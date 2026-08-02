import { invokeDeployment } from "@/lib/agents";

type RouteContext = { params: Promise<{ id: string }> };

export async function POST(request: Request, context: RouteContext) {
  let payload: { input?: unknown };
  try {
    payload = (await request.json()) as { input?: unknown };
  } catch {
    return Response.json({ detail: "Request body must be valid JSON" }, { status: 400 });
  }
  if (typeof payload.input !== "string" || payload.input.trim().length === 0) {
    return Response.json({ detail: "Input is required" }, { status: 400 });
  }
  try {
    const { id } = await context.params;
    const response = await invokeDeployment(id, payload.input);
    return new Response(await response.text(), {
      status: response.status,
      headers: { "Content-Type": response.headers.get("Content-Type") ?? "application/json" },
    });
  } catch {
    return Response.json({ detail: "Deployment service is unavailable" }, { status: 503 });
  }
}
