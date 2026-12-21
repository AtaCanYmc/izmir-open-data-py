import csv
import json
import math
import urllib.parse
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Coroutine, Iterable
from contextlib import aclosing
from typing import TYPE_CHECKING, Any, TypeVar

import httpx

from izmir_open_data.core.csv_utils import iter_csv_records, parse_csv_row
from izmir_open_data.core.exceptions import (
    APIError,
    NetworkError,
    ParsingError,
    TimeoutError,
)
from izmir_open_data.core.retry import parse_retry_after
from izmir_open_data.core.security import (
    MAX_REDIRECTS,
    REDIRECT_STATUS_CODES,
    extract_origin,
    validate_external_url,
)

if TYPE_CHECKING:
    from izmir_open_data.core.client import IzmirClient

T = TypeVar("T")


async def stream_batches(
    fetch_batch_fn: Callable[[int, int], Coroutine[Any, Any, list[T]]],
    batch_size: int = 100,
    max_records: int | float = math.inf,
    initial_offset: int = 0,
) -> AsyncIterator[list[T]]:
    """Yield batches of records using an async paging function."""
    current_offset = initial_offset
    total_yielded = 0

    while total_yielded < max_records:
        limit = int(min(batch_size, max_records - total_yielded))
        batch = await fetch_batch_fn(current_offset, limit)
        if not batch:
            break

        yield batch
        total_yielded += len(batch)
        current_offset += len(batch)

        if len(batch) < limit:
            break


async def stream_records(
    fetch_batch_fn: Callable[[int, int], Coroutine[Any, Any, list[T]]],
    batch_size: int = 100,
    max_records: int | float = math.inf,
    initial_offset: int = 0,
) -> AsyncIterator[T]:
    """Yield records one by one using an async paging function."""
    async for batch in stream_batches(
        fetch_batch_fn=fetch_batch_fn,
        batch_size=batch_size,
        max_records=max_records,
        initial_offset=initial_offset,
    ):
        for item in batch:
            yield item


async def paginate_packages(
    client: "IzmirClient",
    query: str | None = None,
    *,
    page_size: int = 50,
    start_offset: int = 0,
    max_pages: int | None = None,
    max_items: int | None = None,
    fq: str | None = None,
    sort: str | None = None,
) -> AsyncIterator[list[dict[str, Any]]]:
    """Async generator yielding pages of CKAN catalog packages."""
    safe_page_size = max(1, int(page_size))
    offset = max(0, int(start_offset))
    pages_fetched = 0
    total_yielded = 0

    while True:
        if max_pages is not None and pages_fetched >= max_pages:
            break
        if max_items is not None and total_yielded >= max_items:
            break

        remaining = (
            max_items - total_yielded if max_items is not None else safe_page_size
        )
        rows = min(safe_page_size, remaining)
        res = await client.ckan.search_packages(
            query, rows=rows, start=offset, fq=fq, sort=sort
        )
        batch = res.get("results", []) if isinstance(res, dict) else []
        if not batch:
            break
        if max_items is not None:
            batch = batch[:remaining]

        yield batch
        pages_fetched += 1
        total_yielded += len(batch)
        offset += len(batch)

        count = res.get("count")
        if isinstance(count, int) and not isinstance(count, bool) and count >= 0:
            if offset >= count:
                break
        elif len(batch) < rows:
            break


async def paginate_datastore(
    client: "IzmirClient",
    resource_id: str,
    *,
    page_size: int = 100,
    start_offset: int = 0,
    max_pages: int | None = None,
    max_items: int | None = None,
    q: str | None = None,
    filters: dict[str, Any] | None = None,
    sort: str | None = None,
    fields: list[str] | str | None = None,
) -> AsyncIterator[list[dict[str, Any]]]:
    """Async generator yielding pages of CKAN Datastore records."""
    safe_page_size = max(1, int(page_size))
    offset = max(0, int(start_offset))
    pages_fetched = 0
    total_yielded = 0

    while True:
        if max_pages is not None and pages_fetched >= max_pages:
            break
        if max_items is not None and total_yielded >= max_items:
            break

        remaining = (
            max_items - total_yielded if max_items is not None else safe_page_size
        )
        limit = min(safe_page_size, remaining)
        res = await client.ckan.search_datastore(
            resource_id,
            q=q,
            filters=filters,
            limit=limit,
            offset=offset,
            sort=sort,
            fields=fields,
        )
        batch = res.get("records", []) if isinstance(res, dict) else []
        if not batch:
            break
        if max_items is not None:
            batch = batch[:remaining]

        yield batch
        pages_fetched += 1
        total_yielded += len(batch)
        offset += len(batch)

        total = res.get("total")
        if isinstance(total, int) and not isinstance(total, bool) and total >= 0:
            if offset >= total:
                break
        elif len(batch) < limit:
            break


