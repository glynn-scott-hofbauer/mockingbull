import { type ComponentProps, useCallback } from "react";
import { useParams } from "react-router";
import { Effort, Report } from "@/components/runs/evidence";
import { FlowCanvas, type Selection } from "@/components/runs/flow";
import { Decision, Execution, Fields, RiskResult } from "@/components/runs/inspector";
import { Verdict } from "@/components/runs/status";
import { EventLog, StageBars } from "@/components/runs/timeline";
import { Loaded } from "@/components/ui/feedback";
import { Panel } from "@/components/ui/panel";
import type { RunRecord, StageId } from "@/lib/api";
import { day, duration, moment, money, sentence } from "@/lib/format";
import { useMode, useRun } from "@/lib/queries";
import { useSelection } from "./agents";
import { More } from "./overview";

/** The answer in one line, from what was recorded. */
function verdict(run: RunRecord): string {
  const reasons = run.checks.flatMap((check) => check.reasons);
  switch (run.status) {
    case "running":
      return "This run is still going.";
    case "approved":
      return `The risk engine approved it: within all ${run.checks.filter((c) => c.status === "passed").length} limits that apply.`;
    case "rejected":
      return `The risk engine refused it: ${reasons.join("; ")}.`;
    case "no_trade":
      return "The executive read the reports and chose not to trade.";
    case "interrupted":
      return "The app closed before this run finished.";
    case "failed":
      return `The run ended without a trade: ${run.failure ?? "something went wrong"}.`;
  }
}

/** Which part of the record covers each step. */
const SECTION: Record<StageId, string> = {
  research: "evidence",
  report_validation: "evidence",
  executive: "proposal",
  decision_validation: "proposal",
  risk: "risk",
  ledger: "execution",
};

const Section = ({ id, ...panel }: { id: string } & ComponentProps<typeof Panel>) => (
  <div id={id} className="scroll-mt-[4.5rem]">
    <Panel {...panel} />
  </div>
);

function Explorer({ run }: { run: RunRecord }) {
  const mode = useMode();
  const [selection, select] = useSelection(run);
  const jump = useCallback(
    (next: Selection) => {
      select(next);
      const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      document.getElementById(SECTION[next.stage])?.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
    },
    [select],
  );
  const scripted = run.model === null;
  const analysts = run.agents.filter((a) => a.specialty !== "executive");
  const executive = run.agents.find((a) => a.specialty === "executive");
  const proposal = executive?.decision?.proposal;
  const quote = run.quotes.find((q) => q.ticker === proposal?.ticker);
  return (
    <div className="space-y-4">
      <header>
        <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-muted">
          <span>
            {moment(run.started_at)}, {run.label ?? run.model}
          </span>
          <More to={`/${mode}/analysis`}>All runs</More>
        </div>
        <div className="mt-1 flex flex-wrap items-baseline gap-x-4 gap-y-1">
          <h1 className="text-2xl font-semibold tracking-tight">{proposal ? `${sentence(proposal.side)} ${proposal.quantity} ${proposal.ticker}` : run.headline}</h1>
          <Verdict status={run.status} className="text-sm" />
        </div>
        <p className="mt-1.5 max-w-prose text-soft">{verdict(run)}</p>
      </header>

      {proposal && (
        <Panel>
          <Fields
            items={[
              ["Ticker", proposal.ticker],
              ["Proposed", sentence(proposal.side)],
              ["Shares", proposal.quantity],
              ...(run.trade
                ? ([["Filled at", money(run.trade.price)], ["Total", money(run.trade.value)], ["Recorded", moment(run.trade.executed_at)]] as const)
                : ([["Latest close", quote ? money(quote.price) : "None"], ["Close from", day(quote?.as_of)], ["Filled", run.status === "running" ? "Not yet" : "No"]] as const)),
            ]}
          />
        </Panel>
      )}

      <Panel title="How it moved through the system" aside="Pick a step to jump to its record" flush>
        <FlowCanvas agents={run.agents} run={run} selection={selection} onSelect={jump} />
      </Panel>

      <div className="grid items-start gap-4 xl:grid-cols-[1fr_25rem]">
        <div className="min-w-0 space-y-4">
          <Section id="proposal" title={proposal ? "Why it was proposed" : "The executive's decision"} aside="As the executive wrote it">
            <Decision run={run} order={false} />
            {executive?.started_at && (
              <div className="mt-5 border-t pt-4">
                <Effort agent={executive} scripted={scripted} />
              </div>
            )}
          </Section>
          <Section id="evidence" title="Research and evidence" aside="Every claim opens to what was read">
            <div className="space-y-8">
              {analysts.map((agent) => (
                <div key={agent.name} className="space-y-4">
                  <Report agent={agent} />
                  {agent.started_at && <Effort agent={agent} scripted={scripted} />}
                </div>
              ))}
            </div>
          </Section>
          <Section id="risk" title="Risk engine" aside="Fixed limits, in code">
            <RiskResult run={run} />
          </Section>
          <Section id="execution" title="Paper execution">
            <Execution run={run} />
          </Section>
        </div>
        <Panel title="Timeline" aside={<span className="num">{run.finished_at && duration(run.started_at, run.finished_at)}</span>} flush className="xl:sticky xl:top-[4.5rem]">
          <div className="p-2">
            <StageBars run={run} selected={selection.stage} onSelect={(stage) => jump({ stage })} />
          </div>
          <EventLog run={run} onSelect={(stage) => jump({ stage })} className="max-h-[22rem] border-t p-2" />
        </Panel>
      </div>
    </div>
  );
}

export function DecisionPage() {
  const run = useRun(useParams().id);
  return (
    <Loaded query={run} skeleton="h-96">
      {(data) => <Explorer key={data.id} run={data} />}
    </Loaded>
  );
}
