import argparse
import asyncio
import json
import platform
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from time import perf_counter
from typing import Any

import httpx

from benchmarks.metrics import BenchmarkSummary, RequestSample, summarize

ResponseValidator = Callable[[httpx.Response], bool]


async def request_sample(
    client: httpx.AsyncClient,
    method: str,
    path: str,
    validator: ResponseValidator,
    payload: dict[str, str] | None = None,
) -> RequestSample:
    started = perf_counter()
    try:
        response = await client.request(method, path, json=payload)
        valid_response = validator(response)
        status_code = response.status_code
    except httpx.RequestError:
        valid_response = False
        status_code = 0
    return RequestSample(
        duration_ms=(perf_counter() - started) * 1000,
        status_code=status_code,
        valid_response=valid_response,
    )


async def run_batch(
    client: httpx.AsyncClient,
    name: str,
    method: str,
    path: str,
    request_count: int,
    concurrency: int,
    validator: ResponseValidator,
    payload: dict[str, str] | None = None,
) -> BenchmarkSummary:
    semaphore = asyncio.Semaphore(concurrency)

    async def limited_request() -> RequestSample:
        async with semaphore:
            return await request_sample(client, method, path, validator, payload)

    started = perf_counter()
    samples = await asyncio.gather(*(limited_request() for _ in range(request_count)))
    return summarize(name, concurrency, list(samples), perf_counter() - started)


async def create_deployment(client: httpx.AsyncClient) -> tuple[str, str]:
    login = await client.post(
        "/api/auth/login",
        json={"email": "benchmark@local.invalid"},
    )
    login.raise_for_status()
    agent = await client.post(
        "/api/agents",
        json={
            "name": "Calculator benchmark",
            "description": "Temporary local performance benchmark",
            "workflowJson": {
                "nodes": [
                    {
                        "id": "input-1",
                        "type": "input",
                        "position": {"x": 0, "y": 0},
                        "config": {"variableName": "value"},
                    },
                    {
                        "id": "tool-1",
                        "type": "tool",
                        "position": {"x": 250, "y": 0},
                        "config": {
                            "tool": "calculator",
                            "expression": "{value} * 2",
                        },
                    },
                    {
                        "id": "output-1",
                        "type": "output",
                        "position": {"x": 500, "y": 0},
                        "config": {},
                    },
                ],
                "edges": [
                    {"id": "edge-1", "source": "input-1", "target": "tool-1"},
                    {"id": "edge-2", "source": "tool-1", "target": "output-1"},
                ],
            },
        },
    )
    agent.raise_for_status()
    agent_id = str(agent.json()["id"])
    deployment = await client.post(f"/api/agents/{agent_id}/deploy")
    deployment.raise_for_status()
    return agent_id, str(deployment.json()["deploymentKey"])


def valid_health(response: httpx.Response) -> bool:
    return response.status_code == 200 and response.json().get("status") == "healthy"


def valid_calculation(response: httpx.Response) -> bool:
    if response.status_code != 200:
        return False
    return str(response.json().get("output")) in {"42", "42.0"}


async def benchmark(args: argparse.Namespace) -> dict[str, Any]:
    limits = httpx.Limits(
        max_connections=max(args.concurrency) * 2,
        max_keepalive_connections=max(args.concurrency),
    )
    async with httpx.AsyncClient(
        base_url=args.base_url,
        timeout=args.timeout,
        limits=limits,
    ) as client:
        agent_id, deployment_key = await create_deployment(client)
        invoke_path = f"/api/deployments/{deployment_key}/invoke"
        try:
            for _ in range(args.warmup):
                sample = await request_sample(
                    client,
                    "POST",
                    invoke_path,
                    valid_calculation,
                    {"input": "21"},
                )
                if not sample.valid_response:
                    raise RuntimeError("Benchmark warmup failed")
            summaries: list[BenchmarkSummary] = []
            for concurrency in args.concurrency:
                summaries.append(
                    await run_batch(
                        client,
                        "health",
                        "GET",
                        "/api/health",
                        args.health_requests,
                        concurrency,
                        valid_health,
                    )
                )
                summaries.append(
                    await run_batch(
                        client,
                        "calculator_deployment",
                        "POST",
                        invoke_path,
                        args.workflow_requests,
                        concurrency,
                        valid_calculation,
                        {"input": "21"},
                    )
                )
        finally:
            await client.delete(f"/api/agents/{agent_id}")
    return {
        "generatedAt": datetime.now(UTC).isoformat(),
        "baseUrl": args.base_url,
        "environment": {
            "system": platform.system(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "configuration": {
            "healthRequestsPerLevel": args.health_requests,
            "workflowRequestsPerLevel": args.workflow_requests,
            "concurrencyLevels": args.concurrency,
            "warmupRequests": args.warmup,
        },
        "results": [summary.to_dict() for summary in summaries],
    }


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8001")
    parser.add_argument("--health-requests", type=int, default=200)
    parser.add_argument("--workflow-requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, nargs="+", default=[1, 5, 10, 25])
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=30)
    return parser.parse_args()


def main() -> None:
    result = asyncio.run(benchmark(arguments()))
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
