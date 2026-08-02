import Link from "next/link";
import { notFound } from "next/navigation";

import { InvokePanel } from "@/components/deployment/invoke-panel";
import { DeactivateButton } from "@/components/deployment/deactivate-button";
import { getAgent, getDeployment } from "@/lib/agents";

type DeploymentPageProps = { params: Promise<{ id: string }> };

export const dynamic = "force-dynamic";

export default async function DeploymentPage({ params }: DeploymentPageProps) {
  const { id } = await params;
  const deployment = await getDeployment(id);
  if (deployment === null) {
    notFound();
  }
  const agent = await getAgent(deployment.agentId);
  const invokePath = `/api/deployments/${deployment.deploymentKey}/invoke`;
  return (
    <main className="min-h-screen bg-slate-100 px-6 py-10 text-slate-950">
      <div className="mx-auto max-w-5xl">
        <Link href={`/agents/${deployment.agentId}/deployments`} className="text-sm font-semibold text-indigo-700 hover:text-indigo-900">Back to deployments</Link>
        <div className="mt-5 flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-emerald-700">Immutable deployment</p>
            <h1 className="mt-2 text-3xl font-bold tracking-tight">{agent?.name ?? "Agent deployment"} version {deployment.versionNumber}</h1>
          </div>
          <div className="flex items-center gap-3"><span className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${deployment.status === "active" ? "bg-emerald-100 text-emerald-700" : "bg-slate-200 text-slate-600"}`}>{deployment.status}</span>{deployment.status === "active" ? <DeactivateButton deploymentId={deployment.id} /> : null}</div>
        </div>
        <div className="mt-8 grid gap-6 lg:grid-cols-2">
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-bold">Deployment details</h2>
            <dl className="mt-5 space-y-4 text-sm">
              <Detail label="Deployment ID" value={deployment.id} />
              <Detail label="Version ID" value={deployment.agentVersionId} />
              <Detail label="Deployment key" value={deployment.deploymentKey} />
              <Detail label="Created" value={new Date(deployment.createdAt).toLocaleString()} />
            </dl>
          </section>
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-bold">API endpoint</h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">Send a JSON body containing an input string to invoke this immutable version.</p>
            <code className="mt-5 block overflow-x-auto rounded-lg bg-slate-950 p-4 text-xs text-slate-100">POST {invokePath}</code>
            <pre className="mt-3 overflow-x-auto rounded-lg bg-slate-50 p-4 text-xs text-slate-700">{JSON.stringify({ input: "User message" }, null, 2)}</pre>
          </section>
        </div>
        <div className="mt-6">{deployment.status === "active" ? <InvokePanel deploymentKey={deployment.deploymentKey} /> : <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-600 shadow-sm">This deployment key is inactive and cannot be invoked.</div>}</div>
      </div>
    </main>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return <div><dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</dt><dd className="mt-1 break-all font-medium text-slate-800">{value}</dd></div>;
}
