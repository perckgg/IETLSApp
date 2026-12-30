"use client";

import type React from "react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BookOpen,
  Bot,
  FileDown,
  Loader2,
  Trash2,
  Sparkles,
  ArrowLeft,
  Settings,
  ChevronDown,
  ChevronUp,
  BookmarkPlus,
  CheckCircle2,
  Maximize2,
  Minimize2,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { runtimeApiClient } from "@/lib/api/runtime";
import type {
  AIJobRead,
  ArticleHighlightCreateRequest,
  VocabularyCandidate,
  VocabularyUpdateRequest,
  AudioVoice,
  DictionaryLookupResult,
} from "@/lib/api/types";
import { downloadBlob } from "@/lib/download";
import { Notice } from "@/components/ui/notice";
import { ConfirmationDialog } from "@/components/ui/confirmation-dialog";

import dynamic from "next/dynamic";

// Dynamically import sub-components to optimize bundle sizes and resolve SSR issues
const AudioPlayerCard = dynamic(
  () => import("./_components/audio-player-card").then((m) => m.AudioPlayerCard),
  { ssr: false }
);
const QuizPanel = dynamic(
  () => import("./_components/quiz-panel").then((m) => m.QuizPanel),
  { ssr: false }
);
const VocabularyPanel = dynamic(
  () => import("./_components/vocabulary-panel").then((m) => m.VocabularyPanel),
  { ssr: false }
);
const ManualVocabularyPopup = dynamic(
  () => import("./_components/manual-vocab-popup").then((m) => m.ManualVocabularyPopup),
  { ssr: false }
);
const SelectionPopup = dynamic(
  () => import("./_components/selection-popup").then((m) => m.SelectionPopup),
  { ssr: false }
);

// Import static components
import { ArticleContent } from "./_components/article-content";
import { SummaryCard } from "./_components/summary-card";

// Import NLP utilities
import {
  SelectionDraft,
  ManualVocabDraft,
  candidateKey,
  noteKey,
  candidateAnchorId,
  vocabularyToCandidate,
  getArticleImageUrl,
  sentenceForSelection,
  normalizeSelectedVocabularyText,
  contextAroundSelection,
  contextAroundSentence,
  applyManualVocabularyExplanation,
  contextSentenceForCandidate,
  difficultyFromPriority,
  manualDraftToCandidate,
  mergeVocabularyCandidates,
} from "./_lib/text-processing";

const MAX_ANALYSIS_WAIT_MS = 3 * 60 * 1000;
type NoticeState = { tone: "error" | "success"; message: string };
type AnalysisMode = "economy" | "standard" | "premium";

