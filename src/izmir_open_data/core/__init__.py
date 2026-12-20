"""Core client, caching, retry, streaming, and data format utilities."""

from izmir_open_data.core.cache import CacheProvider, MemoryCache
from izmir_open_data.core.client import IzmirClient
from izmir_open_data.core.csv_utils import coerce_csv_cell, parse_csv_records
from izmir_open_data.core.dataframes import normalize_records, to_dataframe, to_polars
from izmir_open_data.core.dates import format_date, normalize_date
from izmir_open_data.core.exceptions import (
    APIError,
    IzmirDataError,
    NetworkError,
    ParsingError,
    TimeoutError,
    ValidationError,
)
from izmir_open_data.core.geojson import (
    extract_coordinates,
    normalize_coordinate,
    to_geojson,
)
from izmir_open_data.core.parquet import read_parquet, to_geoparquet, to_parquet
from izmir_open_data.core.retry import (
    RetryConfig,
    execute_with_retry,
    parse_retry_after,
)
from izmir_open_data.core.stream import stream_batches, stream_records

stream = stream_records

__all__ = [
    "APIError",
    "CacheProvider",
    "IzmirClient",
    "IzmirDataError",
    "MemoryCache",
    "NetworkError",
    "ParsingError",
    "RetryConfig",
    "TimeoutError",
    "ValidationError",
    "coerce_csv_cell",
    "execute_with_retry",
    "extract_coordinates",
    "format_date",
    "normalize_coordinate",
    "normalize_date",
    "normalize_records",
    "parse_csv_records",
    "parse_retry_after",
    "read_parquet",
    "stream",
    "stream_batches",
    "stream_records",
    "to_dataframe",
    "to_geojson",
    "to_geoparquet",
    "to_parquet",
    "to_polars",
]
