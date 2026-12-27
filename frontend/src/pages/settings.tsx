import { Check, CircleDashed, RotateCcw } from "lucide-react";
import { PageTitle } from "@/components/app/shell";
import { Fields } from "@/components/runs/inspector";
import { Button } from "@/components/ui/button";
import { Loaded, Notice } from "@/components/ui/feedback";
import { Panel } from "@/components/ui/panel";
import { count, smallCost } from "@/lib/format";
import { useResetDemo, useStatus } from "@/lib/queries";

const KEYS = [
  { name: "ANTHROPIC_API_KEY", what: "Pays for the Claude calls. Kept on this computer and sent only to Anthropic." },
  { name: "TIINGO_API_KEY", what: "Gets end-of-day prices. Tiingo's free plan is for personal use only." },
  { name: "SEC_CONTACT", what: "A name and email address. The SEC asks who is calling, and it's sent only to them." },
];

export function SettingsPage() {
  const status = useStatus();
  const reset = useResetDemo();
  return (
    <>
      <PageTitle title="Settings">Keys and caps are set on this computer, not in the browser.</PageTitle>
      <Loaded query={status} skeleton="h-64">
        {(data) => {
          const live = data.workspaces.find((w) => w.mode === "live")!;
          return (
            <div className="grid items-start gap-4 xl:grid-cols-2">
              <Panel title="Live runs" aside={live.ready ? "Ready" : "Not ready"}>
                <ul className="space-y-3.5">
                  {KEYS.map((key) => {
                    const missing = live.missing.some((name) => name.startsWith(key.name));
                    return (
                      <li key={key.name} className="flex gap-3">
                        {missing ? <CircleDashed className="mt-0.5 size-4 shrink-0 text-muted" /> : <Check className="mt-0.5 size-4 shrink-0 text-gain" />}
                        <div>
                          <p>
                            <span className="num text-xs">{key.name}</span> <span className="text-xs text-muted">{missing ? "not set" : "set"}</span>
                          </p>
                          <p className="text-xs text-muted">{key.what}</p>
                        </div>
                      </li>
                    );
                  })}
                </ul>
                {live.problem && (
                  <div className="mt-4">
                    <Notice tone="bad">{live.problem}</Notice>
                  </div>
                )}
                <p className="mt-4 border-t pt-3 text-xs text-muted">
                  Copy <span className="num text-soft">.env.example</span> to <span className="num text-soft">.env</span> and fill it in. New values are picked up within a few seconds; to change one that's already set, restart the app.
                </p>
              </Panel>
              <div className="space-y-4">
                <Panel title="Spending caps" aside="Fixed in code">
                  <Fields
                    items={[
                      ["Model", live.model ?? "Default"],
                      ["Tokens per run", count(data.caps.tokens_per_run)],
                      ["Tokens per reply", count(data.caps.tokens_per_reply)],
                      ["Requests per agent", data.caps.requests_per_agent],
                      ["Most a run should cost", data.caps.cost_per_run_usd == null ? "Price unknown" : `About ${smallCost(data.caps.cost_per_run_usd)}`],
                    ]}
                  />
                </Panel>
                <Panel title="Demo">
                  <p className="text-soft">Your demo runs last until you stop the app. Resetting brings back the made-up history it started with, and never touches live data.</p>
                  <div className="mt-3 flex flex-wrap items-center gap-3">
                    <Button onClick={() => reset.mutate()} disabled={reset.isPending || !!data.active_run}>
                      <RotateCcw /> Reset demo
                    </Button>
                    <span role="status" className={reset.error ? "text-xs text-loss" : "text-xs text-muted"}>
                      {reset.error?.message ?? (reset.isSuccess ? "Demo reset." : "")}
                    </span>
                  </div>
                </Panel>
              </div>
            </div>
          );
        }}
      </Loaded>
    </>
  );
}
