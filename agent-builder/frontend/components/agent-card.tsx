import Link from "next/link";

import type { Agent } from "@/types/agent";

const dateFormatter = new Intl.DateTimeFormat("en", {
  dateStyle: "medium",
  timeStyle: "short",
});

const statusStyles = {
  active: "border-emerald-200 bg-emerald-50 text-emerald-700",
  archived: "border-slate-200 bg-slate-100 text-slate-600",
  draft: "border-amber-200 bg-amber-50 text-amber-700",
};

type AgentCardProps = {
  agent: Agent;
};

export function AgentCard({ agent }: AgentCardProps) {
  return (
    <Link
      href={`/agents/${agent.id}`}
      className="group flex min-h-56 flex-col rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:border-indigo-300 hover:shadow-md focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-indigo-600"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex size-11 items-center justify-center rounded-xl bg-indigo-600 text-sm font-bold text-white shadow-sm shadow-indigo-200">
          {agent.name.slice(0, 2).toUpperCase()}
        </div>
        <span
          className={`rounded-full border px-2.5 py-1 text-xs font-semibold capitalize ${statusStyles[agent.status]}`}
        >
          {agent.status}
        </span>
      </div>
      <div className="mt-5">
        <h2 className="text-lg font-semibold tracking-tight text-slate-950 group-hover:text-indigo-700">
          {agent.name}
        </h2>
        <p className="mt-2 line-clamp-2 text-sm leading-6 text-slate-600">
          {agent.description || "No description provided."}
        </p>
      </div>
      <div className="mt-auto flex items-end justify-between gap-4 border-t border-slate-100 pt-5 text-xs text-slate-500">
        <span>
          {agent.workflowJson.nodes.length} nodes, {agent.workflowJson.edges.length} edges
        </span>
        <span>Updated {dateFormatter.format(new Date(agent.updatedAt))}</span>
      </div>
    </Link>
  );
}
