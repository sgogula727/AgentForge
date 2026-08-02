import type { ChangeEvent } from "react";

import {
  BuilderNode,
  defaultNodeConfig,
  nodeDefinitions,
} from "@/components/builder/node-definitions";
import type { WorkflowNodeConfig } from "@/types/agent";

type NodeConfigPanelProps = {
  node: BuilderNode | null;
  onChange: (config: WorkflowNodeConfig) => void;
  onDelete: () => void;
};

const inputClassName =
  "mt-1.5 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-indigo-500 focus:ring-3 focus:ring-indigo-100";

function textValue(config: WorkflowNodeConfig, key: string): string {
  const value = config[key];
  return typeof value === "string" ? value : "";
}

function numberValue(config: WorkflowNodeConfig, key: string, fallback: number): number {
  const value = config[key];
  return typeof value === "number" ? value : fallback;
}

function stringList(config: WorkflowNodeConfig, key: string): string[] {
  const value = config[key];
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
}

function stringRecord(config: WorkflowNodeConfig, key: string): Record<string, string> {
  const value = config[key];
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return {};
  }
  return Object.fromEntries(
    Object.entries(value).filter((entry): entry is [string, string] => typeof entry[1] === "string"),
  );
}

function pairsToText(values: Record<string, string>, separator: string): string {
  return Object.entries(values)
    .map(([key, value]) => `${key}${separator}${value}`)
    .join("\n");
}

function textToPairs(value: string, separator: string): Record<string, string> {
  return Object.fromEntries(
    value
      .split("\n")
      .map((line) => line.split(separator, 2).map((part) => part.trim()))
      .filter((parts): parts is [string, string] => parts.length === 2 && parts[0].length > 0),
  );
}

export function NodeConfigPanel({ node, onChange, onDelete }: NodeConfigPanelProps) {
  if (node === null) {
    return (
      <aside className="w-80 shrink-0 border-l border-slate-200 bg-white p-6">
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
          Configuration
        </p>
        <div className="mt-8 rounded-xl border border-dashed border-slate-300 bg-slate-50 px-5 py-8 text-center">
          <p className="text-sm font-semibold text-slate-700">No node selected</p>
          <p className="mt-2 text-xs leading-5 text-slate-500">
            Select a canvas node to edit its configuration.
          </p>
        </div>
      </aside>
    );
  }

  const { nodeType, config } = node.data;
  const definition = nodeDefinitions[nodeType];
  const update = (key: string, value: unknown) => onChange({ ...config, [key]: value });

  return (
    <aside className="w-80 shrink-0 overflow-y-auto border-l border-slate-200 bg-white p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
            Configuration
          </p>
          <div className="mt-3 flex items-center gap-2">
            <span className={`size-3 rounded-full ${definition.accent}`} />
            <h2 className="font-semibold text-slate-950">{definition.label}</h2>
          </div>
        </div>
        <button
          type="button"
          onClick={onDelete}
          className="rounded-lg border border-rose-200 px-2.5 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-50"
        >
          Delete
        </button>
      </div>

      <div className="mt-6 space-y-5">
        {nodeType === "input" ? (
          <>
            <TextField
              label="Variable name"
              value={textValue(config, "variableName")}
              onChange={(value) => update("variableName", value)}
            />
            <TextAreaField
              label="Description"
              value={textValue(config, "description")}
              onChange={(value) => update("description", value)}
            />
          </>
        ) : null}

        {nodeType === "prompt" ? (
          <>
            <TextAreaField
              label="System instructions"
              value={textValue(config, "systemInstructions")}
              onChange={(value) => update("systemInstructions", value)}
            />
            <TextAreaField
              label="Prompt template"
              value={textValue(config, "promptTemplate")}
              onChange={(value) => update("promptTemplate", value)}
            />
            <TextField
              label="Template variables"
              hint="Comma separated"
              value={stringList(config, "templateVariables").join(", ")}
              onChange={(value) =>
                update(
                  "templateVariables",
                  value
                    .split(",")
                    .map((item) => item.trim())
                    .filter(Boolean),
                )
              }
            />
          </>
        ) : null}

        {nodeType === "llm" ? (
          <>
            <TextField
              label="Mistral model"
              value={textValue(config, "model")}
              onChange={(value) => update("model", value)}
              placeholder="Model from configuration"
            />
            <NumberField
              label="Temperature"
              value={numberValue(config, "temperature", 0.2)}
              min={0}
              max={2}
              step={0.1}
              onChange={(value) => update("temperature", value)}
            />
            <NumberField
              label="Maximum output tokens"
              value={numberValue(config, "maxTokens", 500)}
              min={1}
              max={32768}
              step={1}
              onChange={(value) => update("maxTokens", value)}
            />
            <TextAreaField
              label="System prompt"
              value={textValue(config, "systemPrompt")}
              onChange={(value) => update("systemPrompt", value)}
            />
          </>
        ) : null}

        {nodeType === "tool" ? (
          <ToolFields config={config} onChange={onChange} update={update} />
        ) : null}

        {nodeType === "condition" ? (
          <ConditionFields config={config} update={update} />
        ) : null}

        {nodeType === "output" ? (
          <div className="rounded-xl bg-emerald-50 px-4 py-3 text-xs leading-5 text-emerald-800">
            This node returns the value produced by the preceding node.
          </div>
        ) : null}
      </div>
    </aside>
  );
}

