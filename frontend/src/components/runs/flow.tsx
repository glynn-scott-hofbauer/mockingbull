import { Background, BackgroundVariant, Controls, type Edge, Handle, type Node, type NodeProps, Position, ReactFlow, type ReactFlowInstance } from "@xyflow/react";
import { BookText, ClipboardCheck, FileCheck2, ShieldCheck } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import type { AgentInfo, AgentRun, RunRecord, StageId, StageStatus } from "@/lib/api";
import { cn } from "@/lib/cn";
import { duration } from "@/lib/format";
import { STAGES, STATUS_WORDS } from "@/lib/stages";
import { AgentIcon, SPECIALTIES, type Specialty } from "./agent-icon";

const CODE_ICONS = { report_validation: FileCheck2, decision_validation: ClipboardCheck, risk: ShieldCheck, ledger: BookText };
const WIDTH = 176;
const HEIGHT = 76;
const FIT = { padding: "26px", maxZoom: 1.1 } as const;

interface StepData extends Record<string, unknown> {
  title: string;
  detail: string;
  status: StageStatus | null; // null when there is no run to show
  specialty?: Specialty; // agents only
  stage: StageId;
  selected: boolean;
  vertical: boolean;
  onSelect: () => void;
}
type StepNode = Node<StepData, "step">;

function Step({ data }: NodeProps<StepNode>) {
  const { status, specialty, selected, vertical } = data;
  const bad = status === "failed" || status === "blocked";
  const CodeIcon = CODE_ICONS[data.stage as keyof typeof CODE_ICONS];
  return (
    <>
      <Handle type="target" position={vertical ? Position.Top : Position.Left} />
      <button
        type="button"
        onClick={data.onSelect}
        aria-pressed={selected}
        style={{ width: WIDTH, height: HEIGHT }}
        className={cn(
          "nodrag nopan flex flex-col justify-between border px-3 py-2.5 text-left transition-[background-color,border-color,box-shadow,opacity] duration-300 hover:bg-hover",
          specialty ? "rounded-[18px] border-brand/45 bg-[color-mix(in_oklab,var(--color-brand)_11%,var(--color-surface))]" : "rounded-[3px] border-line-strong bg-raised",
          status === "active" && "border-violet shadow-[0_0_0_3px_rgb(139_92_246/0.22)]",
          bad && "border-loss/70",
          (status === "waiting" || status === "skipped") && "opacity-65",
          selected && "ring-2 ring-violet ring-offset-2 ring-offset-surface",
        )}
      >
        <span className="flex items-center gap-2 text-[13px] font-medium">
          {specialty ? <AgentIcon specialty={specialty} className="size-4 shrink-0 text-violet" /> : <CodeIcon aria-hidden className="size-4 shrink-0 text-muted" />}
          <span className="truncate">{data.title}</span>
        </span>
        <span className="flex items-center justify-between gap-2 text-2xs">
          <span className={cn("flex items-center gap-1.5", bad ? "text-loss" : status === "active" ? "text-violet" : "text-soft")}>
            {status && <span className={cn("size-1.5 rounded-full", bad ? "bg-loss" : status === "active" ? "animate-pulse-soft bg-violet" : status === "done" ? "bg-violet/70" : "bg-line-strong")} />}
            {status ? (status === "done" && specialty ? "Done" : STATUS_WORDS[status]) : specialty ? "Ready" : "Rule"}
          </span>
          <span className="num truncate text-muted">{data.detail}</span>
        </span>
      </button>
      <Handle type="source" position={vertical ? Position.Bottom : Position.Right} />
    </>
  );
}
const nodeTypes = { step: Step };

const AGENT_STAGE: Record<AgentRun["status"], StageStatus> = {
  waiting: "waiting",
  working: "active",
  validating: "done",
  done: "done",
  failed: "failed",
  skipped: "skipped",
};

/** An agent whose answer was refused did its own step; it was the check that failed. */
function agentStatus(agent: AgentRun | undefined, run: RunRecord | undefined): StageStatus | null {
  if (!run) return null;
  if (!agent) return "skipped";
  const check = agent.specialty === "executive" ? "decision_validation" : "report_validation";
  if (agent.status === "failed" && run.stages.find((s) => s.id === check)?.status === "failed") return "done";
  return AGENT_STAGE[agent.status];
}

export interface Selection {
  stage: StageId;
  agent?: string;
}

