import inspect
import json
import math
import re
import urllib.parse
from typing import Any

from fastmcp import FastMCP

from izmir_open_data.core.client import IzmirClient

# Initialize FastMCP server
mcp = FastMCP("izmir-open-data")

DISALLOWED_NAMESPACES = {
    "close",
    "fetch_raw",
    "get",
    "get_ckan",
    "get_ckan_dump",
    "get_csv",
    "cache",
    "clear_cache",
    "retry_config",
    "default_timeout",
    "api_key",
    "base_url",
    "ckan_base_url",
    "ckan_dump_base_url",
}

MAX_RESPONSE_BYTES = 64 * 1024
MAX_SEARCH_LIMIT = 50
MAX_DATASTORE_LIMIT = 100
MAX_RESOURCE_LIMIT = 20
MAX_FIELD_LIMIT = 100
MAX_FILTER_COUNT = 50
MAX_FIELDS_PER_QUERY = 50
_DISALLOWED_FILTER_KEYS = {"__proto__", "constructor", "prototype"}


def _check_response_size(payload: Any) -> Any:
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_RESPONSE_BYTES:
        raise ValueError(
            f"Araç sonucu {MAX_RESPONSE_BYTES} baytlık yanıt sınırını aşıyor. Limiti düşürün veya daha az alan seçin."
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
    if not query or not query.strip() or len(query) > 500:
        raise ValueError(
            "'query' boş olmayan ve 500 karakteri aşmayan bir metin olmalıdır."
        )
    if limit < 1 or limit > MAX_SEARCH_LIMIT:
        raise ValueError(f"'limit' 1 ile {MAX_SEARCH_LIMIT} arasında olmalıdır.")
    if offset < 0:
        raise ValueError("'offset' negatif olamaz.")

    async with IzmirClient() as client:
        res = await client.ckan.search_packages(
            query.strip(),
            rows=limit,
            start=offset,
            fq=fq.strip() if fq and fq.strip() else None,
            sort=sort.strip() if sort and sort.strip() else None,
        )
        results = res.get("results", []) if isinstance(res, dict) else []
        return _check_response_size(
            {
                "count": res.get("count", len(results)) if isinstance(res, dict) else 0,
                "limit": limit,
                "offset": offset,
                "results": [_dataset_summary(pkg) for pkg in results],
            }
        )


@mcp.tool()
async def inspect_dataset(dataset: str, resource_limit: int = 20) -> dict[str, Any]:
    """Inspect a CKAN dataset, its resources, and queryable datastore field schemas."""
    if not dataset or not dataset.strip() or len(dataset) > 1000:
        raise ValueError("'dataset' boş olmayan bir metin olmalıdır.")
    if resource_limit < 1 or resource_limit > MAX_RESOURCE_LIMIT:
        raise ValueError(
            f"'resource_limit' 1 ile {MAX_RESOURCE_LIMIT} arasında olmalıdır."
        )

    async with IzmirClient() as client:
        pkg = await client.ckan.get_package(dataset.strip())
        all_resources = pkg.get("resources", []) if isinstance(pkg, dict) else []
        resources: list[dict[str, Any]] = []
        schema_errors = False

        for resource in all_resources[:resource_limit]:
            inspected = _resource_summary(resource)
            if inspected["datastore_active"] and inspected["id"]:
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
                    schema_errors = True
                    inspected["schema_error"] = str(exc)
            resources.append(inspected)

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
    if not resource_id or not resource_id.strip() or len(resource_id) > 1000:
        raise ValueError("'resource_id' boş olmayan bir metin olmalıdır.")
    if limit < 1 or limit > MAX_DATASTORE_LIMIT:
        raise ValueError(f"'limit' 1 ile {MAX_DATASTORE_LIMIT} arasında olmalıdır.")
    if offset < 0:
        raise ValueError("'offset' negatif olamaz.")

    valid_filters = _validate_filters(filters)
    valid_fields = _validate_fields(fields)

    async with IzmirClient() as client:
        res = await client.ckan.search_datastore(
            resource_id.strip(),
            q=query,
            filters=valid_filters,
            fields=valid_fields,
            sort=sort,
            limit=limit,
            offset=offset,
        )
        return _check_response_size(res)


@mcp.tool()
async def find_nearby_stops(
    latitude: float, longitude: float, limit: int = 10
) -> dict[str, Any]:
    """Find nearest ESHOT bus stops for the given WGS84 latitude and longitude."""
    if not (-90.0 <= latitude <= 90.0):
        raise ValueError("'latitude' -90 ile 90 arasında olmalıdır.")
    if not (-180.0 <= longitude <= 180.0):
        raise ValueError("'longitude' -180 ile 180 arasında olmalıdır.")
    if limit < 1 or limit > 50:
        raise ValueError("'limit' 1 ile 50 arasında olmalıdır.")

    async with IzmirClient() as client:
        raw_stops = await client.eshot.get_yakin_durak_list(latitude, longitude)
        stops_list = raw_stops if isinstance(raw_stops, list) else []
        sorted_stops = sorted(
            stops_list,
            key=lambda s: (
                s.get("mesafe", float("inf")) if isinstance(s, dict) else float("inf")
            ),
        )[:limit]
        return _check_response_size(
            {
                "latitude": latitude,
                "longitude": longitude,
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
    if not resource_id or not resource_id.strip() or len(resource_id) > 1000:
        raise ValueError("'resource_id' boş olmayan bir metin olmalıdır.")
    if sample_limit < 1 or sample_limit > 1000:
        raise ValueError("'sample_limit' 1 ile 1000 arasında olmalıdır.")
    if top_n < 1 or top_n > 100:
        raise ValueError("'top_n' 1 ile 100 arasında olmalıdır.")

    clean_group = group_by.strip() if group_by and group_by.strip() else None

    async with IzmirClient() as client:
        res = await client.ckan.search_datastore(
            resource_id.strip(), limit=sample_limit if clean_group else 0
        )
        raw_fields = res.get("fields", []) if isinstance(res, dict) else []
        fields = [_field_summary(f) for f in raw_fields[:MAX_FIELD_LIMIT]]
        records = res.get("records", []) if isinstance(res, dict) else []

        payload: dict[str, Any] = {
            "resource_id": resource_id.strip(),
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
            payload["breakdown"] = sorted_items[:top_n]
            payload["breakdown_truncated"] = len(sorted_items) > top_n

        return _check_response_size(payload)


@mcp.tool()
async def list_endpoints() -> list[str]:
    """
    List all available namespaces and their endpoints in the Izmir Open Data API.
    Returns a list of strings in the format "namespace.method_name: Description".
    LLMs can use this to discover what data they can fetch.
    """
    endpoints = []
    async with IzmirClient() as client:
        for attr_name in sorted(dir(client)):
            if attr_name.startswith("_") or attr_name in DISALLOWED_NAMESPACES:
                continue

            attr_val = getattr(client, attr_name)
            if (
                hasattr(attr_val, "__class__")
                and "Endpoint" in attr_val.__class__.__name__
            ):
                for method_name in sorted(dir(attr_val)):
                    if method_name.startswith("_"):
                        continue
                    method = getattr(attr_val, method_name)
                    if callable(method):
                        doc = inspect.getdoc(method) or "No description available."
                        short_doc = doc.strip().split("\n")[0]
                        endpoints.append(f"{attr_name}.{method_name}: {short_doc}")

    return endpoints


@mcp.tool()
async def get_dataset(dataset_id: str) -> dict | list:
    """
    Fetch a dataset from the Izmir Open Data API using raw ibb/ dataset id.
    DEPRECATED for direct LLM use: Prefer to use call_endpoint instead.

    Args:
        dataset_id: The ID of the dataset to fetch (e.g., 'cbs/hastaneler')
    """
    unquoted = urllib.parse.unquote(dataset_id)
    if ".." in unquoted or not re.match(r"^[a-zA-Z0-9_\-/]+$", dataset_id):
        raise ValueError("Geçersiz veya güvensiz dataset_id formatı.")

    async with IzmirClient() as client:
        return await client.get(f"ibb/{dataset_id}")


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
    if namespace in DISALLOWED_NAMESPACES or namespace.startswith("_"):
        return f"Error: Unauthorized or invalid namespace: '{namespace}'."

    async with IzmirClient() as client:
        if not hasattr(client, namespace):
            return f"Error: Namespace '{namespace}' not found."

        ns_obj = getattr(client, namespace)
        if not (
            hasattr(ns_obj, "__class__") and "Endpoint" in ns_obj.__class__.__name__
        ):
            return f"Error: '{namespace}' is not a valid API endpoint namespace."

        if not hasattr(ns_obj, endpoint_name) or endpoint_name.startswith("_"):
            return f"Error: Endpoint '{endpoint_name}' not found in namespace '{namespace}'."

        method = getattr(ns_obj, endpoint_name)
        if not callable(method):
            return f"Error: '{endpoint_name}' is not callable."

        try:
            pos_args = args or []
            kw_args = kwargs_dict or {}

            if inspect.iscoroutinefunction(method):
                result = await method(*pos_args, **kw_args)
            else:
                result = method(*pos_args, **kw_args)

            if hasattr(result, "model_dump"):
                return result.model_dump()
            elif (
                isinstance(result, list)
                and len(result) > 0
                and hasattr(result[0], "model_dump")
            ):
                return [item.model_dump() for item in result]

            return result
        except Exception as e:
            return f"Error calling {namespace}.{endpoint_name}: {str(e)}"


def main() -> None:
    """Run the MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
