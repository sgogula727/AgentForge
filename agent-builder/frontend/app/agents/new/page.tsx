import Link from "next/link";

import { CreateAgentForm } from "@/components/create-agent-form";

export default function NewAgentPage() {
  return (
    <main className="min-h-screen bg-slate-50 px-6 py-12 text-slate-950 sm:py-20">
      <div className="mx-auto max-w-xl">
        <Link
          href="/"
          className="text-sm font-semibold text-slate-600 transition hover:text-indigo-700"
        >
          Back to agents
        </Link>

        <section className="mt-8 rounded-3xl border border-slate-200 bg-white p-7 shadow-sm sm:p-10">
          <div className="flex size-12 items-center justify-center rounded-2xl bg-indigo-600 text-sm font-bold text-white shadow-sm shadow-indigo-200">
            01
          </div>
          <p className="mt-7 text-sm font-semibold uppercase tracking-[0.2em] text-indigo-600">
            New workflow
          </p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight">Create an agent</h1>
          <p className="mt-3 text-sm leading-6 text-slate-600">
            Give the agent a clear name and purpose. It will start as a draft with an empty workflow.
          </p>

          <CreateAgentForm />
        </section>
      </div>
    </main>
  );
}
