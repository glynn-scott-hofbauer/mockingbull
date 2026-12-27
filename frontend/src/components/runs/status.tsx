import { Ban, Check, CircleSlash, LoaderCircle, Minus, TriangleAlert } from "lucide-react";
import type { RunStatus, Stage, StageStatus } from "@/lib/api";
import { cn } from "@/lib/cn";
import { STAGES, STATUS_WORDS } from "@/lib/stages";

const VERDICTS: Record<RunStatus, { word: string; className: string; icon: typeof Check }> = {
  running: { word: "Running", className: "text-violet", icon: LoaderCircle },
  approved: { word: "Approved", className: "text-gain", icon: Check },
  rejected: { word: "Rejected", className: "text-loss", icon: Ban },
  no_trade: { word: "No trade", className: "text-soft", icon: Minus },
  failed: { word: "Failed", className: "text-loss", icon: TriangleAlert },
  interrupted: { word: "Interrupted", className: "text-muted", icon: CircleSlash },
};

export function Verdict({ status, className }: { status: RunStatus; className?: string }) {
  const { word, className: colour, icon: Icon } = VERDICTS[status];
  return (
    <span className={cn("inline-flex items-center gap-1.5 text-xs font-medium whitespace-nowrap", colour, className)}>
      <Icon className={cn("size-3.5", status === "running" && "animate-spin")} />
      {word}
    </span>
  );
}

export const STAGE_FILL: Record<StageStatus, string> = {
  waiting: "bg-line",
  active: "bg-violet animate-pulse-soft",
  done: "bg-violet/70",
  blocked: "bg-loss",
  failed: "bg-loss",
  skipped: "bg-line",
};

/** A run at a glance: one mark per step. Round marks are agents, bars are code. */
export function Trace({ stages, className }: { stages: readonly Stage[]; className?: string }) {
  const text = stages.map((s) => `${STAGES[s.id].short}: ${STATUS_WORDS[s.status].toLowerCase()}`).join(", ");
  return (
    <span role="img" aria-label={text} title={text} className={cn("inline-flex items-center gap-1", className)}>
      {stages.map((stage) => (
        <span
          key={stage.id}
          className={cn("transition-colors duration-300", STAGE_FILL[stage.status], STAGES[stage.id].by === "ai" ? "size-2 rounded-full" : "h-1.5 w-3.5 rounded-[1.5px]")}
        />
      ))}
    </span>
  );
}
