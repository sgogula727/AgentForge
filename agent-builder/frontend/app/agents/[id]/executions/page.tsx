import Link from "next/link";
import { notFound } from "next/navigation";

import { getAgent, getAgentExecutions } from "@/lib/agents";
import type { ExecutionStatus } from "@/types/agent";

type HistoryProps = {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ page?: string; status?: string }>;
};

const filters = ["all", "pending", "running", "completed", "failed"] as const;
type Filter = typeof filters[number];

export const dynamic = "force-dynamic";

export default async function ExecutionHistoryPage({ params, searchParams }: HistoryProps) {
  const { id } = await params;
  const query = await searchParams;
  const agent = await getAgent(id);
  if (agent === null) notFound();
  const status = filters.includes(query.status as Filter) ? query.status as Filter : "all";
  const page = Math.max(1, Number.parseInt(query.page ?? "1", 10) || 1);
  const executions = await getAgentExecutions(id, {
    page,
    status: status === "all" ? undefined : status,
  });

  return (
    <main className="min-h-screen bg-slate-100 px-6 py-10 text-slate-950">
      <div className="mx-auto max-w-6xl">
        <div className="flex flex-wrap items-end justify-between gap-5">
          <div>
            <Link href={`/agents/${id}`} className="text-sm font-semibold text-indigo-700 hover:text-indigo-900">Back to builder</Link>
            <h1 className="mt-4 text-3xl font-bold tracking-tight">Execution history</h1>
            <p className="mt-2 text-sm text-slate-600">{agent.name} has {executions.total} matching executions.</p>
          </div>
          <Link href={`/agents/${id}/test`} className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700">Run workflow</Link>
        </div>
        <nav className="mt-8 flex flex-wrap gap-2" aria-label="Execution status filters">
          {filters.map((filter) => (
            <Link key={filter} href={historyUrl(id, filter, 1)} className={`rounded-full px-4 py-2 text-sm font-semibold capitalize ${status === filter ? "bg-slate-950 text-white" : "border border-slate-300 bg-white text-slate-600 hover:bg-slate-50"}`}>{filter}</Link>
          ))}
        </nav>
        {executions.items.length === 0 ? (
          <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-20 text-center text-sm text-slate-500">No executions match this filter.</div>
        ) : (
          <div className="mt-8 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
            {executions.items.map((execution) => (
              <Link key={execution.id} href={`/executions/${execution.id}`} className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 p-5 last:border-b-0 hover:bg-slate-50">
                <div>
                  <p className="font-semibold text-slate-900">{execution.id}</p>
                  <p className="mt-1 text-xs text-slate-500">{new Date(execution.startedAt).toLocaleString()} · {execution.steps.length} steps</p>
                </div>
                <div className="flex items-center gap-4 text-xs">
                  <StatusBadge status={execution.status} />
                  <span className="text-slate-500">{execution.totalTokens === null ? "No token data" : `${execution.totalTokens} tokens`}</span>
                  <span className="font-semibold text-indigo-700">View details</span>
                </div>
              </Link>
            ))}
          </div>
        )}
        <Pagination agentId={id} status={status} page={executions.page} totalPages={executions.totalPages} />
      </div>
    </main>
  );
}

function Pagination({ agentId, status, page, totalPages }: { agentId: string; status: Filter; page: number; totalPages: number }) {
  if (totalPages <= 1) return null;
  return (
    <nav className="mt-6 flex items-center justify-between" aria-label="Execution history pages">
      {page > 1 ? <Link href={historyUrl(agentId, status, page - 1)} className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold">Previous</Link> : <span />}
      <p className="text-sm text-slate-600">Page {page} of {totalPages}</p>
      {page < totalPages ? <Link href={historyUrl(agentId, status, page + 1)} className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold">Next</Link> : <span />}
    </nav>
  );
}

function StatusBadge({ status }: { status: Exclude<ExecutionStatus, "skipped"> }) {
  const style = status === "completed" ? "bg-emerald-100 text-emerald-700" : status === "failed" ? "bg-rose-100 text-rose-700" : "bg-sky-100 text-sky-700";
  return <span className={`rounded-full px-3 py-1 font-semibold capitalize ${style}`}>{status}</span>;
}

function historyUrl(agentId: string, status: Filter, page: number): string {
  const parameters = new URLSearchParams();
  if (status !== "all") parameters.set("status", status);
  if (page > 1) parameters.set("page", String(page));
  const query = parameters.toString();
  return `/agents/${agentId}/executions${query ? `?${query}` : ""}`;
}
