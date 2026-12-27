import { Link } from "react-router";
import type { LedgerRow } from "@/lib/api";
import { day, moment, money, sentence, signedMoney, tone } from "@/lib/format";
import { useMode } from "@/lib/queries";
import { type Column, DataTable } from "../ui/table";

export function TradesTable({ rows, brief = false }: { rows: readonly LedgerRow[]; brief?: boolean }) {
  const mode = useMode();
  const columns: Column<LedgerRow>[] = [
    {
      id: "date",
      label: "Recorded",
      cell: (t) => <span title={t.executed_at ? moment(t.executed_at) : "The time wasn't kept"}>{day(t.trade_date, !brief)}</span>,
      sort: (t) => t.id,
      className: "text-soft",
    },
    { id: "ticker", label: "Ticker", cell: (t) => <span className="num font-medium">{t.ticker}</span>, sort: (t) => t.ticker },
    { id: "side", label: "Action", cell: (t) => sentence(t.side), sort: (t) => t.side },
    { id: "quantity", label: "Shares", cell: (t) => t.quantity, sort: (t) => t.quantity, right: true },
    { id: "price", label: "Price", cell: (t) => money(t.price), sort: (t) => t.price, right: true },
    { id: "value", label: "Total", cell: (t) => money(t.value), sort: (t) => t.value, right: true },
    {
      id: "realized",
      label: "Realized",
      cell: (t) => <span className={t.realized === null ? "text-muted" : tone(t.realized)}>{signedMoney(t.realized)}</span>,
      sort: (t) => t.realized,
      right: true,
    },
    {
      id: "why",
      label: "Decision",
      cell: (t) =>
        t.run_id ? (
          <Link to={`/${mode}/analysis/${t.run_id}`} aria-label={`Why: ${t.side} ${t.quantity} ${t.ticker}`} className="font-medium text-violet hover:text-ink">
            See why
          </Link>
        ) : (
          <span className="text-muted" title="This trade was made before runs were saved">
            Not kept
          </span>
        ),
    },
  ];
  return <DataTable label="Trades" rows={rows} columns={brief ? columns.filter((c) => c.id !== "price" && c.id !== "realized") : columns} rowKey={(t) => t.id} />;
}
