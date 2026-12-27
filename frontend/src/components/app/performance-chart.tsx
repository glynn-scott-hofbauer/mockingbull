import { useMemo, useState } from "react";
import { Area, AreaChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { PortfolioView } from "@/lib/api";
import { cn } from "@/lib/cn";
import { day, money, signedMoney, signedPercent, tone } from "@/lib/format";
import { Empty } from "../ui/feedback";
import { Segmented } from "../ui/segmented";

const RANGES = { "1w": 7, "1m": 31, "3m": 92, all: Infinity } as const;
type Range = keyof typeof RANGES;
const OPTIONS: { value: Range; label: string }[] = [
  { value: "1w", label: "1W" },
  { value: "1m", label: "1M" },
  { value: "3m", label: "3M" },
  { value: "all", label: "All" },
];
type Point = PortfolioView["history"][number];

function Hover({ active, payload }: { active?: boolean; payload?: readonly { payload?: Point }[] }) {
  const point = active ? payload?.[0]?.payload : undefined;
  if (!point) return null;
  return (
    <div className="rounded-md border border-line-strong bg-raised px-3 py-2 text-xs shadow-lg shadow-ground">
      <p className="text-muted">{day(point.day, true)}</p>
      <p className="num mt-0.5 text-sm font-medium">{money(point.value)}</p>
      <p className="num text-muted">{money(point.cash)} cash</p>
    </div>
  );
}

export function PerformanceChart({ portfolio, headline = false, height = 300 }: { portfolio: PortfolioView; headline?: boolean; height?: number }) {
  const [range, setRange] = useState<Range>("all");
  const points = useMemo(() => {
    const last = portfolio.history.at(-1);
    if (!last) return [];
    const from = Date.parse(last.day) - RANGES[range] * 86_400_000;
    return portfolio.history.filter((point) => Date.parse(point.day) >= from);
  }, [portfolio.history, range]);
  const change = points.length > 1 ? points.at(-1)!.value - points[0]!.value : null;

  return (
    <div>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          {headline ? (
            <>
              <h2 className="text-xs text-muted">Total portfolio value</h2>
              <p className="num mt-1 text-4xl font-medium tracking-tighter">{money(portfolio.total)}</p>
              <p className={cn("num mt-1.5 text-xs", tone(portfolio.total_return))}>
                {signedMoney(portfolio.total_return)} ({signedPercent(portfolio.total_return_share)}) <span className="font-sans text-muted">since the start</span>
              </p>
            </>
          ) : (
            change !== null && (
              <p className="text-xs text-muted">
                <span className={cn("num text-sm", tone(change))}>{signedMoney(change)}</span> over this period
              </p>
            )
          )}
        </div>
        <Segmented label="Time range" value={range} onChange={setRange} options={OPTIONS} />
      </div>
      {points.length < 2 ? (
        <div style={{ height }}>
          <Empty title="No history to draw yet">{portfolio.history.length ? "There is only one day in this period. Pick a longer one." : "The line starts with the first paper trade."}</Empty>
        </div>
      ) : (
        <div style={{ height }} className="-mx-1 mt-4" role="img" aria-label={`Portfolio value from ${day(points[0]!.day)} to ${day(points.at(-1)!.day)}, now ${money(points.at(-1)!.value)}`}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={points} margin={{ top: 8, right: 4, bottom: 0, left: 0 }}>
              <defs>
                <linearGradient id="value-fill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0" stopColor="var(--color-brand)" stopOpacity={0.24} />
                  <stop offset="1" stopColor="var(--color-brand)" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid vertical={false} stroke="var(--color-line)" strokeOpacity={0.6} />
              <XAxis dataKey="day" tickFormatter={(value: string) => day(value)} minTickGap={56} tickLine={false} axisLine={false} tick={{ fill: "var(--color-muted)", fontSize: 12 }} dy={6} />
              <YAxis
                orientation="right"
                width={68}
                domain={["auto", "auto"]}
                tickCount={5}
                tickFormatter={(value: number) => `$${value.toLocaleString("en-US")}`}
                tickLine={false}
                axisLine={false}
                tick={{ fill: "var(--color-muted)", fontSize: 12, fontFamily: "var(--font-mono)" }}
              />
              <Tooltip content={<Hover />} cursor={{ stroke: "var(--color-violet)", strokeOpacity: 0.5 }} isAnimationActive={false} />
              <ReferenceLine y={portfolio.starting_cash} ifOverflow="hidden" stroke="var(--color-muted)" strokeDasharray="3 4" strokeOpacity={0.7} />
              <Area
                dataKey="value"
                type="linear"
                stroke="var(--color-violet)"
                strokeWidth={2}
                fill="url(#value-fill)"
                activeDot={{ r: 4, fill: "var(--color-violet)", stroke: "var(--color-surface)", strokeWidth: 2 }}
                animationDuration={400}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
