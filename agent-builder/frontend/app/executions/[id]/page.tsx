import Link from "next/link";
import { notFound } from "next/navigation";

import { getAgent, getExecution } from "@/lib/agents";

type ExecutionPageProps = { params: Promise<{ id: string }> };

export const dynamic = "force-dynamic";

export default async function ExecutionDetailPage({ params }: ExecutionPageProps) {
  const { id } = await params;
  const execution = await getExecution(id);
  if (execution === null) notFound();
  const agent = await getAgent(execution.agentId);
  const duration = execution.completedAt ? new Date(execution.completedAt).getTime() - new Date(execution.startedAt).getTime() : null;

  return (
    <main className="min-h-screen bg-slate-100 px-6 py-10 text-slate-950">
      <div className="mx-auto max-w-6xl">
        <Link href={`/agents/${execution.agentId}/executions`} className="text-sm font-semibold text-indigo-700 hover:text-indigo-900">Back to execution history</Link>
        <div className="mt-4 flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">Execution details</p>
            <h1 className="mt-2 break-all text-3xl font-bold tracking-tight">{execution.id}</h1>
            <p className="mt-2 text-sm text-slate-600">{agent?.name ?? "Deleted agent"} · {new Date(execution.startedAt).toLocaleString()}</p>
          </div>
          <span className={`rounded-full px-4 py-2 text-sm font-semibold capitalize ${execution.status === "completed" ? "bg-emerald-100 text-emerald-700" : execution.status === "failed" ? "bg-rose-100 text-rose-700" : "bg-sky-100 text-sky-700"}`}>{execution.status}</span>
        </div>
        {execution.errorMessage ? <div className="mt-6 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700" role="alert">{execution.errorMessage}</div> : null}
        <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Metric label="Duration" value={duration === null ? "In progress" : `${duration} ms`} />
          <Metric label="Model" value={execution.modelName ?? "Not used"} />
          <Metric label="Total tokens" value={execution.totalTokens ?? "Not available"} />
          <Metric label="Source" value={execution.deploymentId ? "Deployment" : "Test run"} />
        </section>
        <section className="mt-8 grid gap-5 lg:grid-cols-2">
          <JsonCard label="Input" value={execution.inputJson} />
          <JsonCard label="Output" value={execution.outputJson} />
        </section>
        <section className="mt-8">
          <h2 className="text-xl font-bold">Node execution steps</h2>
          <div className="mt-4 space-y-4">
            {execution.steps.map((step, index) => (
              <article key={step.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div><p className="text-xs font-semibold text-slate-500">Step {index + 1}</p><h3 className="mt-1 font-bold">{step.nodeId} · {step.nodeType}</h3></div>
                  <p className="text-sm font-semibold capitalize text-slate-600">{step.status} · {step.durationMs ?? 0} ms</p>
                </div>
                {step.errorMessage ? <p className="mt-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{step.errorMessage}</p> : null}
                <div className="mt-4 grid gap-4 lg:grid-cols-2"><JsonCard label="Step input" value={step.inputJson} compact /><JsonCard label="Step output" value={step.outputJson} compact /></div>
              </article>
            ))}
          </div>
        </section>
      </div>
    </main>
  );
}

function Metric({ label, value }: { label: string; value: string | number }) {
  return <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"><p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p><p className="mt-2 break-words text-lg font-bold">{value}</p></div>;
}

function JsonCard({ label, value, compact = false }: { label: string; value: unknown; compact?: boolean }) {
  return <div className={compact ? "" : "rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"}><p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p><pre className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-slate-950 p-4 text-xs text-slate-100">{value === null ? "Not available" : JSON.stringify(value, null, 2)}</pre></div>;
}
