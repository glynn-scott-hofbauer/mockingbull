import { Play } from "lucide-react";
import { RadioGroup } from "radix-ui";
import { useState } from "react";
import type { Status } from "@/lib/api";
import { count, smallCost } from "@/lib/format";
import { useMode, useStartRun } from "@/lib/queries";
import { Button } from "../ui/button";
import { Notice } from "../ui/feedback";
import { Dialog } from "../ui/overlay";

export function RunDialog({ status, open, onOpenChange }: { status: Status; open: boolean; onOpenChange: (open: boolean) => void }) {
  const mode = useMode();
  const start = useStartRun();
  const space = status.workspaces.find((w) => w.mode === mode)!;
  const [story, setStory] = useState(space.stories[0]?.id ?? "");
  const live = mode === "live";
  const go = () =>
    start.mutate({ story: live ? null : story || space.stories[0]!.id, accept_cost: live }, { onSuccess: () => onOpenChange(false) });

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        start.reset();
        onOpenChange(next);
      }}
      title={live ? "Start a live run" : "Start a demo run"}
      description={live ? "Real Claude calls on real company data. The trade is still pretend." : "Scripted agents and made-up data, through the real pipeline and risk engine."}
    >
      {live ? (
        <dl className="grid grid-cols-2 gap-4 rounded-lg border bg-ground/50 p-4">
          <div>
            <dt className="text-xs text-muted">Most it should cost</dt>
            <dd className="num mt-0.5 text-lg">{status.caps.cost_per_run_usd == null ? "Price unknown" : `About ${smallCost(status.caps.cost_per_run_usd)}`}</dd>
          </div>
          <div>
            <dt className="text-xs text-muted">Token cap</dt>
            <dd className="num mt-0.5 text-lg">{count(status.caps.tokens_per_run)}</dd>
          </div>
          <div className="col-span-2">
            <dt className="text-xs text-muted">Model</dt>
            <dd className="num mt-0.5">{space.model}</dd>
          </div>
        </dl>
      ) : (
        <RadioGroup.Root value={story || space.stories[0]?.id} onValueChange={setStory} aria-label="Story" className="grid gap-1.5">
          {space.stories.map((item) => (
            <RadioGroup.Item
              key={item.id}
              value={item.id}
              className="rounded-lg border px-3.5 py-2.5 text-left transition-colors hover:bg-raised data-[state=checked]:border-brand data-[state=checked]:bg-brand/10"
            >
              <span className="block font-medium">{item.title}</span>
              <span className="block text-xs text-muted">{item.description}</span>
            </RadioGroup.Item>
          ))}
        </RadioGroup.Root>
      )}
      {start.error && (
        <div className="mt-4">
          <Notice tone="bad">{start.error.message}</Notice>
        </div>
      )}
      <div className="mt-5 flex justify-end gap-2">
        <Button look="ghost" onClick={() => onOpenChange(false)}>
          Cancel
        </Button>
        <Button look="primary" onClick={go} disabled={start.isPending}>
          <Play /> {live ? "Start and spend" : "Start demo run"}
        </Button>
      </div>
    </Dialog>
  );
}