async def stream_csv_rows(
    client: "IzmirClient",
    url: str,
    *,
    delimiter: str = ";",
    max_rows: int | None = None,
    parse_numbers: bool = True,
    string_columns: Iterable[str] | None = None,
    timeout: float | None = None,
    allowed_csv_hosts: Iterable[str] | None = None,
) -> AsyncGenerator[dict[str, Any], None]:
    """Stream complete CSV records without loading the full file into memory."""
    effective_timeout = client.default_timeout if timeout is None else timeout
    effective_hosts = (
        client.allowed_csv_hosts if allowed_csv_hosts is None else allowed_csv_hosts
    )
    validate_external_url(url, allowed_hosts=effective_hosts)
    if max_rows is not None and max_rows <= 0:
        return

    str_cols = set(string_columns) if string_columns is not None else None
    headers: list[str] | None = None
    yielded = 0
    current_url = url

    for redirects_followed in range(MAX_REDIRECTS + 1):
        request_url = current_url
        req_headers: dict[str, str] = {}
        if client.api_key and extract_origin(current_url) == client._auth_origin:
            req_headers["Authorization"] = f"Bearer {client.api_key}"

        try:
            async with client._client.stream(
                "GET",
                current_url,
                timeout=effective_timeout,
                headers=req_headers,
                follow_redirects=False,
            ) as response:
                if (
                    response.status_code in REDIRECT_STATUS_CODES
                    and "location" in response.headers
                ):
                    if redirects_followed >= MAX_REDIRECTS:
                        raise APIError(
                            f"Too many redirects ({MAX_REDIRECTS})",
                            response.status_code,
                            url=current_url,
                        )
                    next_url = urllib.parse.urljoin(
                        current_url, response.headers["location"]
                    )
                    validate_external_url(next_url, allowed_hosts=effective_hosts)
                    current_url = next_url
                    continue

                if not response.is_success:
                    raise APIError(
                        f"CSV API response error: {response.status_code}",
                        response.status_code,
                        retry_after_ms=parse_retry_after(
                            response.headers.get("Retry-After")
                        ),
                        url=current_url,
                    )

                async with aclosing(
                    iter_csv_records(response.aiter_text(), delimiter)
                ) as records:
                    async for values in records:
                        if headers is None:
                            headers = [cell.strip() for cell in values]
                            continue

                        yield parse_csv_row(
                            values,
                            headers,
                            parse_numbers=parse_numbers,
                            string_columns=str_cols,
                        )
                        yielded += 1
                        if max_rows is not None and yielded >= max_rows:
                            return
                return
        except httpx.TimeoutException as exc:
            raise TimeoutError(effective_timeout * 1000.0, url=request_url) from exc
        except httpx.RequestError as exc:
            raise NetworkError(f"Ağ hatası: {exc}", url=request_url) from exc
        except csv.Error as exc:
            raise ParsingError(
                f"CSV ayrıştırma hatası: {exc}", url=request_url
            ) from exc


async def stream_datastore_ndjson(
    client: "IzmirClient",
    resource_id: str,
    *,
    page_size: int = 100,
    start_offset: int = 0,
    max_pages: int | None = None,
    max_items: int | None = None,
    q: str | None = None,
    filters: dict[str, Any] | None = None,
    sort: str | None = None,
    fields: list[str] | str | None = None,
) -> AsyncIterator[str]:
    """Stream CKAN Datastore records as NDJSON lines."""
    async for page in paginate_datastore(
        client,
        resource_id,
        page_size=page_size,
        start_offset=start_offset,
        max_pages=max_pages,
        max_items=max_items,
        q=q,
        filters=filters,
        sort=sort,
        fields=fields,
    ):
        for record in page:
            yield json.dumps(record, ensure_ascii=False)
