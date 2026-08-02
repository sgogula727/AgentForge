import Link from "next/link";
import { notFound } from "next/navigation";

import { DeactivateButton } from "@/components/deployment/deactivate-button";
import { getAgent, getAgentDeployments } from "@/lib/agents";

type DeploymentsPageProps = {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ page?: string; status?: string }>;
};

const statuses = ["all", "active", "inactive"] as const;
type StatusFilter = typeof statuses[number];

export const dynamic = "force-dynamic";

export default async function DeploymentsPage({ params, searchParams }: DeploymentsPageProps) {
  const { id } = await params;
  const query = await searchParams;
  const agent = await getAgent(id);
  if (agent === null) notFound();
  const selected = statuses.includes(query.status as StatusFilter) ? query.status as StatusFilter : "all";
  const page = Math.max(1, Number.parseInt(query.page ?? "1", 10) || 1);
  const deployments = await getAgentDeployments(id, { page, status: selected === "all" ? undefined : selected });

  return (
    <main className="min-h-screen bg-slate-100 px-6 py-10 text-slate-950">
      <div className="mx-auto max-w-6xl">
        <Link href={`/agents/${id}`} className="text-sm font-semibold text-indigo-700 hover:text-indigo-900">Back to builder</Link>
        <div className="mt-4"><p className="text-xs font-semibold uppercase tracking-[0.2em] text-emerald-700">Immutable versions</p><h1 className="mt-2 text-3xl font-bold tracking-tight">Deployment management</h1><p className="mt-2 text-sm text-slate-600">{agent.name} has {deployments.total} matching deployments.</p></div>
        <nav className="mt-8 flex gap-2" aria-label="Deployment status filters">
          {statuses.map((status) => <Link key={status} href={deploymentListUrl(id, status, 1)} className={`rounded-full px-4 py-2 text-sm font-semibold capitalize ${selected === status ? "bg-slate-950 text-white" : "border border-slate-300 bg-white text-slate-600"}`}>{status}</Link>)}
        </nav>
        {deployments.items.length === 0 ? <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-20 text-center text-sm text-slate-500">No deployments match this filter.</div> : (
          <div className="mt-8 space-y-4">{deployments.items.map((deployment) => (
            <article key={deployment.id} className="flex flex-wrap items-center justify-between gap-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <Link href={`/deployments/${deployment.id}`} className="min-w-0 flex-1"><p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Version {deployment.versionNumber}</p><p className="mt-1 break-all font-bold text-slate-900">{deployment.id}</p><p className="mt-2 text-xs text-slate-500">Created {new Date(deployment.createdAt).toLocaleString()}</p></Link>
              <div className="flex items-center gap-4"><span className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${deployment.status === "active" ? "bg-emerald-100 text-emerald-700" : "bg-slate-200 text-slate-600"}`}>{deployment.status}</span>{deployment.status === "active" ? <DeactivateButton deploymentId={deployment.id} /> : null}</div>
            </article>
          ))}</div>
        )}
        <Pagination agentId={id} status={selected} page={deployments.page} totalPages={deployments.totalPages} />
      </div>
    </main>
  );
}

function Pagination({ agentId, status, page, totalPages }: { agentId: string; status: StatusFilter; page: number; totalPages: number }) {
  if (totalPages <= 1) return null;
  return <nav className="mt-6 flex items-center justify-between" aria-label="Deployment pages">{page > 1 ? <Link href={deploymentListUrl(agentId, status, page - 1)} className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold">Previous</Link> : <span />}<p className="text-sm text-slate-600">Page {page} of {totalPages}</p>{page < totalPages ? <Link href={deploymentListUrl(agentId, status, page + 1)} className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold">Next</Link> : <span />}</nav>;
}

function deploymentListUrl(agentId: string, status: StatusFilter, page: number): string {
  const parameters = new URLSearchParams();
  if (status !== "all") parameters.set("status", status);
  if (page > 1) parameters.set("page", String(page));
  const query = parameters.toString();
  return `/agents/${agentId}/deployments${query ? `?${query}` : ""}`;
}
