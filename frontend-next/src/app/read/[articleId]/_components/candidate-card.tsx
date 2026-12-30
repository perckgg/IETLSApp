"use client";

import React, { useState, useEffect } from "react";
import { Loader2, BookmarkPlus, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { runtimeApiClient } from "@/lib/api/runtime";
import type { VocabularyCandidate, VocabularyCandidateNote } from "@/lib/api/types";
import {
  contextSentenceForCandidate,
  contextAroundSentence,
  candidateAnchorId,
  relatedTerms,
  renderExampleSentence,
  posClass,
  VocabularyExplanation,
} from "../_lib/text-processing";

interface CandidateCardProps {
  candidate: VocabularyCandidate;
  articleContent: string;
  note: VocabularyCandidateNote | null;
  saving: boolean;
  saved: boolean;
  onSave: () => void;
  savingNote: boolean;
  deletingNote: boolean;
  onSaveNote: (note: string) => void;
  onDeleteNote: () => void;
  aiProvider?: string;
  aiModel?: string;
  onError?: (message: string) => void;
}

export const CandidateCard = React.memo(({
  candidate,
  articleContent,
  note,
  saving,
  saved,
  onSave,
  savingNote,
  deletingNote,
  onSaveNote,
  onDeleteNote,
  aiProvider,
  aiModel,
  onError,
}: CandidateCardProps) => {
  const contextSentence = contextSentenceForCandidate(articleContent, candidate);
  const [noteDraft, setNoteDraft] = useState(note?.note ?? "");
  const [isExplaining, setIsExplaining] = useState(false);
  const [explanation, setExplanation] = useState<VocabularyExplanation | null>(null);
  const [explainError, setExplainError] = useState<string | null>(null);
  const [isGeneratingNote, setIsGeneratingNote] = useState(false);

  useEffect(() => {
    setNoteDraft(note?.note ?? "");
  }, [note?.note]);

  const handleAIExplain = async () => {
    setIsExplaining(true);
    setExplainError(null);
    try {
      const result = await runtimeApiClient().explainVocabulary(
        {
          text: candidate.word_or_phrase,
          sentence: contextSentence || undefined,
          context: contextSentence
            ? contextAroundSentence(articleContent, contextSentence)
            : articleContent.slice(0, 3900),
        },
        {
          provider: aiProvider,
          model: aiModel,
        }
      );
      setExplanation(result as VocabularyExplanation);
    } catch (err) {
      const error = err as Error;
      setExplainError(error?.message || "Failed to generate AI explanation.");
    } finally {
      setIsExplaining(false);
    }
  };

  const handleAIGenNote = async () => {
    setIsGeneratingNote(true);
    try {
      let activeExplanation = explanation;
      if (!activeExplanation) {
        const result = await runtimeApiClient().explainVocabulary(
          {
            text: candidate.word_or_phrase,
            sentence: contextSentence || undefined,
            context: contextSentence
              ? contextAroundSentence(articleContent, contextSentence)
              : articleContent.slice(0, 3900),
          },
          {
            provider: aiProvider,
            model: aiModel,
          }
        );
        activeExplanation = result as VocabularyExplanation;
        setExplanation(activeExplanation);
      }
      
      const vi = activeExplanation.definition_vi || "";
      const noteText = activeExplanation.usage_note || "";
      const ex = activeExplanation.example_sentence || "";
      
      let noteContent = "";
      if (vi) noteContent += `Nghĩa: ${vi}`;
      if (noteText) noteContent += `\nLưu ý: ${noteText}`;
      if (ex) noteContent += `\nVí dụ: ${ex}`;
      
      setNoteDraft(noteContent.trim());
    } catch (err) {
      const error = err as Error;
      if (onError) {
        onError(error?.message || "Failed to generate AI note.");
      }
    } finally {
      setIsGeneratingNote(false);
    }
  };

  const related = relatedTerms(candidate);

  return (
    <div id={candidateAnchorId(candidate)} className="scroll-mt-24 rounded-md border bg-background p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="break-words text-lg font-extrabold">{candidate.word_or_phrase}</h3>
          <div className="mt-1 flex flex-wrap gap-2">
            {candidate.part_of_speech ? (
              <Badge variant="outline" className={posClass(candidate, "badge")}>
                {candidate.part_of_speech}
              </Badge>
            ) : null}
            {candidate.cefr_level ? <Badge variant="outline">{candidate.cefr_level}</Badge> : null}
            <Badge variant="outline">{candidate.priority_score}/10</Badge>
          </div>
        </div>
        {saved ? (
          <Badge variant="outline" className="border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200">
            Saved
          </Badge>
        ) : (
          <Button
            type="button"
            variant="outline"
            size="icon"
            onClick={onSave}
            disabled={saving}
            aria-label={`Save ${candidate.word_or_phrase}`}
          >
            {saving ? (
              <Loader2 className="size-4 animate-spin" aria-hidden={true} />
            ) : (
              <BookmarkPlus className="size-4" aria-hidden={true} />
            )}
          </Button>
        )}
      </div>
      {candidate.simple_explanation ? (
        <p className="mt-3 text-sm leading-6 text-muted-foreground">{candidate.simple_explanation}</p>
      ) : null}
      {contextSentence ? (
        <blockquote className="mt-3 rounded-md bg-muted p-3 text-sm leading-6 text-foreground">
          {renderExampleSentence(contextSentence, candidate)}
        </blockquote>
      ) : null}
      {related.length ? (
        <div className="mt-3 rounded-md border bg-muted/45 px-3 py-2">
          <p className="text-xs font-bold uppercase text-muted-foreground">Related</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {related.map((item) => (
              <span
                key={item}
                className="rounded-md border border-primary/20 bg-background px-2.5 py-1 text-xs font-semibold text-primary shadow-sm"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      ) : null}

      <div className="mt-3 flex items-center gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={handleAIExplain}
          disabled={isExplaining}
          className="h-8 text-xs flex items-center gap-1.5 border-purple-200 hover:bg-purple-50 hover:text-purple-700 dark:border-purple-900 dark:hover:bg-purple-950 dark:hover:text-purple-400"
        >
          {isExplaining ? (
            <Loader2 className="size-3.5 animate-spin" />
          ) : (
            <Sparkles className="size-3.5" />
          )}
          AI Explain
        </Button>
      </div>

      {explanation ? (
        <div className="mt-3 rounded-md border border-purple-200/50 bg-gradient-to-br from-purple-50/40 to-indigo-50/30 p-3.5 dark:border-purple-900/30 dark:from-purple-950/10 dark:to-indigo-950/10 shadow-sm animate-in fade-in slide-in-from-top-1 duration-200">
          <div className="flex items-center gap-1.5 text-xs font-bold uppercase text-purple-700 dark:text-purple-400">
            <Sparkles className="size-3.5" />
            <span>AI Explanation</span>
          </div>
          
          <div className="mt-2.5 space-y-2.5 text-sm">
            {explanation.definition_vi ? (
              <div>
                <span className="font-semibold text-foreground">Nghĩa tiếng Việt: </span>
                <span className="text-foreground font-medium">{explanation.definition_vi}</span>
              </div>
            ) : null}

            {explanation.definition_en ? (
              <div>
                <span className="font-semibold text-foreground">English definition: </span>
                <span className="text-muted-foreground">{explanation.definition_en}</span>
              </div>
            ) : null}
            
            {explanation.usage_note ? (
              <div className="rounded border border-purple-100 bg-purple-50/50 p-2 dark:border-purple-950 dark:bg-purple-950/30">
                <span className="font-semibold text-purple-800 dark:text-purple-300">Learning Note: </span>
                <span className="text-muted-foreground text-xs leading-5 block mt-0.5">{explanation.usage_note}</span>
              </div>
            ) : null}
            
            {explanation.example_sentence ? (
              <div className="text-xs italic text-muted-foreground border-l-2 border-purple-300 pl-2 py-0.5 dark:border-purple-800">
                &ldquo;{explanation.example_sentence}&rdquo;
              </div>
            ) : null}
          </div>
        </div>
      ) : null}

      {explainError ? (
        <div className="mt-3 rounded-md border border-rose-200 bg-rose-50/50 p-3 text-xs text-rose-700 dark:border-rose-900/30 dark:bg-rose-950/20 dark:text-rose-400">
          {explainError}
        </div>
      ) : null}

      <div className="mt-3 rounded-md border border-primary/15 bg-primary/[0.03] p-3">
        <div className="flex items-center justify-between gap-3">
          <p className="text-xs font-bold uppercase text-muted-foreground">Personal note</p>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={handleAIGenNote}
              disabled={isGeneratingNote}
              className="h-7 px-2 text-xs flex items-center gap-1 text-purple-700 hover:text-purple-800 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
            >
              {isGeneratingNote ? (
                <Loader2 className="size-3 animate-spin" />
              ) : (
                <Sparkles className="size-3" />
              )}
              AI Gen Note
            </Button>
            {note?.note ? (
              <Badge variant="outline" className="border-primary/25 bg-background text-primary">
                noted
              </Badge>
            ) : null}
          </div>
        </div>
        <Textarea
          value={noteDraft}
          onChange={(event) => setNoteDraft(event.target.value)}
          rows={3}
          maxLength={1000}
          placeholder="Your memory hook, Vietnamese meaning, or personal example..."
          className="mt-2 bg-background text-sm"
        />
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold text-muted-foreground">{noteDraft.length}/1000</span>
          <div className="flex gap-2">
            {note?.note ? (
              <Button type="button" variant="outline" size="sm" onClick={onDeleteNote} disabled={deletingNote}>
                Clear
              </Button>
            ) : null}
            <Button
              type="button"
              size="sm"
              onClick={() => onSaveNote(noteDraft)}
              disabled={savingNote || noteDraft.trim() === (note?.note ?? "").trim()}
            >
              {savingNote ? <Loader2 className="size-3.5 animate-spin" aria-hidden={true} /> : null}
              Save note
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
});

CandidateCard.displayName = "CandidateCard";
