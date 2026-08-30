"use client";

import { useState, useCallback, useMemo } from "react";
import { cn } from "@/lib/utils";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { QuestionList } from "./QuestionList";
import { AnswerSheetViewer } from "./AnswerSheetViewer";
import { Question, Mapping, AnswerRegion, VisualRegion } from "@/types/assessment";

interface AssessmentWorkspaceProps {
  questions: Question[];
  mappings: Mapping[];
  answers: any[];
  visualRegions: VisualRegion[];
  grading: any;
  selectedQuestionId: string | null;
  setSelectedQuestionId: (id: string | null) => void;
  expandedQuestions: Set<string>;
  toggleQuestionExpansion: (id: string) => void;
  currentPage: number;
  setCurrentPage: (page: number | ((prev: number) => number)) => void;
  zoom: number;
  setZoom: (zoom: number | ((prev: number) => number)) => void;
  totalPages: number;
  viewMode: "side-by-side" | "questions-only" | "answers-only";
  setViewMode: (mode: "side-by-side" | "questions-only" | "answers-only") => void;
  assessmentId?: string;
}

export function AssessmentWorkspace({
  questions,
  mappings,
  answers,
  visualRegions,
  grading,
  selectedQuestionId,
  setSelectedQuestionId,
  expandedQuestions,
  toggleQuestionExpansion,
  currentPage,
  setCurrentPage,
  zoom,
  setZoom,
  totalPages,
  viewMode,
  setViewMode,
  assessmentId,
}: AssessmentWorkspaceProps) {
  const handleViewModeChange = useCallback((value: string) => {
    setViewMode(value as "side-by-side" | "questions-only" | "answers-only");
  }, [setViewMode]);

  const mappingsMap = useMemo(
    () => new Map(mappings.map((m) => [m.question_number, m])),
    [mappings]
  );

  const answersMap = useMemo(
    () => new Map(answers.map((a) => [a.question_number, a])),
    [answers]
  );

  const gradingMap = useMemo(
    () => new Map<string, any>(grading?.graded_questions?.map((g: any) => [g.question_number, g]) || []),
    [grading]
  );

  const selectedQuestion = useMemo(
    () => questions.find((q) => q.question_number === selectedQuestionId),
    [questions, selectedQuestionId]
  );

  const selectedMapping = useMemo(
    () => selectedQuestionId ? mappingsMap.get(selectedQuestionId) : null,
    [mappingsMap, selectedQuestionId]
  );

  const selectedAnswer = useMemo(
    () => selectedQuestionId ? answersMap.get(selectedQuestionId) : null,
    [answersMap, selectedQuestionId]
  );

  const selectedGrading = useMemo(
    () => selectedQuestionId ? gradingMap.get(selectedQuestionId) : null,
    [gradingMap, selectedQuestionId]
  );

  const selectedVisualRegions = useMemo(
    () => selectedQuestionId ? visualRegions.filter((r) => r.question_number === selectedQuestionId) : [],
    [visualRegions, selectedQuestionId]
  );

  const handleSelectQuestion = useCallback((questionNumber: string) => {
    setSelectedQuestionId(questionNumber);
    if (selectedMapping?.answer_regions && selectedMapping.answer_regions.length > 0) {
      const firstRegion = selectedMapping.answer_regions[0];
      setCurrentPage(firstRegion.page);
    }
  }, [setSelectedQuestionId, selectedMapping, setCurrentPage]);

  return (
    <div className="flex h-full overflow-hidden">
      <Tabs value={viewMode} onValueChange={handleViewModeChange} className="flex h-full flex-col">
        <TabsList className="hidden lg:flex h-10 bg-zinc-50 border-b border-zinc-200 px-4">
          <TabsTrigger value="side-by-side" className="gap-2">
            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect x="3" y="3" width="8" height="18" rx="1" />
              <rect x="13" y="3" width="8" height="18" rx="1" />
            </svg>
            Side by Side
          </TabsTrigger>
          <TabsTrigger value="questions-only" className="gap-2">
            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
              <polyline points="10 9 9 9 8 9" />
            </svg>
            Questions
          </TabsTrigger>
          <TabsTrigger value="answers-only" className="gap-2">
            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect x="3" y="3" width="18" height="18" rx="2" />
              <path d="M3 9h18" />
              <path d="M9 21V9" />
            </svg>
            Answer Sheet
          </TabsTrigger>
        </TabsList>

        <TabsContent value="side-by-side" className="flex-1 flex overflow-hidden">
          <div className="flex h-full overflow-hidden">
            {/* Left Panel - Question List */}
            <div className="w-full lg:w-3/5 xl:w-2/5 border-r border-zinc-200 bg-white flex flex-col min-w-0">
              <div className="flex items-center justify-between border-b border-zinc-200 px-4 py-3 bg-zinc-50/50">
                <h3 className="font-semibold text-zinc-900">Extracted Questions</h3>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    questions.forEach((q) => expandedQuestions.add(q.question_number));
                  }}
                  className="text-xs"
                >
                  Expand All
                </Button>
              </div>
              <ScrollArea className="flex-1 p-3">
                <QuestionList
                  questions={questions}
                  mappingsMap={mappingsMap}
                  answersMap={answersMap}
                  gradingMap={gradingMap}
                  selectedQuestionId={selectedQuestionId}
                  expandedQuestions={expandedQuestions}
                  onSelectQuestion={handleSelectQuestion}
                  onToggleExpansion={toggleQuestionExpansion}
                />
              </ScrollArea>
            </div>

            {/* Right Panel - Answer Sheet Viewer */}
            <div className="flex-1 lg:flex-2 flex flex-col min-w-0">
              <AnswerSheetViewer
                selectedQuestion={selectedQuestion}
                selectedMapping={selectedMapping}
                selectedAnswer={selectedAnswer}
                selectedGrading={selectedGrading}
                selectedVisualRegions={selectedVisualRegions}
                currentPage={currentPage}
                setCurrentPage={setCurrentPage}
                zoom={zoom}
                setZoom={setZoom}
                totalPages={totalPages}
                assessmentId={assessmentId}
              />
            </div>
          </div>
        </TabsContent>

        <TabsContent value="questions-only" className="flex-1 flex flex-col">
          <div className="flex items-center justify-between border-b border-zinc-200 px-4 py-3 bg-zinc-50/50">
            <h3 className="font-semibold text-zinc-900">Extracted Questions</h3>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                questions.forEach((q) => expandedQuestions.add(q.question_number));
              }}
              className="text-xs"
            >
              Expand All
            </Button>
          </div>
          <ScrollArea className="flex-1 p-4">
            <QuestionList
              questions={questions}
              mappingsMap={mappingsMap}
              answersMap={answersMap}
              gradingMap={gradingMap}
              selectedQuestionId={selectedQuestionId}
              expandedQuestions={expandedQuestions}
              onSelectQuestion={handleSelectQuestion}
              onToggleExpansion={toggleQuestionExpansion}
              fullWidth
            />
          </ScrollArea>
        </TabsContent>

        <TabsContent value="answers-only" className="flex-1 flex flex-col">
          <div className="flex items-center justify-between border-b border-zinc-200 px-4 py-3 bg-zinc-50/50">
            <h3 className="font-semibold text-zinc-900">Answer Sheet</h3>
            <span className="text-sm text-zinc-500">Page {currentPage} of {totalPages}</span>
          </div>
          <AnswerSheetViewer
            selectedQuestion={selectedQuestion}
            selectedMapping={selectedMapping}
            selectedAnswer={selectedAnswer}
            selectedGrading={selectedGrading}
            selectedVisualRegions={selectedVisualRegions}
            currentPage={currentPage}
            setCurrentPage={setCurrentPage}
            zoom={zoom}
            setZoom={setZoom}
            totalPages={totalPages}
            fullWidth
            assessmentId={assessmentId}
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}