/** Research agents → report check → executive → decision check → risk → ledger. */
export function FlowCanvas({
  agents,
  run,
  selection,
  onSelect,
}: {
  agents: readonly Pick<AgentInfo, "name" | "title" | "specialty" | "ticker">[];
  run?: RunRecord;
  selection?: Selection;
  onSelect: (selection: Selection) => void;
}) {
  const box = useRef<HTMLDivElement>(null);
  const flow = useRef<ReactFlowInstance<StepNode, Edge> | null>(null);
  const [vertical, setVertical] = useState(() => window.innerWidth < 1100);
  const analysts = agents.filter((agent) => agent.specialty !== "executive");

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => {
      setVertical(entry!.contentRect.width < 960);
      requestAnimationFrame(() => void flow.current?.fitView(FIT));
    });
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);

  const { nodes, edges } = useMemo(() => {
    const stageOf = (id: StageId) => run?.stages.find((stage) => stage.id === id);
    const across = (analysts.length - 1) / 2;
    const place = (column: number, lane: number) =>
      vertical ? { x: lane * (WIDTH + 20), y: column * (HEIGHT + 34) } : { x: column * (WIDTH + 32), y: lane * (HEIGHT + 18) };

    const make = (id: string, column: number, lane: number, data: Record<string, unknown> & Pick<StepData, "title" | "detail" | "status" | "specialty" | "stage" | "selected" | "onSelect">): StepNode => ({
      id,
      type: "step",
      position: place(column, lane),
      data: { ...data, vertical },
      width: WIDTH,
      height: HEIGHT,
      focusable: false, // the button inside takes focus
    });

    const agentNode = (agent: (typeof agents)[number], column: number, lane: number, stage: StageId) => {
      const record = run?.agents.find((a) => a.name === agent.name);
      return make(`agent:${agent.name}`, column, lane, {
        title: agent.title,
        detail: record?.finished_at ? duration(record.started_at, record.finished_at) : (agent.ticker ?? ""),
        status: agentStatus(record, run),
        specialty: agent.specialty,
        stage,
        selected: selection?.stage === stage && (!selection.agent || selection.agent === agent.name),
        onSelect: () => onSelect({ stage, agent: agent.name }),
      });
    };
    const codeNode = (id: StageId, column: number) =>
      make(id, column, across, {
        title: STAGES[id].label,
        detail: "",
        status: run ? (stageOf(id)?.status ?? "skipped") : null,
        stage: id,
        selected: selection?.stage === id,
        onSelect: () => onSelect({ stage: id }),
      });

    const executive = agents.find((agent) => agent.specialty === "executive");
    const steps = [
      codeNode("report_validation", 1),
      ...(executive ? [agentNode(executive, 2, across, "executive")] : []),
      codeNode("decision_validation", 3),
      codeNode("risk", 4),
      codeNode("ledger", 5),
    ];
    const sources = analysts.map((agent, lane) => agentNode(agent, 0, lane, "research"));

    const link = (from: StepNode, to: StepNode): Edge => {
      const state = to.data.status;
      const reached = from.data.status === "done" && state !== "skipped" && state !== "waiting";
      return {
        id: `${from.id}>${to.id}`,
        source: from.id,
        target: to.id,
        focusable: false,
        className: state === "active" ? "flowing" : state === "failed" || state === "blocked" ? "stopped" : reached ? "done" : "",
      };
    };
    return {
      nodes: [...sources, ...steps],
      edges: [...sources.map((node) => link(node, steps[0]!)), ...steps.slice(1).map((node, i) => link(steps[i]!, node))],
    };
  }, [agents, analysts, run, selection, onSelect, vertical]);

  const lanes = Math.max(1, analysts.length);
  const height = vertical ? 6 * (HEIGHT + 34) + 20 : Math.max(156, lanes * (HEIGHT + 18) + 50);

  return (
    <div>
      <div ref={box} style={{ height }} className="relative">
        <ReactFlow
          key={vertical ? "down" : "across"}
          aria-label="How a run moves through agents and code"
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          onInit={(instance) => (flow.current = instance)}
          fitView
          fitViewOptions={FIT}
          minZoom={0.3}
          maxZoom={1.6}
          nodesDraggable={false}
          nodesConnectable={false}
          zoomOnScroll={false}
          preventScrolling={false}
          panOnDrag={!vertical}
          proOptions={{ hideAttribution: true }}
        >
          <Background variant={BackgroundVariant.Dots} gap={18} size={1} color="var(--color-line-strong)" />
          {lanes > 4 && <Controls showInteractive={false} />}
        </ReactFlow>
      </div>
      <ul className="flex flex-wrap gap-x-6 gap-y-1 border-t px-4 py-2.5 text-xs text-muted">
        <li className="flex items-center gap-2">
          <span className="h-3 w-5 rounded-full border border-brand/70 bg-brand/20" /> AI agent: reads, writes and suggests
        </li>
        <li className="flex items-center gap-2">
          <span className="h-3 w-5 rounded-[2px] border border-line-strong bg-raised" /> Plain code: fixed rules that agents can't change
        </li>
      </ul>
    </div>
  );
}

export const specialtyLabel = (specialty: Specialty) => SPECIALTIES[specialty].label;