export default function ReaderPage() {
  const params = useParams<{ articleId: string }>();
  const articleId = params.articleId;
  const router = useRouter();
  const queryClient = useQueryClient();
  
  // Model settings
  const [provider, setProvider] = useState("groq");
  const [model, setModel] = useState("");
  const [analysisMode, setAnalysisMode] = useState<AnalysisMode>("standard");
  const [customModels, setCustomModels] = useState<Record<string, string>>({});
  const [showAiConfig, setShowAiConfig] = useState(false);
  
  // Job & Analysis status
  const [jobId, setJobId] = useState<string | null>(null);
  const [analysisStartedAt, setAnalysisStartedAt] = useState<number | null>(null);
  const [message, setMessage] = useState<NoticeState | null>(null);
  
  // Local vocabulary state tracking
  const [savedCandidateKeys, setSavedCandidateKeys] = useState<Set<string>>(() => new Set());
  const [savingCandidateKey, setSavingCandidateKey] = useState<string | null>(null);
  const [vocabularyNotice, setVocabularyNotice] = useState<{
    tone: "error" | "success";
    message: string;
  } | null>(null);
  
  // Draft states
  const [selectionDraft, setSelectionDraft] = useState<SelectionDraft | null>(null);
  const [manualVocabDraft, setManualVocabDraft] = useState<ManualVocabDraft | null>(null);
  
  // Dialog confirmation state
  const [confirmDialog, setConfirmDialog] = useState<{
    isOpen: boolean;
    title: string;
    description: string;
    onConfirm?: () => void;
    tone?: "default" | "destructive" | "warning";
    confirmText?: string;
  }>({ isOpen: false, title: "", description: "" });

  // Summary States
  const [summary, setSummary] = useState<string | null>(null);
  const [englishSummary, setEnglishSummary] = useState<string | null>(null);
  const [vietnameseSummary, setVietnameseSummary] = useState<string | null>(null);

  // Tabs & Reader UX state
  const [activeTab, setActiveTab] = useState("read");
  const [fontSize, setFontSize] = useState<"sm" | "base" | "lg">("base");
  const [paperTheme, setPaperTheme] = useState<"default" | "sepia" | "night">("default");
  const [focusMode, setFocusMode] = useState(false);
  const [scrollProgress, setScrollProgress] = useState(0);
  const articleContainerRef = useRef<HTMLDivElement | null>(null);
  const scrollProgressRef = useRef(0);
  const unsavedSecondsRef = useRef(0);
  const lastSavedPercentRef = useRef(0);
  
  // Quick Dictionary Popover State
  const [quickDictResult, setQuickDictResult] = useState<DictionaryLookupResult | null>(null);
  const [quickDictLoading, setQuickDictLoading] = useState(false);
  const [quickDictPosition, setQuickDictPosition] = useState<{ x: number; y: number } | null>(null);
  const [quickDictError, setQuickDictError] = useState<string | null>(null);
  const [quickDictSaving, setQuickDictSaving] = useState(false);
  const [quickDictSaved, setQuickDictSaved] = useState(false);

  // Close dictionary popover on global clicks
  useEffect(() => {
    const handleGlobalClick = () => {
      setQuickDictPosition(null);
      setQuickDictResult(null);
      setQuickDictError(null);
    };
    window.addEventListener("click", handleGlobalClick);
    return () => window.removeEventListener("click", handleGlobalClick);
  }, []);

  const handleDoubleClickWord = async () => {
    const selection = window.getSelection();
    if (!selection || selection.rangeCount === 0) return;
    
    const word = selection.toString().trim();
    if (!word || word.length < 2 || word.length > 30 || /\s/.test(word) || /[0-9]/.test(word)) {
      return;
    }
    
    const cleanedWord = word.replace(/^[^a-zA-Z]+|[^a-zA-Z]+$/g, "");
    if (!cleanedWord) return;
    
    const rect = selection.getRangeAt(0).getBoundingClientRect();
    setQuickDictPosition({
      x: rect.left,
      y: rect.top,
    });
    
    setQuickDictLoading(true);
    setQuickDictResult(null);
    setQuickDictError(null);
    setQuickDictSaved(false);
    
    try {
      const result = await runtimeApiClient().lookupDictionary(cleanedWord);
      setQuickDictResult(result);
    } catch {
      setQuickDictError("Word not found.");
    } finally {
      setQuickDictLoading(false);
    }
  };

  const handleShowEvidence = (quote: string | null | undefined) => {
    if (!quote) {
      setConfirmDialog({
        isOpen: true,
        title: "No Evidence",
        description: "No evidence quote available for this question.",
      });
      return;
    }
    
    const articleElement = document.querySelector("article");
    if (!articleElement) return;
    
    const paragraphs = Array.from(articleElement.querySelectorAll("div"));
    const targetPara = paragraphs.find((p) =>
      p.textContent?.toLowerCase().includes(quote.toLowerCase())
    );
    
    if (targetPara) {
      targetPara.scrollIntoView({ behavior: "smooth", block: "center" });
      targetPara.classList.add("ring-4", "ring-amber-400", "ring-offset-2", "bg-amber-100/30", "transition-all", "duration-500", "rounded-md");
      setTimeout(() => {
        targetPara.classList.remove("ring-4", "ring-amber-400", "ring-offset-2", "bg-amber-100/30", "rounded-md");
      }, 3000);
    } else {
      const sentences = quote.split(/[.!?]/).map((s) => s.trim()).filter((s) => s.length > 10);
      let found = false;
      for (const sentence of sentences) {
        const match = paragraphs.find((p) =>
          p.textContent?.toLowerCase().includes(sentence.toLowerCase())
        );
        if (match) {
          match.scrollIntoView({ behavior: "smooth", block: "center" });
          match.classList.add("ring-4", "ring-amber-400", "ring-offset-2", "bg-amber-100/30", "transition-all", "duration-500", "rounded-md");
          setTimeout(() => {
            match.classList.remove("ring-4", "ring-amber-400", "ring-offset-2", "bg-amber-100/30", "rounded-md");
          }, 3000);
          found = true;
          break;
        }
      }
      if (!found) {
        setConfirmDialog({
          isOpen: true,
          title: "Not Found",
          description: `We couldn't locate the exact paragraph for quote: "${quote}"`,
        });
      }
    }
  };

  // Queries
  const voicesQuery = useQuery<AudioVoice[]>({
    queryKey: ["audio-voices"],
    queryFn: () => runtimeApiClient().listAudioVoices(),
    staleTime: 5 * 60 * 1000,
  });
  const supportedVoices = voicesQuery.data;

  const articleQuery = useQuery({
    queryKey: ["article", articleId],
    queryFn: () => runtimeApiClient().getArticle(articleId),
    staleTime: 5 * 60 * 1000,
  });

  const progressQuery = useQuery({
    queryKey: ["article-progress", articleId],
    queryFn: () => runtimeApiClient().getArticleProgress(articleId),
    staleTime: 60 * 1000,
  });

  const saveProgressMutation = useMutation({
    mutationFn: (payload: { progress_percent: number; time_spent_seconds?: number; completed?: boolean | null }) =>
      runtimeApiClient().saveArticleProgress(articleId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["article-progress", articleId] });
      void queryClient.invalidateQueries({ queryKey: ["progress-summary"] });
    },
  });

  const candidatesQuery = useQuery({
    queryKey: ["vocabulary-candidates", articleId],
    queryFn: () => runtimeApiClient().listVocabularyCandidates(articleId),
    staleTime: 30 * 1000,
  });


  const summaryQuery = useQuery({
    queryKey: ["article-summary", articleId],
    queryFn: () => runtimeApiClient().getArticleSummary(articleId),
    staleTime: 5 * 60 * 1000,
  });

  useEffect(() => {
    if (summaryQuery.data) {
      setSummary(summaryQuery.data.summary);
      setEnglishSummary(summaryQuery.data.english_summary ?? null);
      setVietnameseSummary(summaryQuery.data.vietnamese_summary ?? null);
    }
  }, [summaryQuery.data]);

  const candidateNotesQuery = useQuery({
    queryKey: ["vocabulary-candidate-notes", articleId],
    queryFn: () => runtimeApiClient().listVocabularyCandidateNotes(articleId),
    staleTime: 30 * 1000,
  });

  const articleVocabularyQuery = useQuery({
    queryKey: ["article-vocabulary", articleId],
    queryFn: () => runtimeApiClient().listVocabulary({ source_article_id: articleId }),
    staleTime: 30 * 1000,
  });

  const highlightsQuery = useQuery({
    queryKey: ["article-highlights", articleId],
    queryFn: () => runtimeApiClient().listArticleHighlights(articleId),
    staleTime: 30 * 1000,
  });

  const questionsQuery = useQuery({
    queryKey: ["article-questions", articleId],
    queryFn: () => runtimeApiClient().listArticleQuestions(articleId),
    staleTime: 5 * 60 * 1000,
  });

  const modelsQuery = useQuery({
    queryKey: ["ai-models"],
    queryFn: () => runtimeApiClient().aiModels(),
    staleTime: 5 * 60 * 1000,
  });

  const jobQuery = useQuery<AIJobRead>({
    queryKey: ["article-job", jobId],
    queryFn: () => runtimeApiClient().getJob(jobId || ""),
    enabled: Boolean(jobId),
    refetchInterval: (query) =>
      ["pending", "running"].includes(query.state.data?.status ?? "") ? 2000 : false,
  });

  // Model setup handlers
  useEffect(() => {
    const models = modelsQuery.data;
    if (!models) return;

    const firstConfigured =
      Object.entries(models).find(([, item]) => item.configured)?.[0] ?? Object.keys(models)[0] ?? "groq";
    setProvider((current) => current || firstConfigured);
    setModel((current) => current || models[firstConfigured]?.default_model || "");
  }, [modelsQuery.data]);

  useEffect(() => {
    const defaultModel = modelsQuery.data?.[provider]?.default_model;
    if (defaultModel) {
      setModel(defaultModel);
    }
  }, [modelsQuery.data, provider]);

  const customModel = customModels[provider] ?? "";
  const selectedModel = customModel.trim() || model;
  const providerOptions = Object.entries(modelsQuery.data ?? {});
  const selectableModelOptions = (modelsQuery.data?.[provider]?.options ?? []).filter(Boolean);

  // Job status tracking
  useEffect(() => {
    if (jobQuery.data?.status === "completed") {
      setMessage({
        tone: "success",
        message: `Analysis completed. ${jobQuery.data.candidates_count ?? 0} candidates found.`,
      });
      setJobId(null);
      setAnalysisStartedAt(null);
      void queryClient.invalidateQueries({ queryKey: ["vocabulary-candidates", articleId] });
      void queryClient.invalidateQueries({ queryKey: ["article", articleId] });
    }

    if (jobQuery.data?.status === "failed") {
      setMessage({ tone: "error", message: jobQuery.data.error_message || "AI analysis failed." });
      setJobId(null);
      setAnalysisStartedAt(null);
      void queryClient.invalidateQueries({ queryKey: ["vocabulary-candidates", articleId] });
    }
  }, [articleId, jobQuery.data, queryClient]);

  useEffect(() => {
    if (!jobId || !analysisStartedAt) return;
    if (Date.now() - analysisStartedAt <= MAX_ANALYSIS_WAIT_MS) return;

    setMessage({
      tone: "error",
      message: "Analysis is taking too long. Existing vocabulary was refreshed; try a faster model if needed.",
    });
    setJobId(null);
    setAnalysisStartedAt(null);
    void queryClient.invalidateQueries({ queryKey: ["vocabulary-candidates", articleId] });
    void queryClient.invalidateQueries({ queryKey: ["article", articleId] });
  }, [analysisStartedAt, articleId, jobId, jobQuery.dataUpdatedAt, queryClient]);

  // Mutations
  const analyzeMutation = useMutation({
    onMutate: () => {
      setMessage(null);
      setAnalysisStartedAt(Date.now());
    },
    mutationFn: () =>
      runtimeApiClient().analyzeArticle(articleId, {
        provider,
        model: selectedModel,
        extraction_mode: "spacy_hybrid",
        analysis_mode: analysisMode,
      }),
    onSuccess: (response) => {
      setMessage({ tone: "success", message: response.message });
      if (response.status === "pending") {
        setJobId(response.job_id);
      } else {
        setAnalysisStartedAt(null);
        void queryClient.invalidateQueries({ queryKey: ["vocabulary-candidates", articleId] });
      }
    },
    onError: () => {
      setAnalysisStartedAt(null);
    },
  });

  const saveMutation = useMutation({
    onMutate: (candidate: VocabularyCandidate) => {
      setSavingCandidateKey(candidateKey(candidate));
      setVocabularyNotice(null);
    },
    mutationFn: (candidate: VocabularyCandidate) =>
      runtimeApiClient().saveVocabulary({
        word_or_phrase: candidate.word_or_phrase,
        lemma: candidate.lemma,
        part_of_speech: candidate.part_of_speech,
        definition_en: candidate.simple_explanation,
        saved_sentence: contextSentenceForCandidate(articleQuery.data?.content ?? "", candidate),
        source_article_id: articleId,
        ielts_topic: candidate.ielts_topic || articleQuery.data?.topic || null,
        personal_note: candidateNotesByKey.get(noteKey(candidate.word_or_phrase))?.note || null,
        difficulty: difficultyFromPriority(candidate.priority_score),
      }),
    onSuccess: async (_savedVocabulary, candidate) => {
      setSavedCandidateKeys((current) => {
        const next = new Set(current);
        next.add(candidateKey(candidate));
        return next;
      });
      await queryClient.invalidateQueries({ queryKey: ["vocabulary"] });
      await queryClient.invalidateQueries({ queryKey: ["article-vocabulary", articleId] });
    },
    onError: (error) => {
      setVocabularyNotice({
        tone: "error",
        message: error instanceof Error ? error.message : "Could not save this vocabulary item.",
      });
    },
    onSettled: () => {
      setSavingCandidateKey(null);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => runtimeApiClient().deleteArticle(articleId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["articles"] });
      router.push("/read");
    },
  });

  const pdfMutation = useMutation({
    mutationFn: () => runtimeApiClient().exportArticlePdf(articleId),
    onSuccess: ({ blob, filename }) => {
      downloadBlob(blob, filename);
    },
  });

  const summaryMutation = useMutation({
    mutationFn: () => runtimeApiClient().generateArticleSummary(articleId),
    onSuccess: (data) => {
      setSummary(data.summary);
      setEnglishSummary(data.english_summary ?? null);
      setVietnameseSummary(data.vietnamese_summary ?? null);
    },
  });

  const generateQuestionsMutation = useMutation({
    mutationFn: () =>
      runtimeApiClient().generateArticleQuestions(articleId, {
        provider,
        model: selectedModel,
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["article-questions", articleId] });
      setMessage({ tone: "success", message: "Practice quiz generated successfully!" });
    },
    onError: (error) => {
      setMessage({
        tone: "error",
        message: error instanceof Error ? error.message : "Failed to generate questions.",
      });
    },
  });





  const candidateNoteMutation = useMutation({
    mutationFn: (payload: { candidate: VocabularyCandidate; note: string }) =>
      runtimeApiClient().saveVocabularyCandidateNote(articleId, {
        candidate_id: payload.candidate.id || null,
        word_or_phrase: payload.candidate.word_or_phrase,
        note: payload.note,
      }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["vocabulary-candidate-notes", articleId] });
    },
  });

  const deleteCandidateNoteMutation = useMutation({
    mutationFn: (candidate: VocabularyCandidate) =>
      runtimeApiClient().deleteVocabularyCandidateNote(articleId, candidate.word_or_phrase),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["vocabulary-candidate-notes", articleId] });
    },
  });

  const createHighlightMutation = useMutation({
    mutationFn: (payload: ArticleHighlightCreateRequest) =>
      runtimeApiClient().createArticleHighlight(articleId, payload),
    onSuccess: async () => {
      setSelectionDraft(null);
      window.getSelection()?.removeAllRanges();
      await queryClient.invalidateQueries({ queryKey: ["article-highlights", articleId] });
    },
  });

  const deleteHighlightMutation = useMutation({
    mutationFn: (highlightId: string) => runtimeApiClient().deleteArticleHighlight(articleId, highlightId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["article-highlights", articleId] });
    },
  });

  const updateHighlightNoteMutation = useMutation({
    mutationFn: (payload: { highlightId: string; note: string }) =>
      runtimeApiClient().updateArticleHighlight(articleId, payload.highlightId, { note: payload.note }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["article-highlights", articleId] });
    },
  });

  const explainManualVocabMutation = useMutation({
    mutationFn: (payload: { text: string; sentence: string; context: string }) =>
      runtimeApiClient().explainVocabulary(
        {
          text: payload.text,
          sentence: payload.sentence,
          context: payload.context,
        },
        { provider, model: selectedModel },
      ),
    onSuccess: (response, payload) => {
      setManualVocabDraft((current) =>
        current && noteKey(current.text) === noteKey(payload.text)
          ? applyManualVocabularyExplanation(current, response)
          : current,
      );
    },
  });

  const saveManualVocabularyMutation = useMutation({
    mutationFn: (draft: ManualVocabDraft) =>
      runtimeApiClient().saveVocabulary({
        word_or_phrase: draft.text.trim(),
        lemma: draft.lemma.trim() || null,
        part_of_speech: draft.partOfSpeech.trim() || null,
        definition_en: draft.definitionEn.trim() || null,
        definition_vi: draft.definitionVi.trim() || null,
        saved_sentence: draft.sentence || null,
        source_article_id: articleId,
        ielts_topic: articleQuery.data?.topic || null,
        personal_note: draft.note.trim() || null,
        difficulty: draft.difficulty,
      }),
    onSuccess: async () => {
      setManualVocabDraft(null);
      await queryClient.invalidateQueries({ queryKey: ["vocabulary"] });
      await queryClient.invalidateQueries({ queryKey: ["article-vocabulary", articleId] });
    },
  });

  const updateSavedVocabularyMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: VocabularyUpdateRequest }) =>
      runtimeApiClient().updateVocabulary(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["vocabulary"] });
      await queryClient.invalidateQueries({ queryKey: ["article-vocabulary", articleId] });
    },
  });

  // Data Selectors
  const article = articleQuery.data;
  const candidates = useMemo(() => candidatesQuery.data ?? [], [candidatesQuery.data]);
  const highlights = useMemo(() => highlightsQuery.data ?? [], [highlightsQuery.data]);
  const savedArticleVocabulary = useMemo(
    () => articleVocabularyQuery.data ?? [],
    [articleVocabularyQuery.data],
  );
  
  const savedVocabularyCandidates = useMemo(
    () => savedArticleVocabulary.map(vocabularyToCandidate),
    [savedArticleVocabulary],
  );
  
  const manualDraftCandidate = useMemo(
    () => (manualVocabDraft ? manualDraftToCandidate(manualVocabDraft, article?.topic ?? null) : null),
    [article?.topic, manualVocabDraft],
  );
  
  const annotatedCandidates = useMemo(
    () => mergeVocabularyCandidates(candidates, savedVocabularyCandidates, manualDraftCandidate),
    [candidates, manualDraftCandidate, savedVocabularyCandidates],
  );

  const candidateNotesByKey = useMemo(
    () => new Map((candidateNotesQuery.data ?? []).map((note) => [noteKey(note.word_or_phrase), note])),
    [candidateNotesQuery.data],
  );

  const questions = questionsQuery.data?.questions ?? [];
  const isQuizMode = activeTab === "quiz";
  const persistedProgress = progressQuery.data;
  const effectiveProgress = Math.max(scrollProgress, persistedProgress?.progress_percent ?? 0);
  const isCompleted = Boolean(persistedProgress?.completed) || effectiveProgress >= 90;
  const persistProgress = saveProgressMutation.mutate;

  useEffect(() => {
    if (persistedProgress?.progress_percent !== undefined) {
      lastSavedPercentRef.current = persistedProgress.progress_percent;
      if (persistedProgress.completed === false) {
        scrollProgressRef.current = persistedProgress.progress_percent;
        setScrollProgress(persistedProgress.progress_percent);
      } else {
        scrollProgressRef.current = Math.max(scrollProgressRef.current, persistedProgress.progress_percent);
        setScrollProgress((prev) => Math.max(prev, persistedProgress.progress_percent));
      }
    }
  }, [persistedProgress?.progress_percent, persistedProgress?.completed]);

  useEffect(() => {
    if (!article) return;

    const handleScroll = () => {
      const el = articleContainerRef.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const total = Math.max(1, el.offsetHeight - window.innerHeight * 0.5);
      const passed = Math.max(0, window.innerHeight * 0.5 - rect.top);
      const pct = Math.min(100, Math.max(0, Math.round((passed / total) * 100)));
      if (pct > scrollProgressRef.current) {
        scrollProgressRef.current = pct;
        setScrollProgress(pct);
      }
    };

    const tickInterval = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        unsavedSecondsRef.current += 1;
      }
    }, 1000);

    const flushProgress = () => {
      const currentPct = Math.max(lastSavedPercentRef.current, scrollProgressRef.current);
      const seconds = unsavedSecondsRef.current;
      if (seconds < 5 && currentPct <= lastSavedPercentRef.current) {
        return;
      }
      unsavedSecondsRef.current = 0;
      lastSavedPercentRef.current = currentPct;
      persistProgress({
        progress_percent: currentPct,
        time_spent_seconds: seconds,
      });
    };

    const handleVisibilityChange = () => {
      if (document.visibilityState === "hidden") {
        flushProgress();
      }
    };

    const syncInterval = window.setInterval(flushProgress, 15000);
    window.addEventListener("scroll", handleScroll, { passive: true });
    document.addEventListener("visibilitychange", handleVisibilityChange);
    return () => {
      window.removeEventListener("scroll", handleScroll);
      document.removeEventListener("visibilitychange", handleVisibilityChange);
      window.clearInterval(tickInterval);
      window.clearInterval(syncInterval);
      flushProgress();
    };
  }, [article, persistProgress]);

  useEffect(() => {
    if (!focusMode) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setFocusMode(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [focusMode]);

  const handleQuickDictSave = useCallback(async () => {
    if (!quickDictResult || !article || quickDictSaving) return;
    setQuickDictSaving(true);
    try {
      const firstDef = quickDictResult.definitions?.[0];
      await runtimeApiClient().saveVocabulary({
        word_or_phrase: quickDictResult.word || quickDictResult.lemma,
        lemma: quickDictResult.lemma,
        part_of_speech: quickDictResult.part_of_speech,
        definition_en: firstDef?.definition_en ?? null,
        saved_sentence: firstDef?.example_en ?? null,
        source_article_id: articleId,
        ielts_topic: article.topic ?? null,
        difficulty: 3,
      });
      setQuickDictSaved(true);
      await queryClient.invalidateQueries({ queryKey: ["vocabulary"] });
      await queryClient.invalidateQueries({ queryKey: ["article-vocabulary", articleId] });
    } catch {
      setQuickDictError("Could not save word.");
    } finally {
      setQuickDictSaving(false);
    }
  }, [article, articleId, queryClient, quickDictResult, quickDictSaving]);

  if (articleQuery.isLoading) {
    return <ReaderShell text="Loading article..." />;
  }

  if (articleQuery.error || !article) {
    return <ReaderShell text={articleQuery.error?.message || "Article not found."} />;
  }

  const articleImageUrl = getArticleImageUrl(article);

  // Scroll to vocabulary card
  function scrollToCandidate(candidate: VocabularyCandidate) {
    const target = document.getElementById(candidateAnchorId(candidate));
    target?.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  // Selection Highlight Handler
  function saveSelectionHighlight(color: string = "yellow") {
    if (!selectionDraft) return;
    createHighlightMutation.mutate({
      start_offset: selectionDraft.startOffset,
      end_offset: selectionDraft.endOffset,
      selected_text: selectionDraft.selectedText,
      color: color,
      note: selectionDraft.note,
    });
  }

  // Manual Vocab Handlers
  function startManualVocabularyCapture() {
    if (!selectionDraft || !article) return;
    const sentence = sentenceForSelection(article.content, selectionDraft.startOffset, selectionDraft.endOffset);
    const draft: ManualVocabDraft = {
      text: normalizeSelectedVocabularyText(selectionDraft.selectedText),
      sentence,
      position: selectionDraft.position,
      startOffset: selectionDraft.startOffset,
      endOffset: selectionDraft.endOffset,
      lemma: "",
      partOfSpeech: "",
      definitionEn: "",
      definitionVi: "",
      note: "",
      difficulty: 3,
    };
    setManualVocabDraft(draft);
    setSelectionDraft(null);
    window.getSelection()?.removeAllRanges();
    explainManualVocabMutation.mutate({
      text: draft.text,
      sentence,
      context: contextAroundSelection(article.content, selectionDraft.startOffset, selectionDraft.endOffset),
    });
  }

  const paperCardClass =
    paperTheme === "sepia"
      ? "border-[#d7c6a5] bg-[#f4ecd8] text-[#3b2f21]"
      : paperTheme === "night"
        ? "border-slate-800 bg-[#121820] text-[#e6edf3]"
        : "border-[#cfd5cc] bg-[#f5f5f0] dark:border-border dark:bg-card";

  const renderArticleCardContent = (isQuizMode = false) => {
    if (!article) return null;
    return (
      <div ref={!isQuizMode ? articleContainerRef : undefined}>
        <Card className={`overflow-hidden rounded-md shadow-sm ${paperCardClass}`}>
          <CardContent className={`px-5 py-8 sm:px-10 lg:px-16 lg:py-14 ${paperTheme === "default" ? "reader-paper" : ""}`}>
          {articleImageUrl ? (
            <figure className="relative z-0 mx-auto mb-10 max-w-3xl overflow-hidden rounded-md border border-[#d3c8b5] shadow-sm">
              <Image
                src={articleImageUrl}
                alt={article.title}
                width={1200}
                height={675}
                className="aspect-[16/9] w-full object-cover"
                loading="lazy"
                unoptimized
              />
            </figure>
          ) : null}

          {/* Inline Selection Popup */}
          {!isQuizMode && selectionDraft ? (
            <SelectionPopup
              draft={selectionDraft}
              saving={createHighlightMutation.isPending}
              onSave={saveSelectionHighlight}
              onLearn={startManualVocabularyCapture}
              onClear={() => setSelectionDraft(null)}
            />
          ) : null}

          {/* Quick Dictionary Popup */}
          {!isQuizMode && quickDictPosition ? (
            <div
              className="fixed z-[85] w-72 rounded-lg border border-primary/15 bg-popover p-3 text-sm text-popover-foreground shadow-2xl animate-in zoom-in-95 duration-100"
              style={{
                left: Math.min(quickDictPosition.x, typeof window !== "undefined" ? window.innerWidth - 300 : 300),
                top: Math.max(10, quickDictPosition.y - 125)
              }}
              onClick={(event) => event.stopPropagation()}
              onMouseDown={(event) => event.stopPropagation()}
              onMouseUp={(event) => event.stopPropagation()}
            >
              {quickDictLoading && (
                <div className="flex items-center justify-center py-3 gap-2">
                  <Loader2 className="size-4 animate-spin text-primary" />
                  <span className="text-xs font-semibold text-muted-foreground">Tra từ điển...</span>
                </div>
              )}
              
              {quickDictError && (
                <div className="text-xs text-rose-500 text-center py-2 font-medium">
                  Không tìm thấy từ này trong từ điển.
                </div>
              )}
              
              {quickDictResult && (
                <div className="space-y-2 max-h-52 overflow-y-auto [scrollbar-width:thin]">
                  <div className="flex items-center justify-between border-b pb-1">
                    <span className="font-extrabold text-base text-primary">{quickDictResult.word}</span>
                    {quickDictResult.phonetic && (
                      <span className="text-xs font-semibold text-muted-foreground font-mono">
                        /{quickDictResult.phonetic}/
                      </span>
                    )}
                  </div>
                  
                  {quickDictResult.definitions && quickDictResult.definitions.length > 0 ? (
                    <div className="space-y-2">
                      {quickDictResult.definitions.slice(0, 2).map((def, idx) => (
                        <div key={idx} className="space-y-0.5">
                          <p className="text-xs font-semibold text-foreground leading-relaxed">
                            {idx + 1}. {def.definition_en}
                          </p>
                          {def.example_en && (
                            <p className="text-[11px] text-muted-foreground italic pl-2 leading-relaxed">
                              &ldquo;{def.example_en}&rdquo;
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-muted-foreground italic">Không tìm thấy định nghĩa.</p>
                  )}

                  <div className="border-t pt-2">
                    <Button
                      type="button"
                      size="sm"
                      variant={quickDictSaved ? "secondary" : "default"}
                      disabled={quickDictSaving || quickDictSaved}
                      onClick={() => void handleQuickDictSave()}
                      className="h-7 w-full text-xs font-bold gap-1.5"
                    >
                      {quickDictSaving ? (
                        <Loader2 className="size-3.5 animate-spin" />
                      ) : quickDictSaved ? (
                        <CheckCircle2 className="size-3.5 text-emerald-500" />
                      ) : (
                        <BookmarkPlus className="size-3.5" />
                      )}
                      {quickDictSaved ? "Saved to Flashcards" : "Save to Vocabulary"}
                    </Button>
                  </div>
                </div>
              )}
            </div>
          ) : null}

          {/* Actual Article content text rendering */}
          <ArticleContent
            content={article.content}
            annotatedCandidates={annotatedCandidates}
            highlights={highlights}
            isQuizMode={isQuizMode}
            fontSize={fontSize}
            paperTheme={paperTheme}
            onCandidateClick={scrollToCandidate}
            onHighlightDelete={(highlightId) => deleteHighlightMutation.mutate(highlightId)}
            onHighlightNoteSave={(highlightId, note) =>
              updateHighlightNoteMutation.mutate({ highlightId, note })
            }
            savingHighlightNoteId={
              updateHighlightNoteMutation.isPending
                ? updateHighlightNoteMutation.variables?.highlightId ?? null
                : null
            }
            onSelectionChange={setSelectionDraft}
            onDoubleClickWord={handleDoubleClickWord}
          />
          </CardContent>
        </Card>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {/* Back to Read Breadcrumb */}
      <div>
        <Link
          href="/read"
          className="inline-flex items-center gap-2 text-sm font-semibold text-primary/80 transition-colors hover:text-primary"
        >
          <ArrowLeft className="size-4" />
          <span>Back to Articles</span>
        </Link>
      </div>

      {/* Premium Header Card */}
      <div className="overflow-hidden rounded-xl border border-border/60 bg-gradient-to-br from-card to-muted/20 p-6 shadow-sm">
        <div className="space-y-4">
          <h1 className="text-2xl font-extrabold tracking-tight text-foreground md:text-3xl lg:text-4xl leading-tight">
            {article.title}
          </h1>
          
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between border-t border-border/40 pt-4 mt-2">
            <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted-foreground">
              <Badge
                variant="secondary"
                className="bg-primary/10 text-primary font-bold border-none hover:bg-primary/15 transition-colors"
              >
                {article.topic || "Uncategorized"}
              </Badge>
              <div className="flex items-center gap-1.5 font-medium">
                <span className="inline-block w-1.5 h-1.5 rounded-full bg-emerald-500" />
                <span>{article.word_count ?? 0} words</span>
              </div>
              <div className="flex items-center gap-1.5 font-medium">
                <span className="inline-block w-1.5 h-1.5 rounded-full bg-sky-500" />
                <span>{article.reading_time_minutes ?? 0} min reading</span>
              </div>
              {article.source_name ? (
                <div className="flex items-center gap-1.5 font-medium">
                  <span className="inline-block w-1.5 h-1.5 rounded-full bg-amber-500" />
                  <span className="underline decoration-dotted">{article.source_name}</span>
                </div>
              ) : null}
            </div>

            {/* Primary Action Buttons */}
            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                onClick={() => analyzeMutation.mutate()}
                disabled={analyzeMutation.isPending || Boolean(jobId)}
                className="bg-primary text-primary-foreground hover:bg-primary/95 shadow-sm font-bold flex items-center gap-2"
              >
                {analyzeMutation.isPending || jobId ? (
                  <Loader2 className="size-4 animate-spin" aria-hidden={true} />
                ) : (
                  <Bot className="size-4" aria-hidden={true} />
                )}
                {jobId ? "Analyzing..." : "Analyze AI"}
              </Button>

              <Button
                type="button"
                variant="outline"
                onClick={() => summaryMutation.mutate()}
                disabled={summaryMutation.isPending}
                className="border-primary/20 hover:bg-primary/5 font-semibold text-foreground flex items-center gap-2"
              >
                {summaryMutation.isPending ? (
                  <Loader2 className="size-4 animate-spin" aria-hidden={true} />
                ) : (
                  <Sparkles className="size-4 text-amber-500" aria-hidden={true} />
                )}
                {summaryMutation.isPending ? "Summarizing..." : "Summarize"}
              </Button>

              <Button
                type="button"
                variant="outline"
                onClick={() => pdfMutation.mutate()}
                disabled={pdfMutation.isPending}
                className="font-semibold flex items-center gap-2"
              >
                <FileDown className="size-4" aria-hidden={true} />
                <span>Export PDF</span>
              </Button>

              <Button
                type="button"
                variant="ghost"
                onClick={() => setShowAiConfig(!showAiConfig)}
                className={`font-semibold flex items-center gap-2 border border-border/50 hover:bg-muted ${
                  showAiConfig ? "bg-muted border-primary/30" : ""
                }`}
              >
                <Settings className="size-4 text-muted-foreground" />
                <span>AI Config</span>
                {showAiConfig ? (
                  <ChevronUp className="size-3 text-muted-foreground" />
                ) : (
                  <ChevronDown className="size-3 text-muted-foreground" />
                )}
              </Button>

              <Button
                type="button"
                variant="ghost"
                onClick={() => {
                  setConfirmDialog({
                    isOpen: true,
                    title: "Delete Article",
                    description: `Are you sure you want to delete "${article.title}"? This action cannot be undone.`,
                    tone: "destructive",
                    confirmText: "Delete",
                    onConfirm: () => deleteMutation.mutate(),
                  });
                }}
                disabled={deleteMutation.isPending}
                className="hover:bg-rose-50 hover:text-rose-600 text-muted-foreground hover:border-rose-200 border border-transparent font-semibold flex items-center gap-2"
              >
                <Trash2 className="size-4" aria-hidden={true} />
                <span className="sr-only lg:not-sr-only">Delete</span>
              </Button>
            </div>
          </div>
        </div>

        {/* Collapsible AI Engine Configs panel */}
        {showAiConfig && (
          <div className="mt-6 border-t border-border/60 pt-6 animate-in slide-in-from-top-4 duration-200">
            <div className="rounded-lg bg-muted/30 p-4 border border-border/40">
              <h3 className="text-sm font-bold text-foreground mb-3 flex items-center gap-2">
                <Bot className="size-4 text-primary" />
                AI Configuration Settings
              </h3>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-muted-foreground">Extraction Mode</label>
                  <Select value={analysisMode} onValueChange={(value) => setAnalysisMode(value as AnalysisMode)}>
                    <SelectTrigger className="w-full bg-card">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="economy">Economy</SelectItem>
                      <SelectItem value="standard">Standard</SelectItem>
                      <SelectItem value="premium">Premium</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-muted-foreground">AI Provider</label>
                  <Select value={provider} onValueChange={setProvider}>
                    <SelectTrigger className="w-full bg-card">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {providerOptions.length ? (
                        providerOptions.map(([name, item]) => (
                          <SelectItem key={name} value={name}>
                            {name}
                            {item.configured ? "" : " (off)"}
                          </SelectItem>
                        ))
                      ) : (
                        <SelectItem value="groq">groq</SelectItem>
                      )}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-muted-foreground">Model</label>
                  <Select value={model} onValueChange={setModel}>
                    <SelectTrigger className="w-full bg-card">
                      <SelectValue placeholder="Select model" />
                    </SelectTrigger>
                    <SelectContent>
                      {selectableModelOptions.length ? (
                        selectableModelOptions.map((item) => (
                          <SelectItem key={item} value={item}>
                            {item}
                          </SelectItem>
                        ))
                      ) : (
                        <SelectItem value="no-model-available" disabled>
                          No model available
                        </SelectItem>
                      )}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-muted-foreground">Custom Model Name</label>
                  <div>
                    <Input
                      value={customModel}
                      onChange={(event) =>
                        setCustomModels((current) => ({
                          ...current,
                          [provider]: event.target.value,
                        }))
                      }
                      placeholder={`Custom ${provider} model`}
                      className="bg-card font-semibold"
                    />
                    {customModel.trim() ? (
                      <p className="mt-1 text-[11px] font-bold text-primary">Using custom override model</p>
                    ) : null}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Notices */}
      {message ? <Notice tone={message.tone} message={message.message} /> : null}
      {summaryMutation.error ? (
        <Notice tone="error" message={summaryMutation.error.message || "Failed to generate summary."} />
      ) : null}
      {analyzeMutation.error ? <Notice tone="error" message={analyzeMutation.error.message} /> : null}
      {saveMutation.error ? <Notice tone="error" message={saveMutation.error.message} /> : null}
      {deleteMutation.error ? <Notice tone="error" message={deleteMutation.error.message} /> : null}
      {pdfMutation.error ? <Notice tone="error" message={pdfMutation.error.message} /> : null}

      {candidateNoteMutation.error ? <Notice tone="error" message={candidateNoteMutation.error.message} /> : null}
      {deleteCandidateNoteMutation.error ? (
        <Notice tone="error" message={deleteCandidateNoteMutation.error.message} />
      ) : null}
      {createHighlightMutation.error ? (
        <Notice tone="error" message={createHighlightMutation.error.message} />
      ) : null}
      {deleteHighlightMutation.error ? (
        <Notice tone="error" message={deleteHighlightMutation.error.message} />
      ) : null}
      {updateHighlightNoteMutation.error ? (
        <Notice tone="error" message={updateHighlightNoteMutation.error.message} />
      ) : null}
      {explainManualVocabMutation.error ? (
        <Notice tone="error" message={explainManualVocabMutation.error.message} />
      ) : null}
      {saveManualVocabularyMutation.error ? (
        <Notice tone="error" message={saveManualVocabularyMutation.error.message} />
      ) : null}

      {/* Audio player card */}
      {!focusMode && (
        <>
          <AudioPlayerCard
            articleId={articleId}
            articleTitle={article.title}
            articleTopic={article.topic}
            supportedVoices={supportedVoices}
          />

          {/* Summary Card */}
          <SummaryCard
            summary={summary}
            englishSummary={englishSummary}
            vietnameseSummary={vietnameseSummary}
          />
        </>
      )}

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6 mt-6">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <TabsList className="grid w-full grid-cols-2 max-w-[400px]">
            <TabsTrigger value="read" className="font-bold flex items-center gap-2">
              <BookOpen className="size-4" /> Read & Study
            </TabsTrigger>
            <TabsTrigger value="quiz" className="font-bold flex items-center gap-2">
              <Sparkles className="size-4 text-amber-500" /> Practice Quiz
            </TabsTrigger>
          </TabsList>

          {/* Reader Controls & Reading Progress */}
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-border/70 bg-card px-3 py-2 text-xs shadow-xs">
            <div className="flex items-center gap-1 border-r border-border/60 pr-2">
              {(["sm", "base", "lg"] as const).map((sz) => (
                <button
                  key={sz}
                  type="button"
                  onClick={() => setFontSize(sz)}
                  className={`rounded px-2 py-1 font-bold transition ${
                    fontSize === sz
                      ? "bg-primary text-primary-foreground"
                      : "text-muted-foreground hover:bg-muted"
                  }`}
                >
                  {sz === "sm" ? "A-" : sz === "base" ? "A" : "A+"}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-1 border-r border-border/60 pr-2">
              {(
                [
                  { id: "default", label: "Auto" },
                  { id: "sepia", label: "Sepia" },
                  { id: "night", label: "Night" },
                ] as const
              ).map((themeOpt) => (
                <button
                  key={themeOpt.id}
                  type="button"
                  onClick={() => setPaperTheme(themeOpt.id)}
                  className={`rounded px-2 py-1 font-semibold transition ${
                    paperTheme === themeOpt.id
                      ? "bg-secondary text-secondary-foreground"
                      : "text-muted-foreground hover:bg-muted"
                  }`}
                >
                  {themeOpt.label}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => setFocusMode((prev) => !prev)}
              className={`inline-flex items-center gap-1 rounded px-2.5 py-1 font-semibold transition ${
                focusMode
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-muted"
              }`}
            >
              {focusMode ? <Minimize2 className="size-3.5" /> : <Maximize2 className="size-3.5" />}
              {focusMode ? "Exit Focus" : "Focus"}
            </button>

            <div className="flex items-center gap-2 border-l border-border/60 pl-2">
              <span className="font-bold text-muted-foreground">{effectiveProgress}%</span>
              <Button
                type="button"
                size="sm"
                variant={isCompleted ? "secondary" : "outline"}
                disabled={saveProgressMutation.isPending}
                onClick={() => {
                  const seconds = unsavedSecondsRef.current;
                  unsavedSecondsRef.current = 0;
                  const nextCompleted = !isCompleted;
                  const nextPercent = nextCompleted ? 100 : Math.min(scrollProgressRef.current, 89);
                  lastSavedPercentRef.current = nextPercent;
                  scrollProgressRef.current = nextPercent;
                  setScrollProgress(nextPercent);
                  saveProgressMutation.mutate({
                    progress_percent: nextPercent,
                    time_spent_seconds: seconds,
                    completed: nextCompleted,
                  });
                }}
                className="h-7 gap-1 px-2 text-xs font-bold"
              >
                <CheckCircle2 className={`size-3.5 ${isCompleted ? "text-emerald-600 dark:text-emerald-400" : ""}`} />
                {isCompleted ? "Completed" : "Mark Done"}
              </Button>
            </div>
          </div>
        </div>

        <TabsContent value="read" className="space-y-6 mt-0">
          {!focusMode && (
            <Card className="rounded-md shadow-sm">
              <CardContent className="grid gap-3 pt-6 md:grid-cols-3">
                <Metric label="Candidates" value={String(candidates.length)} />
                <Metric label="Level" value={article.level_label || "Not analyzed"} />
                <Metric
                  label="Estimated Band"
                  value={article.estimated_ielts_band ? String(article.estimated_ielts_band) : "N/A"}
                />
              </CardContent>
            </Card>
          )}



          {article.pdf_base64 ? (
            <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr] items-start">
              <div className="space-y-6">
                {renderArticleCardContent(false)}
              </div>
              <div className="lg:sticky lg:top-6 lg:max-h-[calc(100vh-48px)] overflow-hidden rounded-md border border-[#cfd5cc] dark:border-border shadow-sm bg-[#f5f5f0] dark:bg-card">
                <iframe
                  src={`data:application/pdf;base64,${article.pdf_base64}#toolbar=1`}
                  className="w-full h-[85vh] border-0"
                  title={article.pdf_filename || "Original PDF"}
                />
              </div>
            </div>
          ) : (
            renderArticleCardContent(false)
          )}

          <Card className="rounded-md shadow-sm">
            <CardHeader>
              <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
                <div>
                  <CardTitle className="text-lg">Vocabulary to Learn</CardTitle>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Saved words and AI candidates from this article.
                  </p>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {vocabularyNotice ? <Notice tone={vocabularyNotice.tone} message={vocabularyNotice.message} /> : null}
              {updateSavedVocabularyMutation.error ? (
                <Notice tone="error" message={updateSavedVocabularyMutation.error.message} />
              ) : null}

              {/* VocabularyPanel replaces massive list and filter rendering */}
              <VocabularyPanel
                vocabularies={savedArticleVocabulary}
                candidates={candidates}
                articleContent={article.content}
                candidateNotesByKey={candidateNotesByKey}
                savingCandidateKey={savingCandidateKey}
                savedCandidateKeys={savedCandidateKeys}
                savedVocabularyCandidates={savedVocabularyCandidates}
                saveMutationPending={saveMutation.isPending}
                candidateNoteMutationPending={candidateNoteMutation.isPending}
                candidateNoteMutationVariables={candidateNoteMutation.variables}
                deleteCandidateNoteMutationPending={deleteCandidateNoteMutation.isPending}
                deleteCandidateNoteMutationVariables={deleteCandidateNoteMutation.variables}
                onSaveCandidate={(candidate) => saveMutation.mutate(candidate)}
                onSaveCandidateNote={(candidate, note) => candidateNoteMutation.mutate({ candidate, note })}
                onDeleteCandidateNote={(candidate) => deleteCandidateNoteMutation.mutate(candidate)}
                aiProvider={provider}
                aiModel={selectedModel}
                onSaveVocabNote={(vocabItem, note) =>
                  updateSavedVocabularyMutation.mutate({
                    id: vocabItem.id,
                    payload: { personal_note: note }
                  })
                }
                savingVocabNoteId={
                  updateSavedVocabularyMutation.isPending
                    ? updateSavedVocabularyMutation.variables?.id ?? null
                    : null
                }
                onConfirmError={(err) =>
                  setConfirmDialog({
                    isOpen: true,
                    title: "Error",
                    description: err,
                  })
                }
              />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="quiz" className="space-y-6 mt-0">
          <div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr] items-start">
            <div className="lg:sticky lg:top-6 lg:max-h-[calc(100vh-48px)] lg:overflow-y-auto lg:pr-2 [scrollbar-width:thin]">
              {renderArticleCardContent(true)}
            </div>
            <div className="lg:sticky lg:top-6 lg:max-h-[calc(100vh-48px)] lg:overflow-y-auto lg:pl-2 [scrollbar-width:thin]">
              <QuizPanel
                questions={questions}
                isLoading={questionsQuery.isLoading}
                isGenerating={generateQuestionsMutation.isPending}
                onGenerate={() => generateQuestionsMutation.mutate()}
                onShowEvidence={handleShowEvidence}
              />
            </div>
          </div>
        </TabsContent>
      </Tabs>

      {/* Manual Vocabulary Overlay Dialog */}
      {!isQuizMode && manualVocabDraft ? (
        <ManualVocabularyPopup
          draft={manualVocabDraft}
          enriching={explainManualVocabMutation.isPending}
          saving={saveManualVocabularyMutation.isPending}
          onChange={(patch) => setManualVocabDraft((current) => (current ? { ...current, ...patch } : current))}
          onExplain={() =>
            explainManualVocabMutation.mutate({
              text: manualVocabDraft.text,
              sentence: manualVocabDraft.sentence,
              context: contextAroundSentence(article.content, manualVocabDraft.sentence),
            })
          }
          onSave={() => saveManualVocabularyMutation.mutate(manualVocabDraft)}
          onClose={() => setManualVocabDraft(null)}
        />
      ) : null}

      <ConfirmationDialog
        isOpen={confirmDialog.isOpen}
        onClose={() => setConfirmDialog((prev) => ({ ...prev, isOpen: false }))}
        onConfirm={confirmDialog.onConfirm}
        title={confirmDialog.title}
        description={confirmDialog.description}
        tone={confirmDialog.tone}
        confirmText={confirmDialog.confirmText}
      />
    </div>
  );
}



function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-md bg-muted px-3 py-2">
      <span className="text-sm font-semibold text-muted-foreground">{label}</span>
      <span className="font-extrabold text-foreground">{value}</span>
    </div>
  );
}

function ReaderShell({ text }: { text: string }) {
  return (
    <div className="rounded-md border bg-card px-4 py-12 text-center text-sm font-semibold text-muted-foreground shadow-sm">
      {text}
    </div>
  );
}
