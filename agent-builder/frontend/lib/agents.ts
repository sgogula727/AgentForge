import "server-only";

import type { Agent, AgentCreateInput, WorkflowDocument } from "@/types/agent";

const backendApiUrl = process.env.BACKEND_API_URL ?? "http://localhost:8000";

export async function getAgents(): Promise<Agent[]> {
  const response = await fetch(`${backendApiUrl}/api/agents`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Agent request failed with status ${response.status}`);
  }

  return (await response.json()) as Agent[];
}

export async function getAgent(agentId: string): Promise<Agent | null> {
  const response = await fetch(`${backendApiUrl}/api/agents/${agentId}`, {
    cache: "no-store",
  });

  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`Agent request failed with status ${response.status}`);
  }

  return (await response.json()) as Agent;
}

export async function createAgent(payload: AgentCreateInput): Promise<Response> {
  return fetch(`${backendApiUrl}/api/agents`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      userId: "00000000-0000-0000-0000-000000000001",
      name: payload.name,
      description: payload.description,
      workflowJson: { nodes: [], edges: [] },
    }),
    cache: "no-store",
  });
}

export async function updateAgentWorkflow(
  agentId: string,
  workflowJson: WorkflowDocument,
): Promise<Response> {
  return fetch(`${backendApiUrl}/api/agents/${agentId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ workflowJson }),
    cache: "no-store",
  });
}
