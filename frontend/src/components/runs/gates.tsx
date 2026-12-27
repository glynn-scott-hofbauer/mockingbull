import { Check, Minus, X } from "lucide-react";
import type { CheckRecord, Exposure } from "@/lib/api";
import { cn } from "@/lib/cn";
import { measure, sentence } from "@/lib/format";

/** How far along a scale a value and its limit sit. The verdict itself comes from Python. */
export function Gauge({ value, limit, kind, bad, label }: { value: number; limit: number; kind: "max" | "min" | "never"; bad: boolean; label: string }) {
  const top = kind === "min" ? 1 : Math.max(limit * 1.6, value * 1.1);
  const at = (x: number) => `${Math.min(100, Math.max(0, (x / top) * 100))}%`;
  return (
    <div role="img" aria-label={label} className="relative h-1.5 rounded-full bg-line">
      <div className={cn("h-full rounded-full transition-[width] duration-500 ease-out", bad ? "bg-loss" : "bg-violet/80")} style={{ width: at(value) }} />
      <div className="absolute -inset-y-1 w-0.5 rounded-full bg-ink" style={{ left: at(limit) }} />
    </div>
  );
}

const ICON = { passed: Check, failed: X, skipped: Minus };
const limitText = (item: { kind: string; limit: number | null; unit: Exposure["unit"] }) =>
  item.limit === null ? "" : `${item.kind === "min" ? "min" : "max"} ${measure(item.limit, item.unit)}`;

/** Every limit applied to one trade, as the risk engine recorded it. */
export function Gates({ checks }: { checks: readonly CheckRecord[] }) {
  return (
    <ul className="divide-y">
      {checks.map((check) => {
        const Icon = ICON[check.status];
        const bad = check.status === "failed";
        const text = check.measured === null ? "" : measure(check.measured, check.unit);
        return (
          <li key={check.id} className="grid grid-cols-[1rem_1fr] items-start gap-x-3 gap-y-2 py-3 first:pt-0 last:pb-0 sm:grid-cols-[1rem_1fr_minmax(9rem,38%)]">
            <Icon aria-label={sentence(check.status)} className={cn("mt-0.5 size-4", bad ? "text-loss" : check.status === "passed" ? "text-gain" : "text-muted")} />
            <div className="min-w-0">
              <p className="font-medium">{check.label}</p>
              <p className={cn("text-xs", bad ? "text-loss" : "text-muted")}>{bad ? check.reasons.map(sentence).join(". ") : check.status === "skipped" ? `Not checked: ${check.note}` : check.rule}</p>
            </div>
            {check.measured !== null && check.limit !== null && (
              <div className="col-start-2 sm:col-start-3">
                <p className="num mb-2 flex justify-between gap-3 text-xs">
                  <span className={bad ? "text-loss" : "text-ink"}>{text}</span>
                  <span className="text-muted">{limitText(check)}</span>
                </p>
                <Gauge value={check.measured} limit={check.limit} kind={check.kind} bad={bad} label={`${text}, ${limitText(check)}`} />
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}

/** Where the portfolio stands against each limit right now. */
export function Exposures({ items }: { items: readonly Exposure[] }) {
  return (
    <ul className="grid gap-px bg-line sm:grid-cols-2 xl:grid-cols-3">
      {items.map((item) => (
        <li key={item.id} className="flex flex-col bg-surface p-4">
          <p className="flex items-baseline justify-between gap-3">
            <span className="font-medium">{item.label}</span>
            <span className="num text-xs text-muted">{limitText(item)}</span>
          </p>
          <p className="mt-1 mb-4 text-xs text-muted">{item.rule}</p>
          <div className="mt-auto">
            <p className="mb-2 flex items-baseline justify-between gap-3 text-xs">
              <span className="num text-sm">{item.current === null ? "Always on" : measure(item.current, item.unit)}</span>
              <span className="text-muted">{item.note}</span>
            </p>
            {item.current !== null && item.limit !== null ? (
              <Gauge
                value={item.current}
                limit={item.limit}
                kind={item.kind}
                bad={item.kind === "min" ? item.current < item.limit : item.current > item.limit}
                label={`${measure(item.current, item.unit)}, ${limitText(item)}`}
              />
            ) : (
              <div className="h-1.5" />
            )}
          </div>
        </li>
      ))}
    </ul>
  );
}
