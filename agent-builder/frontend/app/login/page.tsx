import { redirect } from "next/navigation";

import { LoginForm } from "@/components/auth/login-form";
import { getCurrentUser } from "@/lib/agents";

export const dynamic = "force-dynamic";

export default async function LoginPage() {
  if (await getCurrentUser()) redirect("/");
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 px-6 py-12 text-slate-950">
      <section className="w-full max-w-md rounded-3xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="flex size-12 items-center justify-center rounded-2xl bg-indigo-600 text-sm font-bold text-white">AF</div>
        <p className="mt-7 text-xs font-semibold uppercase tracking-[0.2em] text-indigo-600">AgentForge</p>
        <h1 className="mt-3 text-3xl font-bold tracking-tight">Sign in</h1>
        <p className="mt-3 text-sm leading-6 text-slate-600">Use demo@example.com to try the shared examples. Anyone with a workspace email can access its data. Keep inputs and workflows free of sensitive information.</p>
        <LoginForm />
      </section>
    </main>
  );
}
