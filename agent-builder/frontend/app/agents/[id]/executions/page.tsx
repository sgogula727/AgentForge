import Link from "next/link";
import { notFound } from "next/navigation";

import { getAgent, getAgentExecutions } from "@/lib/agents";

type ExecutionHistoryPageProps = { params: Promise<{ id: string }> };

export const dynamic = "force-dynamic";

export default async function ExecutionHistoryPage({ params }: ExecutionHistoryPageProps) {
  const { id } = await params;
  const agent = await getAgent(id);
  if (agent === null) {
    notFound();
  }
  const executions = await getAgentExecutions(id);
  return (
    <main className="min-h-screen bg-slate-100 px-6 py-10 text-slate-950">
      <div className="mx-auto max-w-6xl">
        <div className="flex flex-wrap items-end justify-between gap-5">
          <div>
            <Link href={`/agents/${id}`} className="text-sm font-semibold text-indigo-700 hover:text-indigo-900">Back to builder</Link>
            <h1 className="mt-4 text-3xl font-bold tracking-tight">Execution history</h1>
            <p className="mt-2 text-sm text-slate-600">{agent.name} has {executions.length} recorded executions.</p>
          </div>
          <Link href={`/agents/${id}/test`} className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700">Run workflow</Link>
        </div>
        {executions.length === 0 ? (
          <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-20 text-center text-sm text-slate-500">No executions have been recorded.</div>
        ) : (
          <div className="mt-8 space-y-4">
            {executions.map((execution) => (
              <details key={execution.id} className="group rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-4">
                  <div>
                    <p className="font-semibold text-slate-900">{execution.id}</p>
                    <p className="mt-1 text-xs text-slate-500">{new Date(execution.startedAt).toLocaleString()} · {execution.steps.length} steps</p>
                  </div>
                  <div className="flex items-center gap-4 text-xs">
                    <span className={`rounded-full px-3 py-1 font-semibold capitalize ${execution.status === "completed" ? "bg-emerald-100 text-emerald-700" : execution.status === "failed" ? "bg-rose-100 text-rose-700" : "bg-sky-100 text-sky-700"}`}>{execution.status}</span>
                    <span className="text-slate-500">{execution.totalTokens === null ? "No token data" : `${execution.totalTokens} tokens`}</span>
                  </div>
                </summary>
                <div className="mt-5 grid gap-4 border-t border-slate-100 pt-5 md:grid-cols-2">
                  <HistoryValue label="Input" value={execution.inputJson} />
                  <HistoryValue label="Output" value={execution.outputJson} />
                </div>
                {execution.errorMessage ? <p className="mt-4 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-700">{execution.errorMessage}</p> : null}
                <div className="mt-4 space-y-2">
                  {execution.steps.map((step) => (
                    <div key={step.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-slate-50 px-4 py-3 text-xs">
                      <span className="font-semibold text-slate-800">{step.nodeId} · {step.nodeType}</span>
                      <span className="capitalize text-slate-600">{step.status} · {step.durationMs ?? 0} ms</span>
                    </div>
                  ))}
                </div>
              </details>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}

function HistoryValue({ label, value }: { label: string; value: unknown }) {
  return (
    <div>
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p>
      <pre className="mt-2 whitespace-pre-wrap break-words rounded-lg bg-slate-950 p-4 text-xs text-slate-100">{value === null ? "Not available" : JSON.stringify(value, null, 2)}</pre>
    </div>
  );
}
