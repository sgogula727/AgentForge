import Link from "next/link";
import { redirect } from "next/navigation";

import { AgentCard } from "@/components/agent-card";
import { LogoutButton } from "@/components/auth/logout-button";
import { getAgents, getCurrentUser } from "@/lib/agents";

export const dynamic = "force-dynamic";

async function loadAgents() {
  try {
    return { agents: await getAgents(), unavailable: false };
  } catch {
    return { agents: [], unavailable: true };
  }
}

export default async function Home() {
  const user = await getCurrentUser();
  if (user === null) redirect("/login");
  const { agents, unavailable } = await loadAgents();

  return (
    <main className="min-h-screen bg-slate-50 text-slate-950">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5 lg:px-8">
          <Link href="/" className="flex items-center gap-3 font-semibold tracking-tight">
            <span className="flex size-9 items-center justify-center rounded-xl bg-indigo-600 text-sm font-bold text-white">
              VA
            </span>
            Visual Agent Builder
          </Link>
          <div className="flex items-center gap-4"><span className="text-xs font-medium text-slate-600">{user.email}</span><LogoutButton /></div>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-6 py-12 lg:px-8">
        <section className="flex flex-col justify-between gap-6 sm:flex-row sm:items-end">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.2em] text-indigo-600">
              Workspace
            </p>
            <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
              Your agents
            </h1>
            <p className="mt-3 max-w-2xl text-base leading-7 text-slate-600">
              Build workflows, test every step, and deploy immutable versions through an API.
            </p>
          </div>
          <Link
            href="/agents/new"
            className="inline-flex h-11 items-center justify-center rounded-xl bg-indigo-600 px-5 text-sm font-semibold text-white shadow-sm shadow-indigo-200 transition hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
          >
            Create agent
          </Link>
        </section>

        {unavailable ? (
          <section className="mt-10 rounded-2xl border border-rose-200 bg-rose-50 px-6 py-8">
            <h2 className="font-semibold text-rose-900">Agents are temporarily unavailable</h2>
            <p className="mt-2 text-sm leading-6 text-rose-700">
              Check that the backend and PostgreSQL services are running, then refresh this page.
            </p>
          </section>
        ) : agents.length === 0 ? (
          <section className="mt-10 flex min-h-80 flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white px-6 text-center">
            <div className="flex size-14 items-center justify-center rounded-2xl bg-indigo-50 font-bold text-indigo-700">
              01
            </div>
            <h2 className="mt-5 text-xl font-semibold tracking-tight">Create your first agent</h2>
            <p className="mt-2 max-w-md text-sm leading-6 text-slate-600">
              Start with an empty workflow, then connect Input, Prompt, LLM, and Output nodes.
            </p>
            <Link
              href="/agents/new"
              className="mt-6 text-sm font-semibold text-indigo-700 hover:text-indigo-900"
            >
              Open agent setup
            </Link>
          </section>
        ) : (
          <section className="mt-10 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
            {agents.map((agent) => (
              <AgentCard key={agent.id} agent={agent} />
            ))}
          </section>
        )}
      </div>
    </main>
  );
}
