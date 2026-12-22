"""Run with docker compose exec -T backend python - < demo.py."""

import os
import sys

import httpx


def workflow(*steps):
    nodes, edges = [], []

    def add(kind, config, parent=None, branch=None, y=0):
        key = f"{kind}-{len(nodes)}"
        x = (parent[1] + 270) if parent else 0
        nodes.append(dict(id=key, type=kind, config=config, position=dict(x=x, y=y)))
        if parent:
            edges.append(dict(id=f"to-{key}", source=parent[0], target=key, sourceHandle=branch))
        return key, x

    last = add("input", {"variableName": "value"})
    for kind, config in steps:
        last = add(kind, config, last)
    if kind == "condition":
        for branch, queue, y in [("true", "Priority", -100), ("false", "Standard", 100)]:
            message = add("prompt", prompt(queue + " queue — {value}"), last, branch, y)
            add("output", {}, message, y=y)
    else:
        add("output", {}, last)
    return dict(nodes=nodes, edges=edges)


def prompt(text):
    return {"promptTemplate": text, "templateVariables": ["value"]}


agents = [
    ("Double a number", "Try 21", workflow(("tool", {"tool": "calculator", "expression": "{value} * 2"}))),
    ("Ticket routing", "Try urgent delivery or general inquiry", workflow(
        ("condition", {"operation": "contains", "comparisonValue": "urgent"}))),
    ("HTTP status lookup", "Enter go to fetch the public example.org page", workflow(
        ("tool", {"tool": "http_get", "url": "https://example.org/"}))),
    ("Mistral summary", "Paste a paragraph for a one-sentence summary", workflow(
        ("prompt", prompt("Summarize in one sentence: {value}")),
        ("llm", {"model": os.environ["MISTRAL_MODEL"], "maxTokens": 120}))),
]

base_url = "http://127.0.0.1:8000/api/"
if sys.argv[1:] == ["--vercel"]:
    base_url = "https://agentforge-api-sg727.vercel.app/api/"
elif sys.argv[1:]:
    raise SystemExit("Usage: python demo.py [--vercel]")

with httpx.Client(base_url=base_url, timeout=30) as client:
    client.post("auth/login", json={"email": "demo@example.com"}).raise_for_status()
    existing = {a["name"]: a for a in client.get("agents").raise_for_status().json()}
    for name, description, graph in agents:
        agent = existing.get(name)
        if agent is None:
            agent = client.post("agents", json=dict(
                name=name, description=description, workflowJson=graph
            )).raise_for_status().json()
        path = f"agents/{agent['id']}"
        if not client.get(path + "/deployments").raise_for_status().json()["total"]:
            client.post(path + "/deploy").raise_for_status()
        print(name)