type UpdateConfig = (key: string, value: unknown) => void;

function ToolFields({
  config,
  onChange,
  update,
}: {
  config: WorkflowNodeConfig;
  onChange: (config: WorkflowNodeConfig) => void;
  update: UpdateConfig;
}) {
  const tool = textValue(config, "tool") || "calculator";
  return (
    <>
      <SelectField
        label="Tool"
        value={tool}
        options={[
          ["calculator", "Calculator"],
          ["http_get", "HTTP GET request"],
        ]}
        onChange={(value) =>
          onChange(
            value === "calculator"
              ? defaultNodeConfig("tool")
              : {
                  tool: "http_get",
                  url: "https://example.com",
                  queryParameters: {},
                  headers: {},
                  timeout: 10,
                  maxResponseSize: 1000000,
                },
          )
        }
      />
      {tool === "calculator" ? (
        <TextField
          label="Expression"
          value={textValue(config, "expression")}
          onChange={(value) => update("expression", value)}
        />
      ) : (
        <>
          <TextField
            label="URL"
            value={textValue(config, "url")}
            onChange={(value) => update("url", value)}
          />
          <TextAreaField
            label="Query parameters"
            hint="One key=value per line"
            value={pairsToText(stringRecord(config, "queryParameters"), "=")}
            onChange={(value) => update("queryParameters", textToPairs(value, "="))}
          />
          <TextAreaField
            label="Headers"
            hint="One name: value per line"
            value={pairsToText(stringRecord(config, "headers"), ":")}
            onChange={(value) => update("headers", textToPairs(value, ":"))}
          />
          <NumberField
            label="Timeout in seconds"
            value={numberValue(config, "timeout", 10)}
            min={1}
            max={30}
            step={1}
            onChange={(value) => update("timeout", value)}
          />
          <NumberField
            label="Maximum response bytes"
            value={numberValue(config, "maxResponseSize", 1000000)}
            min={1}
            max={1000000}
            step={1}
            onChange={(value) => update("maxResponseSize", value)}
          />
        </>
      )}
    </>
  );
}

function ConditionFields({
  config,
  update,
}: {
  config: WorkflowNodeConfig;
  update: UpdateConfig;
}) {
  const operation = textValue(config, "operation") || "equals";
  const needsValue = !["is_empty", "is_not_empty"].includes(operation);
  return (
    <>
      <SelectField
        label="Operation"
        value={operation}
        options={[
          ["equals", "Equals"],
          ["does_not_equal", "Does not equal"],
          ["contains", "Contains"],
          ["does_not_contain", "Does not contain"],
          ["is_empty", "Is empty"],
          ["is_not_empty", "Is not empty"],
        ]}
        onChange={(value) => {
          update("operation", value);
          if (!["is_empty", "is_not_empty"].includes(value)) {
            return;
          }
          update("comparisonValue", undefined);
        }}
      />
      {needsValue ? (
        <TextField
          label="Comparison value"
          value={textValue(config, "comparisonValue")}
          onChange={(value) => update("comparisonValue", value)}
        />
      ) : null}
      <div className="rounded-xl bg-slate-50 px-4 py-3 text-xs leading-5 text-slate-600">
        Connect the green handle for true and the red handle for false.
      </div>
    </>
  );
}

function TextField({
  label,
  value,
  onChange,
  hint,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  hint?: string;
  placeholder?: string;
}) {
  return (
    <label className="block text-xs font-semibold text-slate-700">
      <span className="flex justify-between gap-3">
        {label}
        {hint ? <span className="font-normal text-slate-400">{hint}</span> : null}
      </span>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        className={inputClassName}
      />
    </label>
  );
}

function TextAreaField({
  label,
  value,
  onChange,
  hint,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  hint?: string;
}) {
  return (
    <label className="block text-xs font-semibold text-slate-700">
      <span className="flex justify-between gap-3">
        {label}
        {hint ? <span className="font-normal text-slate-400">{hint}</span> : null}
      </span>
      <textarea
        rows={4}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className={`${inputClassName} resize-y`}
      />
    </label>
  );
}

function NumberField({
  label,
  value,
  min,
  max,
  step,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (value: number) => void;
}) {
  return (
    <label className="block text-xs font-semibold text-slate-700">
      {label}
      <input
        type="number"
        value={value}
        min={min}
        max={max}
        step={step}
        onChange={(event: ChangeEvent<HTMLInputElement>) => onChange(event.target.valueAsNumber)}
        className={inputClassName}
      />
    </label>
  );
}

function SelectField({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: [string, string][];
  onChange: (value: string) => void;
}) {
  return (
    <label className="block text-xs font-semibold text-slate-700">
      {label}
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className={inputClassName}
      >
        {options.map(([optionValue, optionLabel]) => (
          <option key={optionValue} value={optionValue}>
            {optionLabel}
          </option>
        ))}
      </select>
    </label>
  );
}
