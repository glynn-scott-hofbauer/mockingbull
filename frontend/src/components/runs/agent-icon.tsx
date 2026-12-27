import { Building2, ChartCandlestick, FileSpreadsheet, Globe, MessagesSquare, Scale, Search, type LucideIcon } from "lucide-react";
import type { AgentInfo } from "@/lib/api";

export type Specialty = AgentInfo["specialty"];

export const SPECIALTIES: Record<Specialty, { label: string; icon: LucideIcon }> = {
  company: { label: "Company research", icon: Building2 },
  technical: { label: "Technical analysis", icon: ChartCandlestick },
  fundamental: { label: "Fundamental analysis", icon: FileSpreadsheet },
  market: { label: "Market research", icon: Globe },
  sentiment: { label: "Sentiment analysis", icon: MessagesSquare },
  research: { label: "Research", icon: Search },
  executive: { label: "Executive decisions", icon: Scale },
};

export function AgentIcon({ specialty, className }: { specialty: Specialty; className?: string }) {
  const Icon = SPECIALTIES[specialty].icon;
  return <Icon aria-hidden className={className} />;
}
