"use client";

import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";

function ConfidenceBadge({ confidence }: { confidence: number }) {
  const getColor = (c: number) => {
    if (c >= 0.8) return "bg-green-100 text-green-700";
    if (c >= 0.6) return "bg-yellow-100 text-yellow-700";
    if (c >= 0.4) return "bg-orange-100 text-orange-700";
    return "bg-red-100 text-red-700";
  };
  return (
    <span className={cn("px-2 py-0.5 text-xs font-medium rounded-full", getColor(confidence))}>
      {(confidence * 100).toFixed(0)}%
    </span>
  );
}

function QuestionTypeBadge({ type }: { type: string }) {
  const colors: Record<string, string> = {
    "INTERNAL_CHOICE": "bg-blue-100 text-blue-700",
    "MCQ": "bg-blue-100 text-blue-700",
    "SHORT_ANSWER": "bg-green-100 text-green-700",
    "LONG_ANSWER": "bg-purple-100 text-purple-700",
    "DIAGRAM_BASED": "bg-orange-100 text-orange-700",
    "CASE_BASED": "bg-pink-100 text-pink-700",
    "ASSERTION_REASON": "bg-indigo-100 text-indigo-700",
    "UNKNOWN": "bg-gray-100 text-gray-700",
  };
  return (
    <Badge variant="secondary" className={cn("text-xs", colors[type] || "bg-gray-100 text-gray-700")}>
      {type}
    </Badge>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    "ANSWER_MAPPED": "bg-green-100 text-green-700",
    "ANSWER_NOT_FOUND": "bg-red-100 text-red-700",
    "ANSWER_UNMATCHED": "bg-yellow-100 text-yellow-700",
    "ANSWER_MULTI_PAGE": "bg-blue-100 text-blue-700",
  };
  return (
    <Badge variant="secondary" className={cn("text-xs", colors[status] || "bg-gray-100 text-gray-700")}>
      {status.replace(/_/g, " ")}
    </Badge>
  );
}

export { ConfidenceBadge, QuestionTypeBadge, StatusBadge };