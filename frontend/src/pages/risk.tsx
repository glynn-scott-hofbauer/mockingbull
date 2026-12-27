import { PageTitle } from "@/components/app/shell";
import { Exposures } from "@/components/runs/gates";
import { Loaded } from "@/components/ui/feedback";
import { Panel } from "@/components/ui/panel";
import { useRisk, useRuns } from "@/lib/queries";
import { RiskDecisions } from "./overview";

export function RiskPage() {
  const [limits, runs] = [useRisk(), useRuns()];
  return (
    <>
      <PageTitle title="Risk management">A trade must pass every limit. They live in reviewed code, so no agent can change them and neither can this page.</PageTitle>
      <div className="space-y-4">
        <Panel title="Limits, and where the portfolio stands" flush>
          <Loaded query={limits} skeleton="h-56">
            {(data) => <Exposures items={data} />}
          </Loaded>
        </Panel>
        <Panel title="Decisions" flush aside="Newest first">
          <Loaded query={runs}>{(data) => <RiskDecisions runs={data} limit={50} />}</Loaded>
        </Panel>
      </div>
    </>
  );
}
