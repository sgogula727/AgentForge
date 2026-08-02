import { notFound } from "next/navigation";

import { AgentBuilder } from "@/components/builder/agent-builder";
import { getAgent } from "@/lib/agents";

type AgentBuilderPageProps = {
  params: Promise<{ id: string }>;
};

export const dynamic = "force-dynamic";

export default async function AgentBuilderPage({ params }: AgentBuilderPageProps) {
  const { id } = await params;
  const agent = await getAgent(id);

  if (agent === null) {
    notFound();
  }

  return <AgentBuilder agent={agent} />;
}
