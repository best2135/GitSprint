import * as React from "react";
import { cn } from "@/lib/utils";
import { IssuePriority } from "@/types";

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?:
    | "default"
    | "secondary"
    | "outline"
    | "destructive"
    | "success"
    | "warning"
    | "priority";
  priority?: IssuePriority;
}

export function Badge({
  className,
  variant = "default",
  priority,
  children,
  ...props
}: BadgeProps) {
  const base =
    "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-500";

  let variantStyles = "bg-indigo-900/60 text-indigo-300 border border-indigo-700/50";

  if (variant === "secondary") {
    variantStyles = "bg-slate-800 text-slate-300 border border-slate-700";
  } else if (variant === "outline") {
    variantStyles = "text-slate-400 border border-slate-700";
  } else if (variant === "destructive") {
    variantStyles = "bg-red-950/60 text-red-400 border border-red-800/50";
  } else if (variant === "success") {
    variantStyles = "bg-emerald-950/60 text-emerald-400 border border-emerald-800/50";
  } else if (variant === "warning") {
    variantStyles = "bg-amber-950/60 text-amber-400 border border-amber-800/50";
  } else if (variant === "priority" && priority) {
    const pUpper = priority.toUpperCase();
    const priorityMap: Record<string, string> = {
      LOW: "bg-slate-800 text-slate-400 border border-slate-700",
      MEDIUM: "bg-blue-950/60 text-blue-400 border border-blue-800/50",
      HIGH: "bg-amber-950/60 text-amber-400 border border-amber-800/50",
      URGENT: "bg-rose-950/70 text-rose-400 border border-rose-800/60 animate-pulse",
      NONE: "bg-slate-850 text-slate-500 border border-slate-750",
    };
    variantStyles = priorityMap[pUpper] || variantStyles;
  }

  return (
    <div className={cn(base, variantStyles, className)} {...props}>
      {children}
    </div>
  );
}
