import { getCurrentUser } from "@/lib/agents";

export async function GET() {
  try {
    const user = await getCurrentUser();
    return user ? Response.json(user) : Response.json({ detail: "Authentication required" }, { status: 401 });
  } catch {
    return Response.json({ detail: "Authentication service is unavailable" }, { status: 503 });
  }
}
