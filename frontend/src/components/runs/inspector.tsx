import { Link } from "react-router";
import type { AgentRun, RunRecord, StageId } from "@/lib/api";
import { day, moment, money, sentence } from "@/lib/format";
import { useMode } from "@/lib/queries";
import { STAGES } from "@/lib/stages";
import { Empty } from "../ui/feedback";
import { AgentError, Effort, Reads, Report } from "./evidence";
import { Gates } from "./gates";

export function Fields({ items }: { items: readonly (readonly [string, React.ReactNode])[] }) {
  return (
    <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-[repeat(auto-fit,minmax(8.5rem,1fr))]">
      {items.map(([label, value]) => (
        <div key={label} className="min-w-0">
          <dt className="text-xs text-muted">{label}</dt>
          <dd className="num mt-0.5 break-words">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

/** The executive's recorded answer. This is what it wrote, not its private reasoning. */
export function Decision({ run, order = true }: { run: RunRecord; order?: boolean }) {
  const agent = run.agents.find((a) => a.specialty === "executive");
  if (!agent) return null;
  if (agent.error) return <AgentError agent={agent} />;
  const decision = agent.decision;
  if (!decision)
    return <Empty title={agent.status === "skipped" ? "The executive never ran" : agent.status === "waiting" ? "Waiting for the reports" : agent.status === "validating" ? "Checking its answer" : "Weighing the reports"}>{agent.status === "skipped" && "The run ended before it had a report to read."}</Empty>;
  const { proposal } = decision;
  const quote = proposal && run.quotes.find((q) => q.ticker === proposal.ticker);
  return (
    <div className="animate-enter space-y-4">
      <blockquote className="max-w-prose text-base text-ink">{decision.reasoning}</blockquote>
      {proposal ? (
        <>
          {order && <Fields
            items={[
              ["Ticker", proposal.ticker],
              ["Action", sentence(proposal.side)],
              ["Shares", proposal.quantity],
              ["Price available", quote ? `${money(quote.price)}` : "None"],
              ["Price from", day(quote?.as_of)],
            ]}
          />}
          <p className="max-w-prose text-xs text-muted">Rationale filed with the order: {proposal.rationale}</p>
        </>
      ) : (
        <p className="text-muted">It chose not to propose a trade.</p>
      )}
    </div>
  );
}

export function RiskResult({ run }: { run: RunRecord }) {
  if (run.checks.length) return <Gates checks={run.checks} />;
  const none = run.status === "no_trade";
  return <Empty title={run.status === "running" ? "Waiting for a proposal" : "Nothing to check"}>{run.status !== "running" && (none ? "No trade was proposed." : "The run ended before a valid proposal reached the risk engine.")}</Empty>;
}

export function Execution({ run }: { run: RunRecord }) {
  if (!run.trade)
    return <Empty title={run.status === "running" ? "Nothing recorded yet" : "No trade was recorded"}>{run.status !== "running" && "The paper portfolio was left as it was."}</Empty>;
  const { trade } = run;
  return (
    <Fields
      items={[
        ["Paper trade", `#${trade.id}`],
        ["Filled at", money(trade.price)],
        ["Total", money(trade.value)],
        ["Recorded", trade.executed_at ? moment(trade.executed_at) : day(trade.trade_date, true)],
      ]}
    />
  );
}

function Citations({ agent }: { agent: AgentRun }) {
  if (agent.error || !agent.report) return <Report agent={agent} />;
  const cited = new Set(agent.report.claims.flatMap((claim) => claim.sources));
  return (
    <Fields
      items={[
        ["Report from", agent.title],
        ["Format", "Valid"],
        ["Claims", agent.report.claims.length],
        ["Cited facts", `${cited.size}, all read`],
      ]}
    />
  );
}

/** Whatever one step of a run recorded. */
export function StageInspector({ run, stage, agent }: { run: RunRecord; stage: StageId; agent?: string }) {
  const mode = useMode();
  const analysts = run.agents.filter((a) => a.specialty !== "executive" && (!agent || a.name === agent));
  const executive = run.agents.find((a) => a.specialty === "executive");
  const scripted = run.model === null;
  const about = STAGES[stage];
  const shown = stage === "research" ? analysts : stage === "executive" && executive ? [executive] : [];
  return (
    <div key={stage + (agent ?? "")} className="animate-enter space-y-5">
      <p className="text-xs text-muted">{about.does}</p>
      {stage === "research" && analysts.map((a) => <Report key={a.name} agent={a} header={analysts.length > 1} />)}
      {stage === "report_validation" && run.agents.filter((a) => a.specialty !== "executive").map((a) => <Citations key={a.name} agent={a} />)}
      {(stage === "executive" || stage === "decision_validation") && <Decision run={run} />}
      {stage === "risk" && <RiskResult run={run} />}
      {stage === "ledger" && <Execution run={run} />}
      {shown.map((a) => (
        <div key={a.name} className="space-y-4 border-t pt-4">
          <Effort agent={a} scripted={scripted} />
          {a.reads.length > 0 && (
            <div>
              <h3 className="mb-2 text-xs font-medium text-soft">What it read</h3>
              <Reads agent={a} />
            </div>
          )}
          <Link to={`/${mode}/agents/${a.name}`} className="inline-flex h-9 items-center text-xs font-medium text-violet hover:text-ink">
            All of this agent's runs
          </Link>
        </div>
      ))}
    </div>
  );
}
