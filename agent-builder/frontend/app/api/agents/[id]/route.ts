import { updateAgentWorkflow } from "@/lib/agents";
import type { WorkflowDocument } from "@/types/agent";

type RouteContext = {
  params: Promise<{ id: string }>;
};

export async function PUT(request: Request, context: RouteContext) {
  let payload: { workflowJson: WorkflowDocument };

  try {
    payload = (await request.json()) as { workflowJson: WorkflowDocument };
  } catch {
    return Response.json({ detail: "Request body must be valid JSON" }, { status: 400 });
  }

  try {
    const { id } = await context.params;
    const response = await updateAgentWorkflow(id, payload.workflowJson);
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
