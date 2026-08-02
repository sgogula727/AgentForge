"use client";

import {
  addEdge,
  Background,
  Connection,
  Controls,
  Edge,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  useEdgesState,
  useNodesState,
  useReactFlow,
} from "@xyflow/react";
import Link from "next/link";
import { DragEvent, useCallback, useMemo, useState } from "react";

import { NodeConfigPanel } from "@/components/builder/node-config-panel";
import { DeployButton } from "@/components/deployment/deploy-button";
import {
  BuilderNode,
  createBuilderNode,
  nodeDefinitions,
} from "@/components/builder/node-definitions";
import { NodePalette } from "@/components/builder/node-palette";
import { WorkflowNode as WorkflowNodeComponent } from "@/components/builder/workflow-node";
import { validateWorkflow } from "@/lib/workflow-validation";
import type {
  Agent,
  WorkflowDocument,
  WorkflowNodeConfig,
  WorkflowNodeType,
} from "@/types/agent";

type AgentBuilderProps = {
  agent: Agent;
};

type SaveStatus = "idle" | "saving" | "saved" | "error";

const nodeTypes = { workflow: WorkflowNodeComponent };

function initialNodes(agent: Agent): BuilderNode[] {
  return agent.workflowJson.nodes.map((node) => ({
    id: node.id,
    type: "workflow",
    position: node.position,
    data: {
      nodeType: node.type,
      label: nodeDefinitions[node.type].label,
      config: node.config,
      errors: [],
    },
  }));
}

function initialEdges(agent: Agent): Edge[] {
  return agent.workflowJson.edges.map((edge) => ({
    id: edge.id,
    source: edge.source,
    target: edge.target,
    sourceHandle: edge.sourceHandle,
  }));
}

