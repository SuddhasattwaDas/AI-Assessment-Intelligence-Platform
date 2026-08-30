"use client";

import React from "react";
import {
  FileText,
  ChevronLeft,
  Search,
  Filter,
  ChevronLeft as ChevronLeftIcon,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

import { ConfidenceBadge, QuestionTypeBadge, StatusBadge } from "./AssessmentBadges";

interface SidebarProps {
  data: any;
  questions: any[];
  mappings: any[];
  mappingsMap: Map<string, any>;
  filteredQuestions: any[];
  selectedQuestionId: string | null;
  setSelectedQuestionId: (id: string) => void;
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
  searchQuery: string;
  setSearchQuery: (query: string) => void;
  filterStatus: string;
  setFilterStatus: (status: string) => void;
  totalQuestions: number;
}

function renderQuestionItem(
  question: any,
  mappingsMap: Map<string, any>,
  selectedQuestionId: string | null,
  setSelectedQuestionId: (id: string) => void
) {
  const mapping = mappingsMap.get(question.question_number);
  const status = mapping?.status || "ANSWER_NOT_FOUND";
  const isSelected = selectedQuestionId === question.question_number;
  const confidence = question.confidence || 0;

  return (
    <button
      key={question.question_number}
      onClick={() => setSelectedQuestionId(question.question_number)}
      className={cn(
        "w-full text-left p-3 rounded-xl transition-all duration-150 cursor-pointer border",
        isSelected
          ? "bg-primary-50 border-primary-200 ring-2 ring-primary-200 shadow-sm"
          : "border-zinc-100 hover:border-primary-300 hover:bg-zinc-50",
        "group"
      )}
    >
      <div className="flex items-start gap-3">
        <div className={cn(
          "flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-xs font-semibold",
          status === "ANSWER_MAPPED" && "bg-green-100 text-green-700",
          status === "ANSWER_NOT_FOUND" && "bg-red-100 text-red-700",
          status === "ANSWER_UNMATCHED" && "bg-yellow-100 text-yellow-700",
          "bg-zinc-100 text-zinc-600"
        )}>
          {question.question_number}
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-zinc-900 truncate group-hover:text-primary-600 transition-colors">
            {question.question_text?.slice(0, 80)}...
          </p>
          <div className="flex items-center gap-2 mt-2 flex-wrap">
            <QuestionTypeBadge type={question.question_type || "UNKNOWN"} />
            <StatusBadge status={status} />
            <ConfidenceBadge confidence={confidence} />
          </div>
        </div>
        {isSelected && (
          <div className="absolute -right-1 top-1/2 -translate-y-1/2 w-1 h-6 bg-primary-500 rounded-r-full" />
        )}
      </div>
    </button>
  );
}

function renderQuestions(
  filteredQuestions: any[],
  mappingsMap: Map<string, any>,
  selectedQuestionId: string | null,
  setSelectedQuestionId: (id: string) => void
) {
  if (filteredQuestions.length === 0) {
    return (
      <div className="py-8 text-center text-zinc-500">
        <FileText className="mx-auto h-10 w-10 text-zinc-300" />
        <p className="mt-2 text-sm">No questions found</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {filteredQuestions.map((question) => renderQuestionItem(question, mappingsMap, selectedQuestionId, setSelectedQuestionId))}
    </div>
  );
}

export function Sidebar({
  data,
  questions,
  mappings,
  mappingsMap,
  filteredQuestions,
  selectedQuestionId,
  setSelectedQuestionId,
  sidebarOpen,
  setSidebarOpen,
  searchQuery,
  setSearchQuery,
  filterStatus,
  setFilterStatus,
  totalQuestions,
}: SidebarProps) {
  const mappedCount = mappings.filter((m) => m.answer_found).length;
  const notFoundCount = mappings.filter((m) => m.status === "ANSWER_NOT_FOUND").length;
  const unmatchedCount = mappings.filter((m) => m.status === "ANSWER_UNMATCHED").length;

  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-40 w-80 lg:w-96 bg-white border-r border-zinc-200 transform transition-transform duration-300 overflow-y-auto",
        sidebarOpen ? "translate-x-0" : "-translate-x-full"
      )}
      style={{ height: "calc(100vh - 3.5rem)" }}
    >
      <div className="flex h-14 items-center justify-between border-b border-zinc-200 px-4">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-100 text-primary-600">
            <FileText size={18} />
          </div>
          <div>
            <h2 className="font-semibold text-zinc-900 text-sm">{data?.title || "Assessment"}</h2>
            <p className="text-xs text-zinc-500">{data?.subject}</p>
          </div>
        </div>
        <Button
          variant="ghost"
          size="icon"
          onClick={() => setSidebarOpen(false)}
          className="lg:hidden"
          aria-label="Close sidebar"
        >
          <ChevronLeftIcon size={20} />
        </Button>
      </div>

      <div className="p-4 border-b border-zinc-200">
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
        <Select value={filterStatus} onValueChange={setFilterStatus}>
          <SelectTrigger className="w-full">
            <SelectValue placeholder="All statuses" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All</SelectItem>
            <SelectItem value="ANSWER_MAPPED">Mapped</SelectItem>
            <SelectItem value="ANSWER_NOT_FOUND">Not Found</SelectItem>
            <SelectItem value="ANSWER_UNMATCHED">Unmatched</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <div className="px-4 py-3 border-b border-zinc-200 bg-zinc-50/50">
        <div className="grid grid-cols-3 gap-2 text-center">
          <div>
            <p className="text-2xl font-bold text-zinc-900">{questions.length}</p>
            <p className="text-xs text-zinc-500">Total</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-green-600">{mappedCount}</p>
            <p className="text-xs text-zinc-500">Mapped</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-red-600">{notFoundCount}</p>
            <p className="text-xs text-zinc-500">Missing</p>
          </div>
        </div>
      </div>

      <ScrollArea className="flex-1 p-3">
        {renderQuestions(filteredQuestions, mappingsMap, selectedQuestionId, setSelectedQuestionId)}
      </ScrollArea>

      <div className="border-t border-zinc-200 p-4">
        <div className="grid grid-cols-3 gap-2 text-center">
          <div>
            <p className="text-2xl font-bold text-green-600">{mappedCount}</p>
            <p className="text-xs text-zinc-500">Mapped</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-red-600">{notFoundCount}</p>
            <p className="text-xs text-zinc-500">Unanswered</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-yellow-600">{unmatchedCount}</p>
            <p className="text-xs text-zinc-500">Unmatched</p>
          </div>
        </div>
      </div>
    </aside>
  );
}