import type { components } from "./api-types";

type Schemas = components["schemas"];
export type Mode = Schemas["Status"]["workspaces"][number]["mode"];
export type Status = Schemas["Status"];
export type WorkspaceInfo = Schemas["WorkspaceInfo"];
export type AgentInfo = Schemas["AgentInfo"];
export type AgentRun = Schemas["AgentRun"];
export type AgentOutcome = Schemas["AgentOutcome"];
export type AnalystReport = Schemas["AnalystReport"];
export type Fact = Schemas["Fact"];
export type CheckRecord = Schemas["CheckRecord"];
export type Exposure = Schemas["Exposure"];
export type Holding = Schemas["Holding"];
export type LedgerRow = Schemas["LedgerRow"];
export type PortfolioView = Schemas["PortfolioView"];
export type RunRecord = Schemas["RunRecord"];
export type RunStatus = RunRecord["status"];
export type RunSummary = Schemas["RunSummary"];
export type Stage = Schemas["Stage"];
export type StageId = Stage["id"];
export type StageStatus = Stage["status"];

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, init);
  } catch {
    throw new ApiError("Can't reach the MockingBull server. Is it still running in your terminal?", 0);
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: unknown } | null;
    const detail = typeof body?.detail === "string" ? body.detail : `The server returned an error (${response.status}).`;
    throw new ApiError(detail, response.status);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

const post = <T>(path: string, body: unknown = {}) =>
  request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Mockingbull": "1" },
    body: JSON.stringify(body),
  });

export const api = {
  status: () => request<Status>("/status"),
  agents: () => request<AgentInfo[]>("/agents"),
  portfolio: (mode: Mode) => request<PortfolioView>(`/${mode}/portfolio`),
  trades: (mode: Mode) => request<LedgerRow[]>(`/${mode}/trades`),
  risk: (mode: Mode) => request<Exposure[]>(`/${mode}/risk`),
  runs: (mode: Mode) => request<RunSummary[]>(`/${mode}/runs`),
  run: (mode: Mode, id: string) => request<RunRecord>(`/${mode}/runs/${encodeURIComponent(id)}`),
  start: (mode: Mode, body: Schemas["StartRun"]) => post<Schemas["Started"]>(`/${mode}/runs`, body),
  resetDemo: () => post<void>("/demo/reset"),
};
