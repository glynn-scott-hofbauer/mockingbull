import { ChevronRight, Database, TriangleAlert } from "lucide-react";
import { useState } from "react";
import type { AgentRun, Fact } from "@/lib/api";
import { cn } from "@/lib/cn";
import { clock, count, duration, sentence, smallCost } from "@/lib/format";
import { Empty } from "../ui/feedback";

const STANCE = { bullish: "text-gain", neutral: "text-soft", bearish: "text-loss" };

const FactRow = ({ fact }: { fact: Fact }) => (
  <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-0.5 py-1.5">
    <dt className="min-w-0">
      <span className="text-soft">{fact.label}</span>
      <span className="num ml-2 text-2xs break-all text-muted">{fact.id}</span>
    </dt>
    <dd className="num font-medium">{fact.value}</dd>
  </div>
);

/** What one analyst concluded, with each claim open to the facts behind it. */
export function Report({ agent, header = true }: { agent: AgentRun; header?: boolean }) {
  const [open, setOpen] = useState<number | null>(0);
  const report = agent.report;
  if (agent.error) return <AgentError agent={agent} />;
  if (!report)
    return (
      <Empty title={agent.status === "working" ? `${agent.title} is reading its data` : agent.status === "skipped" ? `${agent.title} never ran` : agent.status === "validating" ? "Checking its report" : "No report yet"}>
        {agent.reads.length > 0 && `${agent.facts.length} facts read so far.`}
      </Empty>
    );
  const facts = new Map(agent.facts.map((fact) => [fact.id, fact]));
  return (
    <div className="animate-enter">
      {header && <p className="mb-1 text-xs text-muted">{agent.title}</p>}
      <p className="text-base">
        <strong className={cn("font-semibold", STANCE[report.stance])}>{sentence(report.stance)}</strong>
        <span className="text-muted">, {report.confidence} confidence</span>
      </p>
      <p className="mt-1.5 max-w-prose text-soft">{report.summary}</p>
      <ol className="mt-4 divide-y rounded-lg border">
        {report.claims.map((claim, index) => {
          const shown = open === index;
          return (
            <li key={index}>
              <button
                type="button"
                aria-expanded={shown}
                onClick={() => setOpen(shown ? null : index)}
                className="flex min-h-11 w-full items-center gap-2.5 px-3 py-2 text-left transition-colors hover:bg-raised"
              >
                <ChevronRight className={cn("size-3.5 shrink-0 text-muted transition-transform", shown && "rotate-90")} />
                <span className="flex-1">{claim.statement}</span>
                <span className="text-xs whitespace-nowrap text-muted">
                  {claim.sources.length} {claim.sources.length === 1 ? "source" : "sources"}
                </span>
              </button>
              {shown && (
                <dl className="animate-enter divide-y border-t bg-ground/50 py-1 pr-3 pl-9">
                  {claim.sources.map((id) => {
                    const fact = facts.get(id);
                    return fact ? <FactRow key={id} fact={fact} /> : <div key={id} className="num py-1.5 text-loss">{id}: not recorded</div>;
                  })}
                </dl>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

export const AgentError = ({ agent }: { agent: AgentRun }) => (
  <div role="alert" className="rounded-lg border border-loss/40 bg-loss/5 p-4">
    <p className="flex items-center gap-2 font-medium text-loss">
      <TriangleAlert className="size-4 shrink-0" /> {agent.title} failed, so the run stopped
    </p>
    <p className="num mt-2 text-xs break-words text-soft">{agent.error}</p>
  </div>
);

/** What an agent was shown, whether or not it used it. */
export function Reads({ agent }: { agent: AgentRun }) {
  const [all, setAll] = useState(false);
  if (!agent.reads.length) return null;
  const facts = all ? agent.facts : agent.facts.slice(0, 5);
  return (
    <div>
      <ul className="space-y-1.5">
        {agent.reads.map((read, index) => (
          <li key={index} className="flex flex-wrap items-center gap-x-2 text-xs text-muted">
            <Database className="size-3.5" />
            <span className="num text-soft">{read.tool}</span>
            <span className="num break-all">{read.asked}</span>
            <span className={cn("ml-auto", read.error && "text-loss")}>{read.error ?? `${read.fact_ids.length} facts`}</span>
            <time className="num">{clock(read.at)}</time>
          </li>
        ))}
      </ul>
      <dl className="mt-2 divide-y border-t">
        {facts.map((fact) => (
          <FactRow key={fact.id} fact={fact} />
        ))}
      </dl>
      {agent.facts.length > 5 && (
        <button type="button" onClick={() => setAll(!all)} className="mt-1 h-9 text-xs font-medium text-violet hover:text-ink">
          {all ? "Show fewer" : `Show all ${agent.facts.length} facts`}
        </button>
      )}
    </div>
  );
}

export function Effort({ agent, scripted }: { agent: AgentRun; scripted: boolean }) {
  const none = scripted ? "None, scripted" : "Not recorded";
  const items = [
    ["Duration", duration(agent.started_at, agent.finished_at)],
    ["Tokens", agent.usage ? `${count(agent.usage.input_tokens)} in, ${count(agent.usage.output_tokens)} out` : none],
    ["Model cost", agent.usage ? (agent.usage.cost_usd == null ? "Price unknown" : `About ${smallCost(agent.usage.cost_usd)}`) : none],
  ];
  return (
    <dl className="flex flex-wrap gap-x-8 gap-y-2 text-xs">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt className="text-muted">{label}</dt>
          <dd className="num mt-0.5 text-soft">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
