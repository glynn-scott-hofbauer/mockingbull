import { X } from "lucide-react";
import { Dialog as D, Tooltip as T } from "radix-ui";
import type { ReactNode } from "react";
import { Button } from "./button";

export function Dialog({
  open,
  onOpenChange,
  title,
  description,
  children,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <D.Root open={open} onOpenChange={onOpenChange}>
      <D.Portal>
        <D.Overlay className="fixed inset-0 z-40 animate-overlay bg-ground/75" />
        <D.Content className="fixed inset-x-4 top-[12vh] z-50 mx-auto max-h-[80vh] max-w-lg animate-enter overflow-y-auto rounded-xl border border-line-strong bg-surface p-5 shadow-2xl shadow-ground">
          <div className="mb-4 flex items-start justify-between gap-4">
            <div>
              <D.Title className="text-base font-semibold">{title}</D.Title>
              <D.Description className="mt-1 text-muted">{description}</D.Description>
            </div>
            <D.Close asChild>
              <Button look="ghost" size="icon" aria-label="Close" className="-mt-1.5 -mr-1.5">
                <X />
              </Button>
            </D.Close>
          </div>
          {children}
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}

export const TipProvider = T.Provider;

export function Tip({ text, side = "top", children }: { text: ReactNode; side?: "top" | "right" | "bottom"; children: ReactNode }) {
  return (
    <T.Root>
      <T.Trigger asChild>{children}</T.Trigger>
      <T.Portal>
        <T.Content side={side} sideOffset={6} className="z-50 max-w-64 animate-overlay rounded-md border border-line-strong bg-raised px-2.5 py-1.5 text-xs text-ink shadow-lg shadow-ground">
          {text}
        </T.Content>
      </T.Portal>
    </T.Root>
  );
}
