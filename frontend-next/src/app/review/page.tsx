"use client";

import type React from "react";
import { useCallback, useEffect, useState, useMemo } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clock3, Eye, Flame, RotateCcw, Sparkles, Trophy, CheckCircle2, History, Volume2 } from "lucide-react";
import { runtimeApiClient } from "@/lib/api/runtime";
import type { ReviewRating, VocabularyRead } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

import { Notice } from "@/components/ui/notice";

const ratings: { id: ReviewRating; label: string; interval: string; className: string }[] = [
  {
    id: "again",
    label: "Again",
    interval: "1d",
    className:
      "text-red-700 border-red-200 bg-red-50 hover:bg-red-100/50 dark:text-red-300 dark:border-red-900/50 dark:bg-red-950/30 dark:hover:bg-red-950/50",
  },
  {
    id: "hard",
    label: "Hard",
    interval: "x1.2",
    className:
      "text-amber-700 border-amber-200 bg-amber-50 hover:bg-amber-100/50 dark:text-amber-300 dark:border-amber-900/50 dark:bg-amber-950/30 dark:hover:bg-amber-950/50",
  },
  {
    id: "good",
    label: "Good",
    interval: "ease",
    className:
      "text-emerald-700 border-emerald-200 bg-emerald-50 hover:bg-emerald-100/50 dark:text-emerald-300 dark:border-emerald-900/50 dark:bg-emerald-950/30 dark:hover:bg-emerald-950/50",
  },
  {
    id: "easy",
    label: "Easy",
    interval: "fast",
    className:
      "text-blue-700 border-blue-200 bg-blue-50 hover:bg-blue-100/50 dark:text-blue-300 dark:border-blue-900/50 dark:bg-blue-950/30 dark:hover:bg-blue-950/50",
  },
];

