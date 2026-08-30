"use client";

import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";

import { getAssessmentStatus } from "@/lib/api";

interface ProcessingStateProps {
  assessmentId: string;
  onComplete: () => void;
}

export default function ProcessingState({
  assessmentId,
  onComplete,
}: ProcessingStateProps) {
  const [stage, setStage] =
    useState("Extracting assessment...");

  useEffect(() => {
    let interval: NodeJS.Timeout;

    const pollStatus = async () => {
      try {
        const data =
          await getAssessmentStatus(assessmentId);

        if (data.current_stage) {
          setStage(data.current_stage);
        }

        if (
          data.status === "completed" ||
          data.status === "complete"
        ) {
          clearInterval(interval);
          onComplete();
        }

        if (data.status === "failed") {
          clearInterval(interval);
          setStage("Processing failed");
        }
      } catch (error) {
        console.error(error);
      }
    };

    pollStatus();

    interval = setInterval(
      pollStatus,
      2000
    );

    return () => clearInterval(interval);
  }, [assessmentId, onComplete]);

  return (
    <main className="flex min-h-full flex-1 items-center justify-center bg-[#fafafa]">
      <div className="flex flex-col items-center">
        <div className="relative flex h-28 w-28 items-center justify-center">
          <div className="absolute inset-0 animate-ping rounded-full bg-orange-100 opacity-40" />

          <div className="relative flex h-20 w-20 items-center justify-center rounded-full bg-white shadow-lg">
            <Sparkles
              size={40}
              className="text-orange-500"
            />
          </div>
        </div>

        <h2 className="mt-8 text-2xl font-semibold text-zinc-800">
          Extracting...
        </h2>

        <p className="mt-2 text-sm text-gray-500">
          {stage}
        </p>

        <p className="mt-1 text-xs text-gray-400">
          This may take a while
        </p>
      </div>
    </main>
  );
}