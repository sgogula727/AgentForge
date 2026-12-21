"use client";

import { FormEvent, useState, useSyncExternalStore } from "react";

import type { DeploymentInvokeResult } from "@/types/agent";

// Keep the controlled field disabled until React can receive input events.
const subscribe = () => () => {};

export function InvokePanel({ deploymentKey }: { deploymentKey: string }) {
  const ready = useSyncExternalStore(subscribe, () => true, () => false);
  const [input, setInput] = useState("");
  const [result, setResult] = useState<DeploymentInvokeResult | null>(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);

  async function invoke(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRunning(true);
    setResult(null);
    setError("");
    try {
      const response = await fetch(`/api/deployments/${deploymentKey}/invoke`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ input }),
      });
      const payload = (await response.json()) as DeploymentInvokeResult | { detail?: unknown };
      if (!response.ok || !("executionId" in payload)) {
        const detail = "detail" in payload ? payload.detail : null;
        throw new Error(typeof detail === "string" ? detail : "Deployment invocation failed");
      }
      setResult(payload);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Deployment invocation failed");
    } finally {
      setRunning(false);
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-bold">Test deployment</h2>
      <form onSubmit={invoke} className="mt-5">
        <textarea disabled={!ready} rows={5} value={input} onChange={(event) => setInput(event.target.value)} placeholder="Enter deployment input" className="block w-full resize-y rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100" />
        <button type="submit" disabled={running || input.trim().length === 0} className="mt-4 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50">{running ? "Invoking" : "Invoke deployment"}</button>
      </form>
      {error ? <p className="mt-5 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p> : null}
      {result ? <div className="mt-5 rounded-xl bg-slate-950 p-5 text-slate-100"><p className="text-xs text-slate-400">Execution {result.executionId}</p><pre className="mt-3 whitespace-pre-wrap break-words text-sm">{result.output}</pre></div> : null}
    </section>
  );
}
