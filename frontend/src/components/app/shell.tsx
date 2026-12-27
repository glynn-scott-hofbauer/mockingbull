import { Bot, ChartLine, History, LayoutDashboard, Menu, PanelLeftClose, PanelLeftOpen, Play, ScanSearch, Settings, ShieldCheck, X } from "lucide-react";
import { Dialog as D } from "radix-ui";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router";
import type { Mode, Status } from "@/lib/api";
import { cn } from "@/lib/cn";
import { useLiveUpdates, useMode, useRun, useStatus, useStored } from "@/lib/queries";
import { STAGES } from "@/lib/stages";
import { Button } from "../ui/button";
import { Notice } from "../ui/feedback";
import { Tip } from "../ui/overlay";
import { Segmented } from "../ui/segmented";
import { Mark, Wordmark } from "./logo";
import { RunDialog } from "./run-dialog";
import { Trace } from "../runs/status";

const PAGES = [
  { path: "overview", label: "Overview", icon: LayoutDashboard },
  { path: "portfolio", label: "Portfolio", icon: ChartLine },
  { path: "agents", label: "AI Agents", icon: Bot },
  { path: "analysis", label: "Analysis", icon: ScanSearch },
  { path: "trades", label: "Trade History", icon: History },
  { path: "risk", label: "Risk Management", icon: ShieldCheck },
  { path: "settings", label: "Settings", icon: Settings },
];

function Nav({ slim = false, onGo }: { slim?: boolean; onGo?: () => void }) {
  const mode = useMode();
  return (
    <nav aria-label="Main" className="flex flex-col gap-0.5">
      {PAGES.map(({ path, label, icon: Icon }) => {
        const link = (
          <NavLink
            key={path}
            to={`/${mode}/${path}`}
            onClick={onGo}
            aria-label={slim ? label : undefined}
            className={({ isActive }) =>
              cn(
                "flex h-9 items-center gap-2.5 rounded-md px-2.5 font-medium text-muted transition-colors hover:bg-raised hover:text-ink",
                isActive && "bg-raised text-ink [&_svg]:text-violet",
                path === "settings" && "mt-2",
              )
            }
          >
            <Icon className="size-4 shrink-0" />
            {!slim && label}
          </NavLink>
        );
        return slim ? (
          <Tip key={path} text={label} side="right">
            {link}
          </Tip>
        ) : (
          link
        );
      })}
    </nav>
  );
}

function SystemStatus({ status, failed, slim }: { status?: Status; failed: boolean; slim?: boolean }) {
  const mode = useMode();
  const space = status?.workspaces.find((w) => w.mode === mode);
  const [text, colour] = failed
    ? ["Server not responding", "bg-loss"]
    : !status
      ? ["Connecting", "bg-line-strong"]
      : status.active_run
        ? ["Run in progress", "bg-violet animate-pulse-soft"]
        : space?.ready
          ? ["Ready to run", "bg-gain"]
          : ["Live needs setting up", "bg-muted"];
  return (
    <p role="status" className="flex items-center gap-2 px-2.5 text-xs text-muted" title={text}>
      <span className={cn("size-1.5 shrink-0 rounded-full", colour)} />
      <span className={slim ? "sr-only" : ""}>{text}</span>
    </p>
  );
}

/** A thin strip on every page while a run is going. */
function ActiveRun({ mode, id }: { mode: Mode; id: string }) {
  const here = useMode();
  const run = useRun(here === mode ? id : undefined).data;
  const step = run?.stages.find((s) => s.status === "active");
  return (
    <Link to={`/${mode}/agents`} className="flex h-9 min-w-0 items-center gap-3 rounded-md border border-brand/40 bg-brand/10 px-3 text-xs hover:bg-brand/20">
      {run ? <Trace stages={run.stages} /> : <span className="size-2 animate-pulse-soft rounded-full bg-violet" />}
      <span className="hidden truncate lg:inline">{step ? STAGES[step.id].label : `A ${mode} run is in progress`}</span>
    </Link>
  );
}

