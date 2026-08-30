"use client";

import { useState } from "react";
import { ChevronDown, Sparkles, CheckCircle2, AlertCircle, MinusCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScoreBadge } from "./ScoreBadge";
import { Question, Mapping } from "@/types/assessment";

interface QuestionCardProps {
  question: Question;
  mapping: Mapping | undefined;
  grading: any;
  isSelected: boolean;
  isExpanded: boolean;
  onSelect: () => void;
  onToggleExpand: () => void;
}

export function QuestionCard({
  question,
  mapping,
  grading,
  isSelected,
  isExpanded,
  onSelect,
  onToggleExpand,
}: QuestionCardProps) {
  const status = mapping?.status || "ANSWER_NOT_FOUND";
  const score = grading?.score ?? 0;
  const maxScore = grading?.max_score ?? question.marks ?? 0;
  const feedback = grading?.feedback;
  const percentage = maxScore > 0 ? Math.round((score / maxScore) * 100) : 0;

  const getScoreColor = () => {
    if (percentage === 100) return "bg-success-100 text-success-700 border-success-200";
    if (percentage >= 50) return "bg-amber-100 text-amber-700 border-amber-200";
    if (percentage > 0) return "bg-error-100 text-error-700 border-error-200";
    return "bg-zinc-100 text-zinc-700 border-zinc-200";
  };

  const getStatusColor = () => {
    switch (status) {
      case "ANSWER_MAPPED":
        return "bg-green-100 text-green-700";
      case "ANSWER_NOT_FOUND":
        return "bg-error-100 text-error-700";
      case "ANSWER_UNMATCHED":
        return "bg-amber-100 text-amber-700";
      case "ANSWER_MULTI_PAGE":
        return "bg-primary-100 text-primary-700";
      default:
        return "bg-zinc-100 text-zinc-700";
    }
  };

  const getStatusLabel = () => {
    switch (status) {
      case "ANSWER_MAPPED":
        return "Mapped";
      case "ANSWER_NOT_FOUND":
        return "Not Found";
      case "ANSWER_UNMATCHED":
        return "Unmatched";
      case "ANSWER_MULTI_PAGE":
        return "Multi-page";
      default:
        return status;
    }
  };

  return (
    <Card
      className={cn(
        "transition-all duration-200 cursor-pointer border",
        isSelected
          ? "border-primary-300 bg-primary-50 ring-2 ring-primary-200/50 shadow-sm"
          : "border-zinc-100 hover:border-primary-200 hover:bg-zinc-50",
        isExpanded && "border-primary-300 bg-primary-50"
      )}
      onClick={onSelect}
    >
      <div className="p-4">
        <div className="flex items-start gap-3">
          <div
            className={cn(
              "flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-sm font-semibold flex-shrink-0",
              isSelected || isExpanded
                ? "bg-primary-600 text-white"
                : getStatusColor()
            )}
          >
            {question.question_number}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-zinc-900 leading-relaxed">
              {question.question_text}
            </p>
            <div className="flex items-center gap-2 mt-2 flex-wrap">
              <Badge variant="secondary" className={cn("text-xs", isSelected || isExpanded ? "bg-primary-100 text-primary-700" : "")}>
                {question.question_type || "UNKNOWN"}
              </Badge>
              <Badge variant="secondary" className={cn("text-xs", getStatusColor())}>
                {getStatusLabel()}
              </Badge>
              {question.marks && (
                <Badge variant="secondary" className="text-xs">
                  {question.marks} marks
                </Badge>
              )}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <ScoreBadge
              score={score}
              maxScore={maxScore}
            />
            <button
              onClick={(e) => {
                e.stopPropagation();
                onToggleExpand();
              }}
              className={cn(
                "p-1.5 rounded-lg text-zinc-400 hover:text-zinc-600 hover:bg-zinc-100 transition-colors flex-shrink-0",
                isExpanded && "rotate-180"
              )}
              aria-label={isExpanded ? "Collapse" : "Expand"}
            >
              <ChevronDown size={16} />
            </button>
          </div>
        </div>

        {isExpanded && (
          <div className="mt-4 pt-4 border-t border-zinc-200 animate-fade-in">
            {grading && (
              <div className="space-y-3">
                <div className="flex items-center gap-2">
                  <Sparkles size={14} className="text-primary-600" />
                  <span className="text-sm font-medium text-zinc-900">AI Feedback</span>
                </div>
                <div className="bg-zinc-50/50 rounded-xl p-4 border border-zinc-200">
                  <p className="text-sm text-zinc-700 leading-relaxed">
                    {feedback || "No feedback available"}
                  </p>
                  {grading.key_concepts?.length && (
                    <div className="mt-3">
                      <p className="text-xs font-medium text-zinc-500 uppercase tracking-wide mb-2">
                        Key Concepts
                      </p>
                      <div className="flex flex-wrap gap-1">
                        {grading.key_concepts.map((concept: string, i: number) => (
                          <Badge key={i} variant="outline" className="text-xs">
                            {concept}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
                  <div className="mt-3 flex items-center gap-3">
                    <div className="flex items-center gap-1.5">
                      <div className="w-3 h-3 rounded-full bg-success-500" />
                      <span className="text-xs text-zinc-600">Correct: {grading.key_concepts?.length || 0}</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <div className="w-3 h-3 rounded-full bg-amber-500" />
                      <span className="text-xs text-zinc-600">Partial: {Math.max(0, (grading.key_concepts?.length || 1) - 1)}</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <div className="w-3 h-3 rounded-full bg-error-500" />
                      <span className="text-xs text-zinc-600">Incorrect: {percentage < 50 && score < maxScore ? 1 : 0}</span>
                    </div>
                  </div>
                </div>
              </div>
            )}
            {!grading && (
              <div className="text-center py-4 text-zinc-500">
                <div className="flex items-center justify-center gap-2 text-sm">
                  <Sparkles size={14} className="text-primary-400" />
                  <span>AI grading will appear here after processing</span>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </Card>
  );
}