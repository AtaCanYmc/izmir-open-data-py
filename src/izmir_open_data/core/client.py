import json
import urllib.parse
from collections.abc import Iterable, Mapping
from functools import lru_cache
from typing import Any, get_args, get_origin

import httpx
from pydantic import TypeAdapter
from pydantic import ValidationError as PydanticValidationError

from izmir_open_data.core.cache import CacheProvider, MemoryCache
from izmir_open_data.core.csv_utils import parse_csv_records
from izmir_open_data.core.exceptions import (
    APIError,
    NetworkError,
    ParsingError,
    TimeoutError,
    ValidationError,
)
from izmir_open_data.core.retry import (
    RetryConfig,
    execute_with_retry,
    parse_retry_after,
)
from izmir_open_data.core.security import (
    DEFAULT_ALLOWED_CSV_HOSTS,
    MAX_REDIRECTS,
    REDIRECT_STATUS_CODES,
    create_safe_transport,
    extract_origin,
    normalize_hostname,
    validate_base_url,
    validate_ckan_action,
    validate_external_url,
    validate_relative_path,
)
from izmir_open_data.endpoints.afetler import AfetlerEndpoint
from izmir_open_data.endpoints.bisim import BisimEndpoint
from izmir_open_data.endpoints.ckan import CKANEndpoint
from izmir_open_data.endpoints.cografi import CografiEndpoint
from izmir_open_data.endpoints.eczaneler import EczanelerEndpoint
from izmir_open_data.endpoints.egitim import EgitimEndpoint
from izmir_open_data.endpoints.eshot import EshotEndpoint
from izmir_open_data.endpoints.etkinlikler import EtkinliklerEndpoint
from izmir_open_data.endpoints.hizmet import HizmetEndpoint
from izmir_open_data.endpoints.iklim import IklimEndpoint
from izmir_open_data.endpoints.itfaiye import ItfaiyeEndpoint
from izmir_open_data.endpoints.izban import IzbanEndpoint
from izmir_open_data.endpoints.izmirimkart import IzmirimKartEndpoint
from izmir_open_data.endpoints.izsu import IzsuEndpoint
from izmir_open_data.endpoints.iztek import IztekEndpoint
from izmir_open_data.endpoints.izum import IzumEndpoint
from izmir_open_data.endpoints.kamu import KamuEndpoint
from izmir_open_data.endpoints.kutuphane import KutuphaneEndpoint
from izmir_open_data.endpoints.metro import MetroEndpoint
from izmir_open_data.endpoints.muhtarliklar import MuhtarliklarEndpoint
from izmir_open_data.endpoints.otopark import OtoparkEndpoint
from izmir_open_data.endpoints.pazarlar import PazarlarEndpoint
from izmir_open_data.endpoints.plaj import PlajEndpoint
from izmir_open_data.endpoints.saglik import SaglikEndpoint
from izmir_open_data.endpoints.sosyal import SosyalEndpoint
from izmir_open_data.endpoints.spor import SporEndpoint
from izmir_open_data.endpoints.taksi import TaksiEndpoint
from izmir_open_data.endpoints.tarihi import TarihiEndpoint
from izmir_open_data.endpoints.trafik import TrafikEndpoint
from izmir_open_data.endpoints.tramvay import TramvayEndpoint
from izmir_open_data.endpoints.tren import TrenEndpoint
from izmir_open_data.endpoints.turuncucember import TuruncuCemberEndpoint
from izmir_open_data.endpoints.tuvalet import TuvaletEndpoint
from izmir_open_data.endpoints.vapur import VapurEndpoint
from izmir_open_data.endpoints.wizmirnet import WizmirnetEndpoint


@lru_cache(maxsize=128)
def _cached_type_adapter(model: Any) -> TypeAdapter[Any]:
    return TypeAdapter(model)


def _get_type_adapter(model: Any) -> TypeAdapter[Any]:
    try:
        return _cached_type_adapter(model)
    except TypeError:
        return TypeAdapter(model)


def _parse_json_response(response: httpx.Response, url: str) -> Any:
    try:
        return response.json()
    except (ValueError, json.JSONDecodeError) as exc:
        raise ParsingError(f"Geçersiz JSON yanıtı: {exc}", url=url) from exc


