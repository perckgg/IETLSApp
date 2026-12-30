export interface Article {
  id: string;
  title: string;
  content: string;
  topic: string | null;
  source_url?: string | null;
  source_name?: string | null;
  image_url?: string | null;
  thumbnail_url?: string | null;
  hero_image_url?: string | null;
  level_label?: string | null;
  estimated_ielts_band?: number | null;
  word_count?: number | null;
  reading_time_minutes?: number | null;
  created_at: string | null;
  updated_at?: string | null;
  pdf_base64?: string | null;
  pdf_filename?: string | null;
}

export interface ArticleListItem {
  id: string;
  title: string;
  topic: string | null;
  created_at: string | null;
  source_url?: string | null;
  source_name?: string | null;
  level_label?: string | null;
  estimated_ielts_band?: number | null;
  word_count?: number | null;
  reading_time_minutes?: number | null;
  candidate_count?: number;
}

export interface VocabularyCandidate {
  id?: string | null;
  article_id?: string | null;
  word_or_phrase: string;
  lemma?: string | null;
  part_of_speech?: string | null;
  cefr_level?: string | null;
  item_type?: string | null;
  priority_score: number;
  reason?: string | null;
  ielts_topic?: string | null;
  simple_explanation?: string | null;
  original_sentence?: string | null;
  paragraph_index?: number | null;
  collocations?: string[] | null;
  example_sentences?: string[] | null;
  paraphrases?: string[] | null;
  created_at?: string | null;
}

