"use client";

import React, { useState, useEffect, useMemo } from "react";
import { Loader2, HelpCircle, Sparkles, Clock, RotateCcw, CheckCircle2, XCircle } from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ConfirmationDialog } from "@/components/ui/confirmation-dialog";
import type { ComprehensionQuestion } from "@/lib/api/types";

interface QuizPanelProps {
  questions: ComprehensionQuestion[];
  isLoading: boolean;
  isGenerating: boolean;
  onGenerate: () => void;
  onShowEvidence: (quote: string) => void;
}

export const QuizPanel = React.memo(({
  questions,
  isLoading,
  isGenerating,
  onGenerate,
  onShowEvidence,
}: QuizPanelProps) => {
  const [userAnswers, setUserAnswers] = useState<Record<number, string>>({});
  const [timeLeft, setTimeLeft] = useState(20 * 60);
  const [timerActive, setTimerActive] = useState(false);
  const [quizSubmitted, setQuizSubmitted] = useState(false);
  const [isMockTest, setIsMockTest] = useState(false);

  const [confirmDialog, setConfirmDialog] = useState<{
    isOpen: boolean;
    title: string;
    description: string;
  }>({ isOpen: false, title: "", description: "" });

  // Quiz timer
  useEffect(() => {
    let interval: NodeJS.Timeout | null = null;
    if (timerActive && timeLeft > 0) {
      interval = setInterval(() => {
        setTimeLeft((prev) => {
          if (prev <= 1) {
            setTimerActive(false);
            setQuizSubmitted(true);
            setConfirmDialog({
              isOpen: true,
              title: "Time is Up!",
              description: "Your IELTS Practice Quiz has been auto-submitted.",
            });
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [timerActive, timeLeft]);

  const handleSelectAnswer = (questionId: number, answer: string) => {
    if (quizSubmitted) return;
    setUserAnswers((prev) => ({
      ...prev,
      [questionId]: answer,
    }));
  };

  const handleResetQuiz = () => {
    setUserAnswers({});
    setQuizSubmitted(false);
    setTimeLeft(20 * 60);
    setTimerActive(false);
  };

  const handleSubmitQuiz = () => {
    if (Object.keys(userAnswers).length < questions.length) {
      setConfirmDialog({
        isOpen: true,
        title: "Submit Quiz",
        description: "Please answer all questions before submitting.",
      });
      return;
    }
    setQuizSubmitted(true);
    setTimerActive(false);
  };

  const isAnswerCorrect = (q: ComprehensionQuestion, selectedOption: string) => {
    if (!selectedOption) return false;
    const correct = q.correct_answer.trim();
    const selected = selectedOption.trim();
    
    if (correct.toLowerCase() === selected.toLowerCase()) {
      return true;
    }
    
    if (correct.length === 1 && /^[A-D]$/i.test(correct)) {
      const pattern = new RegExp(`^${correct}[\\s\\)\\.\\-].*`, "i");
      if (pattern.test(selected)) {
        return true;
      }
    }
    
    if (selected.length === 1 && /^[A-D]$/i.test(selected)) {
      const pattern = new RegExp(`^${selected}[\\s\\)\\.\\-].*`, "i");
      if (pattern.test(correct)) {
        return true;
      }
    }
    
    return false;
  };

  const score = useMemo(() => {
    if (!quizSubmitted) return 0;
    let correctCount = 0;
    questions.forEach((q) => {
      if (isAnswerCorrect(q, userAnswers[q.id])) {
        correctCount++;
      }
    });
    return correctCount;
  }, [quizSubmitted, questions, userAnswers]);

  if (isLoading) {
    return (
      <Card className="border border-primary/15 bg-card/60 backdrop-blur-sm p-8 text-center shadow-md">
        <Loader2 className="size-8 animate-spin mx-auto text-primary mb-4" />
        <p className="font-semibold text-muted-foreground">Loading quiz questions...</p>
      </Card>
    );
  }

  if (questions.length === 0) {
    return (
      <Card className="border border-primary/15 bg-card/60 backdrop-blur-sm p-8 text-center shadow-md">
        <HelpCircle className="size-12 mx-auto text-primary/40 mb-4" />
        <h3 className="text-lg font-bold mb-2">No Practice Quiz Yet</h3>
        <p className="text-sm text-muted-foreground mb-6 max-w-md mx-auto">
          Test your IELTS reading comprehension! Generate 5 custom questions (3 True/False/Not Given, 2 Multiple Choice) based on this article.
        </p>
        <Button
          onClick={onGenerate}
          disabled={isGenerating}
          className="w-full sm:w-auto"
        >
          {isGenerating ? (
            <>
              <Loader2 className="size-4 animate-spin mr-2" />
              Generating Quiz...
            </>
          ) : (
            <>
              <Sparkles className="size-4 mr-2" />
              Generate AI Quiz
            </>
          )}
        </Button>
      </Card>
    );
  }

  const formatTimeLeft = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  };

  return (
    <div className="space-y-6">
      {/* Timer & Mode Selector */}
      <Card className="border border-primary/10 shadow-sm bg-card overflow-hidden">
        <CardContent className="p-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Clock className="size-5 text-primary" />
            <div>
              <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground block">Practice Mode</span>
              <div className="flex gap-2 mt-1">
                <button
                  type="button"
                  onClick={() => {
                    if (timerActive) return;
                    setIsMockTest(false);
                    setTimerActive(false);
                  }}
                  className={`px-3 py-1.5 text-xs font-bold rounded border transition-all ${
                    !isMockTest ? "bg-primary text-white border-primary" : "bg-background text-muted-foreground border-border hover:bg-muted"
                  }`}
                  disabled={timerActive || quizSubmitted}
                >
                  Study Mode
                </button>
                <button
                  type="button"
                  onClick={() => {
                    if (timerActive) return;
                    setIsMockTest(true);
                    setTimeLeft(20 * 60);
                  }}
                  className={`px-3 py-1.5 text-xs font-bold rounded border transition-all ${
                    isMockTest ? "bg-purple-600 text-white border-purple-600" : "bg-background text-muted-foreground border-border hover:bg-muted"
                  }`}
                  disabled={timerActive || quizSubmitted}
                >
                  Mock Test (20m)
                </button>
              </div>
            </div>
          </div>

          {isMockTest && (
            <div className="flex items-center gap-3 w-full sm:w-auto justify-end">
              <div className={`font-mono text-xl font-extrabold px-3 py-1.5 rounded-lg border ${
                timeLeft < 120 ? "text-red-500 border-red-200 bg-red-50 animate-pulse" : "text-foreground bg-muted border-border"
              }`}>
                {formatTimeLeft(timeLeft)}
              </div>
              {!timerActive && !quizSubmitted && (
                <Button
                  type="button"
                  size="sm"
                  className="bg-purple-600 hover:bg-purple-700 text-white font-bold h-9 px-4"
                  onClick={() => setTimerActive(true)}
                >
                  Start Test
                </Button>
              )}
              {timerActive && (
                <Badge className="bg-emerald-500 text-white font-bold py-1 px-2.5">
                  Live
                </Badge>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {isMockTest && !timerActive && !quizSubmitted ? (
        <Card className="border border-dashed border-purple-200/60 bg-purple-50/5 p-8 text-center shadow-xs rounded-lg">
          <Clock className="size-12 mx-auto text-purple-400 mb-4 animate-bounce" />
          <h3 className="text-lg font-extrabold text-foreground mb-2">Ready to Start Mock Test?</h3>
          <p className="text-sm text-muted-foreground mb-6 max-w-sm mx-auto">
            You will have exactly 20 minutes to read the article and answer all 5 questions. The test will auto-submit when the timer hits zero.
          </p>
          <Button
            type="button"
            onClick={() => setTimerActive(true)}
            className="bg-purple-600 hover:bg-purple-700 text-white font-extrabold px-6"
          >
            Start 20m Timer Now
          </Button>
        </Card>
      ) : (
        <>
          {quizSubmitted && (
            <Card className="border-emerald-500/30 bg-emerald-500/5 shadow-md overflow-hidden">
              <CardContent className="p-6">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div>
                    <p className="text-sm font-semibold text-muted-foreground">Your Score</p>
                    <p className="text-3xl font-extrabold text-foreground mt-1">
                      {score} <span className="text-lg font-medium text-muted-foreground">/ {questions.length}</span>
                    </p>
                  </div>
                  <div className="flex-1 max-w-[200px]">
                    <div className="h-2 w-full bg-muted rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          score === questions.length ? "bg-emerald-500" : score >= 3 ? "bg-amber-500" : "bg-rose-500"
                        }`}
                        style={{ width: `${(score / questions.length) * 100}%` }}
                      />
                    </div>
                    <p className="text-xs font-semibold text-muted-foreground mt-2">
                      {score === questions.length ? "Perfect Score! Amazing!" : score >= 3 ? "Good job! Keep it up!" : "Review the text and try again!"}
                    </p>
                  </div>
                  <Button variant="outline" size="sm" onClick={handleResetQuiz} className="flex items-center gap-2">
                    <RotateCcw className="size-4" /> Retake Quiz
                  </Button>
                </div>
              </CardContent>
            </Card>
          )}

          <div className="space-y-6">
            {questions.map((q, qIndex) => {
              const selected = userAnswers[q.id];
              
              return (
                <Card key={q.id} className="border border-primary/10 shadow-sm overflow-hidden">
                  <CardHeader className="pb-3 bg-muted/30">
                    <div className="flex items-start justify-between gap-3">
                      <div className="space-y-1">
                        <span className="text-xs font-bold uppercase tracking-wider text-primary">
                          Question {qIndex + 1} • {q.type === "true_false_not_given" ? "True / False / Not Given" : "Multiple Choice"}
                        </span>
                        <h4 className="text-base font-bold text-foreground leading-snug">
                          {q.question_text}
                        </h4>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent className="pt-4 space-y-3">
                    <div className="grid gap-2">
                      {q.choices.map((option: string, optIndex: number) => {
                        const isOptionSelected = selected === option;
                        const isOptionCorrect = isAnswerCorrect(q, option);
                        
                        const letterPrefixes = ["A", "B", "C", "D"];
                        const defaultLetter = letterPrefixes[optIndex] || String(optIndex + 1);
                        const hasLetterPrefix = /^[A-D][\)\.\-\s]/i.test(option);
                        const displayLetter = hasLetterPrefix ? option.slice(0, 1).toUpperCase() : defaultLetter;
                        
                        // Clean option text
                        let displayText = option;
                        if (hasLetterPrefix) {
                          const match = option.match(/^[A-D][\)\.\-\s]+\s*(.*)/i);
                          if (match && match[1]) {
                            displayText = match[1];
                          }
                        }
                        
                        let optionStyle = "border bg-card hover:bg-muted/40 text-left px-4 py-3 text-sm rounded-md font-medium transition-all duration-200";
                        let indicatorNode = null;
                        
                        if (quizSubmitted) {
                          if (isOptionCorrect) {
                            optionStyle = "border-emerald-500 bg-emerald-500/10 text-emerald-950 dark:text-emerald-200 font-semibold text-left px-4 py-3 text-sm rounded-md transition-all duration-200";
                            indicatorNode = <CheckCircle2 className="size-4 text-emerald-600 dark:text-emerald-400 shrink-0 ml-auto" />;
                          } else if (isOptionSelected) {
                            optionStyle = "border-rose-500 bg-rose-500/10 text-rose-950 dark:text-rose-200 font-semibold text-left px-4 py-3 text-sm rounded-md transition-all duration-200";
                            indicatorNode = <XCircle className="size-4 text-rose-600 dark:text-rose-400 shrink-0 ml-auto" />;
                          } else {
                            optionStyle = "border opacity-60 bg-card text-left px-4 py-3 text-sm rounded-md font-medium transition-all duration-200 cursor-not-allowed";
                          }
                        } else if (isOptionSelected) {
                          optionStyle = "border-primary bg-primary/5 text-primary font-semibold text-left px-4 py-3 text-sm rounded-md transition-all duration-200";
                        }
                        
                        return (
                          <button
                            key={option}
                            type="button"
                            disabled={quizSubmitted}
                            onClick={() => handleSelectAnswer(q.id, option)}
                            className={`flex items-center gap-3 w-full ${optionStyle}`}
                          >
                            <span className="flex size-5 items-center justify-center rounded-full border border-current text-xs shrink-0">
                              {displayLetter}
                            </span>
                            <span className="flex-1">{displayText}</span>
                            {indicatorNode}
                          </button>
                        );
                      })}
                    </div>

                    {quizSubmitted && (
                      <div className="mt-4 p-4 rounded-md bg-muted/50 border text-sm space-y-3">
                        <div className="flex items-center justify-between gap-3">
                          <p className="font-bold flex items-center gap-1.5 text-foreground">
                            <Sparkles className="size-4 text-amber-500" /> Explanation:
                          </p>
                          {q.evidence_quote && (
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              className="h-7 text-xs font-bold border-amber-300 bg-amber-50 hover:bg-amber-100 text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:hover:bg-amber-950/60 dark:text-amber-200 flex items-center gap-1"
                              onClick={() => onShowEvidence(q.evidence_quote!)}
                            >
                              <Sparkles className="size-3 text-amber-500" />
                              Show Evidence
                            </Button>
                          )}
                        </div>
                        <p className="text-muted-foreground leading-relaxed">
                          {q.explanation}
                        </p>
                        {q.evidence_quote && (
                          <div className="text-xs text-muted-foreground/80 italic border-t pt-2 mt-2 leading-relaxed">
                            Evidence: &ldquo;{q.evidence_quote}&rdquo;
                          </div>
                        )}
                      </div>
                    )}
                  </CardContent>
                </Card>
              );
            })}
          </div>

          {!quizSubmitted && (
            <div className="flex justify-end pt-4">
              <Button
                type="button"
                onClick={handleSubmitQuiz}
                disabled={Object.keys(userAnswers).length < questions.length}
                size="lg"
                className="w-full sm:w-auto font-bold"
              >
                Submit Answers
              </Button>
            </div>
          )}
        </>
      )}

      <ConfirmationDialog
        isOpen={confirmDialog.isOpen}
        onClose={() => setConfirmDialog((prev) => ({ ...prev, isOpen: false }))}
        title={confirmDialog.title}
        description={confirmDialog.description}
      />
    </div>
  );
});

QuizPanel.displayName = "QuizPanel";
