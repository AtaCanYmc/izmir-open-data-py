import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Literal

from izmir_open_data.core.exceptions import APIError, IzmirDataError

if TYPE_CHECKING:
    from izmir_open_data.core.client import IzmirClient

HealthStatus = Literal["healthy", "degraded", "unhealthy"]


@dataclass
class HealthProbe:
    name: str
    run: Callable[["IzmirClient"], Awaitable[Any]]
    expected_fields: list[str] = field(default_factory=list)
    slow_threshold_ms: int | None = None


@dataclass
class SchemaDriftResult:
    missing_fields: list[str]
    unexpected_fields: list[str]


@dataclass
class EndpointHealthResult:
    name: str
    status: HealthStatus
    latency_ms: int
    record_count: int | None
    missing_fields: list[str]
    unexpected_fields: list[str]
    http_status: int | None = None
    error_code: str | None = None
    error_message: str | None = None


@dataclass
class HealthReport:
    checked_at: str
    overall_status: HealthStatus
    total_probes: int
    healthy: int
    degraded: int
    unhealthy: int
    results: list[EndpointHealthResult]


def _extract_sample_record(data: Any) -> tuple[dict[str, Any] | None, int | None]:
    if isinstance(data, list):
        first = data[0] if data else None
        return (first if isinstance(first, dict) else None, len(data))

    if isinstance(data, dict):
        for array_key in (
            "onemliyer",
            "records",
            "results",
            "istasyonlar",
            "kayitlar",
        ):
            candidate = data.get(array_key)
            if isinstance(candidate, list):
                first = candidate[0] if candidate else None
                return (
                    first if isinstance(first, dict) else data,
                    len(candidate),
                )
        return (data, 1)

    return (None, None)


def detect_schema_drift(
    data: Any, expected_fields: list[str] | None = None
) -> SchemaDriftResult:
    """Compare sample record keys against expected fields to detect upstream schema drift."""
    if not expected_fields:
        return SchemaDriftResult(missing_fields=[], unexpected_fields=[])

    sample, _ = _extract_sample_record(data)
    if not sample:
        return SchemaDriftResult(missing_fields=[], unexpected_fields=[])

    actual_keys = set(sample.keys())
    expected_set = set(expected_fields)
    missing = [f for f in expected_fields if f not in actual_keys]
    unexpected = [k for k in sample.keys() if k not in expected_set]
    return SchemaDriftResult(missing_fields=missing, unexpected_fields=unexpected)


DEFAULT_HEALTH_PROBES: list[HealthProbe] = [
    HealthProbe(
        name="eczaneler.get_nobetci_list",
        run=lambda api: api.eczaneler.get_nobetci_list(),
        expected_fields=[
            "Adi",
            "Telefon",
            "Adres",
            "Bolge",
            "LokasyonX",
            "LokasyonY",
        ],
    ),
    HealthProbe(
        name="bisim.get_istasyon_list",
        run=lambda api: api.bisim.get_istasyon_list(),
    ),
    HealthProbe(
        name="izsu.get_baraj_doluluk_oranlari",
        run=lambda api: api.izsu.get_baraj_doluluk_oranlari(),
        expected_fields=["BarajKuyuAdi", "DolulukOrani", "DurumTarihi"],
    ),
    HealthProbe(
        name="ckan.list_packages",
        run=lambda api: api.ckan.list_packages(limit=5),
    ),
]


async def check_endpoint_health(
    client: "IzmirClient",
    probe: HealthProbe,
    *,
    timeout: float = 10.0,
    slow_threshold_ms: int = 5000,
) -> EndpointHealthResult:
    """Run a single health probe and report availability, latency, and schema drift."""
    threshold = (
        probe.slow_threshold_ms
        if probe.slow_threshold_ms is not None
        else slow_threshold_ms
    )
    started = time.perf_counter()
    try:
        data = await asyncio.wait_for(probe.run(client), timeout=timeout)
        latency_ms = int(round((time.perf_counter() - started) * 1000.0))
        _, count = _extract_sample_record(data)
        drift = detect_schema_drift(data, probe.expected_fields)
        is_degraded = bool(drift.missing_fields) or latency_ms > threshold
        return EndpointHealthResult(
            name=probe.name,
            status="degraded" if is_degraded else "healthy",
            latency_ms=latency_ms,
            record_count=count,
            missing_fields=drift.missing_fields,
            unexpected_fields=drift.unexpected_fields,
        )
    except Exception as exc:
        latency_ms = int(round((time.perf_counter() - started) * 1000.0))
        return EndpointHealthResult(
            name=probe.name,
            status="unhealthy",
            latency_ms=latency_ms,
            record_count=None,
            missing_fields=[],
            unexpected_fields=[],
            http_status=exc.status_code if isinstance(exc, APIError) else None,
            error_code=exc.code if isinstance(exc, IzmirDataError) else "ERROR",
            error_message=str(exc),
        )


async def check_api_health(
    client: "IzmirClient",
    probes: list[HealthProbe] | None = None,
    *,
    timeout: float = 10.0,
    slow_threshold_ms: int = 5000,
) -> HealthReport:
    """Run multiple health probes concurrently and return an aggregate HealthReport."""
    active_probes = DEFAULT_HEALTH_PROBES if probes is None else probes
    results = list(
        await asyncio.gather(
            *[
                check_endpoint_health(
                    client,
                    probe,
                    timeout=timeout,
                    slow_threshold_ms=slow_threshold_ms,
                )
                for probe in active_probes
            ]
        )
    )

    healthy = sum(1 for r in results if r.status == "healthy")
    degraded = sum(1 for r in results if r.status == "degraded")
    unhealthy = sum(1 for r in results if r.status == "unhealthy")

    overall: HealthStatus = "healthy"
    if unhealthy > 0 and healthy == 0 and degraded == 0:
        overall = "unhealthy"
    elif unhealthy > 0 or degraded > 0:
        overall = "degraded"

    return HealthReport(
        checked_at=datetime.now(UTC).isoformat(),
        overall_status=overall,
        total_probes=len(results),
        healthy=healthy,
        degraded=degraded,
        unhealthy=unhealthy,
        results=results,
    )
