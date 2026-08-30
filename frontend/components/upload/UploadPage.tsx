"use client";

import { useState, useCallback } from "react";
import { ArrowRight, Upload, FileText, Loader2, CheckCircle2, X, Image } from "lucide-react";
import { useDropzone } from "react-dropzone";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { toast } from "react-hot-toast";
import { createAssessment, processAssessment } from "@/lib/api";
import { useRouter } from "next/navigation";

interface FileWithPreview extends File {
  preview?: string;
}

export default function UploadPage() {
  const router = useRouter();
  const [questionPaper, setQuestionPaper] = useState<FileWithPreview | null>(null);
  const [answerSheet, setAnswerSheet] = useState<FileWithPreview | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingStage, setProcessingStage] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const onDropQuestionPaper = useDropzone({
    accept: {
      "application/pdf": [".pdf"],
      "image/*": [".jpg", ".jpeg", ".png", ".webp"],
    },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024,
    onDrop: (acceptedFiles) => {
      const file = acceptedFiles[0];
      const fileWithPreview = Object.assign(file, { preview: URL.createObjectURL(file) }) as FileWithPreview;
      setQuestionPaper(fileWithPreview);
    },
    onDropRejected: (fileRejections) => {
      toast.error(fileRejections[0]?.errors[0]?.message || "Invalid file type");
    },
  });

  const onDropAnswerSheet = useDropzone({
    accept: {
      "application/pdf": [".pdf"],
      "image/*": [".jpg", ".jpeg", ".png", ".webp"],
    },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024,
    onDrop: (acceptedFiles) => {
      const file = acceptedFiles[0];
      const fileWithPreview = Object.assign(file, { preview: URL.createObjectURL(file) }) as FileWithPreview;
      setAnswerSheet(fileWithPreview);
    },
    onDropRejected: (fileRejections) => {
      toast.error(fileRejections[0]?.errors[0]?.message || "Invalid file type");
    },
  });

  const handleStartMapping = useCallback(async () => {
    if (!questionPaper || !answerSheet) return;

    try {
      setError(null);
      setIsProcessing(true);
      setProcessingStage("Creating assessment...");

      const assessment = await createAssessment(questionPaper, answerSheet);
      const assessmentId = assessment.assessment_id;

      setProcessingStage("Processing assessment...");
      await processAssessment(assessmentId);

      toast.success("Assessment created successfully!");
      router.push(`/assessment/${assessmentId}`);
    } catch (err) {
      console.error("Error details:", err);
      if (err instanceof Error) {
        console.error("Error message:", err.message);
        console.error("Error stack:", err.stack);
      }
      if (err && typeof err === 'object' && 'status' in err) {
        console.error("API Error status:", (err as any).status);
        console.error("API Error data:", (err as any).data);
      }
      setError("Something went wrong while uploading the assessment.");
      toast.error("Something went wrong while uploading the assessment.");
    } finally {
      setIsProcessing(false);
      setProcessingStage("");
    }
  }, [questionPaper, answerSheet, router]);

  const renderFileCard = useCallback(({
    title,
    highlight,
    file,
    onRemove,
    dropzone,
    icon: Icon,
  }: {
    title: string;
    highlight: string;
    file: FileWithPreview | null;
    onRemove: () => void;
    dropzone: ReturnType<typeof useDropzone>;
    icon: React.ComponentType<any>;
  }) => {
    const { getRootProps, getInputProps, isDragActive } = dropzone;

    if (!file) {
      return (
        <div
          {...getRootProps()}
          className={cn(
            "relative flex h-[200px] w-full flex-col items-center justify-center rounded-2xl border-2 border-dashed transition-all duration-200",
            isDragActive
              ? "border-primary-500 bg-primary-50"
              : "border-zinc-300 hover:border-primary-400 hover:bg-primary-50/50"
          )}
        >
          <input {...getInputProps()} />
          <div className="flex flex-col items-center justify-center h-full w-full p-8 text-center">
            <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-zinc-100">
              <Upload size={28} className="text-zinc-500" />
            </div>
            <p className="text-base text-zinc-600">
              Upload{" "}
              <span className="font-semibold text-primary-600">{highlight}</span>
            </p>
            <p className="mt-2 text-sm text-zinc-400">Max 10MB • PDF or Image</p>
          </div>
        </div>
      );
    }

    return (
      <div className="relative">
        <div className="flex h-[200px] items-center justify-center rounded-2xl border-2 border-dashed border-zinc-300 bg-white p-6">
          <div className="relative flex w-full items-center gap-4 rounded-xl bg-zinc-50 p-5">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl bg-red-50 text-red-500">
              <FileText size={28} />
            </div>
            <div className="min-w-0 flex-1 text-left">
              <p className="truncate text-base font-medium text-zinc-900">{file.name}</p>
              <p className="mt-1 text-sm text-zinc-400">
                {(file.size / 1024 / 1024).toFixed(1)} MB
              </p>
            </div>
            <button
              onClick={onRemove}
              className="absolute top-2 right-2 flex h-8 w-8 items-center justify-center rounded-full bg-zinc-800 text-white hover:bg-zinc-900 transition-colors"
              aria-label="Remove file"
            >
              <X size={16} />
            </button>
          </div>
        </div>
      </div>
    );
  }, []);

  const canStart = questionPaper && answerSheet && !isProcessing;

  return (
    <main className="flex min-h-screen flex-1 flex-col items-center justify-center bg-zinc-50 px-6 py-12">
      <div className="w-full max-w-[800px]">
        {/* Veda AI Logo */}
        <div className="text-center mb-8">
          <img src="/img/VedaAI_Logo.png" alt="Veda AI" className="mx-auto h-14 w-auto" />
        </div>

        {/* Heading */}
        <div className="text-center mb-4">
          <h1 className="text-4xl font-semibold tracking-tight text-zinc-900">
            Upload{" "}
            <span className="text-primary-600">
              Question Paper & Answer Sheets
            </span>
          </h1>
          <p className="mt-3 text-base text-zinc-500">
            Upload both files to get started
          </p>
        </div>

        {/* Teacher Avatar */}
        <div className="mx-auto mt-8 flex h-28 w-28 items-center justify-center rounded-full bg-primary-100 ring-8 ring-primary-50/50 overflow-hidden">
          <img src="/img/vedaAI_Teacher.webp" alt="Teacher Avatar" className="h-full w-full object-cover" />
        </div>

        {/* Upload cards */}
        <div className="mt-12 grid grid-cols-2 gap-6">
          <div className="relative">
            {renderFileCard({
              title: "Question Paper",
              highlight: "Question Paper",
              file: questionPaper,
              onRemove: () => setQuestionPaper(null),
              dropzone: onDropQuestionPaper,
              icon: FileText,
            })}
          </div>

          <div className="relative">
            {renderFileCard({
              title: "Answer Sheet",
              highlight: "Answer Sheet",
              file: answerSheet,
              onRemove: () => setAnswerSheet(null),
              dropzone: onDropAnswerSheet,
              icon: FileText,
            })}
          </div>
        </div>

        {/* Error */}
        {error && (
          <div className="mt-6 rounded-xl bg-error-50 p-4 text-center text-sm text-error-700">
            {error}
          </div>
        )}

        {/* Start Mapping */}
        <div className="mt-10 flex flex-col items-center">
          <Button
            onClick={handleStartMapping}
            disabled={!canStart}
            className="w-full max-w-md"
            size="lg"
          >
            {isProcessing ? (
              <>
                <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                {processingStage || "Processing..."}
              </>
            ) : (
              <>
                <CheckCircle2 className="mr-2 h-5 w-5" />
                Start Mapping
              </>
            )}
            {!isProcessing && <ArrowRight className="ml-1 h-5 w-5" />}
          </Button>

          <p className="mt-5 text-sm text-zinc-400 text-center max-w-md">
            Once both files are uploaded, you&apos;ll be able to map answers with questions
          </p>
        </div>
      </div>
    </main>
  );
}