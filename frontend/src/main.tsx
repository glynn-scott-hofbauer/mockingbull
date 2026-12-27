import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./app";
import { TipProvider } from "./components/ui/overlay";
import "./index.css";
import { ApiError } from "./lib/api";

const client = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      // A clear answer from the server won't change by asking again.
      retry: (failures, error) => !(error instanceof ApiError && error.status >= 400 && error.status < 500) && failures < 2,
    },
  },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <TipProvider delayDuration={300}>
        <App />
      </TipProvider>
    </QueryClientProvider>
  </StrictMode>,
);
