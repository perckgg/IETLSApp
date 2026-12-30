import type {
  ApiErrorPayload,
  Article,
  ArticleCreateRequest,
  ArticleHighlight,
  ArticleHighlightCreateRequest,
  ArticleHighlightUpdateRequest,
  ArticleListItem,
  ArticleNote,
  ArticleNoteUpsertRequest,
  ArticleProgress,
  ArticleProgressUpsertRequest,
  ArticleURLImportRequest,
  AIModelsResponse,
  AIJobRead,
  AnalyzeArticleResponse,
  AudioVoice,
  ComprehensionQuestionsResponse,
  DictionaryLookupResult,
  DiscoverArticleFilters,
  DiscoveredArticle,
  HealthResponse,
  JsonObject,
  ProfileUpdateRequest,
  ProgressSummary,
  ReviewAnswerResponse,
  ReviewQueueItem,
  ReviewRating,
  TeacherAssignmentItem,
  TeacherClassSummary,
  UserProfile,
  VocabularyCandidate,
  VocabularyCandidateNote,
  VocabularyCandidateNoteUpsertRequest,
  VocabularyListFilters,
  VocabularyRead,
  VocabularySaveRequest,
  VocabularyUpdateRequest,
} from "./types";
import { supabase } from "../supabase";

const DEFAULT_API_BASE_URL = "http://localhost:8000/api";

export class ApiError extends Error {
  status: number;
  payload: unknown;

