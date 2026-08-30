export interface BoundingBox {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
  page_width?: number;
  page_height?: number;
}

export interface QuestionOption {
  label: string;
  text: string;
  is_correct?: boolean;
  confidence?: number;
  bbox?: BoundingBox;
}

export interface SubQuestion {
  sub_id?: string;
  question_number: string;
  question_text: string;
  question_type: QuestionType;
  marks?: number;
  options?: QuestionOption[];
  confidence?: number;
  source_pages?: number[];
  bbox?: BoundingBox;
  parent_question_id?: string;
}

export interface AlternativeQuestion {
  alt_id?: string;
  question_number: string;
  question_text: string;
  question_type: QuestionType;
  marks?: number;
  options?: QuestionOption[];
  condition?: string;
  confidence?: number;
  source_pages?: number[];
  bbox?: BoundingBox;
}

export type QuestionType =
  | "MCQ"
  | "MULTIPLE_SELECT"
  | "TRUE_FALSE"
  | "ASSERTION_REASON"
  | "SHORT_ANSWER"
  | "LONG_ANSWER"
  | "CASE_BASED"
  | "DIAGRAM_BASED"
  | "NUMERICAL"
  | "FILL_IN_BLANK"
  | "MATCH_FOLLOWING"
  | "SUB_QUESTION"
  | "INTERNAL_CHOICE"
  | "UNKNOWN";

export interface VisualReference {
  element_id: string;
  element_type: string;
  description: string;
  page_number: number;
  bbox?: BoundingBox;
  image_path?: string;
}

export interface SharedContext {
  context_id: string;
  text: string;
  context_type: string;
  source_pages: number[];
  bbox?: BoundingBox;
  associated_question_ids: string[];
}

export interface Question {
  question_id: string;
  question_number: string;
  display_number: string;
  question_text: string;
  question_type: QuestionType;
  marks?: number;
  section?: string;
  section_order: number;
  options: QuestionOption[];
  sub_questions: SubQuestion[];
  alternatives: AlternativeQuestion[];
  shared_context_id?: string;
  visual_references: VisualReference[];
  confidence: number;
  boundary_confidence: number;
  structural_confidence: number;
  ai_validation_confidence: number;
  confidence_level: "high" | "medium" | "low" | "review";
  source_pages: number[];
  bbox?: BoundingBox;
  extraction_method: string;
  validation_notes?: string[];
  metadata?: Record<string, unknown>;
}

export interface AnswerRegion {
  question_number: string;
  page: number;
  bbox: {
    x0: number;
    y0: number;
    x1: number;
    y1: number;
    page_width?: number;
    page_height?: number;
  };
  text_preview: string;
}

export interface ExtractedAnswer {
  question_number: string;
  text: string;
  confidence: number;
  answer_regions: AnswerRegion[];
  source_pages: number[];
  spans_pages: boolean;
  engine?: string;
}

export type MappingStatus =
  | "ANSWER_MAPPED"
  | "ANSWER_NOT_FOUND"
  | "ANSWER_UNMATCHED"
  | "ANSWER_MULTI_PAGE";

export interface Mapping {
  question_number: string;
  question_text: string;
  question_type: string;
  marks?: number;
  student_answer?: string;
  answer_found: boolean;
  confidence: number;
  status: "ANSWER_MAPPED" | "ANSWER_NOT_FOUND" | "ANSWER_UNMATCHED" | "ANSWER_MULTI_PAGE";
  answer_regions: AnswerRegion[];
  source_pages: number[];
  spans_pages: boolean;
}

export interface GradedQuestion {
  question_number: string;
  question_text: string;
  question_type: string;
  marks: number;
  student_answer: string;
  expected_answer?: string;
  is_correct?: boolean;
  score: number;
  max_score: number;
  percentage: number;
  feedback: string;
  key_concepts: string[];
  confidence: number;
}

export interface GradingSummary {
  overall_percentage: number;
  grade: string;
  correct_count: number;
  partially_correct_count: number;
  incorrect_count: number;
  total_questions: number;
  by_question_type: Record<string, {
    questions: number;
    earned: number;
    max: number;
    percentage: number;
  }>;
  strengths: string[];
  areas_for_improvement: string[];
}

export interface GradingResult {
  assessment_id: string;
  total_questions: number;
  total_score: number;
  max_score: number;
  percentage: number;
  graded_questions: GradedQuestion[];
  summary: {
    overall_percentage: number;
    grade: string;
    correct_count: number;
    partially_correct_count: number;
    incorrect_count: number;
    total_questions: number;
    by_question_type: Record<string, any>;
    strengths: string[];
    areas_for_improvement: string[];
  };
}

export interface AssessmentStructure {
  assessment_id: string;
  title?: string;
  subject?: string;
  instructions: string[];
  sections: Array<{ name: string; page: number }>;
  questions: Question[];
  shared_contexts: any[];
  visual_elements: any[];
  total_questions: number;
  total_marks: number;
  avg_confidence: number;
  low_confidence_count: number;
  review_required_count: number;
  extraction_metadata: Record<string, any>;
}

export interface VisualRegion {
  question_number: string;
  page: number;
  bbox: {
    x0: number;
    y0: number;
    x1: number;
    y1: number;
    page_width?: number;
    page_height?: number;
  };
  text_preview: string;
}

export interface AssessmentDetail {
  assessment_id: string;
  title: string;
  subject: string;
  structure: {
    assessment_id: string;
    title: string;
    subject: string;
    questions: any[];
  };
  questions: any[];
  answers: any[];
  mappings: any[];
  visual_regions: VisualRegion[];
  grading_result: any;
}