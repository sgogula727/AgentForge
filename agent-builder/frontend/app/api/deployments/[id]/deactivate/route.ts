import { deactivateDeployment } from "@/lib/agents";

type RouteContext = { params: Promise<{ id: string }> };

export async function POST(_: Request, context: RouteContext) {
  try {
    const { id } = await context.params;
    const response = await deactivateDeployment(id);
    return Response.json(await response.json(), { status: response.status });
  } catch {
    return Response.json({ detail: "Deployment service is unavailable" }, { status: 503 });
  }
}
