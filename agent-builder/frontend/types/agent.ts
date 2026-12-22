export type AgentStatus = "draft" | "active" | "archived";

export type User = {
  id: string;
  email: string;
  createdAt: string;
};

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
  sourceHandle?: "true" | "false" | null;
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

export type ExecutionStatus = "pending" | "running" | "completed" | "failed" | "skipped";

export type TokenUsage = {
  inputTokens: number;
  outputTokens: number;
  totalTokens: number;
};

export type NodeExecutionResult = {
  nodeId: string;
  nodeType: string;
  status: ExecutionStatus;
  input: unknown;
  output?: unknown;
  errorMessage?: string | null;
  durationMs: number;
};

export type AgentRunResult = {
  executionId: string;
  output: string;
  status: "completed";
  modelName: string | null;
  usage: TokenUsage | null;
  durationMs: number;
  steps: NodeExecutionResult[];
};

export type ExecutionStep = {
  id: string;
  nodeId: string;
  nodeType: string;
  status: ExecutionStatus;
  inputJson: Record<string, unknown> | null;
  outputJson: Record<string, unknown> | null;
  errorMessage: string | null;
  durationMs: number | null;
  createdAt: string;
};

export type Execution = {
  id: string;
  agentId: string;
  deploymentId: string | null;
  status: Exclude<ExecutionStatus, "skipped">;
  inputJson: Record<string, unknown>;
  outputJson: Record<string, unknown> | null;
  errorMessage: string | null;
  modelName: string | null;
  inputTokens: number | null;
  outputTokens: number | null;
  totalTokens: number | null;
  startedAt: string;
  completedAt: string | null;
  steps: ExecutionStep[];
};

export type ExecutionPage = {
  items: Execution[];
  page: number;
  pageSize: number;
  total: number;
  totalPages: number;
};

export type Deployment = {
  id: string;
  agentId: string;
  agentVersionId: string;
  versionNumber: number;
  deploymentKey: string;
  status: "active" | "inactive";
  createdAt: string;
};

export type DeploymentPage = {
  items: Deployment[];
  page: number;
  pageSize: number;
  total: number;
  totalPages: number;
};

export type DeploymentInvokeResult = {
  executionId: string;
  output: string;
  status: "completed";
};
