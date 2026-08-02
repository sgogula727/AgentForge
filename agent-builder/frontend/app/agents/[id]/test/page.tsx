import { notFound } from "next/navigation";

import { ExecutionPanel } from "@/components/testing/execution-panel";
import { getAgent } from "@/lib/agents";
import { validateWorkflow } from "@/lib/workflow-validation";

type AgentTestPageProps = {
  params: Promise<{ id: string }>;
};

export const dynamic = "force-dynamic";

export default async function AgentTestPage({ params }: AgentTestPageProps) {
  const { id } = await params;
  const agent = await getAgent(id);
  if (agent === null) {
    notFound();
  }
  return <ExecutionPanel agent={agent} validationIssues={validateWorkflow(agent.workflowJson)} />;
}
