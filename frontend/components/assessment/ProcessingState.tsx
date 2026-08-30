"use client";

import { useEffect, useState } from "react";
import { Sparkles, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { getAssessmentStatus } from "@/lib/api";

interface ProcessingStateProps {
  assessmentId: string;
  onComplete: () => void;
}

export default function ProcessingState({
  assessmentId,
  onComplete,
}: ProcessingStateProps) {
  const [stage, setStage] = useState("Extracting questions from question paper...");
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    let interval: NodeJS.Timeout;
    let stageIndex = 0;
    const stages = [
      "Extracting questions from question paper...",
      "Analyzing question structure...",
      "Extracting student answers from answer sheet...",
      "Mapping answers to questions...",
      "Running AI grading and feedback...",
      "Finalizing assessment...",
    ];

    const pollStatus = async () => {
      try {
        const data = await getAssessmentStatus(assessmentId);

        if (data.current_stage) {
          setStage(data.current_stage);
        }

        if (data.progress !== undefined) {
          setProgress(data.progress);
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
          setStage("Processing failed. Please try again.");
        }
      } catch (error) {
        console.error(error);
      }
    };

    pollStatus();

    interval = setInterval(() => {
      pollStatus();
      stageIndex = (stageIndex + 1) % stages.length;
      if (!stage.includes("failed")) {
        setStage(stages[stageIndex]);
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [assessmentId, onComplete]);

  return (
    <main className="flex min-h-screen flex-1 items-center justify-center bg-zinc-50 px-6">
      <div className="flex flex-col items-center gap-6 text-center">
        <div className="relative flex h-32 w-32 items-center justify-center">
          <div className="absolute inset-0 animate-ping rounded-full bg-primary-100 opacity-40" />
          <div className="absolute inset-0 animate-ping rounded-full bg-primary-100 opacity-20" style={{ animationDelay: "1s" }} />
          
          <div className="relative flex h-24 w-24 items-center justify-center rounded-full bg-white shadow-lg">
            <Sparkles size={48} className="text-primary-500" />
          </div>
        </div>

        <div className="max-w-md">
          <h2 className="text-3xl font-semibold text-zinc-900">Extracting&hellip;</h2>
          <p className="mt-3 text-base text-zinc-500">{stage}</p>
          <p className="mt-2 text-sm text-zinc-400">This may take a while</p>
          
          <div className="mt-6 w-full max-w-xs mx-auto">
            <div className="h-2 bg-zinc-200 rounded-full overflow-hidden">
              <div
                className="h-full bg-primary-500 rounded-full transition-all duration-500 ease-out"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}