export default function ReviewPage() {
  const queryClient = useQueryClient();
  const [showBack, setShowBack] = useState(false);
  const [studyMode, setStudyMode] = useState<"srs" | "practice" | "quiz">("srs");
  const [practiceIndex, setPracticeIndex] = useState(0);
  const [practiceList, setPracticeList] = useState<VocabularyRead[]>([]);
  const [sessionReviewedCount, setSessionReviewedCount] = useState(0);
  const [sessionHistory, setSessionHistory] = useState<{ id: string; word: string; rating: string; time: string }[]>([]);
  const [quizIndex, setQuizIndex] = useState(0);
  const [quizSelectedOption, setQuizSelectedOption] = useState<string | null>(null);
  const [quizScore, setQuizScore] = useState({ correct: 0, total: 0 });
  const [quizDeck, setQuizDeck] = useState<
    { id: string; word: string; prompt: string; correct: string; options: string[] }[]
  >([]);

  // Queries using React Query
  const reviewsQuery = useQuery({
    queryKey: ["due-reviews"],
    queryFn: () => runtimeApiClient().dueReviews(),
    staleTime: 30_000,
  });

  const summaryQuery = useQuery({
    queryKey: ["progress-summary"],
    queryFn: () => runtimeApiClient().progressSummary(),
    staleTime: 30_000,
  });

  const vocabularyQuery = useQuery({
    queryKey: ["vocabulary-all"],
    queryFn: () => runtimeApiClient().listVocabulary({}),
    staleTime: 60_000,
  });

  // Mutation using React Query
  const answerMutation = useMutation({
    mutationFn: ({ cardId, rating }: { cardId: string; rating: ReviewRating; word: string }) =>
      runtimeApiClient().answerReview(cardId, rating),
    onSuccess: (_, variables) => {
      void queryClient.invalidateQueries({ queryKey: ["due-reviews"] });
      void queryClient.invalidateQueries({ queryKey: ["progress-summary"] });
      void queryClient.invalidateQueries({ queryKey: ["vocabulary-all"] });

      const ratingLabel = ratings.find((r) => r.id === variables.rating)?.label || variables.rating;
      setSessionReviewedCount((prev) => prev + 1);
      setSessionHistory((prev) => [
        {
          id: `${variables.cardId}-${Date.now()}`,
          word: variables.word,
          rating: ratingLabel,
          time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        },
        ...prev.slice(0, 4),
      ]);

      setShowBack(false);
    },
  });

  const queue = useMemo(() => reviewsQuery.data ?? [], [reviewsQuery.data]);
  const summary = summaryQuery.data ?? null;
  const vocabulary = useMemo(() => vocabularyQuery.data ?? [], [vocabularyQuery.data]);
  const streak = summary?.streak ?? 0;

  const buildPracticeList = useCallback((items: VocabularyRead[]) => {
    const activeWords = items.filter((w) => w.status !== "mastered");
    const listToShuffle = activeWords.length > 0 ? activeWords : items;
    return [...listToShuffle].sort(() => Math.random() - 0.5);
  }, []);

  // Initialize practice mode list only when entering practice mode with an empty deck
  useEffect(() => {
    if (studyMode === "practice" && vocabulary.length > 0 && practiceList.length === 0) {
      setPracticeList(buildPracticeList(vocabulary));
      setPracticeIndex(0);
      setShowBack(false);
    }
  }, [studyMode, vocabulary, practiceList.length, buildPracticeList]);

  // Determine active card based on study mode
  const card = useMemo(() => {
    if (studyMode === "srs") {
      return queue[0]?.vocabulary ?? null;
    } else {
      return practiceList[practiceIndex] ?? null;
    }
  }, [studyMode, queue, practiceList, practiceIndex]);

  const dueCount = queue.length;
  const goalTotal = sessionReviewedCount + dueCount;
  const goalDone = sessionReviewedCount;
  const goalWidth = goalTotal > 0 ? `${Math.round((goalDone / goalTotal) * 100)}%` : "100%";

  const answer = useCallback(
    (rating: ReviewRating) => {
      if (!card || answerMutation.isPending) return;
      answerMutation.mutate({ cardId: card.id, rating, word: card.word_or_phrase });
    },
    [card, answerMutation],
  );

  const handleRefresh = () => {
    void reviewsQuery.refetch();
    void summaryQuery.refetch();
    void vocabularyQuery.refetch();
    setShowBack(false);
    if (studyMode === "practice") {
      setPracticeList(buildPracticeList(vocabulary));
      setPracticeIndex(0);
    }
  };

  const buildQuizDeck = useCallback((items: VocabularyRead[]) => {
    const usable = items.filter((w) => (w.definition_en || w.definition_vi)?.trim());
    if (usable.length < 4) return [];
    const shuffled = [...usable].sort(() => Math.random() - 0.5).slice(0, 10);
    return shuffled
      .map((item) => {
        const correct = (item.definition_en || item.definition_vi || "").trim();
        const uniqueDistractors = Array.from(
          new Set(
            usable
              .filter((other) => other.id !== item.id)
              .map((other) => (other.definition_en || other.definition_vi || "").trim())
              .filter((def) => def && def !== correct),
          ),
        )
          .sort(() => Math.random() - 0.5)
          .slice(0, 3);
        const options = [correct, ...uniqueDistractors].sort(() => Math.random() - 0.5);
        return {
          id: item.id,
          word: item.word_or_phrase,
          prompt: item.saved_sentence || `Choose the matching definition for "${item.word_or_phrase}":`,
          correct,
          options,
        };
      })
      .filter((q) => q.options.length >= 2);
  }, []);

  const currentQuizQuestion = quizDeck[quizIndex] ?? null;

  // Keyboard shortcut listener
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      const target = event.target;
      if (
        target instanceof HTMLElement &&
        (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT", "BUTTON"].includes(target.tagName))
      ) {
        return;
      }

      if (!card || answerMutation.isPending) {
        return;
      }

      if (event.code === "Space") {
        event.preventDefault();
        setShowBack((value) => !value);
        return;
      }

      if (studyMode === "practice" && practiceList.length > 0) {
        if (event.key === "ArrowLeft") {
          event.preventDefault();
          setShowBack(false);
          setPracticeIndex((prev) => (prev > 0 ? prev - 1 : practiceList.length - 1));
          return;
        }
        if (event.key === "ArrowRight") {
          event.preventDefault();
          setShowBack(false);
          setPracticeIndex((prev) => (prev < practiceList.length - 1 ? prev + 1 : 0));
          return;
        }
      }

      if (!showBack || studyMode !== "srs") {
        return;
      }

      const rating = ratings[Number(event.key) - 1]?.id;
      if (rating) {
        event.preventDefault();
        answer(rating);
      }
    }

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [card, showBack, answerMutation.isPending, studyMode, practiceList.length, answer]);

  // Study progress breakdown calculations
  const roadmapStats = useMemo(() => {
    const total = vocabulary.length;
    const newCount = vocabulary.filter((w) => w.status === "new").length;
    const learningCount = vocabulary.filter((w) => w.status === "learning").length;
    const masteredCount = vocabulary.filter((w) => w.status === "mastered").length;

    const newPct = total ? Math.round((newCount / total) * 100) : 0;
    const learningPct = total ? Math.round((learningCount / total) * 100) : 0;
    const masteredPct = total ? Math.round((masteredCount / total) * 100) : 0;

    return { total, newCount, learningCount, masteredCount, newPct, learningPct, masteredPct };
  }, [vocabulary]);

  const error =
    (reviewsQuery.error as Error)?.message ||
    (summaryQuery.error as Error)?.message ||
    (vocabularyQuery.error as Error)?.message ||
    (answerMutation.error as Error)?.message ||
    null;

  const isLoading = reviewsQuery.isLoading || summaryQuery.isLoading;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 border-b pb-5 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-semibold text-primary">SRS Learning</p>
          <h1 className="mt-1 text-3xl font-bold tracking-tight">Flashcards</h1>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex rounded-lg border bg-muted p-1">
            <button
              onClick={() => {
                setStudyMode("srs");
                setShowBack(false);
              }}
              className={cn(
                "rounded-md px-3 py-1.5 text-xs font-bold transition-all",
                studyMode === "srs"
                  ? "bg-primary text-primary-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              SRS Due ({dueCount})
            </button>
            <button
              onClick={() => {
                setStudyMode("practice");
                setPracticeList(buildPracticeList(vocabulary));
                setPracticeIndex(0);
                setShowBack(false);
              }}
              className={cn(
                "rounded-md px-3 py-1.5 text-xs font-bold transition-all",
                studyMode === "practice"
                  ? "bg-primary text-primary-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              Practice Mode
            </button>
            <button
              onClick={() => {
                setStudyMode("quiz");
                setQuizDeck(buildQuizDeck(vocabulary));
                setQuizIndex(0);
                setQuizSelectedOption(null);
                setQuizScore({ correct: 0, total: 0 });
              }}
              className={cn(
                "rounded-md px-3 py-1.5 text-xs font-bold transition-all",
                studyMode === "quiz"
                  ? "bg-primary text-primary-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              Vocab Quiz
            </button>
          </div>
          <Button
            type="button"
            variant="outline"
            onClick={handleRefresh}
            disabled={isLoading}
            className="font-bold gap-2"
          >
            <RotateCcw className={cn("size-4", isLoading && "animate-spin")} aria-hidden={true} />
            Refresh
          </Button>
        </div>
      </div>

      {error ? <Notice tone="error" message={error} /> : null}

      <section className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="space-y-5">
          {/* Progress Goal Bar */}
          {studyMode === "srs" && (
            <div className="rounded-xl border border-border/80 bg-card p-5 shadow-sm">
              <div className="flex items-center justify-between gap-4 text-sm font-bold text-foreground">
                <span className="flex items-center gap-1.5">
                  <CheckCircle2 className="size-4 text-primary" />
                  Today Goal Progress
                </span>
                <span className="text-xs text-muted-foreground">
                  {goalDone}/{goalTotal} cards completed
                </span>
              </div>
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-muted">
                <div className="h-full rounded-full bg-primary transition-all duration-500" style={{ width: goalWidth }} />
              </div>
            </div>
          )}

          {studyMode === "quiz" ? (
            <div className="rounded-2xl border border-border/80 bg-card p-6 shadow-md space-y-5">
              {quizDeck.length === 0 ? (
                <div className="py-12 text-center space-y-2">
                  <h2 className="text-xl font-extrabold">Need at least 4 saved words with definitions</h2>
                  <p className="text-sm text-muted-foreground">
                    Save a few more vocabulary cards from your articles to unlock Multiple Choice Quiz mode.
                  </p>
                </div>
              ) : currentQuizQuestion ? (
                <>
                  <div className="flex items-center justify-between border-b pb-3 text-xs font-bold text-muted-foreground">
                    <span>
                      Question {quizIndex + 1} / {quizDeck.length}
                    </span>
                    <Badge variant="secondary">
                      Score: {quizScore.correct}/{quizScore.total}
                    </Badge>
                  </div>
                  <div className="space-y-2">
                    <h2 className="text-3xl font-extrabold text-primary">{currentQuizQuestion.word}</h2>
                    <p className="text-sm text-muted-foreground italic">{currentQuizQuestion.prompt}</p>
                  </div>
                  <div className="space-y-2.5">
                    {currentQuizQuestion.options.map((opt) => {
                      const isPicked = quizSelectedOption === opt;
                      const isCorrect = opt === currentQuizQuestion.correct;
                      const answered = quizSelectedOption !== null;
                      return (
                        <button
                          key={opt}
                          type="button"
                          disabled={answered}
                          onClick={() => {
                            setQuizSelectedOption(opt);
                            setQuizScore((prev) => ({
                              correct: prev.correct + (isCorrect ? 1 : 0),
                              total: prev.total + 1,
                            }));
                          }}
                          className={cn(
                            "w-full rounded-xl border p-3.5 text-left text-sm font-medium transition",
                            !answered && "hover:border-primary/50 hover:bg-muted/40",
                            answered &&
                              isCorrect &&
                              "border-emerald-500 bg-emerald-50 text-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200",
                            answered &&
                              isPicked &&
                              !isCorrect &&
                              "border-red-500 bg-red-50 text-red-900 dark:bg-red-950/40 dark:text-red-200",
                          )}
                        >
                          {opt}
                        </button>
                      );
                    })}
                  </div>
                  {quizSelectedOption !== null && (
                    <div className="flex justify-end pt-2">
                      <Button
                        type="button"
                        onClick={() => {
                          if (quizIndex < quizDeck.length - 1) {
                            setQuizIndex((prev) => prev + 1);
                            setQuizSelectedOption(null);
                          } else {
                            setQuizDeck(buildQuizDeck(vocabulary));
                            setQuizIndex(0);
                            setQuizSelectedOption(null);
                            setQuizScore({ correct: 0, total: 0 });
                          }
                        }}
                        className="font-bold"
                      >
                        {quizIndex < quizDeck.length - 1 ? "Next Question" : "Start New Quiz"}
                      </Button>
                    </div>
                  )}
                </>
              ) : null}
            </div>
          ) : (
            <>
              {/* Interactive 3D Flip Flashcard */}
              <div 
                style={{ perspective: "1000px" }}
                className="w-full min-h-[24rem] select-none"
              >
            <div 
              onClick={() => card && setShowBack((prev) => !prev)}
              style={{ 
                transformStyle: "preserve-3d",
                transform: showBack ? "rotateY(180deg)" : "rotateY(0deg)",
                transition: "transform 0.6s cubic-bezier(0.4, 0, 0.2, 1)"
              }}
              className="relative w-full min-h-[24rem] h-full"
            >
              {/* Front Face of the Flashcard */}
              <div 
                style={{ backfaceVisibility: "hidden" }}
                className="absolute inset-0 flex flex-col items-center justify-between rounded-2xl border border-border/80 bg-card p-8 text-center shadow-md cursor-pointer hover:border-primary/30 transition-colors"
              >
                <div className="flex items-center justify-center gap-2">
                  <Sparkles className="size-5 text-primary animate-pulse" />
                  <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                    {studyMode === "srs"
                      ? "SRS Active Card"
                      : practiceList.length > 0
                        ? `Practice Card ${practiceIndex + 1}/${practiceList.length}`
                        : "Practice Deck Empty"}
                  </span>
                </div>

                {isLoading ? (
                  <div className="text-sm font-semibold text-muted-foreground animate-pulse">Loading card...</div>
                ) : card ? (
                  <div className="space-y-3 py-6">
                    <h2 className="text-5xl font-extrabold tracking-tight text-foreground break-words max-w-xl">
                      {card.word_or_phrase}
                    </h2>
                    {card.lemma && card.lemma !== card.word_or_phrase ? (
                      <p className="text-sm text-muted-foreground italic font-medium">Lemma: {card.lemma}</p>
                    ) : null}
                  </div>
                ) : (
                  <div className="space-y-3 py-6">
                    <Trophy className="size-12 text-amber-500 mx-auto" />
                    <h2 className="text-2xl font-extrabold text-foreground">
                      {studyMode === "srs" ? "No reviews due!" : "Active practice list is empty."}
                    </h2>
                    <p className="text-sm text-muted-foreground max-w-sm mx-auto font-medium">
                      {studyMode === "srs" 
                        ? "Great job! You have cleared all your spaced repetition reviews. Tap Practice Mode to continue studying."
                        : "Add more words to your vocabulary stack to review them."}
                    </p>
                  </div>
                )}

                <div className="text-xs font-bold text-muted-foreground/80 flex items-center gap-1.5 bg-muted/60 px-4 py-2 rounded-full">
                  {card ? "Click card or press SPACE to flip" : "Perfect status checked"}
                </div>
              </div>

              {/* Back Face of the Flashcard */}
              <div 
                onClick={(e) => e.stopPropagation()}
                style={{ 
                  backfaceVisibility: "hidden",
                  transform: "rotateY(180deg)"
                }}
                className="absolute inset-0 flex flex-col justify-between rounded-2xl border border-border/80 bg-card p-6 shadow-md overflow-y-auto"
              >
                {card ? (
                  <>
                    <div className="flex items-start justify-between gap-4 border-b border-border/30 pb-3">
                      <div>
                        <h3 className="text-2xl font-extrabold text-foreground break-words">{card.word_or_phrase}</h3>
                        <div className="mt-1 flex flex-wrap gap-1.5 items-center">
                          {card.part_of_speech ? (
                            <Badge variant="outline" className="capitalize text-xs font-bold bg-muted/40 px-2 py-0.5 border-border/60">
                              {card.part_of_speech}
                            </Badge>
                          ) : null}
                          <Badge variant="outline" className="text-xs font-bold bg-teal-50/30 text-teal-800 border-teal-100/60 dark:bg-teal-950/20 dark:text-teal-400 dark:border-teal-900/40">
                            {card.ielts_topic || "General"}
                          </Badge>
                        </div>
                      </div>
                      
                      <div className="flex items-center gap-2 shrink-0">
                        {/* Quick Flip Back Button */}
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => setShowBack(false)}
                          className="text-xs font-bold gap-1.5 text-muted-foreground hover:text-foreground border border-border/50 hover:bg-muted rounded-xl h-9 px-3"
                        >
                          <Eye className="size-3.5" />
                          <span>Show Question</span>
                        </Button>

                        {/* Audio Button */}
                        {card.definition_en && (
                          <Button
                            type="button"
                            variant="outline"
                            size="icon"
                            className="size-9 rounded-xl border-border/60 text-muted-foreground hover:text-foreground shrink-0"
                            onClick={() => {
                              const textToSpeech = window.speechSynthesis;
                              if (textToSpeech) {
                                const utterance = new SpeechSynthesisUtterance(card.word_or_phrase);
                                utterance.lang = "en-US";
                                textToSpeech.speak(utterance);
                              }
                            }}
                          >
                            <Volume2 className="size-4" />
                            <span className="sr-only">Pronounce word</span>
                          </Button>
                        )}
                      </div>
                    </div>

                    <div className="flex-1 py-4 space-y-4 text-sm">
                      {/* Definitions */}
                      <div className="grid gap-3 sm:grid-cols-2">
                        {card.definition_en && (
                          <div className="rounded-xl bg-muted/30 p-3.5 border border-border/40">
                            <p className="text-[10px] font-bold uppercase text-muted-foreground tracking-wider">Definition EN</p>
                            <p className="mt-1 font-medium text-foreground leading-relaxed">{card.definition_en}</p>
                          </div>
                        )}
                        {card.definition_vi && (
                          <div className="rounded-xl bg-amber-50/10 p-3.5 border border-amber-200/50 dark:border-amber-900/40">
                            <p className="text-[10px] font-bold uppercase text-amber-700/80 dark:text-amber-400 tracking-wider">Definition VI</p>
                            <p className="mt-1 font-semibold text-foreground leading-relaxed">{card.definition_vi}</p>
                          </div>
                        )}
                      </div>

                      {/* Saved Sentence */}
                      {card.saved_sentence ? (
                        <div className="rounded-xl border-l-4 border-primary bg-secondary/25 p-3.5 text-foreground">
                          <p className="text-[10px] font-bold uppercase text-primary tracking-wider mb-1">Context Sentence</p>
                          <p className="font-reader font-medium leading-relaxed italic">&ldquo;{card.saved_sentence}&rdquo;</p>
                        </div>
                      ) : null}

                      {/* Personal Note */}
                      {card.personal_note ? (
                        <div className="rounded-xl bg-muted/40 p-3.5 border border-border/40">
                          <p className="text-[10px] font-bold uppercase text-muted-foreground tracking-wider mb-1">Personal Note</p>
                          <p className="font-medium text-muted-foreground">{card.personal_note}</p>
                        </div>
                      ) : null}
                    </div>


                  </>
                ) : (
                  <div className="flex items-center justify-center h-full">
                    <p className="text-sm font-semibold text-muted-foreground">Flipped Card</p>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Rating controls / Practice controls */}
          {card && (
            <div className="space-y-3">
              {studyMode === "srs" && showBack ? (
                <div className="space-y-2">
                  <p className="text-xs font-bold text-muted-foreground uppercase tracking-wider text-center">Rate your retention</p>
                  <div className="grid gap-3 grid-cols-2 sm:grid-cols-4">
                    {ratings.map((rating, index) => (
                      <button
                        key={rating.id}
                        type="button"
                        disabled={answerMutation.isPending}
                        onClick={() => answer(rating.id)}
                        className={cn(
                          "min-h-[5rem] rounded-xl border p-3.5 text-left font-bold shadow-sm transition-all duration-200 hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60",
                          rating.className
                        )}
                      >
                        <div className="flex justify-between items-center text-[10px] opacity-75">
                          <span>Key {index + 1}</span>
                          <span className="font-mono">{rating.interval}</span>
                        </div>
                        <span className="mt-1 block text-lg">{rating.label}</span>
                      </button>
                    ))}
                  </div>
                </div>
              ) : studyMode === "practice" ? (
                <div className="flex items-center gap-3">
                  <Button
                    type="button"
                    variant="outline"
                    className="flex-1 h-12 font-bold rounded-xl"
                    onClick={() => {
                      setShowBack(false);
                      setPracticeIndex((prev) => (prev > 0 ? prev - 1 : practiceList.length - 1));
                    }}
                  >
                    Previous Card
                  </Button>
                  <Button
                    type="button"
                    className="flex-1 h-12 font-bold rounded-xl bg-primary text-primary-foreground"
                    onClick={() => {
                      setShowBack(false);
                      setPracticeIndex((prev) => (prev < practiceList.length - 1 ? prev + 1 : 0));
                    }}
                  >
                    Next Card
                  </Button>
                </div>
              ) : (
                <div className="flex justify-center">
                  <Button
                    type="button"
                    onClick={() => setShowBack(true)}
                    className="h-12 px-6 rounded-xl font-bold bg-primary text-primary-foreground shadow-md gap-2"
                  >
                    <Eye className="size-4" aria-hidden={true} />
                    Reveal Answer
                  </Button>
                </div>
              )}
            </div>
          )}
            </>
          )}
        </div>

        {/* Sidebar Panel */}
        <div className="space-y-6">
          {/* Stats Widget */}
          <aside className="rounded-2xl border border-border/80 bg-card p-5 shadow-sm">
            <h2 className="text-base font-bold text-primary mb-4">Retention Stats</h2>
            <div className="space-y-4">
              <Stat icon={Flame} label="Current Streak" value={`${streak} Days`} />
              <Stat icon={Trophy} label="Mastered Words" value={`${roadmapStats.masteredCount}`} />
              <Stat icon={Clock3} label="SRS Due Count" value={`${dueCount} active`} />
            </div>
          </aside>

          {/* Roadmap breakdown widget */}
          <aside className="rounded-2xl border border-border/80 bg-card p-5 shadow-sm">
            <h2 className="text-base font-bold text-primary mb-4">Study Roadmap</h2>
            <div className="space-y-4">
              <div className="flex justify-between text-xs font-bold text-muted-foreground">
                <span>Overall Stack Progress</span>
                <span className="text-foreground">{roadmapStats.total} words</span>
              </div>
              <div className="flex h-3 overflow-hidden rounded-full bg-muted/70">
                <div className="h-full bg-blue-500 transition-all duration-300" style={{ width: `${roadmapStats.newPct}%` }} title={`New: ${roadmapStats.newCount}`} />
                <div className="h-full bg-amber-500 transition-all duration-300" style={{ width: `${roadmapStats.learningPct}%` }} title={`Learning: ${roadmapStats.learningCount}`} />
                <div className="h-full bg-emerald-500 transition-all duration-300" style={{ width: `${roadmapStats.masteredPct}%` }} title={`Mastered: ${roadmapStats.masteredCount}`} />
              </div>
              <div className="grid grid-cols-3 gap-1 pt-1 text-[10px] font-bold text-muted-foreground">
                <span className="flex items-center gap-1.5"><span className="size-2 rounded-full bg-blue-500 shrink-0"></span> New ({roadmapStats.newCount})</span>
                <span className="flex items-center gap-1.5"><span className="size-2 rounded-full bg-amber-500 shrink-0"></span> Learn ({roadmapStats.learningCount})</span>
                <span className="flex items-center gap-1.5"><span className="size-2 rounded-full bg-emerald-500 shrink-0"></span> Done ({roadmapStats.masteredCount})</span>
              </div>
            </div>
          </aside>

          {/* Session history tracking */}
          {sessionHistory.length > 0 && (
            <aside className="rounded-2xl border border-border/80 bg-card p-5 shadow-sm">
              <div className="flex items-center gap-2 mb-3">
                <History className="size-4.5 text-primary" />
                <h2 className="text-base font-bold text-primary">Session Activity</h2>
              </div>
              <div className="space-y-2.5">
                {sessionHistory.map((item) => (
                  <div key={item.id} className="flex items-center justify-between text-xs border-b border-border/30 pb-2 last:border-0 last:pb-0">
                    <span className="font-semibold text-foreground truncate max-w-[120px]">{item.word}</span>
                    <div className="flex items-center gap-2">
                      <span className={cn(
                        "rounded-full px-2 py-0.5 text-[10px] font-bold uppercase",
                        item.rating === "Easy" && "bg-blue-50 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300",
                        item.rating === "Good" && "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300",
                        item.rating === "Hard" && "bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-300",
                        item.rating === "Again" && "bg-red-50 text-red-700 dark:bg-red-950/40 dark:text-red-300"
                      )}>
                        {item.rating}
                      </span>
                      <span className="text-[10px] text-muted-foreground">{item.time}</span>
                    </div>
                  </div>
                ))}
              </div>
            </aside>
          )}
        </div>
      </section>
    </div>
  );
}

function Stat({
  icon: Icon,
  label,
  value,
}: {
  icon: React.ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center gap-3.5">
      <span className="flex size-11 items-center justify-center rounded-xl bg-secondary text-primary shrink-0">
        <Icon className="size-5.5" aria-hidden={true} />
      </span>
      <div>
        <span className="block text-[10px] font-bold uppercase text-muted-foreground tracking-wider">{label}</span>
        <span className="mt-0.5 block text-xl font-extrabold text-foreground">{value}</span>
      </div>
    </div>
  );
}