def _validate_response_model(data: Any, response_model: Any, url: str) -> Any:
    try:
        return _get_type_adapter(response_model).validate_python(data)
    except PydanticValidationError as exc:
        details = [
            f"{'.'.join(str(part) for part in err.get('loc', ()))}: {err.get('msg', '')}".lstrip(
                ": "
            )
            for err in exc.errors()
        ]
        raise ValidationError(
            f"Yanıt doğrulama hatası ({len(details)} hata)",
            details=details,
            url=url,
        ) from exc


def _format_model_key(model: Any) -> str:
    origin = get_origin(model)
    if origin is not None:
        origin_key = _format_model_key(origin)
        args = get_args(model)
        if args:
            args_key = ",".join(_format_model_key(arg) for arg in args)
            return f"{origin_key}[{args_key}]"
        return origin_key
    if isinstance(model, type):
        return f"{model.__module__}.{model.__qualname__}"
    return repr(model)


def _response_model_cache_key(response_model: Any) -> str:
    if response_model is None:
        return ""
    return f":model={_format_model_key(response_model)}"


class IzmirClient:
    """Async client for Izmir Open Data API."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://openapi.izmir.bel.tr/api/",
        ckan_base_url: str = "https://acikveri.bizizmir.com/api/3/action/",
        ckan_dump_base_url: str = "https://acikveri.bizizmir.com/datastore/dump/",
        cache: bool | CacheProvider | None = None,
        retry: bool | RetryConfig | None = None,
        timeout: float = 30.0,
        allowed_csv_hosts: Iterable[str] | None = None,
        *,
        open_data_base_url: str = "https://acikveriwapi.izmir.bel.tr/",
    ):
        self.api_key = api_key
        self.base_url = validate_base_url(base_url, "base_url")
        self.ckan_base_url = validate_base_url(ckan_base_url, "ckan_base_url")
        self.ckan_dump_base_url = validate_base_url(
            ckan_dump_base_url, "ckan_dump_base_url"
        )
        self.open_data_base_url = validate_base_url(
            open_data_base_url, "open_data_base_url"
        )
        self.retry_config = retry
        self.default_timeout = timeout
        self.allowed_csv_hosts: frozenset[str] = (
            frozenset(
                normalize_hostname(h) for h in allowed_csv_hosts if h and h.strip()
            )
            if allowed_csv_hosts is not None
            else DEFAULT_ALLOWED_CSV_HOSTS
        )
        self._auth_origin = extract_origin(self.base_url)

        if cache is True:
            self._cache: CacheProvider | None = MemoryCache()
        elif cache is False or cache is None:
            self._cache = None
        else:
            self._cache = cache

        headers = {"User-Agent": "izmir-open-data-py/0.5.1"}  # x-release-please-version

        self._client = httpx.AsyncClient(
            headers=headers,
            timeout=timeout,
            transport=create_safe_transport(),
            follow_redirects=False,
            trust_env=False,
        )
        self._init_endpoints()

    @property
    def cache(self) -> CacheProvider | None:
        """Active cache provider."""
        return self._cache

    async def clear_cache(self) -> None:
        """Clear all entries in the cache."""
        if self._cache is not None:
            await self._cache.clear()

    def _init_endpoints(self) -> None:
        """Initialize all endpoint namespaces."""
        self.afetler = AfetlerEndpoint(self)
        self.bisim = BisimEndpoint(self)
        self.cografi = CografiEndpoint(self)
        self.eczaneler = EczanelerEndpoint(self)
        self.egitim = EgitimEndpoint(self)
        self.eshot = EshotEndpoint(self)
        self.etkinlikler = EtkinliklerEndpoint(self)
        self.hizmet = HizmetEndpoint(self)
        self.iklim = IklimEndpoint(self)
        self.izban = IzbanEndpoint(self)
        self.izmirimkart = IzmirimKartEndpoint(self)
        self.izsu = IzsuEndpoint(self)
        self.iztek = IztekEndpoint(self)
        self.kamu = KamuEndpoint(self)
        self.kutuphane = KutuphaneEndpoint(self)
        self.metro = MetroEndpoint(self)
        self.muhtarliklar = MuhtarliklarEndpoint(self)
        self.otopark = OtoparkEndpoint(self)
        self.pazarlar = PazarlarEndpoint(self)
        self.plaj = PlajEndpoint(self)
        self.saglik = SaglikEndpoint(self)
        self.sosyal = SosyalEndpoint(self)
        self.spor = SporEndpoint(self)
        self.taksi = TaksiEndpoint(self)
        self.tarihi = TarihiEndpoint(self)
        self.trafik = TrafikEndpoint(self)
        self.tramvay = TramvayEndpoint(self)
        self.tren = TrenEndpoint(self)
        self.vapur = VapurEndpoint(self)
        self.wizmirnet = WizmirnetEndpoint(self)

        # New CKAN and portal modules
        self.ckan = CKANEndpoint(self)
        self.itfaiye = ItfaiyeEndpoint(self)
        self.izum = IzumEndpoint(self)
        self.turuncucember = TuruncuCemberEndpoint(self)
        self.tuvalet = TuvaletEndpoint(self)

    def _build_request_headers(
        self,
        url: str,
        headers: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        req_headers = dict(headers) if headers else {}
        if (
            self.api_key
            and extract_origin(url) == self._auth_origin
            and not any(k.lower() == "authorization" for k in req_headers)
        ):
            req_headers["Authorization"] = f"Bearer {self.api_key}"
        return req_headers

    async def fetch_raw(
        self,
        url: str,
        method: str = "GET",
        *,
        timeout: float | None = None,
        allowed_hosts: Iterable[str] | None = None,
        max_redirects: int = MAX_REDIRECTS,
        **kwargs: Any,
    ) -> httpx.Response:
        """Execute a raw HTTP request with origin-scoped auth, redirect revalidation, and normalized errors."""
        effective_timeout = self.default_timeout if timeout is None else timeout
        current_url = url
        current_method = method
        req_kwargs = dict(kwargs)
        req_kwargs.pop("follow_redirects", None)
        base_headers = dict(req_kwargs.pop("headers", None) or {})
        initial_origin = extract_origin(current_url)

        for redirects_followed in range(max_redirects + 1):
            current_origin = extract_origin(current_url)
            req_headers = self._build_request_headers(current_url, base_headers)
            try:
                response = await self._client.request(
                    current_method,
                    current_url,
                    timeout=effective_timeout,
                    headers=req_headers,
                    follow_redirects=False,
                    **req_kwargs,
                )
            except httpx.TimeoutException as exc:
                raise TimeoutError(
                    effective_timeout * 1000.0,
                    url=current_url,
                ) from exc
            except httpx.RequestError as exc:
                raise NetworkError(f"Ağ hatası: {exc}", url=current_url) from exc

            if (
                response.status_code in REDIRECT_STATUS_CODES
                and "location" in response.headers
            ):
                if redirects_followed >= max_redirects:
                    await response.aclose()
                    raise APIError(
                        f"Too many redirects ({max_redirects})",
                        response.status_code,
                        url=current_url,
                    )

                next_url = urllib.parse.urljoin(
                    current_url, response.headers["location"]
                )
                redirect_allowlist = (
                    allowed_hosts
                    if allowed_hosts is not None
                    else ({initial_origin[1]} | DEFAULT_ALLOWED_CSV_HOSTS)
                )
                await response.aclose()
                validate_external_url(next_url, allowed_hosts=redirect_allowlist)

                next_origin = extract_origin(next_url)
                if next_origin != current_origin or next_origin != initial_origin:
                    for key in list(base_headers.keys()):
                        if key.lower() in (
                            "authorization",
                            "proxy-authorization",
                            "cookie",
                        ):
                            del base_headers[key]

                if response.status_code == 303 or (
                    response.status_code in (301, 302)
                    and current_method.upper() == "POST"
                ):
                    if current_method.upper() not in ("GET", "HEAD"):
                        current_method = "GET"
                        req_kwargs.pop("content", None)
                        req_kwargs.pop("data", None)
                        req_kwargs.pop("json", None)
                req_kwargs.pop("params", None)
                current_url = next_url
                continue

            return response

        raise APIError(f"Too many redirects ({max_redirects})", url=current_url)

    async def get(
        self,
        path: str,
        response_model: Any = None,
        *,
        timeout: float | None = None,
        use_cache: bool = True,
    ) -> Any:
        """Standard API fetch with cache, retry, and path traversal protection."""
        normalized_path = validate_relative_path(path)
        url = f"{self.base_url.rstrip('/')}/{normalized_path}"
        if extract_origin(url) != extract_origin(self.base_url):
            raise ValueError(f"Geçersiz veya güvensiz istek yolu: {path}")
        return await self._get_json(
            url, response_model, timeout=timeout, use_cache=use_cache
        )

    async def get_open_data(
        self,
        path: str,
        response_model: Any = None,
        *,
        params: Mapping[str, str | int | float | bool | None] | None = None,
        timeout: float | None = None,
        use_cache: bool = True,
    ) -> Any:
        """Fetch JSON from the municipality's newer Open Data API."""
        normalized_path = validate_relative_path(path)
        if "?" in normalized_path or "#" in normalized_path:
            raise ValueError("Pass query parameters through params.")
        url = f"{self.open_data_base_url.rstrip('/')}/{normalized_path}"
        if extract_origin(url) != extract_origin(self.open_data_base_url):
            raise ValueError(f"Geçersiz veya güvensiz istek yolu: {path}")
        query = urllib.parse.urlencode(
            sorted(
                (key, str(value).lower() if isinstance(value, bool) else value)
                for key, value in (params or {}).items()
                if value is not None
            )
        )
        if query:
            url += f"?{query}"
        return await self._get_json(
            url, response_model, timeout=timeout, use_cache=use_cache, open_data=True
        )

    async def _get_json(
        self,
        url: str,
        response_model: Any,
        *,
        timeout: float | None,
        use_cache: bool,
        open_data: bool = False,
    ) -> Any:
        prefix = "OPEN_DATA" if open_data else "GET"
        cache_key = f"{prefix}:{url}{_response_model_cache_key(response_model)}"

        if self._cache is not None and use_cache:
            cached = await self._cache.get(cache_key)
            if cached is not None:
                return cached

        async def _fetch():
            response = await self.fetch_raw(url, timeout=timeout)
            if not response.is_success:
                raise APIError(
                    f"API response error: {response.status_code}",
                    response.status_code,
                    retry_after_ms=parse_retry_after(
                        response.headers.get("Retry-After")
                    ),
                    url=url,
                )
            if response.status_code == 204:
                return None
            data = _parse_json_response(response, url)
            if open_data and isinstance(data, dict):
                if data.get("ok") is False or data.get("Kod", 0) not in (0, "0"):
                    status = data.get("statusCode")
                    if isinstance(status, str) and status.isdecimal():
                        status = int(status)
                    if not isinstance(status, int) or not 400 <= status <= 599:
                        status = None
                    raise APIError(
                        str(
                            data.get("errorMessage")
                            or data.get("Mesaj")
                            or "Open Data API error"
                        ),
                        status,
                        retry_after_ms=parse_retry_after(
                            response.headers.get("Retry-After")
                        ),
                        url=url,
                    )
            if response_model is not None:
                return _validate_response_model(data, response_model, url)
            return data

        result = (
            await execute_with_retry(_fetch, self.retry_config)
            if self.retry_config
            else await _fetch()
        )

        if self._cache is not None and use_cache and result is not None:
            await self._cache.set(cache_key, result)

        return result

    async def get_ckan(
        self,
        action: str,
        params: dict[str, Any] | None = None,
        response_model: Any = None,
        *,
        timeout: float | None = None,
        use_cache: bool = True,
    ) -> Any:
        """Fetch from CKAN API with cache, retry, and safety protections."""
        clean_action = validate_ckan_action(action)
        url = f"{self.ckan_base_url.rstrip('/')}/{clean_action}"
        if extract_origin(url) != extract_origin(self.ckan_base_url):
            raise ValueError(f"Geçersiz veya güvensiz CKAN aksiyonu: {action}")
        query_params = params or {}

        # Canonicalize query params once for both cache key and request
        formatted_params: dict[str, Any] = {}
        for k, v in query_params.items():
            if v is None:
                continue
            if isinstance(v, (dict, list)):
                formatted_params[k] = json.dumps(
                    v, sort_keys=True, separators=(",", ":")
                )
            else:
                formatted_params[k] = v

        encoded_qs = urllib.parse.urlencode(sorted(formatted_params.items()))
        model_suffix = _response_model_cache_key(response_model)
        cache_key = (
            f"CKAN:{url}?{encoded_qs}{model_suffix}"
            if encoded_qs
            else f"CKAN:{url}{model_suffix}"
        )

        if self._cache is not None and use_cache:
            cached = await self._cache.get(cache_key)
            if cached is not None:
                return cached

        async def _fetch():
            response = await self.fetch_raw(
                url, params=formatted_params, timeout=timeout
            )
            if not response.is_success:
                raise APIError(
                    f"CKAN API response error: {response.status_code}",
                    response.status_code,
                    retry_after_ms=parse_retry_after(
                        response.headers.get("Retry-After")
                    ),
                    url=url,
                )

            data = _parse_json_response(response, url)
            if not isinstance(data, dict):
                raise ParsingError(
                    "Beklenmeyen CKAN yanıt biçimi: JSON nesnesi bekleniyordu.",
                    url=url,
                )
            if data.get("success"):
                res = data.get("result")
                if response_model is not None:
                    return _validate_response_model(res, response_model, url)
                return res
            raw_error = data.get("error")
            if isinstance(raw_error, dict):
                error_msg = str(
                    raw_error.get("message")
                    or raw_error.get("__type")
                    or "Unknown CKAN error"
                )
            elif raw_error is not None:
                error_msg = str(raw_error)
            else:
                error_msg = "Unknown CKAN error"
            raise APIError(f"CKAN Error: {error_msg}", url=url)

        result = (
            await execute_with_retry(_fetch, self.retry_config)
            if self.retry_config
            else await _fetch()
        )

        if self._cache is not None and use_cache and result is not None:
            await self._cache.set(cache_key, result)

        return result

    async def get_ckan_dump(
        self,
        resource_id: str,
        response_model: Any = None,
        *,
        timeout: float | None = None,
        use_cache: bool = True,
    ) -> Any:
        """Fetch from CKAN Dump API with URL encoding."""
        stripped_id = resource_id.strip()
        if not stripped_id:
            raise ValueError("Geçersiz veya boş resource_id.")
        clean_id = urllib.parse.quote(stripped_id, safe="")
        url = f"{self.ckan_dump_base_url.rstrip('/')}/{clean_id}?format=json"
        cache_key = f"DUMP:{url}{_response_model_cache_key(response_model)}"

        if self._cache is not None and use_cache:
            cached = await self._cache.get(cache_key)
            if cached is not None:
                return cached

        async def _fetch():
            response = await self.fetch_raw(url, timeout=timeout)
            if not response.is_success:
                raise APIError(
                    f"CKAN Dump API response error: {response.status_code}",
                    response.status_code,
                    retry_after_ms=parse_retry_after(
                        response.headers.get("Retry-After")
                    ),
                    url=url,
                )

            data = _parse_json_response(response, url)
            if response_model is not None:
                return _validate_response_model(data, response_model, url)
            return data

        result = (
            await execute_with_retry(_fetch, self.retry_config)
            if self.retry_config
            else await _fetch()
        )

        if self._cache is not None and use_cache and result is not None:
            await self._cache.set(cache_key, result)

        return result

    async def get_csv(
        self,
        url: str,
        delimiter: str = ";",
        *,
        parse_numbers: bool = True,
        string_columns: Iterable[str] | None = None,
        timeout: float | None = None,
        use_cache: bool = True,
        allowed_csv_hosts: Iterable[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch and parse CSV data with RFC-4180, BOM, SSRF, and prototype-pollution protection."""
        effective_hosts = (
            self.allowed_csv_hosts if allowed_csv_hosts is None else allowed_csv_hosts
        )
        validate_external_url(url, allowed_hosts=effective_hosts)

        str_cols_key = (
            ",".join(sorted(set(string_columns))) if string_columns is not None else ""
        )
        cache_key = f"CSV:{url}:{delimiter}:{parse_numbers}:{str_cols_key}"

        if self._cache is not None and use_cache:
            cached = await self._cache.get(cache_key)
            if cached is not None:
                return cached

        async def _fetch():
            response = await self.fetch_raw(
                url,
                timeout=timeout,
                allowed_hosts=effective_hosts,
            )
            if not response.is_success:
                raise APIError(
                    f"CSV API response error: {response.status_code}",
                    response.status_code,
                    retry_after_ms=parse_retry_after(
                        response.headers.get("Retry-After")
                    ),
                    url=url,
                )

            return parse_csv_records(
                response.text,
                delimiter=delimiter,
                parse_numbers=parse_numbers,
                string_columns=string_columns,
            )

        result = (
            await execute_with_retry(_fetch, self.retry_config)
            if self.retry_config
            else await _fetch()
        )

        if self._cache is not None and use_cache and result is not None:
            await self._cache.set(cache_key, result)

        return result

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    async def __aenter__(self) -> "IzmirClient":
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()
