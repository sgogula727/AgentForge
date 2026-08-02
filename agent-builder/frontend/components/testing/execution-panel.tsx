"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";

import type {
  Agent,
  AgentRunResult,
  Execution,
  ExecutionStatus,
  NodeExecutionResult,
} from "@/types/agent";
import type { WorkflowIssue } from "@/lib/workflow-validation";

type ExecutionPanelProps = {
  agent: Agent;
  validationIssues: WorkflowIssue[];
};

type RunState = {
  status: ExecutionStatus;
  result: AgentRunResult | null;
  failedExecution: Execution | null;
  error: string;
};

const initialRunState: RunState = {
  status: "pending",
  result: null,
  failedExecution: null,
  error: "",
};

function displayValue(value: unknown): string {
  if (typeof value === "string") {
    return value;
  }
  if (value === undefined || value === null) {
    return "Not available";
  }
  return JSON.stringify(value, null, 2);
}

function responseError(payload: unknown): { message: string; executionId: string | null } {
  if (typeof payload !== "object" || payload === null) {
    return { message: "Workflow execution failed", executionId: null };
  }
  const detail = "detail" in payload ? payload.detail : null;
  if (typeof detail === "string") {
    return { message: detail, executionId: null };
  }
  if (typeof detail === "object" && detail !== null) {
    const message = "error" in detail && typeof detail.error === "string"
      ? detail.error
      : "Workflow execution failed";
    const executionId = "executionId" in detail && typeof detail.executionId === "string"
      ? detail.executionId
      : null;
    return { message, executionId };
  }
  return { message: "Workflow execution failed", executionId: null };
}

