import { logout } from "@/lib/agents";

export async function POST() {
  try {
    const response = await logout();
    const headers = new Headers();
    const cookie = response.headers.get("Set-Cookie");
    if (cookie) headers.set("Set-Cookie", cookie);
    return new Response(null, { status: response.status, headers });
  } catch {
    return Response.json({ detail: "Authentication service is unavailable" }, { status: 503 });
  }
}
