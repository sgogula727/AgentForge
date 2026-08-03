from benchmarks.metrics import RequestSample, percentile, summarize


def test_percentile_interpolates_ordered_samples() -> None:
    values = [40, 10, 30, 20]

    assert percentile(values, 0.5) == 25
    assert percentile(values, 0.95) == 38.5
    assert percentile([], 0.95) == 0


def test_summary_reports_latency_throughput_and_errors() -> None:
    samples = [
        RequestSample(duration_ms=10, status_code=200, valid_response=True),
        RequestSample(duration_ms=20, status_code=200, valid_response=True),
        RequestSample(duration_ms=30, status_code=500, valid_response=False),
        RequestSample(duration_ms=40, status_code=200, valid_response=False),
    ]

    result = summarize("workflow", 2, samples, duration_seconds=2)

    assert result.requests == 4
    assert result.successful_requests == 2
    assert result.failed_requests == 2
    assert result.error_rate_percent == 50
    assert result.requests_per_second == 2
    assert result.latency_p50_ms == 15
