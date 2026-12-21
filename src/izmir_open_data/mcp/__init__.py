import asyncio
import inspect
import json
import math
import re
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from fastmcp import FastMCP

from izmir_open_data.core.client import IzmirClient
from izmir_open_data.core.exceptions import IzmirDataError
from izmir_open_data.core.geojson import normalize_coordinate
from izmir_open_data.core.security import validate_relative_path
from izmir_open_data.endpoints.base import BaseEndpoint

# Initialize FastMCP server
mcp = FastMCP("izmir-open-data")

DISALLOWED_NAMESPACES = {
    "close",
    "fetch_raw",
    "get",
    "get_open_data",
    "get_ckan",
    "get_ckan_dump",
    "get_csv",
    "cache",
    "clear_cache",
    "retry_config",
    "default_timeout",
    "api_key",
    "base_url",
    "open_data_base_url",
    "ckan_base_url",
    "ckan_dump_base_url",
    "allowed_csv_hosts",
}

MAX_RESPONSE_BYTES = 64 * 1024
MAX_SEARCH_LIMIT = 50
MAX_DATASTORE_LIMIT = 100
MAX_RESOURCE_LIMIT = 20
MAX_FIELD_LIMIT = 100
MAX_FILTER_COUNT = 50
MAX_FIELDS_PER_QUERY = 50
MAX_QUERY_LENGTH = 500
MAX_FQ_LENGTH = 1000
MAX_SORT_LENGTH = 200
MAX_GROUP_BY_LENGTH = 200
MAX_INSPECT_CONCURRENCY = 5
MAX_SERIALIZATION_DEPTH = 32
_DISALLOWED_FILTER_KEYS = {"__proto__", "constructor", "prototype"}
_DISALLOWED_KWARGS = {"allowed_csv_hosts", "__proto__", "constructor", "prototype"}
_RESOURCE_ID_RE = re.compile(r"^[a-zA-Z0-9_\-]+\Z")
_DATASET_ID_RE = re.compile(r"^[a-zA-Z0-9_\-]+(?:/[a-zA-Z0-9_\-]+)*\Z")


def _has_control_chars(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def _validate_int_range(
    value: Any, name: str, min_val: int, max_val: int | None = None
) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"'{name}' geçerli bir tam sayı olmalıdır.")
    if value < min_val or (max_val is not None and value > max_val):
        if max_val is not None:
            raise ValueError(f"'{name}' {min_val} ile {max_val} arasında olmalıdır.")
        raise ValueError(f"'{name}' en az {min_val} olmalıdır.")
    return value


def _validate_finite_float(
    value: Any, name: str, min_val: float, max_val: float
) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError(f"'{name}' sonlu bir sayı olmalıdır.")
    fval = float(value)
    if not (min_val <= fval <= max_val):
        raise ValueError(f"'{name}' {min_val} ile {max_val} arasında olmalıdır.")
    return fval


def _validate_optional_text(value: str | None, name: str, max_len: int) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > max_len or _has_control_chars(value):
        raise ValueError(
            f"'{name}' en fazla {max_len} karakterlik geçerli bir metin olmalıdır."
        )
    trimmed = value.strip()
    return trimmed if trimmed else None


def _validate_resource_id(resource_id: str) -> str:
    if (
        not isinstance(resource_id, str)
        or not resource_id.strip()
        or len(resource_id) > 1000
    ):
        raise ValueError("'resource_id' boş olmayan bir metin olmalıdır.")
    clean = resource_id.strip()
    if not _RESOURCE_ID_RE.fullmatch(clean):
        raise ValueError("Geçersiz veya güvensiz 'resource_id' formatı.")
    return clean


def _parse_distance(stop: Any) -> float:
    if not isinstance(stop, dict):
        return float("inf")
    val = normalize_coordinate(stop.get("mesafe"))
    if val is None or val < 0:
        return float("inf")
    return val


