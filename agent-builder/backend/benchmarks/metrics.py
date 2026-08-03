from collections.abc import Sequence
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class RequestSample:
    duration_ms: float
    status_code: int
    valid_response: bool


@dataclass(frozen=True)
class BenchmarkSummary:
    name: str
    concurrency: int
    requests: int
    successful_requests: int
    failed_requests: int
    error_rate_percent: float
    requests_per_second: float
    duration_seconds: float
    latency_min_ms: float
    latency_mean_ms: float
    latency_p50_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    latency_max_ms: float

    def to_dict(self) -> dict[str, str | int | float]:
        return asdict(self)


def percentile(values: Sequence[float], percentage: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentage
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def summarize(
    name: str,
    concurrency: int,
    samples: list[RequestSample],
    duration_seconds: float,
) -> BenchmarkSummary:
    successful = [
        sample
        for sample in samples
        if 200 <= sample.status_code < 300 and sample.valid_response
    ]
    latencies = [sample.duration_ms for sample in successful]
    request_count = len(samples)
    successful_count = len(successful)
    failed_count = request_count - successful_count
    return BenchmarkSummary(
        name=name,
        concurrency=concurrency,
        requests=request_count,
        successful_requests=successful_count,
        failed_requests=failed_count,
        error_rate_percent=_round(
            failed_count / request_count * 100 if request_count else 0
        ),
        requests_per_second=_round(
            request_count / duration_seconds if duration_seconds else 0
        ),
        duration_seconds=_round(duration_seconds),
        latency_min_ms=_round(min(latencies) if latencies else 0),
        latency_mean_ms=_round(sum(latencies) / len(latencies) if latencies else 0),
        latency_p50_ms=_round(percentile(latencies, 0.50)),
        latency_p95_ms=_round(percentile(latencies, 0.95)),
        latency_p99_ms=_round(percentile(latencies, 0.99)),
        latency_max_ms=_round(max(latencies) if latencies else 0),
    )


def _round(value: float) -> float:
    return round(value, 2)