export function ExecutionPanel({ agent, validationIssues }: ExecutionPanelProps) {
  const [input, setInput] = useState("");
  const [runState, setRunState] = useState<RunState>(initialRunState);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (input.trim().length === 0 || runState.status === "running" || validationIssues.length > 0) {
      return;
    }
    setRunState({ status: "running", result: null, failedExecution: null, error: "" });
    try {
      const response = await fetch(`/api/agents/${agent.id}/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ input }),
      });
      const payload = (await response.json()) as unknown;
      if (response.ok) {
        setRunState({
          status: "completed",
          result: payload as AgentRunResult,
          failedExecution: null,
          error: "",
        });
        return;
      }
      const failure = responseError(payload);
      let failedExecution: Execution | null = null;
      if (failure.executionId !== null) {
        const executionResponse = await fetch(`/api/executions/${failure.executionId}`);
        if (executionResponse.ok) {
          failedExecution = (await executionResponse.json()) as Execution;
        }
      }
      setRunState({
        status: "failed",
        result: null,
        failedExecution,
        error: failure.message,
      });
    } catch {
      setRunState({
        status: "failed",
        result: null,
        failedExecution: null,
        error: "Execution service is unavailable",
      });
    }
  }

  const successfulSteps = runState.result?.steps ?? [];
  const failedSteps = runState.failedExecution?.steps.map((step) => ({
    nodeId: step.nodeId,
    nodeType: step.nodeType,
    status: step.status,
    input: step.inputJson?.value,
    output: step.outputJson?.value,
    errorMessage: step.errorMessage,
    durationMs: step.durationMs ?? 0,
  })) ?? [];
  const steps = successfulSteps.length > 0 ? successfulSteps : failedSteps;
  const durationMs = runState.result?.durationMs ?? executionDuration(runState.failedExecution);

  return (
    <main className="min-h-screen bg-slate-100 px-6 py-8 text-slate-950">
      <div className="mx-auto max-w-6xl">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-3 text-sm font-semibold">
              <Link href={`/agents/${agent.id}`} className="text-indigo-700 hover:text-indigo-900">
                Builder
              </Link>
              <span className="text-slate-300">/</span>
              <Link href="/" className="text-slate-500 hover:text-slate-800">Dashboard</Link>
            </div>
            <h1 className="mt-4 text-3xl font-bold tracking-tight">Test {agent.name}</h1>
            <p className="mt-2 text-sm text-slate-600">
              Runs use the currently saved workflow and persist their execution history.
            </p>
          </div>
          <StatusBadge status={runState.status} />
        </header>

        <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(280px,1fr)]">
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            {validationIssues.length > 0 ? (
              <div className="mb-5 rounded-xl border border-rose-200 bg-rose-50 p-4" role="alert">
                <p className="text-sm font-semibold text-rose-800">Workflow is not ready to run</p>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-rose-700">
                  {validationIssues.map((issue, index) => <li key={`${issue.nodeId}-${index}`}>{issue.message}</li>)}
                </ul>
              </div>
            ) : null}
            <form onSubmit={submit}>
              <label className="block text-sm font-semibold text-slate-800" htmlFor="test-input">
                Test input
              </label>
              <textarea
                id="test-input"
                rows={6}
                value={input}
                onChange={(event) => setInput(event.target.value)}
                placeholder="Enter the message for the workflow input node"
                className="mt-3 block w-full resize-y rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100"
              />
              <button
                type="submit"
                disabled={input.trim().length === 0 || runState.status === "running" || validationIssues.length > 0}
                className="mt-4 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {runState.status === "running" ? "Running workflow" : "Run workflow"}
              </button>
            </form>

            {runState.error ? (
              <div className="mt-6 rounded-xl border border-rose-200 bg-rose-50 p-4">
                <p className="text-sm font-semibold text-rose-800">Execution failed</p>
                <p className="mt-1 text-sm text-rose-700">{runState.error}</p>
              </div>
            ) : null}

            {runState.result ? (
              <div className="mt-6">
                <h2 className="text-sm font-semibold text-slate-800">Final output</h2>
                <pre className="mt-3 whitespace-pre-wrap break-words rounded-xl bg-slate-950 p-5 text-sm leading-6 text-slate-100">
                  {runState.result.output}
                </pre>
              </div>
            ) : null}
          </section>

          <ExecutionSummary
            result={runState.result}
            failedExecution={runState.failedExecution}
            durationMs={durationMs}
          />
        </div>

        <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-bold">Node execution history</h2>
          {steps.length === 0 ? (
            <p className="mt-4 rounded-xl bg-slate-50 px-4 py-8 text-center text-sm text-slate-500">
              Run the workflow to see each node result.
            </p>
          ) : (
            <div className="mt-5 space-y-4">
              {steps.map((step, index) => <StepCard key={`${step.nodeId}-${index}`} step={step} index={index} />)}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}

function ExecutionSummary({
  result,
  failedExecution,
  durationMs,
}: {
  result: AgentRunResult | null;
  failedExecution: Execution | null;
  durationMs: number | null;
}) {
  const modelName = result?.modelName ?? failedExecution?.modelName ?? "Not available";
  const usage = result?.usage;
  const totalTokens = usage?.totalTokens ?? failedExecution?.totalTokens;
  return (
    <aside className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-bold">Execution details</h2>
      <dl className="mt-5 space-y-4 text-sm">
        <SummaryRow label="Execution ID" value={result?.executionId ?? failedExecution?.id ?? "Not available"} />
        <SummaryRow label="Model used" value={modelName} />
        <SummaryRow label="Input tokens" value={usage?.inputTokens ?? failedExecution?.inputTokens ?? "Not available"} />
        <SummaryRow label="Output tokens" value={usage?.outputTokens ?? failedExecution?.outputTokens ?? "Not available"} />
        <SummaryRow label="Total tokens" value={totalTokens ?? "Not available"} />
        <SummaryRow label="Duration" value={durationMs === null ? "Not available" : `${durationMs} ms`} />
      </dl>
    </aside>
  );
}

function SummaryRow({ label, value }: { label: string; value: string | number }) {
  return (
    <div>
      <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</dt>
      <dd className="mt-1 break-all font-medium text-slate-800">{value}</dd>
    </div>
  );
}

function StepCard({ step, index }: { step: NodeExecutionResult; index: number }) {
  return (
    <article className="rounded-xl border border-slate-200 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="flex size-8 items-center justify-center rounded-full bg-slate-100 text-xs font-bold text-slate-600">{index + 1}</span>
          <div>
            <p className="font-semibold text-slate-900">{step.nodeId}</p>
            <p className="text-xs uppercase tracking-wide text-slate-500">{step.nodeType}</p>
          </div>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <StatusBadge status={step.status} />
          <span className="text-slate-500">{step.durationMs} ms</span>
        </div>
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-2">
        <StepValue label="Input" value={step.input} />
        <StepValue label="Output" value={step.output} />
      </div>
      {step.errorMessage ? <p className="mt-4 rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{step.errorMessage}</p> : null}
    </article>
  );
}

function StepValue({ label, value }: { label: string; value: unknown }) {
  return (
    <div>
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p>
      <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-slate-50 p-3 text-xs leading-5 text-slate-700">{displayValue(value)}</pre>
    </div>
  );
}

function StatusBadge({ status }: { status: ExecutionStatus }) {
  const styles: Record<ExecutionStatus, string> = {
    pending: "bg-slate-100 text-slate-600",
    running: "bg-sky-100 text-sky-700",
    completed: "bg-emerald-100 text-emerald-700",
    failed: "bg-rose-100 text-rose-700",
    skipped: "bg-amber-100 text-amber-700",
  };
  return <span className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${styles[status]}`}>{status}</span>;
}

function executionDuration(execution: Execution | null): number | null {
  if (execution?.completedAt === null || execution?.completedAt === undefined) {
    return null;
  }
  return Math.max(0, new Date(execution.completedAt).getTime() - new Date(execution.startedAt).getTime());
}