def _serialize_result(
    value: Any, *, _depth: int = 0, _seen: set[int] | None = None
) -> Any:
    if _depth > MAX_SERIALIZATION_DEPTH:
        raise ValueError("Araç sonucu izin verilen maksimum iç içe derinliği aşıyor.")

    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Araç sonucu geçersiz sayısal değer (NaN/Inf) içeriyor.")
        return value
    if isinstance(value, Decimal):
        fval = float(value)
        if not math.isfinite(fval):
            raise ValueError("Araç sonucu geçersiz sayısal değer (NaN/Inf) içeriyor.")
        return fval
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Enum):
        return _serialize_result(value.value, _depth=_depth + 1, _seen=_seen)

    seen = set() if _seen is None else _seen
    if hasattr(value, "model_dump"):
        obj_id = id(value)
        if obj_id in seen:
            raise ValueError("Araç sonucu döngüsel referans içeriyor.")
        seen.add(obj_id)
        try:
            try:
                dumped = value.model_dump(mode="json")
            except TypeError:
                dumped = value.model_dump()
            return _serialize_result(dumped, _depth=_depth + 1, _seen=seen)
        finally:
            seen.remove(obj_id)

    if isinstance(value, (list, tuple)):
        obj_id = id(value)
        if obj_id in seen:
            raise ValueError("Araç sonucu döngüsel referans içeriyor.")
        seen.add(obj_id)
        try:
            return [
                _serialize_result(item, _depth=_depth + 1, _seen=seen) for item in value
            ]
        finally:
            seen.remove(obj_id)

    if isinstance(value, dict):
        obj_id = id(value)
        if obj_id in seen:
            raise ValueError("Araç sonucu döngüsel referans içeriyor.")
        seen.add(obj_id)
        try:
            return {
                str(k): _serialize_result(v, _depth=_depth + 1, _seen=seen)
                for k, v in value.items()
            }
        finally:
            seen.remove(obj_id)

    raise ValueError("Araç sonucu JSON olarak serileştirilemiyor.")


