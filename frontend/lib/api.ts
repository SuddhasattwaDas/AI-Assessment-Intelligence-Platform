const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8002";

class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public data?: unknown
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorData: unknown;
    try {
      errorData = await response.json();
    } catch {
      errorData = await response.text();
    }
    throw new ApiError(
      errorData instanceof Error ? errorData.message : "Request failed",
      response.status,
      errorData
    );
  }
  return response.json();
}

export async function createAssessment(
  questionPaper: File,
  answerSheet: File,
  title?: string,
  subject?: string
) {
  const formData = new FormData();
  formData.append("question_paper", questionPaper);
  formData.append("answer_sheet", answerSheet);
  if (title) formData.append("title", title);
  if (subject) formData.append("subject", subject);

  const response = await fetch(`${API_BASE_URL}/api/v1/assessments`, {
    method: "POST",
    body: formData,
  });

  return handleResponse<{ assessment_id: string; status: string }>(response);
}

export async function processAssessment(
  assessmentId: string,
  autoGrade = false
) {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/assessments/${assessmentId}/process`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ auto_grade: autoGrade }),
    }
  );

  return handleResponse(response);
}

export async function getAssessment(assessmentId: string) {
  const response = await fetch(`${API_BASE_URL}/api/v1/assessments/${assessmentId}`);
  return handleResponse(response);
}

export async function getAssessmentStatus(assessmentId: string): Promise<{
  assessment_id: string;
  job_id?: string;
  status: string;
  progress: number;
  current_stage?: string;
  error_message?: string;
}> {
  const response = await fetch(`${API_BASE_URL}/api/v1/assessments/${assessmentId}/status`);
  return handleResponse(response);
}

export async function getQuestions(assessmentId: string) {
  const response = await fetch(`${API_BASE_URL}/api/v1/assessments/${assessmentId}/questions`);
  return handleResponse(response);
}

export async function getAnswers(assessmentId: string) {
  const response = await fetch(`${API_BASE_URL}/api/v1/assessments/${assessmentId}/answers`);
  return handleResponse(response);
}

export async function getMappings(assessmentId: string) {
  const response = await fetch(`${API_BASE_URL}/api/v1/assessments/${assessmentId}/mappings`);
  return handleResponse(response);
}

export async function getVisualRegions(assessmentId: string) {
  const response = await fetch(`${API_BASE_URL}/api/v1/assessments/${assessmentId}/visual-regions`);
  return handleResponse(response);
}

export async function getGrading(assessmentId: string) {
  const response = await fetch(`${API_BASE_URL}/api/v1/assessments/${assessmentId}/grade`);
  return handleResponse(response);
}

export async function getAssessmentDetail(assessmentId: string) {
  const response = await fetch(`${API_BASE_URL}/api/v1/assessments/${assessmentId}`);
  return handleResponse(response);
}

export async function retryJob(jobId: string) {
  const response = await fetch(`${API_BASE_URL}/api/v1/jobs/${jobId}/retry`, {
    method: "POST",
  });
  return handleResponse(response);
}

export async function listJobs(params?: { status?: string; limit?: number; offset?: number }) {
  const searchParams = new URLSearchParams();
  if (params?.status) searchParams.set("status", params.status);
  if (params?.limit) searchParams.set("limit", params.limit.toString());
  if (params?.offset) searchParams.set("offset", params.offset.toString());

  const response = await fetch(`${API_BASE_URL}/api/v1/jobs?${searchParams.toString()}`);
  return handleResponse(response);
}

export async function getJobStats() {
  const response = await fetch(`${API_BASE_URL}/api/v1/jobs/stats/overview`);
  return handleResponse(response);
}

export { ApiError };