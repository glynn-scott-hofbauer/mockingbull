/** Display only. Every figure arrives already worked out by the Python code. */

export const NONE = "–";
const dollars = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const signedDollars = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", signDisplay: "exceptZero" });

type Maybe = number | null | undefined;

export const money = (value: Maybe) => (value == null ? NONE : dollars.format(value));
export const signedMoney = (value: Maybe) => (value == null ? NONE : signedDollars.format(value));
export const percent = (share: Maybe, digits = 2) => (share == null ? NONE : `${(share * 100).toFixed(digits)}%`);
export const signedPercent = (share: Maybe) =>
  share == null ? NONE : `${share > 0 ? "+" : ""}${(share * 100).toFixed(2)}%`;
export const count = (value: Maybe) => (value == null ? NONE : value.toLocaleString("en-US"));
export const smallCost = (value: Maybe) => (value == null ? NONE : `$${value.toFixed(value < 0.01 ? 4 : 2)}`);

/** Dates without a time are UTC calendar days, and must not shift with the viewer's time zone. */
export const day = (iso: string | null | undefined, year = false) =>
  iso
    ? new Date(`${iso.slice(0, 10)}T00:00:00Z`).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: year ? "numeric" : undefined,
        timeZone: "UTC",
      })
    : NONE;
export const moment = (iso: string | null | undefined) =>
  iso
    ? new Date(iso).toLocaleString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })
    : NONE;
export const clock = (iso: string) => new Date(iso).toLocaleTimeString("en-US", { hour12: false });

export function duration(start: string | null | undefined, end: string | null | undefined): string {
  if (!start || !end) return NONE;
  const ms = Math.max(0, Date.parse(end) - Date.parse(start));
  if (ms < 1000) return `${ms} ms`;
  if (ms < 60_000) return `${(ms / 1000).toFixed(1)} s`;
  return `${Math.floor(ms / 60_000)}m ${Math.round((ms % 60_000) / 1000)}s`;
}

/** A measured limit in its own unit: a share, a number of trades, or days. */
export function measure(value: Maybe, unit: "share" | "trades" | "days" | null): string {
  if (value == null) return NONE;
  if (unit === "share") return percent(value);
  if (unit === "days") return `${value} ${value === 1 ? "day" : "days"}`;
  return String(value);
}

export const sentence = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
export const tone = (value: Maybe) => (!value ? "text-ink" : value > 0 ? "text-gain" : "text-loss");