def _check_response_size(payload: Any) -> Any:
    try:
        encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode(
            "utf-8"
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Araç sonucu JSON olarak serileştirilemiyor.") from exc
    if len(encoded) > MAX_RESPONSE_BYTES:
        raise ValueError(
            f"Araç sonucu {MAX_RESPONSE_BYTES} baytlık yanıt sınırını aşıyor ({len(encoded)} bayt). "
            "Limiti düşürün veya daha az alan seçin."
        )
    return payload


def _dataset_summary(pkg: dict[str, Any]) -> dict[str, Any]:
    notes = pkg.get("notes") or ""
    org = pkg.get("organization")
    return {
        "id": pkg.get("id"),
        "name": pkg.get("name"),
        "title": pkg.get("title"),
        "notes": notes[:500] if notes else None,
        "notes_truncated": len(notes) > 500,
        "organization": (
            {"name": org.get("name"), "title": org.get("title")}
            if isinstance(org, dict)
            else None
        ),
        "num_resources": pkg.get("num_resources"),
        "tags": [
            t.get("name") for t in (pkg.get("tags") or [])[:10] if isinstance(t, dict)
        ],
    }


def _resource_summary(resource: dict[str, Any]) -> dict[str, Any]:
    desc = resource.get("description") or ""
    return {
        "id": resource.get("id"),
        "name": resource.get("name"),
        "description": desc[:500] if desc else None,
        "description_truncated": len(desc) > 500,
        "format": resource.get("format"),
        "url": resource.get("url"),
        "datastore_active": resource.get("datastore_active") is True,
    }


def _field_summary(field: dict[str, Any]) -> dict[str, Any]:
    raw_info = field.get("info")
    info: dict[str, Any] = raw_info if isinstance(raw_info, dict) else {}
    notes = info.get("notes") or ""
    return {
        "id": field.get("id"),
        "type": field.get("type"),
        "label": info.get("label"),
        "notes": notes[:200] if notes else None,
        "notes_truncated": len(notes) > 200,
    }


def _validate_filters(filters: dict[str, Any] | None) -> dict[str, Any] | None:
    if filters is None:
        return None
    if not isinstance(filters, dict) or len(filters) > MAX_FILTER_COUNT:
        raise ValueError(
            f"'filters' en fazla {MAX_FILTER_COUNT} kayıt içeren bir nesne olmalıdır."
        )
    cleaned: dict[str, Any] = {}
    for key, val in filters.items():
        if (
            not isinstance(key, str)
            or not key.strip()
            or len(key) > 200
            or key in _DISALLOWED_FILTER_KEYS
            or not isinstance(val, (str, int, float, bool))
            or (isinstance(val, float) and not math.isfinite(val))
            or (isinstance(val, str) and len(val) > 1000)
        ):
            raise ValueError("Geçersiz filtre alan adı veya değeri.")
        cleaned[key] = val
    return cleaned


def _validate_fields(fields: list[str] | None) -> list[str] | None:
    if fields is None:
        return None
    if not isinstance(fields, list) or len(fields) > MAX_FIELDS_PER_QUERY:
        raise ValueError(
            f"'fields' en fazla {MAX_FIELDS_PER_QUERY} alan adı içeren bir liste olmalıdır."
        )
    cleaned: list[str] = []
    for field in fields:
        if not isinstance(field, str) or not field.strip() or len(field) > 200:
            raise ValueError(
                "Her alan adı boş olmayan ve 200 karakteri aşmayan bir metin olmalıdır."
            )
        cleaned.append(field.strip())
    return cleaned


@mcp.tool()
async def search_datasets(
    query: str,
    limit: int = 10,
    offset: int = 0,
    fq: str | None = None,
    sort: str | None = None,
) -> dict[str, Any]:
    """Search the CKAN dataset catalog by text and return concise dataset summaries."""
    if (
        not isinstance(query, str)
        or not query.strip()
        or len(query) > MAX_QUERY_LENGTH
        or _has_control_chars(query)
    ):
        raise ValueError(
            f"'query' boş olmayan ve {MAX_QUERY_LENGTH} karakteri aşmayan bir metin olmalıdır."
        )
    valid_limit = _validate_int_range(limit, "limit", 1, MAX_SEARCH_LIMIT)
    valid_offset = _validate_int_range(offset, "offset", 0)
    valid_fq = _validate_optional_text(fq, "fq", MAX_FQ_LENGTH)
    valid_sort = _validate_optional_text(sort, "sort", MAX_SORT_LENGTH)

    async with IzmirClient() as client:
        res = await client.ckan.search_packages(
            query.strip(),
            rows=valid_limit,
            start=valid_offset,
            fq=valid_fq,
            sort=valid_sort,
        )
        results = res.get("results", []) if isinstance(res, dict) else []
        count = res.get("count", len(results)) if isinstance(res, dict) else 0
        next_offset = valid_offset + len(results)
        has_more = isinstance(count, int) and next_offset < count
        return _check_response_size(
            {
                "count": count,
                "limit": valid_limit,
                "offset": valid_offset,
                "has_more": has_more,
                "next_offset": next_offset if has_more else None,
                "results": [_dataset_summary(pkg) for pkg in results],
            }
        )


@mcp.tool()
async def inspect_dataset(dataset: str, resource_limit: int = 20) -> dict[str, Any]:
    """Inspect a CKAN dataset, its resources, and queryable datastore field schemas."""
    if (
        not isinstance(dataset, str)
        or not dataset.strip()
        or len(dataset) > 1000
        or _has_control_chars(dataset)
        or any(bad in dataset for bad in ("..", "/", "\\", "?", "#"))
    ):
        raise ValueError("'dataset' geçerli ve boş olmayan bir metin olmalıdır.")
    valid_resource_limit = _validate_int_range(
        resource_limit, "resource_limit", 1, MAX_RESOURCE_LIMIT
    )

    async with IzmirClient() as client:
        pkg = await client.ckan.get_package(dataset.strip())
        all_resources = pkg.get("resources", []) if isinstance(pkg, dict) else []
        semaphore = asyncio.Semaphore(MAX_INSPECT_CONCURRENCY)

        async def _inspect_one(resource: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            inspected = _resource_summary(resource)
            had_error = False
            if inspected["datastore_active"] and inspected["id"]:
                async with semaphore:
                    try:
                        schema = await client.ckan.search_datastore(
                            inspected["id"], limit=0
                        )
                        fields = (
                            schema.get("fields", []) if isinstance(schema, dict) else []
                        )
                        inspected["fields"] = [
                            _field_summary(f) for f in fields[:MAX_FIELD_LIMIT]
                        ]
                        inspected["fields_total"] = len(fields)
                        inspected["fields_truncated"] = len(fields) > MAX_FIELD_LIMIT
                    except Exception as exc:
                        had_error = True
                        if isinstance(exc, IzmirDataError):
                            inspected["schema_error"] = f"{exc.code}: {str(exc)[:200]}"
                        else:
                            inspected["schema_error"] = "Şema sorgulanamadı."
            return inspected, had_error

        inspected_pairs = await asyncio.gather(
            *[_inspect_one(res) for res in all_resources[:valid_resource_limit]]
        )
        resources = [pair[0] for pair in inspected_pairs]
        schema_errors = any(pair[1] for pair in inspected_pairs)

        payload: dict[str, Any] = {
            "dataset": _dataset_summary(pkg),
            "resources": resources,
            "resources_returned": len(resources),
            "resources_total": len(all_resources),
            "resources_truncated": len(all_resources) > len(resources),
            "schema_errors": schema_errors,
        }
        return _check_response_size(payload)


@mcp.tool()
async def query_datastore(
    resource_id: str,
    query: str | None = None,
    filters: dict[str, Any] | None = None,
    fields: list[str] | None = None,
    sort: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> dict[str, Any]:
    """Query records from a CKAN Datastore resource with filters, fields, sorting, and pagination."""
    clean_resource_id = _validate_resource_id(resource_id)
    valid_limit = _validate_int_range(limit, "limit", 1, MAX_DATASTORE_LIMIT)
    valid_offset = _validate_int_range(offset, "offset", 0)
    valid_query = _validate_optional_text(query, "query", MAX_QUERY_LENGTH)
    valid_sort = _validate_optional_text(sort, "sort", MAX_SORT_LENGTH)
    valid_filters = _validate_filters(filters)
    valid_fields = _validate_fields(fields)

    async with IzmirClient() as client:
        res = await client.ckan.search_datastore(
            clean_resource_id,
            q=valid_query,
            filters=valid_filters,
            fields=valid_fields,
            sort=valid_sort,
            limit=valid_limit,
            offset=valid_offset,
        )
        if isinstance(res, dict) and isinstance(res.get("records"), list):
            payload = dict(res)
            total = payload.get("total")
            next_offset = valid_offset + len(payload["records"])
            has_more = isinstance(total, int) and next_offset < total
            payload["has_more"] = has_more
            payload["next_offset"] = next_offset if has_more else None
            return _check_response_size(payload)
        return _check_response_size(res)


@mcp.tool()
async def find_nearby_stops(
    latitude: float, longitude: float, limit: int = 10
) -> dict[str, Any]:
    """Find nearest ESHOT bus stops for the given WGS84 latitude and longitude."""
    valid_lat = _validate_finite_float(latitude, "latitude", -90.0, 90.0)
    valid_lon = _validate_finite_float(longitude, "longitude", -180.0, 180.0)
    valid_limit = _validate_int_range(limit, "limit", 1, 50)

    async with IzmirClient() as client:
        raw_stops = await client.eshot.get_yakin_durak_list(valid_lat, valid_lon)
        stops_list = raw_stops if isinstance(raw_stops, list) else []
        sorted_stops = [
            stop
            for _, stop in sorted(
                enumerate(stops_list),
                key=lambda pair: (_parse_distance(pair[1]), pair[0]),
            )
        ][:valid_limit]
        return _check_response_size(
            {
                "latitude": valid_lat,
                "longitude": valid_lon,
                "total_returned": len(sorted_stops),
                "stops": sorted_stops,
            }
        )


@mcp.tool()
async def summarize_datastore(
    resource_id: str,
    group_by: str | None = None,
    sample_limit: int = 500,
    top_n: int = 20,
) -> dict[str, Any]:
    """Summarize total records, field schema, and optional value distribution for a CKAN Datastore."""
    clean_resource_id = _validate_resource_id(resource_id)
    valid_sample_limit = _validate_int_range(sample_limit, "sample_limit", 1, 1000)
    valid_top_n = _validate_int_range(top_n, "top_n", 1, 100)
    clean_group = _validate_optional_text(group_by, "group_by", MAX_GROUP_BY_LENGTH)

    async with IzmirClient() as client:
        res = await client.ckan.search_datastore(
            clean_resource_id, limit=valid_sample_limit if clean_group else 0
        )
        raw_fields = res.get("fields", []) if isinstance(res, dict) else []
        fields = [_field_summary(f) for f in raw_fields[:MAX_FIELD_LIMIT]]
        records = res.get("records", []) if isinstance(res, dict) else []

        payload: dict[str, Any] = {
            "resource_id": clean_resource_id,
            "total": res.get("total", len(records)) if isinstance(res, dict) else 0,
            "sampled": len(records),
            "field_count": len(raw_fields),
            "fields": fields,
        }

        if clean_group:
            counts: dict[str, int] = {}
            for record in records:
                raw = record.get(clean_group) if isinstance(record, dict) else None
                key = (
                    "(boş)"
                    if raw is None or str(raw).strip() == ""
                    else str(raw).strip()
                )
                counts[key] = counts.get(key, 0) + 1
            sorted_items = [
                {"value": val, "count": cnt}
                for val, cnt in sorted(
                    counts.items(), key=lambda pair: (-pair[1], pair[0])
                )
            ]
            payload["group_by"] = clean_group
            payload["breakdown"] = sorted_items[:valid_top_n]
            payload["breakdown_truncated"] = len(sorted_items) > valid_top_n

        return _check_response_size(payload)


@mcp.tool()
async def list_endpoints(namespace: str | None = None) -> list[str]:
    """
    List all available namespaces and their async endpoints in the Izmir Open Data API.
    Returns a list of strings in the format "namespace.method_name: Description".
    Optionally filter by a single namespace (e.g. 'eczaneler', 'eshot', 'ckan').
    """
    filter_ns = _validate_optional_text(namespace, "namespace", 100)
    endpoints: list[str] = []
    async with IzmirClient() as client:
        for attr_name in sorted(dir(client)):
            if attr_name.startswith("_") or attr_name in DISALLOWED_NAMESPACES:
                continue
            if filter_ns is not None and attr_name != filter_ns:
                continue

            attr_val = getattr(client, attr_name)
            if isinstance(attr_val, BaseEndpoint):
                for method_name in sorted(dir(attr_val)):
                    if method_name.startswith("_"):
                        continue
                    method = getattr(attr_val, method_name)
                    if inspect.iscoroutinefunction(method):
                        doc = inspect.getdoc(method) or "No description available."
                        short_doc = doc.strip().split("\n")[0]
                        endpoints.append(f"{attr_name}.{method_name}: {short_doc}")

    return _check_response_size(endpoints)


@mcp.tool()
async def get_dataset(dataset_id: str) -> dict | list:
    """
    Fetch a dataset from the Izmir Open Data API using raw ibb/ dataset id.
    DEPRECATED for direct LLM use: Prefer to use call_endpoint instead.

    Args:
        dataset_id: The ID of the dataset to fetch (e.g., 'cbs/hastaneler')
    """
    if not isinstance(dataset_id, str) or not _DATASET_ID_RE.fullmatch(dataset_id):
        raise ValueError("Geçersiz veya güvensiz dataset_id formatı.")
    try:
        clean_id = validate_relative_path(dataset_id)
    except ValueError as exc:
        raise ValueError("Geçersiz veya güvensiz dataset_id formatı.") from exc

    async with IzmirClient() as client:
        data = await client.get(f"ibb/{clean_id}")
        return _check_response_size(_serialize_result(data))


@mcp.tool()
async def call_endpoint(
    namespace: str,
    endpoint_name: str,
    kwargs_dict: dict[str, Any] | None = None,
    args: list[Any] | None = None,
) -> dict | list | str:
    """
    Call a specific endpoint from the Izmir Open Data Python Client.
    Use list_endpoints() first to see available namespaces and endpoint_names.

    Args:
        namespace: The namespace (e.g. 'eshot', 'bisim', 'kamu', 'otopark', 'ckan', 'itfaiye', 'tuvalet')
        endpoint_name: The method name (e.g. 'get_istasyon_list', 'search_packages', 'get_akilli_tuvaletler')
        kwargs_dict: Optional dictionary of keyword arguments to pass to the method.
        args: Optional list of positional arguments to pass to the method.
    """
    if (
        not isinstance(namespace, str)
        or namespace in DISALLOWED_NAMESPACES
        or namespace.startswith("_")
    ):
        return f"Error: Unauthorized or invalid namespace: '{namespace}'."

    if args is not None and not isinstance(args, list):
        raise ValueError("'args' bir liste olmalıdır.")
    if kwargs_dict is not None:
        if not isinstance(kwargs_dict, dict):
            raise ValueError("'kwargs_dict' bir sözlük olmalıdır.")
        for key in kwargs_dict:
            if not isinstance(key, str) or key in _DISALLOWED_KWARGS:
                raise ValueError(f"İzin verilmeyen parametre adı: '{key}'.")

    async with IzmirClient() as client:
        if not hasattr(client, namespace):
            return f"Error: Namespace '{namespace}' not found."

        ns_obj = getattr(client, namespace)
        if not isinstance(ns_obj, BaseEndpoint):
            return f"Error: '{namespace}' is not a valid API endpoint namespace."

        if (
            not isinstance(endpoint_name, str)
            or not hasattr(ns_obj, endpoint_name)
            or endpoint_name.startswith("_")
        ):
            return f"Error: Endpoint '{endpoint_name}' not found in namespace '{namespace}'."

        method = getattr(ns_obj, endpoint_name)
        if not inspect.iscoroutinefunction(method):
            raise ValueError(
                f"'{namespace}.{endpoint_name}' doğrudan çağrılabilir bir asenkron uç nokta değil."
            )

        pos_args = args or []
        kw_args = kwargs_dict or {}
        try:
            result = await method(*pos_args, **kw_args)
        except TypeError as exc:
            raise ValueError(
                f"'{namespace}.{endpoint_name}' için geçersiz parametreler."
            ) from exc
        serialized = _serialize_result(result)
        return _check_response_size(serialized)


def main() -> None:
    """Run the MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
