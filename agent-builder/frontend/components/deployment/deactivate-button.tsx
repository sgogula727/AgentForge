"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

export function DeactivateButton({ deploymentId }: { deploymentId: string }) {
  const router = useRouter();
  const [state, setState] = useState<"idle" | "working" | "error">("idle");

  async function deactivate() {
    if (!window.confirm("Deactivate this deployment key? It will no longer accept API invocations.")) return;
    setState("working");
    const response = await fetch(`/api/deployments/${deploymentId}/deactivate`, { method: "POST" });
    if (!response.ok) {
      setState("error");
      return;
    }
    router.refresh();
  }

  return (
    <div className="text-right">
      <button type="button" onClick={deactivate} disabled={state === "working"} className="rounded-xl border border-rose-300 bg-white px-4 py-2 text-sm font-semibold text-rose-700 hover:bg-rose-50 disabled:opacity-50">{state === "working" ? "Deactivating" : "Deactivate"}</button>
      {state === "error" ? <p className="mt-2 text-xs font-medium text-rose-700">Deployment could not be deactivated</p> : null}
    </div>
  );
}
