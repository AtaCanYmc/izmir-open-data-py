import csv
import json
import math
import urllib.parse
from collections.abc import AsyncIterator, Callable, Coroutine, Iterable
from typing import TYPE_CHECKING, Any, TypeVar

from izmir_open_data.core.csv_utils import parse_csv_row
from izmir_open_data.core.exceptions import APIError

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

        yield batch
        pages_fetched += 1
        total_yielded += len(batch)
        offset += len(batch)

        count = res.get("count", 0) if isinstance(res, dict) else 0
        if len(batch) < rows or (isinstance(count, int) and offset >= count):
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

        yield batch
        pages_fetched += 1
        total_yielded += len(batch)
        offset += len(batch)

        total = res.get("total") if isinstance(res, dict) else None
        if len(batch) < limit or (isinstance(total, int) and offset >= total):
            break


async def stream_csv_rows(
    client: "IzmirClient",
    url: str,
    *,
    delimiter: str = ";",
    max_rows: int | None = None,
    parse_numbers: bool = True,
    string_columns: Iterable[str] | None = None,
    timeout: float = 30.0,
) -> AsyncIterator[dict[str, Any]]:
    """Stream large municipal CSV files line by line without loading the full file into memory."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("CSV istekleri yalnızca HTTP veya HTTPS şemalarını destekler.")

    str_cols = set(string_columns) if string_columns is not None else None
    headers: list[str] | None = None
    yielded = 0

    async with client._client.stream("GET", url, timeout=timeout) as response:
        if not response.is_success:
            raise APIError(
                f"CSV API response error: {response.status_code}",
                response.status_code,
                url=url,
            )

        async for raw_line in response.aiter_lines():
            line = raw_line.rstrip("\r")
            if not line.strip():
                continue
            if headers is None:
                clean = line[1:] if line.startswith("\ufeff") else line
                headers = [
                    cell.strip()
                    for cell in next(csv.reader([clean], delimiter=delimiter))
                ]
                continue

            values = next(csv.reader([line], delimiter=delimiter))
            yield parse_csv_row(
                values,
                headers,
                parse_numbers=parse_numbers,
                string_columns=str_cols,
            )
            yielded += 1
            if max_rows is not None and yielded >= max_rows:
                return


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
