from typing import Annotated, Literal, Self

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel


class WorkflowModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
        allow_inf_nan=False,
    )


class Position(WorkflowModel):
    x: float
    y: float


class InputConfig(WorkflowModel):
    variable_name: str = Field(min_length=1, max_length=255, pattern=r".*\S.*")
    description: str | None = None


class PromptConfig(WorkflowModel):
    system_instructions: str = ""
    prompt_template: str = Field(min_length=1, pattern=r".*\S.*")
    template_variables: list[str] = Field(default_factory=list)


class LlmConfig(WorkflowModel):
    model: str = Field(min_length=1, max_length=255, pattern=r".*\S.*")
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_tokens: int = Field(default=500, ge=1, le=32768)
    system_prompt: str = ""


class CalculatorToolConfig(WorkflowModel):
    tool: Literal["calculator"]
    expression: str = Field(min_length=1, pattern=r".*\S.*")


class HttpGetToolConfig(WorkflowModel):
    tool: Literal["http_get"]
    url: AnyHttpUrl
    query_parameters: dict[str, str] = Field(default_factory=dict)
    headers: dict[str, str] = Field(default_factory=dict)
    timeout: float = Field(default=10, gt=0, le=30)
    max_response_size: int = Field(default=1_000_000, ge=1, le=1_000_000)


ToolConfig = Annotated[
    CalculatorToolConfig | HttpGetToolConfig,
    Field(discriminator="tool"),
]


class ConditionConfig(WorkflowModel):
    operation: Literal[
        "equals",
        "does_not_equal",
        "contains",
        "does_not_contain",
        "is_empty",
        "is_not_empty",
    ]
    comparison_value: str | None = None

    @model_validator(mode="after")
    def validate_comparison_value(self) -> Self:
        value_operations = {
            "equals",
            "does_not_equal",
            "contains",
            "does_not_contain",
        }
        if self.operation in value_operations and self.comparison_value is None:
            raise ValueError("comparisonValue is required for this operation")
        if self.operation not in value_operations and self.comparison_value is not None:
            raise ValueError("comparisonValue is not allowed for this operation")
        return self


class OutputConfig(WorkflowModel):
    pass


class InputNode(WorkflowModel):
    id: str = Field(min_length=1, max_length=255)
    type: Literal["input"]
    position: Position
    config: InputConfig


class PromptNode(WorkflowModel):
    id: str = Field(min_length=1, max_length=255)
    type: Literal["prompt"]
    position: Position
    config: PromptConfig


class LlmNode(WorkflowModel):
    id: str = Field(min_length=1, max_length=255)
    type: Literal["llm"]
    position: Position
    config: LlmConfig


class ToolNode(WorkflowModel):
    id: str = Field(min_length=1, max_length=255)
    type: Literal["tool"]
    position: Position
    config: ToolConfig


class ConditionNode(WorkflowModel):
    id: str = Field(min_length=1, max_length=255)
    type: Literal["condition"]
    position: Position
    config: ConditionConfig


class OutputNode(WorkflowModel):
    id: str = Field(min_length=1, max_length=255)
    type: Literal["output"]
    position: Position
    config: OutputConfig


WorkflowNode = Annotated[
    InputNode | PromptNode | LlmNode | ToolNode | ConditionNode | OutputNode,
    Field(discriminator="type"),
]


class WorkflowEdge(WorkflowModel):
    id: str = Field(min_length=1, max_length=255)
    source: str = Field(min_length=1, max_length=255)
    target: str = Field(min_length=1, max_length=255)
    source_handle: Literal["true", "false"] | None = None


class WorkflowDefinition(WorkflowModel):
    nodes: list[WorkflowNode]
    edges: list[WorkflowEdge]