  constructor(message: string, status: number, payload?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

export class ApiClient {
  private readonly baseUrl: string;

  constructor(baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? DEFAULT_API_BASE_URL) {
    this.baseUrl = baseUrl.replace(/\/$/, "");
  }

  async health(): Promise<HealthResponse> {
    return this.request<HealthResponse>("/health");
  }

  async listArticles(): Promise<ArticleListItem[]> {
    return this.request<ArticleListItem[]>("/articles");
  }

  async listAssignedArticles(): Promise<ArticleListItem[]> {
    return this.request<ArticleListItem[]>("/articles/assigned");
  }

  async createArticle(payload: ArticleCreateRequest): Promise<Article> {
    return this.request<Article>("/articles", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async importArticleUrl(payload: ArticleURLImportRequest): Promise<Article> {
    return this.request<Article>("/articles/import-url", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async importArticlePdf(payload: {
    file: File;
    topic?: string;
    title_override?: string;
  }): Promise<Article> {
    const form = new FormData();
    form.append("file", payload.file);
    if (payload.topic) {
      form.append("topic", payload.topic);
    }
    if (payload.title_override) {
      form.append("title_override", payload.title_override);
    }
    return this.requestMultipart<Article>("/articles/import-pdf", form);
  }

  async discoverArticles(filters: DiscoverArticleFilters = {}): Promise<DiscoveredArticle[]> {
    const params = new URLSearchParams();

    for (const [key, value] of Object.entries(filters)) {
      if (value !== undefined && value !== null && value !== "") {
        params.set(key, String(value));
      }
    }

    return this.request<DiscoveredArticle[]>(`/articles/discover?${params.toString()}`);
  }

  async getArticle(articleId: string): Promise<Article> {
    return this.request<Article>(`/articles/${articleId}`);
  }

  async getArticleProgress(articleId: string): Promise<ArticleProgress> {
    return this.request<ArticleProgress>(`/articles/${articleId}/progress`);
  }

  async saveArticleProgress(
    articleId: string,
    payload: ArticleProgressUpsertRequest,
  ): Promise<ArticleProgress> {
    return this.request<ArticleProgress>(`/articles/${articleId}/progress`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  }

  async deleteArticle(articleId: string): Promise<void> {
    return this.request<void>(`/articles/${articleId}`, {
      method: "DELETE",
    });
  }

  async analyzeArticle(
    articleId: string,
    options: AIRequestOptions & { force?: boolean } = {},
  ): Promise<AnalyzeArticleResponse> {
    const params = new URLSearchParams();

    if (options.force) {
      params.set("force", "true");
    }

    if (options.provider) {
      params.set("provider", options.provider);
    }

    if (options.model) {
      params.set("model", options.model);
    }

    if (options.extraction_mode) {
      params.set("extraction_mode", options.extraction_mode);
    }

    if (options.analysis_mode) {
      params.set("analysis_mode", options.analysis_mode);
    }

    const query = params.toString();
    return this.request<AnalyzeArticleResponse>(
      `/articles/${articleId}/analyze${query ? `?${query}` : ""}`,
      { method: "POST" },
    );
  }

  async getJob(jobId: string): Promise<AIJobRead> {
    return this.request<AIJobRead>(`/articles/jobs/${jobId}`);
  }

  async listVocabularyCandidates(articleId: string): Promise<VocabularyCandidate[]> {
    return this.request<VocabularyCandidate[]>(`/articles/${articleId}/vocabulary-candidates`);
  }

  async getArticleNote(articleId: string): Promise<ArticleNote | null> {
    return this.request<ArticleNote | null>(`/articles/${articleId}/notes`);
  }

  async saveArticleNote(articleId: string, payload: ArticleNoteUpsertRequest): Promise<ArticleNote> {
    return this.request<ArticleNote>(`/articles/${articleId}/notes`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  }

  async listVocabularyCandidateNotes(articleId: string): Promise<VocabularyCandidateNote[]> {
    return this.request<VocabularyCandidateNote[]>(`/articles/${articleId}/vocabulary-notes`);
  }

  async saveVocabularyCandidateNote(
    articleId: string,
    payload: VocabularyCandidateNoteUpsertRequest,
  ): Promise<VocabularyCandidateNote> {
    return this.request<VocabularyCandidateNote>(`/articles/${articleId}/vocabulary-notes`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  }

  async deleteVocabularyCandidateNote(articleId: string, wordOrPhrase: string): Promise<void> {
    return this.request<void>(
      `/articles/${articleId}/vocabulary-notes/${encodeURIComponent(wordOrPhrase)}`,
      { method: "DELETE" },
    );
  }

  async listArticleHighlights(articleId: string): Promise<ArticleHighlight[]> {
    return this.request<ArticleHighlight[]>(`/articles/${articleId}/highlights`);
  }

  async createArticleHighlight(
    articleId: string,
    payload: ArticleHighlightCreateRequest,
  ): Promise<ArticleHighlight> {
    return this.request<ArticleHighlight>(`/articles/${articleId}/highlights`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async updateArticleHighlight(
    articleId: string,
    highlightId: string,
    payload: ArticleHighlightUpdateRequest,
  ): Promise<ArticleHighlight> {
    return this.request<ArticleHighlight>(`/articles/${articleId}/highlights/${highlightId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  }

  async deleteArticleHighlight(articleId: string, highlightId: string): Promise<void> {
    return this.request<void>(`/articles/${articleId}/highlights/${highlightId}`, {
      method: "DELETE",
    });
  }

  async exportArticlePdf(articleId: string): Promise<{ blob: Blob; filename: string }> {
    const headers = await this.getHeaders();
    const response = await fetch(`${this.baseUrl}/articles/${articleId}/export.pdf`, {
      headers,
      cache: "no-store",
    });

    if (!response.ok) {
      throw await buildApiError(response);
    }

    return {
      blob: await response.blob(),
      filename: filenameFromDisposition(response.headers.get("content-disposition")),
    };
  }

  async exportArticleGoogleDrive(articleId: string): Promise<JsonObject> {
    return this.request<JsonObject>(`/articles/${articleId}/export/google-drive`, {
      method: "POST",
    });
  }

  async progressSummary(): Promise<ProgressSummary> {
    return this.request<ProgressSummary>("/progress/summary");
  }

  async aiModels(): Promise<AIModelsResponse> {
    return this.request<AIModelsResponse>("/ai/models");
  }

  async dueReviews(): Promise<ReviewQueueItem[]> {
    return this.request<ReviewQueueItem[]>("/reviews/today");
  }

  async lookupDictionary(word: string): Promise<DictionaryLookupResult> {
    const params = new URLSearchParams({ word });
    return this.request<DictionaryLookupResult>(`/dictionary/lookup?${params.toString()}`);
  }

  async saveVocabulary(payload: VocabularySaveRequest): Promise<VocabularyRead> {
    return this.request<VocabularyRead>("/vocabulary/save", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async listVocabulary(filters: VocabularyListFilters = {}): Promise<VocabularyRead[]> {
    const params = new URLSearchParams();

    for (const [key, value] of Object.entries(filters)) {
      if (value !== undefined && value !== null && value !== "") {
        params.set(key, String(value));
      }
    }

    const query = params.toString();
    return this.request<VocabularyRead[]>(query ? `/vocabulary?${query}` : "/vocabulary");
  }

  async updateVocabulary(
    vocabularyId: string,
    payload: VocabularyUpdateRequest,
  ): Promise<VocabularyRead> {
    return this.request<VocabularyRead>(`/vocabulary/${vocabularyId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  }

  async deleteVocabulary(vocabularyId: string): Promise<void> {
    return this.request<void>(`/vocabulary/${vocabularyId}`, {
      method: "DELETE",
    });
  }

  async answerReview(vocabularyId: string, rating: ReviewRating): Promise<ReviewAnswerResponse> {
    return this.request<ReviewAnswerResponse>(`/reviews/${vocabularyId}/answer`, {
      method: "POST",
      body: JSON.stringify({ rating }),
    });
  }

  async explainSentence(
    payload: { sentence: string; context?: string },
    options: AIRequestOptions = {},
  ): Promise<JsonObject> {
    return this.request<JsonObject>(withAIOptions("/ai/explain-sentence", options), {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async explainVocabulary(
    payload: { text: string; sentence?: string; context?: string },
    options: AIRequestOptions = {},
  ): Promise<JsonObject> {
    return this.request<JsonObject>(withAIOptions("/ai/explain-vocabulary", options), {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async generateExamples(
    payload: { word_or_phrase: string; context?: string },
    options: AIRequestOptions = {},
  ): Promise<JsonObject> {
    return this.request<JsonObject>(withAIOptions("/ai/generate-examples", options), {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async paraphrases(
    payload: { text: string; context?: string },
    options: AIRequestOptions = {},
  ): Promise<JsonObject> {
    return this.request<JsonObject>(withAIOptions("/ai/paraphrases", options), {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async simplifyParagraph(
    payload: { paragraph: string },
    options: AIRequestOptions = {},
  ): Promise<JsonObject> {
    return this.request<JsonObject>(withAIOptions("/ai/simplify-paragraph", options), {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async writingFeedback(
    payload: { task_type: "Task 1" | "Task 2"; prompt_question?: string; essay: string },
    options: AIRequestOptions = {},
  ): Promise<JsonObject> {
    return this.request<JsonObject>(withAIOptions("/ai/writing-feedback", options), {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  private async getHeaders(initHeaders?: HeadersInit): Promise<HeadersInit> {
    const sessionRes = await supabase.auth.getSession();
    const token = sessionRes.data.session?.access_token ?? null;

    const headers: Record<string, string> = {};
    if (initHeaders) {
      if (initHeaders instanceof Headers) {
        initHeaders.forEach((value, key) => {
          headers[key] = value;
        });
      } else if (Array.isArray(initHeaders)) {
        initHeaders.forEach(([key, value]) => {
          headers[key] = value;
        });
      } else {
        Object.assign(headers, initHeaders);
      }
    }

    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    return headers;
  }

  async request<TResponse>(
    path: string,
    init: RequestInit = {},
  ): Promise<TResponse> {
    const headers = await this.getHeaders({
      "Content-Type": "application/json",
      ...(init.headers ?? {}),
    });
    const isStaticGet = (init.method === "GET" || !init.method) &&
      (path.includes("/voices") || path.includes("/models") || path.includes("/health"));
    const response = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers,
      cache: init.cache ?? (isStaticGet ? "default" : "no-store"),
    });

    if (!response.ok) {
      throw await buildApiError(response);
    }

    if (response.status === 204) {
      return undefined as TResponse;
    }

    return response.json() as Promise<TResponse>;
  }

  async requestMultipart<TResponse>(path: string, body: FormData): Promise<TResponse> {
    const headers = await this.getHeaders();
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      body,
      headers,
      cache: "no-store",
    });

    if (!response.ok) {
      throw await buildApiError(response);
    }

    if (response.status === 204) {
      return undefined as TResponse;
    }

    return response.json() as Promise<TResponse>;
  }

  async listAudioVoices(): Promise<AudioVoice[]> {
    return this.request<AudioVoice[]>("/articles/voices");
  }

  getAudioUrl(articleId: string, voice: string, speed: number, token?: string): string {
    const params = new URLSearchParams({ voice, speed: String(speed) });
    if (token) {
      params.set("token", token);
    }
    return `${this.baseUrl}/articles/${articleId}/audio?${params.toString()}`;
  }

  async getArticleSummary(articleId: string): Promise<{
    summary: string | null;
    english_summary?: string | null;
    vietnamese_summary?: string | null;
  }> {
    return this.request<{
      summary: string | null;
      english_summary?: string | null;
      vietnamese_summary?: string | null;
    }>(`/articles/${articleId}/summary`);
  }

  async generateArticleSummary(articleId: string): Promise<{
    summary: string;
    english_summary?: string;
    vietnamese_summary?: string;
  }> {
    return this.request<{
      summary: string;
      english_summary?: string;
      vietnamese_summary?: string;
    }>(`/articles/${articleId}/summary`, {
      method: "POST",
    });
  }

  async listArticleQuestions(articleId: string): Promise<ComprehensionQuestionsResponse> {
    return this.request<ComprehensionQuestionsResponse>(`/articles/${articleId}/questions`);
  }

  async generateArticleQuestions(
    articleId: string,
    options: AIRequestOptions = {},
  ): Promise<ComprehensionQuestionsResponse> {
    const params = new URLSearchParams();
    if (options.provider) {
      params.set("provider", options.provider);
    }
    if (options.model) {
      params.set("model", options.model);
    }
    const query = params.toString();
    return this.request<ComprehensionQuestionsResponse>(
      `/articles/${articleId}/questions${query ? `?${query}` : ""}`,
      { method: "POST" },
    );
  }

  async getProfile(): Promise<UserProfile> {
    return this.request<UserProfile>("/profile");
  }

  async updateProfile(payload: ProfileUpdateRequest): Promise<UserProfile> {
    return this.request<UserProfile>("/profile", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  }

  async getTeacherClassProgress(): Promise<TeacherClassSummary> {
    return this.request<TeacherClassSummary>("/teacher/class-progress");
  }

  async listTeacherAssignments(): Promise<TeacherAssignmentItem[]> {
    return this.request<TeacherAssignmentItem[]>("/teacher/assignments");
  }

  async deleteTeacherAssignment(assignmentId: string): Promise<void> {
    return this.request<void>(`/teacher/assignments/${assignmentId}`, {
      method: "DELETE",
    });
  }

  async assignArticle(
    articleId: string,
    payload: { student_id?: string | null; note?: string | null } = {},
  ): Promise<JsonObject> {
    return this.request<JsonObject>(`/teacher/articles/${articleId}/assign`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  async exportTeacherProgressReportPdf(): Promise<{ blob: Blob; filename: string }> {
    const headers = await this.getHeaders();
    const response = await fetch(`${this.baseUrl}/teacher/progress-report.pdf`, {
      headers,
      cache: "no-store",
    });

    if (!response.ok) {
      throw await buildApiError(response);
    }

    return {
      blob: await response.blob(),
      filename: filenameFromDisposition(response.headers.get("content-disposition")),
    };
  }
}

export const apiClient = new ApiClient();

export interface AIRequestOptions {
  provider?: string;
  model?: string;
  extraction_mode?: "ai_only" | "spacy_hybrid";
  analysis_mode?: "economy" | "standard" | "premium";
}

async function buildApiError(response: Response): Promise<ApiError> {
  const payload = await readErrorPayload(response);
  const message = extractErrorMessage(payload) || `Request failed with status ${response.status}`;
  return new ApiError(message, response.status, payload);
}

async function readErrorPayload(response: Response): Promise<ApiErrorPayload | string | null> {
  const contentType = response.headers.get("content-type") ?? "";

  if (contentType.includes("application/json")) {
    try {
      return (await response.json()) as ApiErrorPayload;
    } catch {
      return null;
    }
  }

  try {
    return await response.text();
  } catch {
    return null;
  }
}

function extractErrorMessage(payload: ApiErrorPayload | string | null): string | null {
  if (!payload) {
    return null;
  }

  if (typeof payload === "string") {
    return payload;
  }

  if (typeof payload.message === "string") {
    return payload.message;
  }

  if (typeof payload.detail === "string") {
    return payload.detail;
  }

  if (Array.isArray(payload.detail)) {
    return payload.detail
      .map((item) => item.msg)
      .filter(Boolean)
      .join("; ");
  }

  return null;
}

function withAIOptions(path: string, options: AIRequestOptions): string {
  const params = new URLSearchParams();

  if (options.provider) {
    params.set("provider", options.provider);
  }

  if (options.model) {
    params.set("model", options.model);
  }

  const query = params.toString();
  return query ? `${path}?${query}` : path;
}

function filenameFromDisposition(disposition: string | null): string {
  if (!disposition) {
    return "ielts-reading-article.pdf";
  }

  const match = disposition.match(/filename="?([^"]+)"?/i);
  return match?.[1] ?? "ielts-reading-article.pdf";
}
