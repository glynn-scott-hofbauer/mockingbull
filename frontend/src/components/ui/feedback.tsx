import { CircleAlert, RotateCw } from "lucide-react";
import type { ReactNode } from "react";
import type { UseQueryResult } from "@tanstack/react-query";
import { cn } from "@/lib/cn";
import { Button } from "./button";

export const Skeleton = ({ className }: { className?: string }) => (
  <div aria-hidden className={cn("animate-pulse-soft rounded-md bg-raised", className)} />
);

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="flex h-full min-h-24 flex-col items-center justify-center gap-1 px-6 py-4 text-center">
      <p className="font-medium text-soft">{title}</p>
      {children && <div className="max-w-sm text-xs text-muted">{children}</div>}
    </div>
  );
}

export function Notice({ children, tone = "info" }: { children: ReactNode; tone?: "info" | "bad" }) {
  return (
    <div
      role={tone === "bad" ? "alert" : "status"}
      className={cn("flex items-start gap-2.5 rounded-lg border px-3.5 py-2.5 text-xs", tone === "bad" ? "border-loss/40 bg-loss/5 text-loss" : "bg-raised text-soft")}
    >
      <CircleAlert className="mt-0.5 size-3.5 shrink-0" />
      <div className="min-w-0">{children}</div>
    </div>
  );
}

/** Shows a query's data, or says plainly that it is loading or failed. */
export function Loaded<T>({ query, skeleton, children }: { query: UseQueryResult<T>; skeleton?: string; children: (data: T) => ReactNode }) {
  if (query.data !== undefined) return <>{children(query.data)}</>;
  if (query.error)
    return (
      <div role="alert" className="flex min-h-28 flex-col items-center justify-center gap-3 p-6 text-center">
        <p className="max-w-md text-soft">{query.error.message}</p>
        <Button size="sm" onClick={() => void query.refetch()}>
          <RotateCw /> Try again
        </Button>
      </div>
    );
  return (
    <div role="status" aria-label="Loading" className="p-4">
      <Skeleton className={cn("h-24 w-full", skeleton)} />
    </div>
  );
}
