import { useState } from "react";
import { Link, useParams } from "react-router";
import { PageTitle } from "@/components/app/shell";
import { SPECIALTIES } from "@/components/runs/agent-icon";
import { Effort, Reads, Report } from "@/components/runs/evidence";
import { Decision } from "@/components/runs/inspector";
import { Empty, Loaded } from "@/components/ui/feedback";
import { Panel } from "@/components/ui/panel";
import { Segmented } from "@/components/ui/segmented";
import { type Column, DataTable } from "@/components/ui/table";
import type { AgentInfo, AgentOutcome, RunSummary } from "@/lib/api";
import { count, duration, moment, sentence, smallCost } from "@/lib/format";
import { useAgents, useMode, useRun, useRuns } from "@/lib/queries";
import { More } from "./overview";

type Entry = AgentOutcome & { run: RunSummary };

function Past({ entries }: { entries: Entry[] }) {
  const mode = useMode();
  const [show, setShow] = useState<"all" | "failed">("all");
  const shown = entries.filter((entry) => show === "all" || entry.status === "failed");
  const columns: Column<Entry>[] = [
    { id: "when", label: "Started", cell: (e) => <Link to={`/${mode}/analysis/${e.run.id}`} className="font-medium hover:text-violet">{moment(e.started_at)}</Link>, sort: (e) => e.started_at },
    {
      id: "result",
      label: "Result",
      cell: (e) => <span className={e.error ? "text-loss" : "text-soft"}>{e.error ? "Failed" : e.stance ? `${sentence(e.stance)}, ${e.confidence}` : e.status === "done" ? "Decided" : "Working"}</span>,
      sort: (e) => (e.error ? "failed" : (e.stance ?? "")),
    },
    { id: "said", label: "Summary", cell: (e) => <span className="block max-w-md truncate text-muted" title={e.error ?? e.summary ?? ""}>{e.error ?? e.summary}</span> },
    { id: "took", label: "Duration", cell: (e) => duration(e.started_at, e.finished_at), right: true },
    { id: "tokens", label: "Tokens", cell: (e) => (e.usage ? count(e.usage.input_tokens + e.usage.output_tokens) : <span className="text-muted">None</span>), right: true },
    { id: "cost", label: "Cost", cell: (e) => (e.usage ? smallCost(e.usage.cost_usd) : <span className="text-muted">None</span>), right: true },
  ];
  return (
    <Panel
      title="Past runs"
      flush
      aside={
        <Segmented
          label="Which runs"
          value={show}
          onChange={setShow}
          options={[
            { value: "all", label: "All" },
            { value: "failed", label: "Failures" },
          ]}
        />
      }
    >
      {shown.length ? <DataTable label="Past runs" rows={shown} columns={columns} rowKey={(e) => e.run.id} /> : <Empty title={show === "failed" ? "No failures" : "Never run"} />}
    </Panel>
  );
}

function Profile({ agent }: { agent: AgentInfo }) {
  const mode = useMode();
  const runs = useRuns();
  const entries: Entry[] = (runs.data ?? []).flatMap((run) => run.agents.filter((a) => a.name === agent.name && a.started_at).map((a) => ({ ...a, run })));
  const latest = useRun(entries[0]?.run.id).data;
  const record = latest?.agents.find((a) => a.name === agent.name);
  return (
    <div className="space-y-4">
      <PageTitle title={agent.title} aside={<More to={`/${mode}/agents`}>All agents</More>}>
        {SPECIALTIES[agent.specialty].label}
        {agent.ticker && ` on ${agent.ticker}`}. {agent.kind === "executive" ? "It reads the reports and may suggest one trade." : "It reads, then reports to the executive."}
      </PageTitle>
      <div className="grid items-start gap-4 xl:grid-cols-[1fr_24rem]">
        <Panel title="Latest analysis" aside={latest && <More to={`/${mode}/analysis/${latest.id}`}>{moment(latest.started_at)}</More>}>
          {latest && record ? (
            <div className="space-y-5">
              {agent.kind === "executive" ? <Decision run={latest} /> : <Report agent={record} header={false} />}
              <div className="border-t pt-4">
                <Effort agent={record} scripted={latest.model === null} />
              </div>
              {record.reads.length > 0 && (
                <div className="border-t pt-4">
                  <h3 className="mb-2 text-xs font-medium text-soft">What it read</h3>
                  <Reads agent={record} />
                </div>
              )}
            </div>
          ) : (
            <Empty title={runs.isPending ? "Loading" : "Never run"}>{!runs.isPending && "Its first analysis will show up here."}</Empty>
          )}
        </Panel>
        <div className="space-y-4">
          <Panel title="What it can use">
            {agent.tools.length ? (
              <ul className="space-y-3">
                {agent.tools.map((tool) => (
                  <li key={tool.name}>
                    <p className="num text-xs text-ink">{tool.name}</p>
                    <p className="mt-0.5 text-xs text-muted">{tool.description}</p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-muted">No tools. It gets the reports, latest prices, portfolio and risk limits as text.</p>
            )}
            <p className="mt-3 border-t pt-3 text-xs text-muted">Tools can only read. Agents can't reach the ledger or the limits.</p>
          </Panel>
          <Panel title="Its instructions">
            <details>
              <summary className="cursor-pointer text-xs font-medium text-violet hover:text-ink">Read the full text</summary>
              <p className="mt-3 text-xs whitespace-pre-line text-soft">{agent.instructions}</p>
            </details>
          </Panel>
        </div>
      </div>
      <Past entries={entries} />
    </div>
  );
}

export function AgentPage() {
  const { name } = useParams();
  const agents = useAgents();
  return (
    <Loaded query={agents} skeleton="h-64">
      {(list) => {
        const agent = list.find((a) => a.name === name);
        return agent ? <Profile key={agent.name} agent={agent} /> : <Empty title="There's no agent with this name" />;
      }}
    </Loaded>
  );
}
