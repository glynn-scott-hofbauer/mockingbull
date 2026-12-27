import { ArrowRight } from "lucide-react";
import { Link } from "react-router";
import { Allocation, Holdings } from "@/components/app/holdings";
import { PerformanceChart } from "@/components/app/performance-chart";
import { TradesTable } from "@/components/app/trades-table";
import { AgentIcon, SPECIALTIES } from "@/components/runs/agent-icon";
import { Trace, Verdict } from "@/components/runs/status";
import { Empty, Loaded, Notice } from "@/components/ui/feedback";
import { Panel } from "@/components/ui/panel";
import type { PortfolioView, RunSummary } from "@/lib/api";
import { cn } from "@/lib/cn";
import { moment, money, percent, sentence, signedMoney, tone } from "@/lib/format";
import { useAgents, useMode, usePortfolio, useRuns, useTrades } from "@/lib/queries";

export const More = ({ to, children }: { to: string; children: string }) => (
  <Link to={to} className="inline-flex h-8 items-center gap-1 font-medium text-violet hover:text-ink">
    {children} <ArrowRight className="size-3.5" />
  </Link>
);

function Figures({ portfolio: p }: { portfolio: PortfolioView }) {
  const rows: [string, string, string?][] = [
    ["Available cash", money(p.cash)],
    ["Cash share", percent(p.cash_weight, 1)],
    ["Unrealized", signedMoney(p.unrealized), tone(p.unrealized)],
    ["Realized", signedMoney(p.realized), tone(p.realized)],
    ["Started with", money(p.starting_cash)],
    ["Trades today", String(p.trades_today)],
  ];
  return (
    <dl className="grid grid-cols-2 gap-px border-t bg-line sm:grid-cols-3 xl:grid-cols-1 xl:border-t-0 xl:border-l">
      {rows.map(([label, value, colour]) => (
        <div key={label} className="flex flex-col justify-center gap-0.5 bg-surface px-4 py-3">
          <dt className="text-xs text-muted">{label}</dt>
          <dd className={cn("num text-base", colour)}>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function Proposals({ runs }: { runs: RunSummary[] }) {
  const mode = useMode();
  const proposed = runs.filter((run) => run.proposal).slice(0, 5);
  if (!proposed.length) return <Empty title="No proposals yet">When the executive suggests a trade, it shows up here with its verdict.</Empty>;
  return (
    <ul className="divide-y">
      {proposed.map(({ id, proposal, ...run }) => (
        <li key={id}>
          <Link to={`/${mode}/analysis/${id}`} className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 px-4 py-3 transition-colors hover:bg-raised/60 sm:grid-cols-[1fr_auto_6rem]">
            <span className="min-w-0">
              <span className="num font-medium">
                {sentence(proposal!.side)} {proposal!.quantity} {proposal!.ticker}
              </span>
              <span className="block truncate text-xs text-muted">{proposal!.rationale}</span>
            </span>
            <Trace stages={run.stages} className="hidden sm:inline-flex" />
            <span className="text-right">
              <Verdict status={run.status} />
              <span className="block text-2xs text-muted">{moment(run.started_at)}</span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

export function RiskDecisions({ runs, limit = 5 }: { runs: RunSummary[]; limit?: number }) {
  const mode = useMode();
  const checked = runs.filter((run) => run.checks.length).slice(0, limit);
  if (!checked.length) return <Empty title="No decisions yet">The risk engine rules on every valid proposal.</Empty>;
  return (
    <ul className="divide-y">
      {checked.map((run) => {
        const reasons = run.checks.flatMap((check) => check.reasons);
        const applied = run.checks.filter((check) => check.status !== "skipped").length;
        return (
          <li key={run.id}>
            <Link to={`/${mode}/analysis/${run.id}`} className="block px-4 py-3 transition-colors hover:bg-raised/60">
              <span className="flex items-center justify-between gap-3">
                <Verdict status={run.status} />
                <span className="text-2xs text-muted">{moment(run.started_at)}</span>
              </span>
              <span className="mt-1 block text-xs text-soft">
                {run.proposal && (
                  <span className="text-ink">
                    {sentence(run.proposal.side)} {run.proposal.quantity} {run.proposal.ticker}:{" "}
                  </span>
                )}
                {reasons.length ? reasons.join("; ") : `within all ${applied} limits that apply`}
              </span>
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

function AgentStatus({ runs }: { runs: RunSummary[] }) {
  const mode = useMode();
  const agents = useAgents();
  return (
    <Loaded query={agents}>
      {(list) => (
        <ul className="divide-y">
          {list.map((agent) => {
            const last = runs.flatMap((run) => run.agents.filter((a) => a.name === agent.name && a.started_at))[0];
            const failed = last?.status === "failed";
            const working = last?.status === "working" || last?.status === "validating";
            return (
              <li key={agent.name}>
                <Link to={`/${mode}/agents/${agent.name}`} className="flex items-center gap-3 px-4 py-3 transition-colors hover:bg-raised/60">
                  <span className="grid size-8 shrink-0 place-items-center rounded-full border border-brand/40 bg-brand/10">
                    <AgentIcon specialty={agent.specialty} className="size-4 text-violet" />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block font-medium">{agent.title}</span>
                    <span className="block truncate text-xs text-muted">
                      {SPECIALTIES[agent.specialty].label}
                      {agent.ticker && `, ${agent.ticker}`}
                    </span>
                  </span>
                  <span className="text-right text-xs">
                    <span className={cn("block", working ? "text-violet" : failed ? "text-loss" : "text-soft")}>{working ? "Working" : failed ? "Last run failed" : "Ready"}</span>
                    <span className="block text-2xs text-muted">{last ? moment(last.started_at) : "Never run"}</span>
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </Loaded>
  );
}

export function OverviewPage() {
  const mode = useMode();
  const [portfolio, runs, trades] = [usePortfolio(), useRuns(), useTrades()];
  return (
    <div className="grid gap-4 xl:grid-cols-12">
      <h1 className="sr-only">Overview</h1>
      <section aria-label="Performance" className="overflow-hidden rounded-xl border bg-surface xl:col-span-12">
        <Loaded query={portfolio} skeleton="h-96">
          {(data) => (
            <div className="grid xl:grid-cols-[1fr_13rem]">
              <div className="min-w-0 p-4 sm:p-5">
                {data.price_warning && (
                  <div className="mb-4">
                    <Notice>{data.price_warning}</Notice>
                  </div>
                )}
                <PerformanceChart portfolio={data} headline height={290} />
              </div>
              <Figures portfolio={data} />
            </div>
          )}
        </Loaded>
      </section>

      <div className="flex min-w-0 flex-col gap-4 xl:col-span-8">
        <Panel title="Trade proposals" flush aside={<More to={`/${mode}/analysis`}>All runs</More>}>
          <Loaded query={runs}>{(data) => <Proposals runs={data} />}</Loaded>
        </Panel>
        <Panel title="Holdings" flush aside={<More to={`/${mode}/portfolio`}>Portfolio</More>}>
          <Loaded query={portfolio}>{(data) => <Holdings portfolio={data} brief />}</Loaded>
        </Panel>
        <Panel title="Recent trades" flush aside={<More to={`/${mode}/trades`}>Trade history</More>}>
          <Loaded query={trades}>
            {(data) => (data.length ? <TradesTable rows={data.slice(0, 5)} brief /> : <Empty title="No trades yet">Approved proposals are recorded here.</Empty>)}
          </Loaded>
        </Panel>
      </div>
      <div className="flex min-w-0 flex-col gap-4 xl:col-span-4">
        <Panel title="Agents" flush aside={<More to={`/${mode}/agents`}>Command center</More>}>
          <Loaded query={runs}>{(data) => <AgentStatus runs={data} />}</Loaded>
        </Panel>
        <Panel title="Allocation">
          <Loaded query={portfolio}>{(data) => <Allocation portfolio={data} />}</Loaded>
        </Panel>
        <Panel title="Risk decisions" flush aside={<More to={`/${mode}/risk`}>Limits</More>}>
          <Loaded query={runs}>{(data) => <RiskDecisions runs={data} />}</Loaded>
        </Panel>
      </div>
    </div>
  );
}
