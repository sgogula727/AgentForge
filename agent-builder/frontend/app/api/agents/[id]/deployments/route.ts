import { getAgentDeployments } from "@/lib/agents";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(request: Request, context: RouteContext) {
  try {
    const { id } = await context.params;
    const parameters = new URL(request.url).searchParams;
    return Response.json(await getAgentDeployments(id, {
      page: Number(parameters.get("page") ?? 1),
      pageSize: Number(parameters.get("pageSize") ?? 10),
      status: parameters.get("status") ?? undefined,
    }));
  } catch {
    return Response.json({ detail: "Deployment service is unavailable" }, { status: 503 });
  }
}
