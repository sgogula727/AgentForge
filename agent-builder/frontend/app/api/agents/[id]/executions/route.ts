import { getAgentExecutions } from "@/lib/agents";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(_: Request, context: RouteContext) {
  try {
    const { id } = await context.params;
    return Response.json(await getAgentExecutions(id));
  } catch {
    return Response.json({ detail: "Execution service is unavailable" }, { status: 503 });
  }
}