function AgentBuilderCanvas({ agent }: AgentBuilderProps) {
  const [nodes, setNodes, onNodesChange] = useNodesState<BuilderNode>(initialNodes(agent));
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges(agent));
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [saveStatus, setSaveStatus] = useState<SaveStatus>("idle");
  const [saveError, setSaveError] = useState("");
  const { screenToFlowPosition } = useReactFlow<BuilderNode, Edge>();

  const workflowJson = useMemo<WorkflowDocument>(() => ({
    nodes: nodes.map((node) => ({ id: node.id, type: node.data.nodeType, position: node.position, config: node.data.config })),
    edges: edges.map((edge) => ({
      id: edge.id,
      source: edge.source,
      target: edge.target,
      ...(edge.sourceHandle === "true" || edge.sourceHandle === "false" ? { sourceHandle: edge.sourceHandle } : {}),
    })),
  }), [edges, nodes]);
  const validationIssues = useMemo(() => validateWorkflow(workflowJson), [workflowJson]);
  const renderedNodes = useMemo(() => nodes.map((node) => ({
    ...node,
    data: {
      ...node.data,
      errors: validationIssues.filter((issue) => issue.nodeId === node.id).map((issue) => issue.message),
    },
  })), [nodes, validationIssues]);

  const selectedNode = useMemo(
    () => nodes.find((node) => node.id === selectedNodeId) ?? null,
    [nodes, selectedNodeId],
  );

  const addNode = useCallback(
    (nodeType: WorkflowNodeType, position?: { x: number; y: number }) => {
      const fallbackPosition = { x: 120 + nodes.length * 30, y: 100 + nodes.length * 24 };
      const node = createBuilderNode(nodeType, position ?? fallbackPosition);
      setNodes((currentNodes) => [...currentNodes, node]);
      setSelectedNodeId(node.id);
      setSaveStatus("idle");
    },
    [nodes.length, setNodes],
  );

  const onConnect = useCallback(
    (connection: Connection) => {
      setEdges((currentEdges) =>
        addEdge({ ...connection, id: `edge-${crypto.randomUUID()}` }, currentEdges),
      );
      setSaveStatus("idle");
    },
    [setEdges],
  );

  const onDrop = useCallback(
    (event: DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      const nodeType = event.dataTransfer.getData(
        "application/workflow-node",
      ) as WorkflowNodeType;
      if (!(nodeType in nodeDefinitions)) {
        return;
      }
      addNode(nodeType, screenToFlowPosition({ x: event.clientX, y: event.clientY }));
    },
    [addNode, screenToFlowPosition],
  );

  const updateSelectedConfig = useCallback(
    (config: WorkflowNodeConfig) => {
      if (selectedNodeId === null) {
        return;
      }
      setNodes((currentNodes) =>
        currentNodes.map((node) =>
          node.id === selectedNodeId ? { ...node, data: { ...node.data, config } } : node,
        ),
      );
      setSaveStatus("idle");
    },
    [selectedNodeId, setNodes],
  );

  const deleteSelectedNode = useCallback(() => {
    if (selectedNodeId === null) {
      return;
    }
    setNodes((currentNodes) => currentNodes.filter((node) => node.id !== selectedNodeId));
    setEdges((currentEdges) =>
      currentEdges.filter(
        (edge) => edge.source !== selectedNodeId && edge.target !== selectedNodeId,
      ),
    );
    setSelectedNodeId(null);
    setSaveStatus("idle");
  }, [selectedNodeId, setEdges, setNodes]);

  const saveWorkflow = useCallback(async () => {
    setSaveStatus("saving");
    setSaveError("");
    try {
      const response = await fetch(`/api/agents/${agent.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ workflowJson }),
      });
      if (!response.ok) {
        throw new Error(`Save failed with status ${response.status}`);
      }
      setSaveStatus("saved");
    } catch (error) {
      setSaveStatus("error");
      setSaveError(error instanceof Error ? error.message : "Workflow could not be saved");
    }
  }, [agent.id, workflowJson]);

  return (
    <main className="flex h-screen min-h-[680px] flex-col overflow-hidden bg-slate-100 text-slate-950">
      <header className="flex h-20 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-6">
        <div className="flex items-center gap-5">
          <Link href="/" className="text-sm font-semibold text-indigo-700 hover:text-indigo-900">
            Dashboard
          </Link>
          <div className="h-8 w-px bg-slate-200" />
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold">{agent.name}</h1>
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
                {agent.status}
              </span>
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              {nodes.length} nodes · {edges.length} connections
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="text-right text-xs">
            {saveStatus === "saved" ? <p className="font-semibold text-emerald-700">Saved</p> : null}
            {saveStatus === "error" ? <p className="font-semibold text-rose-700">{saveError}</p> : null}
          </div>
          {validationIssues.length === 0 ? (
            <Link href={`/agents/${agent.id}/test`} className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">Test workflow</Link>
          ) : (
            <span title="Resolve workflow issues before testing" className="cursor-not-allowed rounded-xl border border-slate-200 bg-slate-100 px-4 py-2.5 text-sm font-semibold text-slate-400">Test workflow</span>
          )}
          <Link
            href={`/agents/${agent.id}/executions`}
            className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            History
          </Link>
          <Link href={`/agents/${agent.id}/deployments`} className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">Deployments</Link>
          <DeployButton agentId={agent.id} disabled={validationIssues.length > 0} />
          <button
            type="button"
            onClick={saveWorkflow}
            disabled={saveStatus === "saving"}
            className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:cursor-wait disabled:opacity-60"
          >
            {saveStatus === "saving" ? "Saving" : "Save workflow"}
          </button>
        </div>
      </header>
      <div className="flex min-h-0 flex-1">
        <NodePalette onAdd={addNode} />
        <section className="min-w-0 flex-1" onDrop={onDrop} onDragOver={(event) => event.preventDefault()}>
          <ReactFlow<BuilderNode, Edge>
            nodes={renderedNodes}
            edges={edges}
            nodeTypes={nodeTypes}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onNodeClick={(_, node) => setSelectedNodeId(node.id)}
            onPaneClick={() => setSelectedNodeId(null)}
            onNodesDelete={(deletedNodes) => {
              if (deletedNodes.some((node) => node.id === selectedNodeId)) {
                setSelectedNodeId(null);
              }
              setSaveStatus("idle");
            }}
            onEdgesDelete={() => setSaveStatus("idle")}
            fitView
            minZoom={0.25}
            maxZoom={2}
            defaultEdgeOptions={{ animated: true }}
          >
            <Background gap={20} size={1} color="#cbd5e1" />
            <Controls />
            <MiniMap pannable zoomable nodeColor="#6366f1" />
          </ReactFlow>
        </section>
        {validationIssues.length > 0 ? (
          <div className="absolute bottom-6 left-72 z-10 max-h-48 w-96 overflow-auto rounded-xl border border-rose-200 bg-white p-4 shadow-xl">
            <p className="text-sm font-bold text-rose-800">{validationIssues.length} workflow {validationIssues.length === 1 ? "issue" : "issues"}</p>
            <ul className="mt-2 space-y-1 text-xs text-rose-700">
              {validationIssues.slice(0, 6).map((issue, index) => <li key={`${issue.nodeId}-${index}`}>{issue.message}</li>)}
            </ul>
          </div>
        ) : null}
        <NodeConfigPanel
          node={selectedNode}
          onChange={updateSelectedConfig}
          onDelete={deleteSelectedNode}
        />
      </div>
    </main>
  );
}

export function AgentBuilder({ agent }: AgentBuilderProps) {
  return (
    <ReactFlowProvider>
      <AgentBuilderCanvas agent={agent} />
    </ReactFlowProvider>
  );
}
