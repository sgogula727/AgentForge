import "server-only";

import type { Agent } from "@/types/agent";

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
