export type AgentStatus = "draft" | "active" | "archived";

export type WorkflowNodeType =
  | "input"
  | "prompt"
  | "llm"
  | "tool"
  | "condition"
  | "output";

export type WorkflowNodeConfig = Record<string, unknown>;

export type WorkflowNode = {
  id: string;
  type: WorkflowNodeType;
  position: { x: number; y: number };
  config: WorkflowNodeConfig;
};

export type WorkflowEdge = {
  id: string;
  source: string;
  target: string;
  sourceHandle?: "true" | "false";
};

export type WorkflowDocument = {
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
};

export type Agent = {
  id: string;
  userId: string;
  name: string;
  description: string | null;
  workflowJson: WorkflowDocument;
  status: AgentStatus;
  createdAt: string;
  updatedAt: string;
};

export type AgentCreateInput = {
  name: string;
  description: string | null;
};
