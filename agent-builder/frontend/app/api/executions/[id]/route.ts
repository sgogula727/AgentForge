import { getExecution } from "@/lib/agents";

type RouteContext = {
  params: Promise<{ id: string }>;
};

export async function GET(_: Request, context: RouteContext) {
  try {
    const { id } = await context.params;
    const execution = await getExecution(id);
    if (execution === null) {
      return Response.json({ detail: "Execution not found" }, { status: 404 });
    }
    return Response.json(execution);
  } catch {
    return Response.json({ detail: "Execution service is unavailable" }, { status: 503 });
  }
}
