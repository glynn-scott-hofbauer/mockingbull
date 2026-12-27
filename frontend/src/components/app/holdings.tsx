import type { Holding, PortfolioView } from "@/lib/api";
import { cn } from "@/lib/cn";
import { day, money, percent, signedMoney, signedPercent, tone } from "@/lib/format";
import { Empty } from "../ui/feedback";
import { type Column, DataTable } from "../ui/table";

const COLUMNS: Column<Holding>[] = [
  { id: "ticker", label: "Ticker", cell: (h) => <span className="num font-medium">{h.ticker}</span>, sort: (h) => h.ticker },
  { id: "shares", label: "Shares", cell: (h) => h.shares, sort: (h) => h.shares, right: true },
  { id: "average", label: "Average cost", cell: (h) => money(h.average_cost), sort: (h) => h.average_cost, right: true },
  {
    id: "price",
    label: "Last close",
    cell: (h) => (h.price === null ? "No price" : <span title={`Close on ${day(h.price_as_of, true)}`}>{money(h.price)}</span>),
    sort: (h) => h.price,
    right: true,
  },
  { id: "value", label: "Market value", cell: (h) => money(h.value), sort: (h) => h.value, right: true },
  {
    id: "gain",
    label: "Unrealized",
    cell: (h) => (
      <span className={tone(h.unrealized)}>
        {signedMoney(h.unrealized)} <span className="text-xs opacity-80">{signedPercent(h.unrealized_share)}</span>
      </span>
    ),
    sort: (h) => h.unrealized,
    right: true,
  },
  { id: "weight", label: "Weight", cell: (h) => percent(h.weight, 1), sort: (h) => h.weight, right: true },
];

export function Holdings({ portfolio, brief = false }: { portfolio: PortfolioView; brief?: boolean }) {
  if (!portfolio.holdings.length) return <Empty title="Nothing held">An approved paper buy will show up here.</Empty>;
  const columns = brief ? COLUMNS.filter((c) => c.id !== "average" && c.id !== "price") : COLUMNS;
  return <DataTable label="Holdings" rows={portfolio.holdings} columns={columns} rowKey={(h) => h.ticker} />;
}

// Cash is always neutral. Holdings take these in order, then share the last.
const FILLS = ["bg-brand", "bg-[#5b8def]", "bg-[#d9a441]", "bg-[#4fa88f]", "bg-line-strong"];

export function Allocation({ portfolio }: { portfolio: PortfolioView }) {
  if (portfolio.cash_weight === null) return <Empty title="Can't be worked out">At least one holding has no known price.</Empty>;
  const parts = [
    ...portfolio.holdings.map((h, i) => ({ name: h.ticker, weight: h.weight ?? 0, value: h.value, fill: FILLS[Math.min(i, FILLS.length - 1)]! })),
    { name: "Cash", weight: portfolio.cash_weight, value: portfolio.cash, fill: "bg-[#3b3b50]" },
  ];
  return (
    <div>
      <div aria-hidden className="flex h-3 gap-0.5 overflow-hidden rounded-sm">
        {parts.map((part) => (
          <div key={part.name} className={cn("min-w-1 transition-[flex-grow] duration-500", part.fill)} style={{ flexGrow: part.weight, flexBasis: 0 }} />
        ))}
      </div>
      <ul className="mt-3 space-y-2">
        {parts.map((part) => (
          <li key={part.name} className="flex items-center gap-2.5">
            <span className={cn("size-2 rounded-[2px]", part.fill)} />
            <span className="flex-1">{part.name}</span>
            <span className="num text-muted">{money(part.value)}</span>
            <span className="num w-14 text-right">{percent(part.weight, 1)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
