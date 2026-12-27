import type { RunRecord, StageId, StageStatus } from "./api";

/** The pipeline's fixed steps. Agents think; code checks and acts. */
export const STAGES: Record<StageId, { label: string; short: string; by: "ai" | "code"; does: string }> = {
  research: { label: "Research agents", short: "Research", by: "ai", does: "Each analyst reads its data and files a report." },
  report_validation: {
    label: "Report validation",
    short: "Report check",
    by: "code",
    does: "Checks each report's format, and that every source it cites was really read.",
  },
  executive: { label: "Executive agent", short: "Executive", by: "ai", does: "Weighs the reports and may propose one trade." },
  decision_validation: {
    label: "Decision validation",
    short: "Decision check",
    by: "code",
    does: "Checks that the proposal is a complete, possible order.",
  },
  risk: { label: "Risk engine", short: "Risk", by: "code", does: "Applies every hard limit. Nothing can skip it." },
  ledger: { label: "Paper ledger", short: "Ledger", by: "code", does: "Records an approved trade at the latest close." },
};
export const STAGE_IDS = Object.keys(STAGES) as StageId[];

export const STATUS_WORDS: Record<StageStatus, string> = {
  waiting: "Waiting",
  active: "Working",
  done: "Passed",
  blocked: "Rejected",
  failed: "Failed",
  skipped: "Not reached",
};

/** Where to look first: the step in progress, the one that stopped the run, or the last. */
export function focusStage(run: Pick<RunRecord, "stages">): StageId {
  const hit =
    run.stages.find((s) => s.status === "active") ??
    run.stages.find((s) => s.status === "failed" || s.status === "blocked") ??
    run.stages.findLast((s) => s.status === "done");
  // On an approved run, the checks say more than the ledger's receipt.
  return hit?.id === "ledger" && hit.status === "done" ? "risk" : (hit?.id ?? "research");
}
