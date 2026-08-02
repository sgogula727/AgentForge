import type { Node } from "@xyflow/react";

import type { WorkflowNodeConfig, WorkflowNodeType } from "@/types/agent";

export type BuilderNodeData = {
  nodeType: WorkflowNodeType;
  label: string;
  config: WorkflowNodeConfig;
  errors: string[];
} & Record<string, unknown>;

export type BuilderNode = Node<BuilderNodeData, "workflow">;

export const nodeDefinitions: Record<
  WorkflowNodeType,
  { label: string; description: string; accent: string }
> = {
  input: {
    label: "Input",
    description: "Accept workflow input",
    accent: "bg-sky-500",
  },
  prompt: {
    label: "Prompt",
    description: "Build model messages",
    accent: "bg-violet-500",
  },
  llm: {
    label: "LLM",
    description: "Call a Mistral model",
    accent: "bg-indigo-600",
  },
  tool: {
    label: "Tool",
    description: "Run a safe tool",
    accent: "bg-amber-500",
  },
  condition: {
    label: "Condition",
    description: "Choose a branch",
    accent: "bg-rose-500",
  },
  output: {
    label: "Output",
    description: "Return the final result",
    accent: "bg-emerald-500",
  },
};

export function defaultNodeConfig(nodeType: WorkflowNodeType): WorkflowNodeConfig {
  if (nodeType === "input") {
    return { variableName: "user_message", description: "" };
  }
  if (nodeType === "prompt") {
    return {
      systemInstructions: "",
      promptTemplate: "{user_message}",
      templateVariables: ["user_message"],
    };
  }
  if (nodeType === "llm") {
    return { model: "", temperature: 0.2, maxTokens: 500, systemPrompt: "" };
  }
  if (nodeType === "tool") {
    return { tool: "calculator", expression: "1 + 1" };
  }
  if (nodeType === "condition") {
    return { operation: "equals", comparisonValue: "" };
  }
  return {};
}

export function createBuilderNode(
  nodeType: WorkflowNodeType,
  position: { x: number; y: number },
): BuilderNode {
  const definition = nodeDefinitions[nodeType];
  return {
    id: `${nodeType}-${crypto.randomUUID()}`,
    type: "workflow",
    position,
    data: {
      nodeType,
      label: definition.label,
      config: defaultNodeConfig(nodeType),
      errors: [],
    },
  };
}
