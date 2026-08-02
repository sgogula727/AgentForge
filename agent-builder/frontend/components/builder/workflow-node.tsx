import { Handle, NodeProps, Position } from "@xyflow/react";

import { BuilderNode, nodeDefinitions } from "@/components/builder/node-definitions";

export function WorkflowNode({ data, selected }: NodeProps<BuilderNode>) {
  const definition = nodeDefinitions[data.nodeType];
  const isInput = data.nodeType === "input";
  const isOutput = data.nodeType === "output";
  const isCondition = data.nodeType === "condition";
  const hasErrors = data.errors.length > 0;

  return (
    <div
      className={`min-w-44 rounded-xl border bg-white shadow-sm transition ${
        hasErrors
          ? "border-rose-500 ring-4 ring-rose-100"
          : selected
            ? "border-indigo-500 ring-4 ring-indigo-100"
            : "border-slate-200"
      }`}
    >
      {!isInput ? (
        <Handle
          type="target"
          position={Position.Left}
          className="!size-3 !border-2 !border-white !bg-slate-500"
        />
      ) : null}
      <div className="flex items-center gap-3 px-4 py-3">
        <span className={`size-3 rounded-full ${definition.accent}`} />
        <div>
          <p className="text-sm font-semibold text-slate-900">{definition.label}</p>
          <p className="mt-0.5 text-[11px] text-slate-500">{definition.description}</p>
        </div>
      </div>
      {hasErrors ? (
        <div className="border-t border-rose-100 bg-rose-50 px-4 py-2 text-[11px] font-medium text-rose-700">
          {data.errors[0]}
        </div>
      ) : null}
      {isCondition ? (
        <>
          <Handle
            id="true"
            type="source"
            position={Position.Right}
            style={{ top: "35%" }}
            className="!size-3 !border-2 !border-white !bg-emerald-500"
          />
          <Handle
            id="false"
            type="source"
            position={Position.Right}
            style={{ top: "68%" }}
            className="!size-3 !border-2 !border-white !bg-rose-500"
          />
        </>
      ) : !isOutput ? (
        <Handle
          type="source"
          position={Position.Right}
          className="!size-3 !border-2 !border-white !bg-indigo-600"
        />
      ) : null}
    </div>
  );
}
