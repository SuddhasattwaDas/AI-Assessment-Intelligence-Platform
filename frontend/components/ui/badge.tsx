"use client";

import * as React from "react";
import { cn } from "@/lib/utils";

const badgeVariants = {
  base: "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
  variants: {
    default: "bg-zinc-100 text-zinc-700",
    success: "bg-success-100 text-success-700",
    warning: "bg-amber-100 text-amber-700",
    destructive: "bg-error-100 text-error-700",
    secondary: "bg-zinc-100 text-zinc-700",
    outline: "border border-zinc-300 bg-transparent",
  },
};

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: "default" | "success" | "warning" | "destructive" | "secondary" | "outline";
}

export function Badge({ className, variant = "default", ...props }: BadgeProps) {
  return (
    <span className={cn(badgeVariants.base, badgeVariants.variants[variant], className)} {...props} />
  );
}