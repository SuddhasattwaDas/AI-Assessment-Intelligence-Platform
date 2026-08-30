import { create } from "zustand";
import { persist } from "zustand/middleware";
import { Question, Mapping, ExtractedAnswer, AssessmentStructure, GradingResult, VisualRegion } from "@/types/assessment";

interface AssessmentState {
  // Current assessment
  currentAssessmentId: string | null;
  structure: AssessmentStructure | null;
  questions: any[];
  answers: any[];
  mappings: any[];
  visualRegions: any[];
  grading: any;

  // UI State
  selectedQuestionId: string | null;
  filterStatus: "all" | "mapped" | "unanswered" | "unmatched";
  viewMode: "side-by-side" | "questions-only" | "answers-only";
  sidebarOpen: boolean;
  searchQuery: string;

  // Actions
  setAssessment: (id: string, data: any) => void;
  clearAssessment: () => void;
  setSelectedQuestion: (id: string | null) => void;
  setFilterStatus: (status: "all" | "mapped" | "unanswered" | "unmatched") => void;
  setViewMode: (mode: "side-by-side" | "questions-only" | "answers-only") => void;
  setSidebarOpen: (open: boolean) => void;
  setSearchQuery: (query: string) => void;
  updateMapping: (questionNumber: string, updates: Partial<any>) => void;
}

export const useAssessmentStore = create<AssessmentState>()(
  persist(
    (set, get) => ({
      // Initial state
      currentAssessmentId: null,
      structure: null,
      questions: [],
      answers: [],
      mappings: [],
      visualRegions: [],
      grading: null,

      selectedQuestionId: null,
      filterStatus: "all",
      viewMode: "side-by-side",
      sidebarOpen: true,
      searchQuery: "",

      setAssessment: (id, data) =>
        set({
          currentAssessmentId: id,
          structure: data.structure,
          questions: data.questions || [],
          answers: data.answers || [],
          mappings: data.mappings || [],
          visualRegions: data.visual_regions || [],
          grading: data.grading_result,
          selectedQuestionId: data.questions?.[0]?.question_number || null,
          filterStatus: "all",
          viewMode: "side-by-side",
          searchQuery: "",
        }),

      clearAssessment: () =>
        set({
          currentAssessmentId: null,
          structure: null,
          questions: [],
          answers: [],
          mappings: [],
          visualRegions: [],
          grading: null,
          selectedQuestionId: null,
          filterStatus: "all",
          viewMode: "side-by-side",
          sidebarOpen: true,
          searchQuery: "",
        }),

      setSelectedQuestion: (id) => set({ selectedQuestionId: id }),
      setFilterStatus: (status) => set({ filterStatus: status }),
      setViewMode: (mode) => set({ viewMode: mode }),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      setSearchQuery: (query) => set({ searchQuery: query }),

      updateMapping: (questionNumber, updates) =>
        set((state) => ({
          mappings: state.mappings.map((m) =>
            m.question_number === questionNumber ? { ...m, ...updates } : m
          ),
        })),
    }),
    {
      name: "veda-ai-assessment",
      partialize: (state) => ({
        // Only persist UI preferences, not assessment data
        viewMode: state.viewMode,
        sidebarOpen: state.sidebarOpen,
      }),
    }
  )
);

// Selectors for derived state
export const useFilteredQuestions = () => {
  const { questions, mappings, filterStatus, searchQuery } = useAssessmentStore();
  return questions.filter((q) => {
    const mapping = mappings.find((m) => m.question_number === q.question_number);
    const status = mapping?.status || "unanswered";

    if (filterStatus !== "all" && status !== filterStatus) return false;

    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      const matchesNumber = q.question_number.toLowerCase().includes(query);
      const matchesText = q.question_text?.toLowerCase().includes(query);
      return matchesNumber || matchesText;
    }

    return true;
  });
};

export const useStatusCounts = () => {
  const { questions, mappings } = useAssessmentStore();
  return {
    all: questions.length,
    mapped: questions.filter((q) => mappings.find((m) => m.question_number === q.question_number)?.status === "mapped").length,
    unanswered: questions.filter((q) => mappings.find((m) => m.question_number === q.question_number)?.status === "unanswered").length,
    unmatched: questions.filter((q) => mappings.find((m) => m.question_number === q.question_number)?.status === "unmatched").length,
  };
};