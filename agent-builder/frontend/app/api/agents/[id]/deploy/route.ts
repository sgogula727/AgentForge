import { deployAgent } from "@/lib/agents";

type RouteContext = { params: Promise<{ id: string }> };

export async function POST(_: Request, context: RouteContext) {
  try {
    const { id } = await context.params;
    const response = await deployAgent(id);
    return new Response(await response.text(), {
      status: response.status,
      headers: { "Content-Type": response.headers.get("Content-Type") ?? "application/json" },
    });
  } catch {
    return Response.json({ detail: "Deployment service is unavailable" }, { status: 503 });
  }
}
