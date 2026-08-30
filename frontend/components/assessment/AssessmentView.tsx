"use client";

import { useState, useEffect, useMemo } from "react";
import { cn } from "@/lib/utils";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger, DropdownMenuSeparator } from "@/components/ui/dropdown-menu";
import { getAssessment } from "@/lib/api";
import { AssessmentWorkspace } from "./AssessmentWorkspace";
import ProcessingState from "./ProcessingState";
import { ChevronLeft, Layout, LayoutPanelLeft, FileText, Download, Eye, EyeOff, Bell, User, LogOut, ChevronDown, Menu, Search, Filter, X, RotateCcw, Expand } from "lucide-react";

interface AssessmentViewProps {
  assessmentId: string;
}

type ViewMode = "side-by-side" | "questions-only" | "answers-only";

export function AssessmentView({ assessmentId }: AssessmentViewProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<any>(null);
  const [viewMode, setViewMode] = useState<ViewMode>("side-by-side");
  const [selectedQuestionId, setSelectedQuestionId] = useState<string | null>(null);
  const [filterStatus, setFilterStatus] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [showVisualRegions, setShowVisualRegions] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [expandedQuestions, setExpandedQuestions] = useState<Set<string>>(new Set());
  const [currentPage, setCurrentPage] = useState(1);
  const [zoom, setZoom] = useState(1);
  const [totalPages, setTotalPages] = useState(0);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const result = await getAssessment(assessmentId) as any;
        setData(result);
        
        if (result.status === "processing" || result.status === "pending") {
          setProcessing(true);
        } else {
          setProcessing(false);
          if (result.questions?.length > 0 && !selectedQuestionId) {
            setSelectedQuestionId(result.questions[0].question_number);
          }
        }
      } catch (err) {
        setError("Failed to load assessment");
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [assessmentId, selectedQuestionId]);

  const questions = data?.questions || [];
  const answers = data?.answers || [];
  const mappings = data?.mappings || [];
  const visualRegions = data?.visual_regions || [];
  const grading = data?.grading_result;

  const mappingsMap = useMemo(
    () => new Map<string, any>(mappings.map((m: any) => [m.question_number, m])),
    [mappings]
  );

  const answersMap = useMemo(
    () => new Map<string, any>(answers.map((a: any) => [a.question_number, a])),
    [answers]
  );

  const gradingMap = useMemo(
    () => new Map<string, any>(grading?.graded_questions?.map((g: any) => [g.question_number, g]) || []),
    [grading]
  );

  const filteredQuestions = useMemo(() => {
    return questions.filter((q: any) => {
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
  }, [questions, mappingsMap, filterStatus, searchQuery]);

  useEffect(() => {
    if (filteredQuestions.length > 0 && !selectedQuestionId) {
      setSelectedQuestionId(filteredQuestions[0].question_number);
    }
  }, [filteredQuestions, selectedQuestionId]);

  const selectedQuestion = questions.find((q: any) => q.question_number === selectedQuestionId);
  const selectedMapping = selectedQuestionId ? mappingsMap.get(selectedQuestionId) : undefined;
  
  useEffect(() => {
    if (selectedMapping?.answer_regions && selectedMapping.answer_regions.length > 0) {
      const firstRegion = selectedMapping.answer_regions[0];
      setCurrentPage(firstRegion.page);
    }
  }, [selectedMapping]);

  const toggleQuestionExpansion = (questionNumber: string) => {
    setExpandedQuestions((prev) => {
      const next = new Set(prev);
      if (next.has(questionNumber)) {
        next.delete(questionNumber);
      } else {
        next.add(questionNumber);
      }
      return next;
    });
  };

  const totalQuestions = questions.length;
  const mappedCount = mappings.filter((m: any) => m.answer_found).length;
  const notFoundCount = mappings.filter((m: any) => m.status === "ANSWER_NOT_FOUND").length;
  const unmatchedCount = mappings.filter((m: any) => m.status === "ANSWER_UNMATCHED").length;

  if (processing && !data) {
    return <ProcessingState assessmentId={assessmentId} onComplete={() => setProcessing(false)} />;
  }

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-primary-500 border-t-transparent" />
          <p className="text-zinc-600">Loading assessment...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Card className="w-full max-w-md">
          <div className="p-6 text-center">
            <svg className="mx-auto h-12 w-12 text-error-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <h2 className="mt-4 text-xl font-semibold text-zinc-900">Failed to load assessment</h2>
            <p className="mt-2 text-zinc-600">{error}</p>
            <Button className="mt-6" onClick={() => window.location.reload()}>Retry</Button>
          </div>
        </Card>
      </div>
    );
  }

  if (!data) {
    return null;
  }

  return (
    <div className="h-screen flex flex-col bg-zinc-50 overflow-hidden">
      <header className="sticky top-0 z-30 h-14 border-b border-zinc-200 bg-white/80 backdrop-blur-sm">
        <div className="flex h-full items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-4">
            <div className="hidden sm:flex items-center gap-2 border border-zinc-200 rounded-xl px-4 py-2 bg-zinc-50">
              <span className="text-sm text-zinc-500">Exams</span>
              <span className="text-sm font-medium text-zinc-900">/</span>
              <span className="text-sm font-medium text-primary-600">Assessment View</span>
            </div>
            <div>
              <h1 className="text-lg font-semibold text-zinc-900 truncate max-w-[300px]">
                {data?.title || "Assessment"}
              </h1>
              <p className="text-xs text-zinc-500">{data?.subject || "No subject"}</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <div className="hidden sm:flex items-center gap-1 border border-zinc-200 rounded-lg p-1 bg-zinc-50">
              {(["side-by-side", "questions-only", "answers-only"] as ViewMode[]).map((mode) => (
                <button
                  key={mode}
                  onClick={() => setViewMode(mode)}
                  className={cn(
                    "px-3 py-1.5 text-sm font-medium rounded-md transition",
                    viewMode === mode
                      ? "bg-white text-primary-600 shadow-sm"
                      : "text-zinc-600 hover:text-zinc-900"
                  )}
                >
                  {mode === "side-by-side" && <LayoutPanelLeft size={14} className="mr-1" />}
                  {mode === "questions-only" && <FileText size={14} className="mr-1" />}
                  {mode === "answers-only" && <FileText size={14} className="mr-1" />}
                  <span className="hidden sm:inline ml-1 capitalize">{mode.replace("-", " ")}</span>
                </button>
              ))}
            </div>

            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button variant="outline" size="icon" className="h-9 w-9">
                    <Download size={18} />
                  </Button>
                </TooltipTrigger>
                <TooltipContent align="end">
                  <p>Export assessment data</p>
                </TooltipContent>
              </Tooltip>

              <Button
                variant="ghost"
                size="icon"
                className="h-9 w-9"
                onClick={() => setShowVisualRegions(!showVisualRegions)}
              >
                {showVisualRegions ? <Eye size={20} /> : <EyeOff size={20} />}
              </Button>
            </TooltipProvider>

            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="h-9 w-9 rounded-full gap-1">
                  <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary-100 text-primary-600 font-medium text-sm">
                    MR
                  </div>
                  <ChevronDown size={14} />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-48">
                <div className="px-2 py-1.5 border-b border-zinc-200">
                  <p className="text-sm font-medium text-zinc-900">Madhur Rastogi</p>
                  <p className="text-xs text-zinc-500">teacher@dpsbokaro.edu.in</p>
                </div>
                <DropdownMenuSeparator />
                <DropdownMenuItem className="flex items-center gap-2">
                  <User size={14} />
                  Profile
                </DropdownMenuItem>
                <DropdownMenuItem className="flex items-center gap-2">
                  <LogOut size={14} />
                  Sign out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </header>

      <div className="flex-1 overflow-hidden">
        <AssessmentWorkspace
          questions={questions}
          mappings={mappings}
          answers={answers}
          visualRegions={visualRegions}
          grading={grading}
          selectedQuestionId={selectedQuestionId}
          setSelectedQuestionId={setSelectedQuestionId}
          expandedQuestions={expandedQuestions}
          toggleQuestionExpansion={toggleQuestionExpansion}
          currentPage={currentPage}
          setCurrentPage={setCurrentPage}
          zoom={zoom}
          setZoom={setZoom}
          totalPages={totalPages || data?.answer_sheet_pages || 1}
          viewMode={viewMode}
          setViewMode={setViewMode}
          assessmentId={assessmentId}
        />
      </div>
    </div>
  );
}