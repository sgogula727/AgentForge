"use client";

import { useState } from "react";

import type { Deployment } from "@/types/agent";

export function DeployButton({ agentId, disabled = false }: { agentId: string; disabled?: boolean }) {
  const [status, setStatus] = useState<"idle" | "deploying" | "error">("idle");
  const [error, setError] = useState("");

  async function deploy() {
    setStatus("deploying");
    setError("");
    try {
      const response = await fetch(`/api/agents/${agentId}/deploy`, { method: "POST" });
      const payload = (await response.json()) as Deployment | { detail?: unknown };
      if (!response.ok || !("id" in payload)) {
        const detail = "detail" in payload ? payload.detail : null;
        throw new Error(typeof detail === "string" ? detail : "Workflow could not be deployed");
      }
      window.location.assign(`/deployments/${payload.id}`);
    } catch (caught) {
      setStatus("error");
      setError(caught instanceof Error ? caught.message : "Workflow could not be deployed");
    }
  }

  return (
    <div className="flex items-center gap-2">
      {error ? <span className="max-w-48 text-right text-xs font-medium text-rose-700">{error}</span> : null}
      <button type="button" onClick={deploy} disabled={disabled || status === "deploying"} title={disabled ? "Resolve workflow issues before deploying" : undefined} className="rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50">
        {status === "deploying" ? "Deploying" : "Deploy"}
      </button>
    </div>
  );
}
