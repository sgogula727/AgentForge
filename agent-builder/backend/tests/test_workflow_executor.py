import asyncio
from typing import Any

import pytest
from pytest import MonkeyPatch

from app.providers import ModelProvider, ProviderResult, ProviderTimeoutError
from app.workflow import WorkflowExecutionError, WorkflowExecutor


class RecordingProvider(ModelProvider):
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.messages: list[dict[str, str]] = []
        self.config: dict[str, Any] = {}

    async def generate(
        self,
        messages: list[dict[str, str]],
        config: dict[str, Any],
    ) -> ProviderResult:
        self.messages = messages
        self.config = config
        if self.error is not None:
            raise self.error
        return {
            "content": "A concise answer",
            "model": "response-model",
            "latency_ms": 15,
            "usage": {
                "input_tokens": 8,
                "output_tokens": 4,
                "total_tokens": 12,
            },
            "finish_reason": "stop",
        }


def basic_workflow() -> dict[str, Any]:
    return {
        "nodes": [
            {
                "id": "input-1",
                "type": "input",
                "position": {"x": 0, "y": 0},
                "config": {"variableName": "user_message"},
            },
            {
                "id": "prompt-1",
                "type": "prompt",
                "position": {"x": 200, "y": 0},
                "config": {
                    "systemInstructions": "Answer clearly",
                    "promptTemplate": "Question: {user_message}",
                    "templateVariables": ["user_message"],
                },
            },
            {
                "id": "llm-1",
                "type": "llm",
                "position": {"x": 400, "y": 0},
                "config": {
                    "model": "request-model",
                    "temperature": 0.3,
                    "maxTokens": 250,
                    "systemPrompt": "Stay concise",
                },
            },
            {
                "id": "output-1",
                "type": "output",
                "position": {"x": 600, "y": 0},
                "config": {},
            },
        ],
        "edges": [
            {"id": "edge-1", "source": "input-1", "target": "prompt-1"},
            {"id": "edge-2", "source": "prompt-1", "target": "llm-1"},
            {"id": "edge-3", "source": "llm-1", "target": "output-1"},
        ],
    }


def test_executes_basic_langgraph_workflow() -> None:
    provider = RecordingProvider()
    executor = WorkflowExecutor(provider)

    result = asyncio.run(executor.execute(basic_workflow(), "What is LangGraph?"))

    assert result.output == "A concise answer"
    assert [step.node_type for step in result.steps] == [
        "input",
        "prompt",
        "llm",
        "output",
    ]
    assert all(step.status == "completed" for step in result.steps)
    assert provider.messages == [
        {"role": "system", "content": "Stay concise"},
        {"role": "system", "content": "Answer clearly"},
        {"role": "user", "content": "Question: What is LangGraph?"},
    ]
    assert provider.config["model"] == "request-model"
    assert provider.config["maxTokens"] == 250
    assert result.model_name == "response-model"
    assert result.usage == {
        "input_tokens": 8,
        "output_tokens": 4,
        "total_tokens": 12,
    }
    assert result.duration_ms >= 0


def test_records_prompt_failure() -> None:
    workflow = basic_workflow()
    workflow["nodes"][1]["config"]["templateVariables"] = ["missing_value"]
    executor = WorkflowExecutor(RecordingProvider())

    with pytest.raises(WorkflowExecutionError) as captured:
        asyncio.run(executor.execute(workflow, "Hello"))

    assert captured.value.node_id == "prompt-1"
    assert [step.status for step in captured.value.steps] == ["completed", "failed"]
    assert (
        captured.value.steps[-1].error_message
        == "Prompt variable missing_value is missing"
    )


def test_records_provider_failure() -> None:
    provider = RecordingProvider(ProviderTimeoutError("Mistral request timed out"))
    executor = WorkflowExecutor(provider)

    with pytest.raises(WorkflowExecutionError) as captured:
        asyncio.run(executor.execute(basic_workflow(), "Hello"))

    assert captured.value.node_id == "llm-1"
    assert captured.value.steps[-1].node_type == "llm"
    assert captured.value.steps[-1].status == "failed"
    assert captured.value.steps[-1].error_message == "Mistral request timed out"


def test_rejects_unsupported_basic_workflow() -> None:
    workflow = {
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
                "position": {"x": 200, "y": 0},
                "config": {"tool": "calculator", "expression": "{value} * 2"},
            },
            {
                "id": "output-1",
                "type": "output",
                "position": {"x": 400, "y": 0},
                "config": {},
            },
        ],
        "edges": [
            {"id": "edge-1", "source": "input-1", "target": "tool-1"},
            {"id": "edge-2", "source": "tool-1", "target": "output-1"},
        ],
    }
    executor = WorkflowExecutor(RecordingProvider())

    with pytest.raises(WorkflowExecutionError, match="requires Input → Prompt → LLM"):
        asyncio.run(executor.execute(workflow, "2"))


def test_enforces_runtime_execution_limit(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr("app.workflow.executor.MAX_EXECUTION_STEPS", 2)
    executor = WorkflowExecutor(RecordingProvider())

    with pytest.raises(
        WorkflowExecutionError, match="exceeded 2 execution steps"
    ) as captured:
        asyncio.run(executor.execute(basic_workflow(), "Hello"))

    assert captured.value.node_id == "llm-1"
    assert len(captured.value.steps) == 2
