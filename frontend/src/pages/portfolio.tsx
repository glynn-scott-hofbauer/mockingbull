import { Allocation, Holdings } from "@/components/app/holdings";
import { PerformanceChart } from "@/components/app/performance-chart";
import { PageTitle } from "@/components/app/shell";
import { Fields } from "@/components/runs/inspector";
import { Loaded, Notice } from "@/components/ui/feedback";
import { Panel } from "@/components/ui/panel";
import { money, signedMoney, signedPercent, tone } from "@/lib/format";
import { usePortfolio } from "@/lib/queries";
import { TradeExplorer } from "./trades";

export function PortfolioPage() {
  const portfolio = usePortfolio();
  return (
    <>
      <PageTitle title="Portfolio">Worked out from the paper ledger and end-of-day closes. Gains use the average cost of the shares held.</PageTitle>
      <Loaded query={portfolio} skeleton="h-96">
        {(data) => (
          <div className="space-y-4">
            {data.price_warning && <Notice>{data.price_warning}</Notice>}
            <Panel>
              <Fields
                items={[
                  ["Total value", money(data.total)],
                  ["Cash", money(data.cash)],
                  ["Total return", <span className={tone(data.total_return)}>{signedMoney(data.total_return)} ({signedPercent(data.total_return_share)})</span>],
                  ["Unrealized", <span className={tone(data.unrealized)}>{signedMoney(data.unrealized)}</span>],
                  ["Realized", <span className={tone(data.realized)}>{signedMoney(data.realized)}</span>],
                ]}
              />
            </Panel>
            <Panel title="Holdings" flush>
              <Holdings portfolio={data} />
            </Panel>
            <div className="grid items-start gap-4 xl:grid-cols-[1fr_22rem]">
              <Panel title="Performance" aside="Dashed line: starting cash">
                <PerformanceChart portfolio={data} height={260} />
              </Panel>
              <Panel title="Allocation">
                <Allocation portfolio={data} />
              </Panel>
            </div>
          </div>
        )}
      </Loaded>
      <div className="mt-4">
        <TradeExplorer title="Trades" />
      </div>
    </>
  );
}
