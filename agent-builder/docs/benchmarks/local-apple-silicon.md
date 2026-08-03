# Local Apple Silicon Benchmark

## Summary

On August 2, 2026, two local Docker trials completed 800 measured calculator workflow invocations with no errors. The API sustained more than 100 persisted workflow invocations per second through concurrency 25 in both trials. Peak observed throughput was 139.13 requests per second at concurrency 5.

Sequential workflow latency was 8.02 to 8.68 milliseconds at p50 and 15.20 to 16.31 milliseconds at p95. The health endpoint processed approximately 1,600 to 2,500 requests per second across the tested concurrency levels.

These are local development measurements on Apple Silicon, not production capacity guarantees. They do not measure Mistral response latency because the benchmark intentionally uses the deterministic calculator tool and makes no paid external model requests.

## Workload

Each calculator invocation executes an immutable Input to Calculator to Output deployment. The backend validates and executes the graph, writes one execution and three execution-step records to PostgreSQL, and updates temporary execution state in Redis.

Each trial used:

- 200 health requests per concurrency level
- 100 calculator deployment requests per concurrency level
- Concurrency levels 1, 5, 10, and 25
- 10 calculator warmup requests
- A dedicated backend container with a 1,000-request-per-minute rate limit
- The normal Docker Compose PostgreSQL and Redis services
- Linux ARM64 containers through Docker Desktop on Apple Silicon

## Results

### Calculator deployment

| Trial | Concurrency | Requests | Errors | Requests/second | p50 ms | p95 ms | p99 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 100 | 0 | 102.37 | 8.02 | 15.20 | 50.94 |
| 1 | 5 | 100 | 0 | 134.43 | 34.59 | 52.96 | 66.25 |
| 1 | 10 | 100 | 0 | 114.30 | 80.57 | 123.19 | 125.18 |
| 1 | 25 | 100 | 0 | 111.99 | 211.38 | 289.60 | 299.57 |
| 2 | 1 | 100 | 0 | 93.60 | 8.68 | 16.31 | 44.68 |
| 2 | 5 | 100 | 0 | 139.13 | 34.01 | 43.14 | 61.80 |
| 2 | 10 | 100 | 0 | 117.64 | 81.66 | 112.90 | 114.22 |
| 2 | 25 | 100 | 0 | 115.08 | 213.83 | 278.90 | 286.28 |

### Health endpoint

| Trial | Concurrency | Requests | Errors | Requests/second | p50 ms | p95 ms | p99 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 200 | 0 | 2055.50 | 0.44 | 0.66 | 0.96 |
| 1 | 5 | 200 | 0 | 2474.59 | 1.47 | 1.90 | 5.00 |
| 1 | 10 | 200 | 0 | 2187.14 | 3.36 | 4.32 | 29.87 |
| 1 | 25 | 200 | 0 | 1933.17 | 8.85 | 32.44 | 47.03 |
| 2 | 1 | 200 | 0 | 1603.18 | 0.47 | 1.17 | 2.20 |
| 2 | 5 | 200 | 0 | 2192.50 | 1.51 | 3.30 | 8.28 |
| 2 | 10 | 200 | 0 | 2223.63 | 3.30 | 4.56 | 30.11 |
| 2 | 25 | 200 | 0 | 1904.36 | 8.96 | 31.42 | 45.90 |

## Reproduce

Run the benchmark against an isolated backend configured with a test-only rate limit of 1,000 requests per minute:

```bash
cd backend
python -m benchmarks.deployment_load \
  --base-url http://localhost:8001 \
  --health-requests 200 \
  --workflow-requests 100 \
  --concurrency 1 5 10 25
```

The runner creates and deploys a temporary calculator agent, verifies every response, prints JSON results, and deletes the agent and its execution records when finished.

## Limitations

- The client and services ran on the same development computer.
- The trials were short and do not establish sustained-load capacity.
- The benchmark does not include network latency from a hosted client.
- The benchmark does not include Mistral latency, token generation, or provider rate limits.
- Production results depend on infrastructure, database sizing, worker count, network conditions, workflow complexity, and external services.
