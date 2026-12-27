import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { api, type Mode, type RunRecord } from "./api";

/** The workspace is part of every address, so demo and live can't be mistaken for each other. */
export function useMode(): Mode {
  return useParams().mode === "live" ? "live" : "demo";
}

export const useStatus = () =>
  useQuery({
    queryKey: ["status"],
    queryFn: api.status,
    refetchInterval: 5000, // notices a run started elsewhere, or the server stopping
  });

export const useAgents = () => useQuery({ queryKey: ["agents"], queryFn: api.agents, staleTime: Infinity });

export function usePortfolio() {
  const mode = useMode();
  return useQuery({ queryKey: [mode, "portfolio"], queryFn: () => api.portfolio(mode) });
}
export function useTrades() {
  const mode = useMode();
  return useQuery({ queryKey: [mode, "trades"], queryFn: () => api.trades(mode) });
}
export function useRisk() {
  const mode = useMode();
  return useQuery({ queryKey: [mode, "risk"], queryFn: () => api.risk(mode) });
}
export function useRuns() {
  const mode = useMode();
  return useQuery({ queryKey: [mode, "runs"], queryFn: () => api.runs(mode) });
}
export function useRun(id: string | undefined) {
  const mode = useMode();
  return useQuery({ queryKey: [mode, "run", id], queryFn: () => api.run(mode, id!), enabled: !!id });
}

/** Follows the run in progress and feeds each update to every screen that shows it. */
export function useLiveUpdates() {
  const client = useQueryClient();
  const active = useStatus().data?.active_run;
  const mode = active?.mode;
  const id = active?.id;
  useEffect(() => {
    if (!mode || !id) return;
    const source = new EventSource(`/api/${mode}/runs/${id}/stream`);
    source.onmessage = (event) => client.setQueryData([mode, "run", id], JSON.parse(event.data) as RunRecord);
    source.addEventListener("done", () => {
      source.close();
      void client.invalidateQueries({ queryKey: [mode] });
      void client.invalidateQueries({ queryKey: ["status"] });
    });
    return () => source.close();
  }, [client, mode, id]);
}

export function useStartRun() {
  const client = useQueryClient();
  const mode = useMode();
  const navigate = useNavigate();
  return useMutation({
    mutationFn: (body: { story: string | null; accept_cost: boolean }) => api.start(mode, body),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ["status"] });
      void client.invalidateQueries({ queryKey: [mode, "runs"] });
      void navigate(`/${mode}/agents`);
    },
  });
}

export function useResetDemo() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: api.resetDemo,
    onSuccess: () => {
      client.removeQueries({ queryKey: ["demo", "run"] });
      return client.invalidateQueries({ queryKey: ["demo"] });
    },
  });
}

export function useStored(key: string, initial: string) {
  const [value, setValue] = useState(() => localStorage.getItem(key) ?? initial);
  useEffect(() => localStorage.setItem(key, value), [key, value]);
  return [value, setValue] as const;
}

export function useMedia(query: string) {
  const [matches, setMatches] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const media = window.matchMedia(query);
    const update = () => setMatches(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, [query]);
  return matches;
}
