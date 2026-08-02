import { getDeployment } from "@/lib/agents";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(_: Request, context: RouteContext) {
  try {
    const { id } = await context.params;
    const deployment = await getDeployment(id);
    if (deployment === null) {
      return Response.json({ detail: "Deployment not found" }, { status: 404 });
    }
    return Response.json(deployment);
  } catch {
    return Response.json({ detail: "Deployment service is unavailable" }, { status: 503 });
  }
}
