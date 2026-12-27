import { createBrowserRouter, Link, Navigate, RouterProvider, useParams, useRouteError } from "react-router";
import { Shell } from "./components/app/shell";
import { Empty } from "./components/ui/feedback";
import { AgentPage } from "./pages/agent";
import { AgentsPage } from "./pages/agents";
import { AnalysisPage } from "./pages/analysis";
import { DecisionPage } from "./pages/decision";
import { OverviewPage } from "./pages/overview";
import { PortfolioPage } from "./pages/portfolio";
import { RiskPage } from "./pages/risk";
import { SettingsPage } from "./pages/settings";
import { TradesPage } from "./pages/trades";

const Home = () => <Navigate to={`/${localStorage.getItem("mode") === "live" ? "live" : "demo"}/overview`} replace />;

function NotFound() {
  const { mode } = useParams();
  return (
    <Empty title="There's no page here">
      <Link to={`/${mode === "live" ? "live" : "demo"}/overview`} className="text-violet hover:text-ink">
        Go to the overview
      </Link>
    </Empty>
  );
}

function Crash() {
  const error = useRouteError();
  return (
    <div role="alert" className="mx-auto mt-24 max-w-md px-6 text-center">
      <h1 className="text-lg font-semibold">This page stopped working</h1>
      <p className="num mt-2 text-xs text-muted">{error instanceof Error ? error.message : "Unknown error"}</p>
      <a href="/" className="mt-4 inline-block font-medium text-violet hover:text-ink">
        Reload MockingBull
      </a>
    </div>
  );
}

const router = createBrowserRouter([
  { path: "/", element: <Home />, errorElement: <Crash /> },
  {
    path: "/:mode",
    element: <Shell />,
    errorElement: <Crash />,
    children: [
      { index: true, element: <Navigate to="overview" replace /> },
      { path: "overview", element: <OverviewPage /> },
      { path: "portfolio", element: <PortfolioPage /> },
      { path: "agents", element: <AgentsPage /> },
      { path: "agents/:name", element: <AgentPage /> },
      { path: "analysis", element: <AnalysisPage /> },
      { path: "analysis/:id", element: <DecisionPage /> },
      { path: "trades", element: <TradesPage /> },
      { path: "risk", element: <RiskPage /> },
      { path: "settings", element: <SettingsPage /> },
      { path: "*", element: <NotFound /> },
    ],
  },
  { path: "*", element: <Home /> },
]);

export const App = () => <RouterProvider router={router} />;
