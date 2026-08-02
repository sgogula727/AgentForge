import type { DragEvent } from "react";

import { nodeDefinitions } from "@/components/builder/node-definitions";
import type { WorkflowNodeType } from "@/types/agent";

type NodePaletteProps = {
  onAdd: (nodeType: WorkflowNodeType) => void;
};

const nodeTypes = Object.keys(nodeDefinitions) as WorkflowNodeType[];

export function NodePalette({ onAdd }: NodePaletteProps) {
  function handleDragStart(
    event: DragEvent<HTMLButtonElement>,
    nodeType: WorkflowNodeType,
  ) {
    event.dataTransfer.setData("application/workflow-node", nodeType);
    event.dataTransfer.effectAllowed = "move";
  }

  return (
    <aside className="w-60 shrink-0 overflow-y-auto border-r border-slate-200 bg-white p-4">
      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
        Nodes
      </p>
      <p className="mt-2 text-xs leading-5 text-slate-500">
        Drag onto the canvas or click to add.
      </p>
      <div className="mt-5 space-y-2">
        {nodeTypes.map((nodeType) => {
          const definition = nodeDefinitions[nodeType];
          return (
            <button
              key={nodeType}
              type="button"
              draggable
              onDragStart={(event) => handleDragStart(event, nodeType)}
              onClick={() => onAdd(nodeType)}
              className="flex w-full cursor-grab items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 text-left transition hover:border-indigo-300 hover:bg-indigo-50 active:cursor-grabbing"
            >
              <span className={`size-3 shrink-0 rounded-full ${definition.accent}`} />
              <span>
                <span className="block text-sm font-semibold text-slate-900">
                  {definition.label}
                </span>
                <span className="mt-0.5 block text-[11px] text-slate-500">
                  {definition.description}
                </span>
              </span>
            </button>
          );
        })}
      </div>
    </aside>
  );
}
