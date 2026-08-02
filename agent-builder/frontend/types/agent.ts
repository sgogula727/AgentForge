export type AgentStatus = "draft" | "active" | "archived";

export type WorkflowDocument = {
  nodes: Record<string, unknown>[];
  edges: Record<string, unknown>[];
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
