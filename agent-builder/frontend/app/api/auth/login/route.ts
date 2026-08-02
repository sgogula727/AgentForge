import { login } from "@/lib/agents";

export async function POST(request: Request) {
  try {
    const payload = (await request.json()) as { email?: unknown };
    const response = await login(typeof payload.email === "string" ? payload.email : "");
    const headers = new Headers({ "Content-Type": response.headers.get("Content-Type") ?? "application/json" });
    const cookie = response.headers.get("Set-Cookie");
    if (cookie) headers.set("Set-Cookie", cookie);
    return new Response(await response.text(), { status: response.status, headers });
  } catch {
    return Response.json({ detail: "Authentication service is unavailable" }, { status: 503 });
  }
}
