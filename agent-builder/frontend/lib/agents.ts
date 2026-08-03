import "server-only";

import { cookies } from "next/headers";

import type {
  Agent,
  AgentCreateInput,
  Deployment,
  DeploymentPage,
  Execution,
  ExecutionPage,
  User,
  WorkflowDocument,
} from "@/types/agent";

function normalizeBackendUrl(value: string): string {
  if (value.startsWith("http://") || value.startsWith("https://")) return value;
  return `http://${value}`;
}

const backendApiUrl = normalizeBackendUrl(
  process.env.BACKEND_API_URL ?? "http://localhost:8000",
);

async function backendFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const cookie = (await cookies()).toString();
  const headers = new Headers(init.headers);
  if (cookie) headers.set("Cookie", cookie);
  return fetch(`${backendApiUrl}${path}`, { ...init, headers });
}

export async function getAgents(): Promise<Agent[]> {
  const response = await backendFetch("/api/agents", {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Agent request failed with status ${response.status}`);
  }

  return (await response.json()) as Agent[];
}

export async function getAgent(agentId: string): Promise<Agent | null> {
  const response = await backendFetch(`/api/agents/${agentId}`, {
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
  return backendFetch("/api/agents", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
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
  return backendFetch(`/api/agents/${agentId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ workflowJson }),
    cache: "no-store",
  });
}

export async function runAgent(agentId: string, input: string): Promise<Response> {
  return backendFetch(`/api/agents/${agentId}/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ input }),
    cache: "no-store",
  });
}

export async function getExecution(executionId: string): Promise<Execution | null> {
  const response = await backendFetch(`/api/executions/${executionId}`, {
    cache: "no-store",
  });
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`Execution request failed with status ${response.status}`);
  }
  return (await response.json()) as Execution;
}

export async function getAgentExecutions(
  agentId: string,
  options: { page?: number; pageSize?: number; status?: string } = {},
): Promise<ExecutionPage> {
  const parameters = new URLSearchParams({
    page: String(options.page ?? 1),
    pageSize: String(options.pageSize ?? 10),
  });
  if (options.status) parameters.set("status", options.status);
  const response = await backendFetch(`/api/agents/${agentId}/executions?${parameters}`, {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Execution request failed with status ${response.status}`);
  }
  return (await response.json()) as ExecutionPage;
}

export async function deployAgent(agentId: string): Promise<Response> {
  return backendFetch(`/api/agents/${agentId}/deploy`, {
    method: "POST",
    cache: "no-store",
  });
}

export async function getDeployment(deploymentId: string): Promise<Deployment | null> {
  const response = await backendFetch(`/api/deployments/${deploymentId}`, {
    cache: "no-store",
  });
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`Deployment request failed with status ${response.status}`);
  }
  return (await response.json()) as Deployment;
}

export async function getAgentDeployments(
  agentId: string,
  options: { page?: number; pageSize?: number; status?: string } = {},
): Promise<DeploymentPage> {
  const parameters = new URLSearchParams({
    page: String(options.page ?? 1),
    pageSize: String(options.pageSize ?? 10),
  });
  if (options.status) parameters.set("status", options.status);
  const response = await backendFetch(`/api/agents/${agentId}/deployments?${parameters}`, { cache: "no-store" });
  if (!response.ok) throw new Error(`Deployment request failed with status ${response.status}`);
  return (await response.json()) as DeploymentPage;
}

export async function deactivateDeployment(deploymentId: string): Promise<Response> {
  return backendFetch(`/api/deployments/${deploymentId}/deactivate`, {
    method: "POST",
    cache: "no-store",
  });
}

export async function invokeDeployment(deploymentKey: string, input: string): Promise<Response> {
  return backendFetch(`/api/deployments/${deploymentKey}/invoke`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ input }),
    cache: "no-store",
  });
}

export async function getCurrentUser(): Promise<User | null> {
  const response = await backendFetch("/api/auth/me", { cache: "no-store" });
  if (response.status === 401) return null;
  if (!response.ok) throw new Error(`Authentication request failed with status ${response.status}`);
  return (await response.json()) as User;
}

export async function login(email: string): Promise<Response> {
  return backendFetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
    cache: "no-store",
  });
}

export async function logout(): Promise<Response> {
  return backendFetch("/api/auth/logout", { method: "POST", cache: "no-store" });
}
