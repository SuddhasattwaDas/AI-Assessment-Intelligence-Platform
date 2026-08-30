"use client";

import { useParams } from "next/navigation";
import { AppShell } from "@/components/layout/AppShell";
import { AssessmentView } from "@/components/assessment/AssessmentView";

export default function AssessmentPage() {
  const params = useParams();
  const assessmentId = params.id as string;

  return (
    <AppShell>
      <AssessmentView assessmentId={assessmentId} />
    </AppShell>
  );
}