export interface ArticleNote {
  id: string;
  user_id: string;
  article_id: string;
  content: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface ArticleNoteUpsertRequest {
  content: string;
}

export interface VocabularyCandidateNote {
  id: string;
  user_id: string;
  article_id: string;
  candidate_id?: string | null;
  word_or_phrase: string;
  note: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface VocabularyCandidateNoteUpsertRequest {
  candidate_id?: string | null;
  word_or_phrase: string;
  note: string;
}

export interface ArticleHighlight {
  id: string;
  user_id: string;
  article_id: string;
  start_offset: number;
  end_offset: number;
  selected_text: string;
  color: string;
  note: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface ArticleHighlightCreateRequest {
  start_offset: number;
  end_offset: number;
  selected_text: string;
  color?: string;
  note?: string;
}

export interface ArticleHighlightUpdateRequest {
  color?: string;
  note?: string;
}

export interface HealthResponse {
  status: string;
  app: string;
}

export interface TopicCount {
  topic: string;
  count: number;
}

export interface DailyActivityCount {
  date: string;
  reviews_count: number;
}

export interface VocabStatusBreakdown {
  new: number;
  learning: number;
  mastered: number;
}

export interface ProgressSummary {
  articles_count: number;
  saved_words_count: number;
  review_due_count: number;
  mastered_words_count: number;
  streak: number;
  topics: TopicCount[];
  completed_articles_count?: number;
  vocab_breakdown?: VocabStatusBreakdown;
  recent_activity?: DailyActivityCount[];
}

export interface ArticleProgress {
  id?: string | null;
  user_id?: string | null;
  article_id: string;
  progress_percent: number;
  time_spent_seconds: number;
  completed: boolean;
  last_read_at?: string | null;
}

export interface ArticleProgressUpsertRequest {
  progress_percent: number;
  time_spent_seconds?: number;
  completed?: boolean | null;
}

export interface VocabularyRead {
  id: string;
  user_id: string | null;
  source_article_id: string | null;
  word_or_phrase: string;
  lemma: string | null;
  part_of_speech: string | null;
  definition_en: string | null;
  definition_vi: string | null;
  saved_sentence: string | null;
  personal_note: string | null;
  ielts_topic: string | null;
  difficulty: number;
  status: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface VocabularySaveRequest {
  word_or_phrase: string;
  lemma?: string | null;
  part_of_speech?: string | null;
  definition_en?: string | null;
  definition_vi?: string | null;
  saved_sentence?: string | null;
  source_article_id?: string | null;
  ielts_topic?: string | null;
  personal_note?: string | null;
  difficulty?: number;
}

export interface VocabularyUpdateRequest {
  status?: string;
  personal_note?: string | null;
  difficulty?: number;
  definition_en?: string | null;
  definition_vi?: string | null;
  saved_sentence?: string | null;
  ielts_topic?: string | null;
}

export interface VocabularyListFilters {
  search?: string;
  topic?: string;
  status_filter?: string;
  difficulty?: number;
  source_article_id?: string;
}

export interface DictionarySense {
  definition_en: string;
  example_en: string | null;
  synonyms: string[];
  antonyms: string[];
}

export interface DictionaryLookupResult {
  word: string;
  lemma: string;
  part_of_speech: string | null;
  phonetic: string | null;
  audio_url: string | null;
  definitions: DictionarySense[];
  source_provider: string;
  cached: boolean;
  raw: unknown;
}

export interface ArticleCreateRequest {
  title: string;
  content: string;
  source_url?: string | null;
  source_name?: string | null;
  topic?: string | null;
}

export interface ArticleURLImportRequest {
  source_url: string;
  topic?: string | null;
}

export interface DiscoveredArticle {
  title: string;
  url: string;
  source_name: string;
  published_at: string | null;
  summary: string | null;
  is_imported?: boolean;
  imported_article_id?: string | null;
  is_analyzed?: boolean;
}

export interface DiscoverArticleFilters {
  topic?: string;
  limit?: number;
  from_date?: string;
  to_date?: string;
}

export interface AnalyzeArticleResponse {
  job_id: string;
  article_id: string;
  status: string;
  message: string;
  candidates_count: number | null;
}

export interface AIJobRead {
  job_id: string;
  article_id: string | null;
  status: string;
  candidates_count: number | null;
  completed_at: string | null;
  error_message: string | null;
}

export interface ReviewQueueItem {
  vocabulary: VocabularyRead;
  latest_interval_days: number;
  latest_ease_factor: number;
  next_review_at: string | null;
}

export type ReviewRating = "again" | "hard" | "good" | "easy";

export interface ReviewAnswerResponse {
  user_vocabulary_id: string;
  rating: ReviewRating;
  interval_days: number;
  ease_factor: number;
  next_review_at: string;
}

export interface AIProviderModels {
  configured: boolean;
  default_model: string;
  options: string[];
}

export type AIModelsResponse = Record<string, AIProviderModels>;

export type JsonObject = Record<string, unknown>;

export interface ApiErrorPayload {
  detail?: string | { msg?: string }[] | Record<string, unknown>;
  message?: string;
}

export interface AudioVoice {
  id: string;
  name: string;
}

export interface ComprehensionQuestion {
  id: number;
  type: string;
  question_text: string;
  choices: string[];
  correct_answer: string;
  explanation: string;
  evidence_quote?: string | null;
}

export interface ComprehensionQuestionsResponse {
  questions: ComprehensionQuestion[];
}

export interface UserProfile {
  id: string;
  display_name: string | null;
  target_band: number;
  current_band: number | null;
  daily_word_goal: number;
  daily_article_goal: number;
  role: "student" | "teacher";
  created_at?: string | null;
  updated_at?: string | null;
}

export interface ProfileUpdateRequest {
  display_name?: string | null;
  target_band?: number | null;
  current_band?: number | null;
  daily_word_goal?: number | null;
  daily_article_goal?: number | null;
}

export interface TeacherStudentProgress {
  student_id: string;
  display_name: string;
  target_band: number;
  current_band: number | null;
  articles_count: number;
  completed_articles_count: number;
  saved_words_count: number;
  mastered_words_count: number;
  streak: number;
}

export interface HardVocabularyItem {
  word_or_phrase: string;
  learners_count: number;
  avg_difficulty: number;
}

export interface TeacherClassSummary {
  total_students: number;
  total_assigned_articles: number;
  students: TeacherStudentProgress[];
  hardest_words: HardVocabularyItem[];
}

export interface TeacherAssignmentItem {
  id: string;
  article_id: string;
  article_title: string;
  article_topic?: string | null;
  student_id?: string | null;
  note?: string | null;
  created_at?: string | null;
}

