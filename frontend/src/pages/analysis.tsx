import { useState } from "react";
import { Link } from "react-router";
import { PageTitle } from "@/components/app/shell";
import { Trace, Verdict } from "@/components/runs/status";
import { Empty, Loaded } from "@/components/ui/feedback";
import { Panel } from "@/components/ui/panel";
import { Segmented } from "@/components/ui/segmented";
import { type Column, DataTable } from "@/components/ui/table";
import type { RunSummary } from "@/lib/api";
import { duration, moment } from "@/lib/format";
import { useMode, useRuns } from "@/lib/queries";

type Filter = "all" | "approved" | "rejected" | "no_trade" | "failed";
const FILTERS: { value: Filter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Rejected" },
  { value: "no_trade", label: "No trade" },
  { value: "failed", label: "Failed" },
];

export function AnalysisPage() {
  const mode = useMode();
  const runs = useRuns();
  const [filter, setFilter] = useState<Filter>("all");
  const columns: Column<RunSummary>[] = [
    {
      id: "outcome",
      label: "Outcome",
      cell: (run) => (
        <Link to={`/${mode}/analysis/${run.id}`} className="font-medium hover:text-violet">
          {run.headline}
        </Link>
      ),
      sort: (run) => run.headline,
    },
    { id: "verdict", label: "Verdict", cell: (run) => <Verdict status={run.status} />, sort: (run) => run.status },
    { id: "trace", label: "Steps", cell: (run) => <Trace stages={run.stages} /> },
    { id: "source", label: mode === "demo" ? "Story" : "Model", cell: (run) => run.label ?? run.model, sort: (run) => run.label ?? run.model, className: "text-soft" },
    { id: "when", label: "Started", cell: (run) => moment(run.started_at), sort: (run) => run.started_at, className: "text-soft" },
    { id: "took", label: "Duration", cell: (run) => duration(run.started_at, run.finished_at), right: true },
  ];
  return (
    <>
      <PageTitle title="Analysis" aside={<Segmented label="Verdict" value={filter} onChange={setFilter} options={FILTERS} className="max-w-full overflow-x-auto" />}>
        Every run, whether or not it led to a trade. Open one to see what was decided and why.
      </PageTitle>
      <Panel flush>
        <Loaded query={runs}>
          {(data) => {
            const shown = data.filter((run) => filter === "all" || run.status === filter || (filter === "failed" && run.status === "interrupted"));
            return shown.length ? <DataTable label="Runs" rows={shown} columns={columns} rowKey={(run) => run.id} /> : <Empty title={data.length ? "No runs with this verdict" : "No runs yet"}>{!data.length && "Use Run analysis to start one."}</Empty>;
          }}
        </Loaded>
      </Panel>
    </>
  );
}
