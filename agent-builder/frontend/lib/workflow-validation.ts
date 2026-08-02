import type { WorkflowDocument, WorkflowNode, WorkflowNodeConfig } from "@/types/agent";

export type WorkflowIssue = {
  nodeId: string | null;
  message: string;
};

function text(config: WorkflowNodeConfig, key: string): string {
  return typeof config[key] === "string" ? config[key].trim() : "";
}

function nodeIssues(node: WorkflowNode): WorkflowIssue[] {
  const issue = (message: string): WorkflowIssue => ({ nodeId: node.id, message });
  if (node.type === "input" && !text(node.config, "variableName")) return [issue("Variable name is required")];
  if (node.type === "prompt" && !text(node.config, "promptTemplate")) return [issue("Prompt template is required")];
  if (node.type === "llm" && !text(node.config, "model")) return [issue("Mistral model is required")];
  if (node.type === "tool" && text(node.config, "tool") === "calculator" && !text(node.config, "expression")) return [issue("Calculator expression is required")];
  if (node.type === "tool" && text(node.config, "tool") === "http_get" && !text(node.config, "url")) return [issue("HTTP URL is required")];
  const operation = text(node.config, "operation");
  if (node.type === "condition" && !operation) return [issue("Condition operation is required")];
  if (node.type === "condition" && !["is_empty", "is_not_empty"].includes(operation) && !text(node.config, "comparisonValue")) return [issue("Comparison value is required")];
  return [];
}

export function validateWorkflow(workflow: WorkflowDocument): WorkflowIssue[] {
  const issues = workflow.nodes.flatMap(nodeIssues);
  const nodesById = new Map(workflow.nodes.map((node) => [node.id, node]));
  const duplicateNodeIds = workflow.nodes.filter((node, index) => workflow.nodes.findIndex((item) => item.id === node.id) !== index);
  const duplicateEdgeIds = workflow.edges.filter((edge, index) => workflow.edges.findIndex((item) => item.id === edge.id) !== index);
  for (const node of duplicateNodeIds) issues.push({ nodeId: node.id, message: `Duplicate node ID ${node.id}` });
  for (const edge of duplicateEdgeIds) issues.push({ nodeId: null, message: `Duplicate connection ID ${edge.id}` });
  if (workflow.nodes.length > 20) issues.push({ nodeId: null, message: "Workflow cannot exceed 20 nodes" });
  const inputs = workflow.nodes.filter((node) => node.type === "input");
  const outputs = workflow.nodes.filter((node) => node.type === "output");
  if (inputs.length !== 1) issues.push({ nodeId: null, message: "Workflow must contain exactly one Input node" });
  if (outputs.length === 0) issues.push({ nodeId: null, message: "Workflow must contain at least one Output node" });
  for (const edge of workflow.edges) {
    if (!nodesById.has(edge.source) || !nodesById.has(edge.target)) issues.push({ nodeId: null, message: `Connection ${edge.id} references a missing node` });
  }
  const outgoing = new Map<string, typeof workflow.edges>();
  const incoming = new Map<string, typeof workflow.edges>();
  for (const node of workflow.nodes) outgoing.set(node.id, []);
  for (const node of workflow.nodes) incoming.set(node.id, []);
  for (const edge of workflow.edges) {
    outgoing.get(edge.source)?.push(edge);
    incoming.get(edge.target)?.push(edge);
  }
  for (const node of workflow.nodes) {
    const edges = outgoing.get(node.id) ?? [];
    if (node.type === "input" && (incoming.get(node.id)?.length ?? 0) > 0) issues.push({ nodeId: node.id, message: "Input cannot have incoming connections" });
    if (node.type !== "input" && (incoming.get(node.id)?.length ?? 0) === 0) issues.push({ nodeId: node.id, message: "Node requires an incoming connection" });
    if (node.type === "output" && edges.length > 0) issues.push({ nodeId: node.id, message: "Output cannot have outgoing connections" });
    if (node.type === "condition") {
      const handles = new Set(edges.map((edge) => edge.sourceHandle));
      if (edges.length !== 2 || !handles.has("true") || !handles.has("false")) issues.push({ nodeId: node.id, message: "Condition requires true and false connections" });
    } else if (node.type !== "output" && edges.length !== 1) {
      issues.push({ nodeId: node.id, message: "Node requires one outgoing connection" });
    }
    if (node.type !== "condition" && edges.some((edge) => edge.sourceHandle !== undefined)) issues.push({ nodeId: node.id, message: "Only Condition nodes can use branch handles" });
  }
  if (inputs.length === 1) {
    const reachable = new Set<string>();
    const pending = [inputs[0].id];
    while (pending.length > 0) {
      const nodeId = pending.pop();
      if (!nodeId || reachable.has(nodeId)) continue;
      reachable.add(nodeId);
      for (const edge of outgoing.get(nodeId) ?? []) pending.push(edge.target);
    }
    for (const node of workflow.nodes) if (!reachable.has(node.id)) issues.push({ nodeId: node.id, message: "Node is not reachable from Input" });
  }
  const indegree = new Map(workflow.nodes.map((node) => [node.id, 0]));
  for (const edge of workflow.edges) if (indegree.has(edge.target)) indegree.set(edge.target, (indegree.get(edge.target) ?? 0) + 1);
  const queue = [...indegree.entries()].filter(([, count]) => count === 0).map(([id]) => id);
  let visited = 0;
  while (queue.length > 0) {
    const nodeId = queue.shift();
    if (!nodeId) continue;
    visited += 1;
    for (const edge of outgoing.get(nodeId) ?? []) {
      const next = (indegree.get(edge.target) ?? 0) - 1;
      indegree.set(edge.target, next);
      if (next === 0) queue.push(edge.target);
    }
  }
  if (visited !== workflow.nodes.length) issues.push({ nodeId: null, message: "Workflow contains an uncontrolled cycle" });
  return issues;
}
