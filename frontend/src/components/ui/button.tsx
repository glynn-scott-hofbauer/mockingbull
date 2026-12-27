import { cva, type VariantProps } from "class-variance-authority";
import type { ComponentProps } from "react";
import { cn } from "@/lib/cn";

const styles = cva(
  "inline-flex shrink-0 items-center justify-center gap-2 rounded-md font-medium whitespace-nowrap transition-colors duration-150 active:translate-y-px disabled:pointer-events-none disabled:opacity-50 [&_svg]:size-4 [&_svg]:shrink-0",
  {
    variants: {
      look: {
        primary: "bg-brand-deep text-white shadow-[inset_0_1px_0_rgb(255_255_255/0.16)] hover:bg-brand",
        outline: "border border-line-strong bg-raised text-ink hover:bg-hover",
        ghost: "text-soft hover:bg-hover hover:text-ink",
        danger: "border border-loss/40 text-loss hover:bg-loss/10",
      },
      size: { md: "h-9 px-3.5 text-sm", sm: "h-8 px-2.5 text-xs", icon: "size-9" },
    },
    defaultVariants: { look: "outline", size: "md" },
  },
);

export function Button({ look, size, className, ...props }: ComponentProps<"button"> & VariantProps<typeof styles>) {
  return <button type="button" className={cn(styles({ look, size }), className)} {...props} />;
}
