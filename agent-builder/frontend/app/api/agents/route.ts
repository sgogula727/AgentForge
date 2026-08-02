import { createAgent } from "@/lib/agents";
import type { AgentCreateInput } from "@/types/agent";

export async function POST(request: Request) {
  let payload: AgentCreateInput;

  try {
    payload = (await request.json()) as AgentCreateInput;
  } catch {
    return Response.json({ detail: "Request body must be valid JSON" }, { status: 400 });
  }

  try {
    const response = await createAgent(payload);
    return new Response(await response.text(), {
      status: response.status,
      headers: {
        "Content-Type": response.headers.get("Content-Type") ?? "application/json",
      },
    });
  } catch {
    return Response.json({ detail: "Agent service is unavailable" }, { status: 503 });
  }
}
