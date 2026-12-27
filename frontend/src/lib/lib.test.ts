import { describe, expect, it } from "vitest";
import type { Stage, StageStatus } from "./api";
import { cn } from "./cn";
import { day, duration, measure, NONE, signedMoney, signedPercent, tone } from "./format";
import { focusStage, STAGE_IDS } from "./stages";

describe("format", () => {
  it("shows a dash, never zero, for something unknown", () => {
    expect(signedMoney(null)).toBe(NONE);
    expect(signedPercent(undefined)).toBe(NONE);
    expect(duration("2026-01-05T15:00:00Z", null)).toBe(NONE);
  });
  it("signs gains and losses", () => {
    expect(signedMoney(12.5)).toBe("+$12.50");
    expect(signedMoney(-12.5)).toBe("-$12.50");
    expect(signedMoney(0)).toBe("$0.00");
    expect(tone(-1)).toBe("text-loss");
  });
  it("keeps calendar days fixed in any time zone", () => {
    expect(day("2026-01-05", true)).toBe("Jan 5, 2026");
  });
  it("uses each limit's own unit", () => {
    expect(measure(0.05, "share")).toBe("5.00%");
    expect(measure(1, "days")).toBe("1 day");
    expect(measure(3, "trades")).toBe("3");
  });
  it("keeps small text and colour classes together", () => {
    expect(cn("text-2xs", "text-muted")).toBe("text-2xs text-muted");
  });
});

describe("focusStage", () => {
  const run = (...statuses: StageStatus[]) => ({
    stages: STAGE_IDS.map((id, i): Stage => ({ id, status: statuses[i]!, started_at: null, finished_at: null })),
  });
  it("follows the step in progress", () => {
    expect(focusStage(run("done", "active", "waiting", "waiting", "waiting", "waiting"))).toBe("report_validation");
  });
  it("stops where the run stopped", () => {
    expect(focusStage(run("done", "done", "done", "failed", "skipped", "skipped"))).toBe("decision_validation");
    expect(focusStage(run("done", "done", "done", "done", "blocked", "skipped"))).toBe("risk");
  });
  it("shows the checks on an approved run", () => {
    expect(focusStage(run("done", "done", "done", "done", "done", "done"))).toBe("risk");
  });
});
