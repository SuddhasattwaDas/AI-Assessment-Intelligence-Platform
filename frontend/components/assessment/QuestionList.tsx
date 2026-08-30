"use client";

import { cn } from "@/lib/utils";
import { QuestionCard } from "./QuestionCard";
import { Question, Mapping } from "@/types/assessment";

interface QuestionListProps {
  questions: Question[];
  mappingsMap: Map<string, Mapping>;
  answersMap: Map<string, any>;
  gradingMap: Map<string, any>;
  selectedQuestionId: string | null;
  expandedQuestions: Set<string>;
  onSelectQuestion: (questionNumber: string) => void;
  onToggleExpansion: (questionNumber: string) => void;
  fullWidth?: boolean;
}

export function QuestionList({
  questions,
  mappingsMap,
  answersMap,
  gradingMap,
  selectedQuestionId,
  expandedQuestions,
  onSelectQuestion,
  onToggleExpansion,
  fullWidth = false,
}: QuestionListProps) {
  return (
    <div className={cn("space-y-3", fullWidth && "max-w-3xl mx-auto")}>
      {questions.map((question) => {
        const mapping = mappingsMap.get(question.question_number);
        const answer = answersMap.get(question.question_number);
        const grading = gradingMap.get(question.question_number);
        const isSelected = selectedQuestionId === question.question_number;
        const isExpanded = expandedQuestions.has(question.question_number);

        return (
          <QuestionCard
            key={question.question_number}
            question={question}
            mapping={mapping}
            grading={grading}
            isSelected={isSelected}
            isExpanded={isExpanded}
            onSelect={() => onSelectQuestion(question.question_number)}
            onToggleExpand={() => onToggleExpansion(question.question_number)}
          />
        );
      })}
      
      {questions.length === 0 && (
        <div className="py-12 text-center text-zinc-500">
          <svg className="mx-auto h-12 w-12 text-zinc-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
            <polyline points="14 2 14 8 20 8" />
            <line x1="16" y1="13" x2="8" y2="13" />
            <line x1="16" y1="17" x2="8" y2="17" />
            <polyline points="10 9 9 9 8 9" />
          </svg>
          <p className="mt-3 text-base">No questions found</p>
        </div>
      )}
    </div>
  );
}