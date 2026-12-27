import { cn } from "@/lib/cn";

/** Horns that are also an M, closing to a point. */
export const Mark = ({ className }: { className?: string }) => (
  <svg viewBox="0 0 32 32" aria-hidden className={cn("size-6 text-violet", className)} fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round">
    <path d="M6 7c0 5 2.400 7.600 6.600 8L16 25l3.400-10C23.600 14.600 26 12 26 7" />
    <path d="M12.600 15h6.800" />
  </svg>
);

export const Wordmark = () => (
  <span className="text-[0.95rem] font-semibold tracking-tight">
    Mocking<span className="text-violet">Bull</span>
  </span>
);
