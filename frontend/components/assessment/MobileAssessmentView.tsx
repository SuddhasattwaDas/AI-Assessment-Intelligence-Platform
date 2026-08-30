"use client";

import { useState, useEffect, useMemo, useCallback } from "react";
import { cn } from "@/lib/utils";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ChevronLeft, FileText, Layout, LayoutPanelLeft, Search, X, Minus, Plus, ChevronLeft as ChevronLeftIcon, ChevronRight, RotateCcw } from "lucide-react";
import { QuestionList } from "./QuestionList";
import { AnswerSheetViewer } from "./AnswerSheetViewer";
import { VisualRegionOverlay } from "./VisualRegionOverlay";
import { Question, Mapping, VisualRegion } from "@/types/assessment";

interface MobileAssessmentViewProps {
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
  onBack: () => void;
  assessmentId?: string;
}

export function MobileAssessmentView({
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
  onBack,
  assessmentId,
}: MobileAssessmentViewProps) {
  const [activeTab, setActiveTab] = useState<"questions" | "answers">("questions");
  const handleTabChange = useCallback((value: string) => {
    setActiveTab(value as "questions" | "answers");
  }, []);
  const [filterStatus, setFilterStatus] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");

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

  const filteredQuestions = questions.filter((q) => {
    const mapping = mappingsMap.get(q.question_number);
    const status = mapping?.status || "ANSWER_NOT_FOUND";

    if (filterStatus !== "all" && status !== filterStatus) return false;

    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      const matchesNumber = q.question_number.toLowerCase().includes(query);
      const matchesText = q.question_text?.toLowerCase().includes(query);
      return matchesNumber || matchesText;
    }

    return true;
  });

  const selectedQuestion = questions.find((q) => q.question_number === selectedQuestionId);
  const selectedMapping = selectedQuestionId ? mappingsMap.get(selectedQuestionId) : undefined;
  const selectedAnswer = selectedQuestionId ? answersMap.get(selectedQuestionId) : undefined;
  const selectedGrading = selectedQuestionId ? gradingMap.get(selectedQuestionId) : undefined;
  const selectedVisualRegions = selectedQuestionId 
    ? visualRegions.filter((r) => r.question_number === selectedQuestionId)
    : [];

  useEffect(() => {
    if (selectedMapping?.answer_regions && selectedMapping.answer_regions.length > 0) {
      const firstRegion = selectedMapping.answer_regions[0];
      setCurrentPage(firstRegion.page);
    }
  }, [selectedMapping, setCurrentPage]);

  const handleSelectQuestion = (questionNumber: string) => {
    setSelectedQuestionId(questionNumber);
    setActiveTab("answers");
  };

  const handleZoomIn = () => setZoom((prev) => Math.min(prev + 0.25, 3));
  const handleZoomOut = () => setZoom((prev) => Math.max(prev - 0.25, 0.5));
  const handleZoomReset = () => setZoom(1);
  const handlePrevPage = () => setCurrentPage((prev) => Math.max(prev - 1, 1));
  const handleNextPage = () => setCurrentPage((prev) => Math.min(prev + 1, totalPages));

  return (
    <div className="flex h-screen bg-zinc-50 flex-col lg:hidden">
      {/* Mobile Header */}
      <header className="sticky top-0 z-30 h-14 border-b border-zinc-200 bg-white/80 backdrop-blur-sm">
        <div className="flex h-full items-center justify-between px-4">
          <Button variant="ghost" size="icon" onClick={onBack} className="h-10 w-10">
            <ChevronLeft size={20} />
          </Button>
          
          <div className="flex-1 text-center">
            <h1 className="text-base font-semibold text-zinc-900 truncate">Assessment</h1>
          </div>

          <div className="w-10" />
        </div>
      </header>

      {/* Tab Navigation */}
      <Tabs value={activeTab} onValueChange={handleTabChange} className="w-full flex-1 flex flex-col">
        <div className="sticky top-14 z-20 bg-white border-b border-zinc-200">
          <TabsList className="grid w-full grid-cols-2 bg-zinc-50">
            <TabsTrigger value="questions" className="py-3 text-sm font-medium">
              <FileText className="mr-1 h-4 w-4" />
              Questions
            </TabsTrigger>
            <TabsTrigger value="answers" className="py-3 text-sm font-medium">
              <Layout className="mr-1 h-4 w-4" />
              Answer Sheet
            </TabsTrigger>
          </TabsList>
        </div>

        <div className="flex-1 overflow-hidden">
          {/* Questions Tab */}
          <TabsContent value="questions" className="flex-1 flex flex-col">
          <div className="p-3 border-b border-zinc-200 bg-zinc-50/50">
            <div className="relative mb-3">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-400" />
              <input
                type="text"
                placeholder="Search questions..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-3 py-2 text-sm border border-zinc-300 rounded-xl bg-white focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20"
              />
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-zinc-600">
                {filteredQuestions.length} / {questions.length} questions
              </span>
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
              fullWidth
            />
          </ScrollArea>
        </TabsContent>

        {/* Answers Tab */}
        <TabsContent value="answers" className="flex-1 flex flex-col">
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
        </div>
      </Tabs>
    </div>
  );
}