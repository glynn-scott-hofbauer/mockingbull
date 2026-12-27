import { clsx, type ClassValue } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

// It has to know our extra text size, or it mistakes it for a colour.
const merge = extendTailwindMerge({ extend: { classGroups: { "font-size": [{ text: ["2xs"] }] } } });

export const cn = (...classes: ClassValue[]) => merge(clsx(classes));
