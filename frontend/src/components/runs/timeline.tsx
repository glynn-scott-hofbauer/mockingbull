import { useEffect, useRef } from "react";
import type { RunRecord, StageId } from "@/lib/api";
import { cn } from "@/lib/cn";
import { clock, duration } from "@/lib/format";
import { STAGES, STATUS_WORDS } from "@/lib/stages";
import { STAGE_FILL } from "./status";

/** When each step ran and for how long. Pick one to inspect it. */
export function StageBars({ run, selected, onSelect }: { run: RunRecord; selected: StageId; onSelect: (stage: StageId) => void }) {
  const start = Date.parse(run.started_at);
  const times = run.timeline.map((entry) => entry.at);
  const end = run.finished_at ? Date.parse(run.finished_at) : Math.max(start + 1, ...times.map((t) => Date.parse(t)));
  const at = (iso: string | null | undefined) => (((iso ? Date.parse(iso) : end) - start) / Math.max(1, end - start)) * 100;
  return (
    <ol>
      {run.stages.map((stage) => (
        <li key={stage.id}>
          <button
            type="button"
            aria-pressed={selected === stage.id}
            onClick={() => onSelect(stage.id)}
            className={cn("grid min-h-10 w-full grid-cols-[7rem_1fr_5.5rem] items-center gap-3 rounded-md px-2.5 text-left text-xs transition-colors hover:bg-raised", selected === stage.id && "bg-raised")}
          >
            <span className={stage.status === "skipped" || stage.status === "waiting" ? "text-muted" : "text-ink"}>{STAGES[stage.id].short}</span>
            <span aria-hidden className="relative h-1.5 rounded-full bg-line/60">
              {stage.started_at && (
                <span
                  className={cn("absolute inset-y-0 min-w-1.5 transition-[width] duration-300", STAGE_FILL[stage.status], STAGES[stage.id].by === "ai" ? "rounded-full" : "rounded-[1.5px]")}
                  style={{ left: `${Math.min(98, at(stage.started_at))}%`, width: `${Math.max(0, at(stage.finished_at) - at(stage.started_at))}%` }}
                />
              )}
            </span>
            <span className={cn("num text-right", stage.status === "failed" || stage.status === "blocked" ? "text-loss" : "text-muted")}>
              {stage.finished_at && stage.status === "done" ? duration(stage.started_at, stage.finished_at) : STATUS_WORDS[stage.status]}
            </span>
          </button>
        </li>
      ))}
    </ol>
  );
}

const DOT = { info: "bg-line-strong", good: "bg-gain", bad: "bg-loss" };

/** Everything that happened, in order. */
export function EventLog({ run, onSelect, className }: { run: RunRecord; onSelect?: (stage: StageId) => void; className?: string }) {
  const list = useRef<HTMLOListElement>(null);
  const live = run.status === "running";
  useEffect(() => {
    if (live && list.current) list.current.scrollTop = list.current.scrollHeight;
  }, [live, run.timeline.length]);
  return (
    <ol ref={list} aria-live={live ? "polite" : "off"} aria-label="Events" tabIndex={0} className={cn("overflow-y-auto", className)}>
      {run.timeline.map((entry, index) => (
        <li key={index} className="animate-enter">
          <button
            type="button"
            disabled={!onSelect}
            onClick={() => onSelect?.(entry.stage)}
            className="grid w-full grid-cols-[auto_auto_1fr] items-baseline gap-2.5 rounded-md px-2.5 py-1.5 text-left text-xs enabled:hover:bg-raised"
          >
            <time className="num text-muted">{clock(entry.at)}</time>
            <span className={cn("size-1.5 -translate-y-px rounded-full", DOT[entry.tone])} />
            <span className={cn("min-w-0 break-words", entry.tone === "bad" ? "text-loss" : "text-soft")}>{entry.text}</span>
          </button>
        </li>
      ))}
    </ol>
  );
}

