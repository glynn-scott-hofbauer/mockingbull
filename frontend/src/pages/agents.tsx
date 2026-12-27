import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router";
import { PageTitle } from "@/components/app/shell";
import { AgentIcon, SPECIALTIES, type Specialty } from "@/components/runs/agent-icon";
import { FlowCanvas, type Selection } from "@/components/runs/flow";
import { StageInspector } from "@/components/runs/inspector";
import { Verdict } from "@/components/runs/status";
import { EventLog, StageBars } from "@/components/runs/timeline";
import { Empty, Loaded } from "@/components/ui/feedback";
import { Panel } from "@/components/ui/panel";
import { type Column, DataTable } from "@/components/ui/table";
import type { AgentInfo, AgentOutcome, RunRecord } from "@/lib/api";
import { count, duration, moment, sentence, smallCost } from "@/lib/format";
import { useAgents, useMode, useRun, useRuns, useStatus } from "@/lib/queries";
import { focusStage, STAGES } from "@/lib/stages";
import { More } from "./overview";

/** Follows the run's progress until someone picks a step to look at. */
export function useSelection(run: RunRecord | undefined) {
  const [picked, setPicked] = useState<(Selection & { run?: string }) | null>(null);
  const id = run?.id;
  useEffect(() => setPicked(null), [id]);
  const select = useCallback((next: Selection) => setPicked(next), []);
  const selection: Selection = picked ?? { stage: run ? focusStage(run) : "research" };
  return [selection, select] as const;
}

type Row = AgentInfo & { last?: AgentOutcome; runs: number; failures: number };

function Roster({ agents }: { agents: AgentInfo[] }) {
  const mode = useMode();
  const runs = useRuns().data ?? [];
  const rows: Row[] = agents.map((agent) => {
    const mine = runs.flatMap((run) => run.agents.filter((a) => a.name === agent.name && a.started_at));
    return { ...agent, last: mine[0], runs: mine.length, failures: mine.filter((a) => a.status === "failed").length };
  });
  const columns: Column<Row>[] = [
    {
      id: "agent",
      label: "Agent",
      sort: (a) => a.title,
      cell: (a) => (
        <Link to={`/${mode}/agents/${a.name}`} className="flex items-center gap-2.5 font-medium hover:text-violet">
          <AgentIcon specialty={a.specialty} className="size-4 text-violet" /> {a.title}
        </Link>
      ),
    },
    { id: "specialty", label: "Specialization", cell: (a) => `${SPECIALTIES[a.specialty].label}${a.ticker ? `, ${a.ticker}` : ""}`, className: "text-soft" },
    { id: "said", label: "Latest result", cell: (a) => <span className={a.last?.error ? "text-loss" : "text-soft"}>{!a.last ? "Never run" : a.last.error ? "Failed" : a.last.stance ? `${sentence(a.last.stance)}, ${a.last.confidence}` : a.last.status === "done" ? "Decided" : "Working"}</span> },
    { id: "when", label: "Last run", cell: (a) => moment(a.last?.started_at), sort: (a) => a.last?.started_at ?? null, className: "text-soft" },
    { id: "took", label: "Duration", cell: (a) => duration(a.last?.started_at, a.last?.finished_at), right: true },
    { id: "tokens", label: "Tokens", cell: (a) => (a.last?.usage ? count(a.last.usage.input_tokens + a.last.usage.output_tokens) : <span className="text-muted">None</span>), right: true },
    { id: "cost", label: "Cost", cell: (a) => (a.last?.usage ? smallCost(a.last.usage.cost_usd) : <span className="text-muted">None</span>), right: true },
    { id: "runs", label: "Runs", cell: (a) => a.runs, sort: (a) => a.runs, right: true },
    { id: "failures", label: "Failures", cell: (a) => <span className={a.failures ? "text-loss" : ""}>{a.failures}</span>, sort: (a) => a.failures, right: true },
  ];
  return <DataTable label="Agents" rows={rows} columns={columns} rowKey={(a) => a.name} />;
}

/** Kinds of agent the app has room for, but that nobody has built. */
function Unfilled({ agents }: { agents: AgentInfo[] }) {
  const have = new Set(agents.map((agent) => agent.specialty));
  const missing = (["technical", "fundamental", "market", "sentiment"] as Specialty[]).filter((s) => !have.has(s));
  if (!missing.length) return null;
  return (
    <p className="border-t px-4 py-3 text-xs text-muted">
      Not built yet: {missing.map((s) => SPECIALTIES[s].label.toLowerCase()).join(", ")}. An agent appears here once it's in the Python registry.
    </p>
  );
}

export function AgentsPage() {
  const mode = useMode();
  const agents = useAgents();
  const runs = useRuns();
  const active = useStatus().data?.active_run;
  const id = active?.mode === mode ? active.id : runs.data?.[0]?.id;
  const run = useRun(id).data;
  const [selection, select] = useSelection(run);

  return (
    <div className="space-y-4">
      <PageTitle title="Agent command center">Agents study the evidence and suggest. Code checks their work, and only code can record a trade.</PageTitle>
      <Panel
        title={run ? (run.status === "running" ? "Run in progress" : "Latest run") : "How a run works"}
        flush
        aside={
          run && (
            <>
              <span className="hidden sm:inline">{run.label ?? run.model}</span>
              <Verdict status={run.status} />
              <More to={`/${mode}/analysis/${run.id}`}>Open</More>
            </>
          )
        }
      >
        <Loaded query={agents} skeleton="h-48">
          {(list) => <FlowCanvas agents={list} run={run} selection={run && selection} onSelect={select} />}
        </Loaded>
      </Panel>

      {run ? (
        <div className="grid items-start gap-4 xl:grid-cols-[1fr_26rem]">
          <Panel title={STAGES[selection.stage].label} aside={STAGES[selection.stage].by === "ai" ? "AI agent" : "Plain code"}>
            <StageInspector run={run} {...selection} />
          </Panel>
          <Panel title="Timeline" aside={<span className="num">{run.finished_at && duration(run.started_at, run.finished_at)}</span>} flush>
            <div className="p-2">
              <StageBars run={run} selected={selection.stage} onSelect={(stage) => select({ stage })} />
            </div>
            <EventLog run={run} onSelect={(stage) => select({ stage })} className="max-h-72 border-t p-2" />
          </Panel>
        </div>
      ) : (
        runs.data?.length === 0 && (
          <Panel>
            <Empty title="No runs yet">Start an analysis and you can follow each step here as it happens.</Empty>
          </Panel>
        )
      )}

      <Panel title="Agents" flush>
        <Loaded query={agents}>
          {(list) => (
            <>
              <Roster agents={list} />
              <Unfilled agents={list} />
            </>
          )}
        </Loaded>
      </Panel>
    </div>
  );
}
