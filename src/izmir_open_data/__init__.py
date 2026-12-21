"""Izmir Open Data Python Client."""

__version__ = "0.5.0"  # x-release-please-version

from .core.cache import CacheProvider, MemoryCache
from .core.client import IzmirClient
from .core.csv_utils import coerce_csv_cell, parse_csv_records
from .core.dataframes import normalize_records, to_dataframe, to_polars
from .core.dates import format_date, normalize_date
from .core.exceptions import (
    APIError,
    IzmirDataError,
    NetworkError,
    ParsingError,
    TimeoutError,
    ValidationError,
)
from .core.geojson import (
    extract_coordinates,
    normalize_coordinate,
    to_geojson,
    to_geojson_feature,
)
from .core.monitoring import (
    DEFAULT_HEALTH_PROBES,
    EndpointHealthResult,
    HealthProbe,
    HealthReport,
    SchemaDriftResult,
    check_api_health,
    check_endpoint_health,
    detect_schema_drift,
)
from .core.parquet import read_parquet, to_geoparquet, to_parquet
from .core.retry import RetryConfig, execute_with_retry, parse_retry_after
from .core.security import DEFAULT_ALLOWED_CSV_HOSTS, sanitize_csv_cell
from .core.stream import (
    paginate_datastore,
    paginate_packages,
    stream_batches,
    stream_csv_rows,
    stream_datastore_ndjson,
    stream_records,
)
from .endpoints.ckan_query_builder import CKANQueryBuilder
from .testing import MockIzmirClient, get_fixture

# Alias IzmirAPI to IzmirClient for parity with izmir-open-data-js
IzmirAPI = IzmirClient

__all__ = [
    "IzmirClient",
    "IzmirAPI",
    "IzmirDataError",
    "APIError",
    "TimeoutError",
    "NetworkError",
    "ValidationError",
    "ParsingError",
    "MemoryCache",
    "CacheProvider",
    "RetryConfig",
    "DEFAULT_ALLOWED_CSV_HOSTS",
    "sanitize_csv_cell",
    "execute_with_retry",
    "parse_retry_after",
    "parse_csv_records",
    "coerce_csv_cell",
    "format_date",
    "normalize_date",
    "normalize_coordinate",
    "extract_coordinates",
    "to_geojson_feature",
    "to_geojson",
    "CKANQueryBuilder",
    "to_dataframe",
    "to_polars",
    "normalize_records",
    "to_parquet",
    "read_parquet",
    "to_geoparquet",
    "stream_records",
    "stream_batches",
    "stream_csv_rows",
    "stream_datastore_ndjson",
    "paginate_packages",
    "paginate_datastore",
    "HealthProbe",
    "HealthReport",
    "EndpointHealthResult",
    "SchemaDriftResult",
    "DEFAULT_HEALTH_PROBES",
    "detect_schema_drift",
    "check_endpoint_health",
    "check_api_health",
    "MockIzmirClient",
    "get_fixture",
]
