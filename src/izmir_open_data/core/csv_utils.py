import csv
import io
import math
import re
from collections.abc import AsyncGenerator, AsyncIterable, Iterable
from typing import Any

_STRICT_NUMBER_RE = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)$")
_DISALLOWED_HEADERS = {"__proto__", "constructor", "prototype"}


def coerce_csv_cell(value: str, *, parse_numbers: bool = True) -> str | int | float:
    """Safely coerce a CSV cell to int/float only if the entire string is a valid number."""
    if not parse_numbers:
        return value
    if not value or not _STRICT_NUMBER_RE.match(value):
        return value
    try:
        if "." in value:
            num = float(value)
            return num if math.isfinite(num) else value
        return int(value)
    except ValueError:
        return value


def parse_csv_row(
    values: list[str],
    headers: list[str],
    *,
    parse_numbers: bool = True,
    string_columns: set[str] | None = None,
) -> dict[str, Any]:
    """Convert a parsed CSV row and header list into a dictionary with prototype-pollution protection."""
    row: dict[str, Any] = {}
    for idx, header in enumerate(headers):
        if not header or header in _DISALLOWED_HEADERS:
            continue
        raw_val = values[idx].strip() if idx < len(values) else ""
        keep_as_str = not parse_numbers or (
            string_columns is not None and header in string_columns
        )
        row[header] = coerce_csv_cell(raw_val, parse_numbers=not keep_as_str)
    return row


async def iter_csv_records(
    chunks: AsyncIterable[str], delimiter: str = ";"
) -> AsyncGenerator[list[str], None]:
    """Frame complete CSV records from decoded chunks, preserving quoted newlines."""
    parts: list[str] = []
    at_field_start = True
    in_quotes = False
    after_quote = False
    skip_lf = False
    allow_bom = True

    async for chunk in chunks:
        start = 0
        for index, char in enumerate(chunk):
            # A CR outside quotes ends a record, including when CRLF spans chunks.
            if skip_lf:
                skip_lf = False
                if char == "\n":
                    start = index + 1
                    continue

            if allow_bom and not parts and index == start and char == "\ufeff":
                allow_bom = False
                start = index + 1
                continue

            if in_quotes:
                if char == '"':
                    in_quotes = False
                    after_quote = True
                continue

            # Two adjacent quotes inside a quoted field represent a literal quote.
            if after_quote:
                after_quote = False
                if char == '"':
                    in_quotes = True
                    continue

            if char in ("\r", "\n"):
                parts.append(chunk[start:index])
                record = "".join(parts)
                parts.clear()
                start = index + 1
                at_field_start = True
                skip_lf = char == "\r"
                if record.strip():
                    allow_bom = False
                    yield next(csv.reader([record], delimiter=delimiter))
                del record
            elif at_field_start and char == '"':
                in_quotes = True
                at_field_start = False
            else:
                at_field_start = char == delimiter

        if start < len(chunk):
            parts.append(chunk[start:])

    if in_quotes:
        raise csv.Error("Unexpected end of CSV data inside a quoted field")

    record = "".join(parts)
    if record.strip():
        yield next(csv.reader([record], delimiter=delimiter))


def parse_csv_records(
    text: str,
    delimiter: str = ";",
    *,
    parse_numbers: bool = True,
    string_columns: Iterable[str] | None = None,
) -> list[dict[str, Any]]:
    """Parse RFC-4180 CSV text (UTF-8 BOM, CRLF, quoted delimiters) into a list of dicts."""
    normalized = text[1:] if text.startswith("\ufeff") else text
    reader = csv.reader(io.StringIO(normalized), delimiter=delimiter)

    headers: list[str] | None = None
    for row in reader:
        if not row or all(cell.strip() == "" for cell in row):
            continue
        headers = [cell.strip() for cell in row]
        break

    if not headers:
        return []

    str_cols = set(string_columns) if string_columns is not None else None
    results: list[dict[str, Any]] = []
    for row in reader:
        if not row or all(cell.strip() == "" for cell in row):
            continue
        results.append(
            parse_csv_row(
                row,
                headers,
                parse_numbers=parse_numbers,
                string_columns=str_cols,
            )
        )
    return results
