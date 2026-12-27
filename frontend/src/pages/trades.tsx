import { Search } from "lucide-react";
import { useState } from "react";
import { PageTitle } from "@/components/app/shell";
import { TradesTable } from "@/components/app/trades-table";
import { Empty, Loaded } from "@/components/ui/feedback";
import { Panel } from "@/components/ui/panel";
import { Segmented } from "@/components/ui/segmented";
import { useTrades } from "@/lib/queries";

export function TradeExplorer({ title }: { title?: string }) {
  const trades = useTrades();
  const [side, setSide] = useState<"all" | "buy" | "sell">("all");
  const [text, setText] = useState("");
  const wanted = text.trim().toLowerCase();
  return (
    <Panel flush>
      <div className="flex flex-wrap items-center gap-3 border-b px-4 py-2">
        {title && <h2 className="mr-auto font-medium">{title}</h2>}
        <label className="relative w-full sm:w-64">
          <span className="sr-only">Filter by ticker or rationale</span>
          <Search className="pointer-events-none absolute top-2.5 left-2.5 size-4 text-muted" />
          <input
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Ticker or rationale"
            className="h-9 w-full rounded-md border bg-ground pr-3 pl-8.5 text-base placeholder:text-muted sm:text-sm"
          />
        </label>
        <Segmented
          label="Action"
          value={side}
          onChange={setSide}
          options={[
            { value: "all", label: "All" },
            { value: "buy", label: "Buys" },
            { value: "sell", label: "Sells" },
          ]}
        />
      </div>
      <Loaded query={trades}>
        {(data) => {
          const rows = data.filter((t) => (side === "all" || t.side === side) && `${t.ticker} ${t.rationale}`.toLowerCase().includes(wanted));
          return rows.length ? <TradesTable rows={rows} /> : <Empty title={data.length ? "No trades match" : "No trades yet"}>{!data.length && "Approved proposals are recorded here."}</Empty>;
        }}
      </Loaded>
    </Panel>
  );
}

export function TradesPage() {
  return (
    <>
      <PageTitle title="Trade history">Every trade in the paper ledger. None of them involved real money or a broker.</PageTitle>
      <TradeExplorer />
    </>
  );
}
