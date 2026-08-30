"use client";

import { cn } from "@/lib/utils";

interface ScoreBadgeProps {
  score: number;
  maxScore: number;
  className?: string;
}

export function ScoreBadge({ score, maxScore, className }: ScoreBadgeProps) {
  const percentage = maxScore > 0 ? (score / maxScore) * 100 : 0;
  
  const getColor = () => {
    if (percentage === 100) return "bg-success-100 text-success-700 border-success-200";
    if (percentage >= 50) return "bg-amber-100 text-amber-700 border-amber-200";
    return "bg-error-100 text-error-700 border-error-200";
  };

  return (
    <span
      className={cn(
        "inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold border",
        getColor(),
        className
      )}
    >
      {score}/{maxScore}
    </span>
  );
}

export function ScoreBadgeCompact({ score, maxScore, className }: ScoreBadgeProps) {
  const percentage = maxScore > 0 ? (score / maxScore) * 100 : 0;
  
  const getColor = () => {
    if (percentage === 100) return "bg-success-100 text-success-700";
    if (percentage >= 50) return "bg-amber-100 text-amber-700";
    return "bg-error-100 text-error-700";
  };

  return (
    <span
      className={cn(
        "inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold",
        getColor(),
        className
      )}
    >
      {score}/{maxScore}
    </span>
  );
}