export function Shell() {
  useLiveUpdates();
  const mode = useMode();
  const status = useStatus();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [side, setSide] = useStored("sidebar", "open");
  const [, remember] = useStored("mode", mode);
  const [menu, setMenu] = useState(false);
  const [starting, setStarting] = useState(false);
  const slim = side === "slim";
  const section = pathname.split("/")[2] ?? "overview";
  const space = status.data?.workspaces.find((w) => w.mode === mode);
  const active = status.data?.active_run;

  useEffect(() => remember(mode), [mode, remember]);
  useEffect(() => {
    document.title = `${PAGES.find((page) => page.path === section)?.label ?? "MockingBull"} · MockingBull`;
    window.scrollTo(0, 0);
  }, [pathname, section]);

  const change = (next: Mode) => void navigate(`/${next}/${section}`);

  return (
    <div className="flex min-h-dvh">
      <a href="#main" className="sr-only z-50 rounded-md bg-raised px-3 py-2 focus:not-sr-only focus:fixed focus:top-2 focus:left-2">
        Skip to content
      </a>
      <aside className={cn("sticky top-0 hidden h-dvh shrink-0 flex-col border-r bg-surface/60 p-2.5 transition-[width] duration-200 ease-out md:flex", slim ? "w-[3.75rem]" : "w-56")}>
        <Link to={`/${mode}/overview`} aria-label="MockingBull overview" className="mb-4 flex h-10 items-center gap-2 px-1.5">
          <Mark className="shrink-0" />
          {!slim && <Wordmark />}
        </Link>
        <Nav slim={slim} />
        <div className="mt-auto flex flex-col gap-3">
          <SystemStatus status={status.data} failed={!!status.error} slim={slim} />
          <Button look="ghost" className={slim ? "px-0" : "justify-start px-2.5"} onClick={() => setSide(slim ? "open" : "slim")} aria-label={slim ? "Expand sidebar" : "Collapse sidebar"}>
            {slim ? <PanelLeftOpen /> : <PanelLeftClose />}
            {!slim && "Collapse"}
          </Button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b bg-ground/90 px-4 backdrop-blur-sm sm:px-6">
          <D.Root open={menu} onOpenChange={setMenu}>
            <D.Trigger asChild>
              <Button look="ghost" size="icon" aria-label="Open menu" className="-ml-2 md:hidden">
                <Menu />
              </Button>
            </D.Trigger>
            <D.Portal>
              <D.Overlay className="fixed inset-0 z-40 animate-overlay bg-ground/75" />
              <D.Content aria-describedby={undefined} className="fixed inset-y-0 left-0 z-50 flex w-64 animate-overlay flex-col border-r bg-surface p-3">
                <div className="mb-3 flex items-center justify-between pl-1.5">
                  <D.Title className="flex items-center gap-2">
                    <Mark /> <Wordmark />
                  </D.Title>
                  <D.Close asChild>
                    <Button look="ghost" size="icon" aria-label="Close menu">
                      <X />
                    </Button>
                  </D.Close>
                </div>
                <Nav onGo={() => setMenu(false)} />
                <div className="mt-auto pb-1">
                  <SystemStatus status={status.data} failed={!!status.error} />
                </div>
              </D.Content>
            </D.Portal>
          </D.Root>
          <Segmented
            label="Workspace"
            value={mode}
            onChange={change}
            options={[
              { value: "demo", label: "Demo" },
              { value: "live", label: "Live" },
            ]}
          />
          <p className="hidden truncate text-xs text-muted sm:block">{mode === "demo" ? "Paper trading, made-up data" : "Paper trading, real data"}</p>
          <div className="ml-auto flex min-w-0 items-center gap-2.5">
            {active && <ActiveRun mode={active.mode} id={active.id} />}
            <Button look="primary" disabled={!space?.ready || !!active} onClick={() => setStarting(true)}>
              <Play /> {active ? "Running" : "Run analysis"}
            </Button>
          </div>
        </header>
        <main id="main" tabIndex={-1} className="mx-auto w-full max-w-[90rem] flex-1 px-4 py-6 outline-none sm:px-6">
          {status.error && (
            <div className="mb-5">
              <Notice tone="bad">{status.error.message}</Notice>
            </div>
          )}
          {space && !space.ready && section !== "settings" && (
            <div className="mb-5">
              <Notice>
                {space.problem ?? "Live runs need a few settings first."}{" "}
                <Link to={`/${mode}/settings`} className="font-medium text-violet hover:text-ink">
                  See what's missing
                </Link>
              </Notice>
            </div>
          )}
          <Outlet key={mode} />
        </main>
      </div>
      {status.data && <RunDialog status={status.data} open={starting} onOpenChange={setStarting} />}
    </div>
  );
}

export function PageTitle({ title, children, aside }: { title: string; children?: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
        {children && <p className="mt-1 max-w-3xl text-pretty text-muted">{children}</p>}
      </div>
      {aside}
    </div>
  );
}
