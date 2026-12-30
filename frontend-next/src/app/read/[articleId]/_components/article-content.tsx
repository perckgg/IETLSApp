"use client";

import React, { useState, useEffect, useRef, useMemo } from "react";
import { Loader2, Trash2, Highlighter, X, Save } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import type {
  VocabularyCandidate,
  ArticleHighlight,
} from "@/lib/api/types";
import {
  ParagraphSlice,
  AiTextRange,
  UserTextRange,
  SelectionDraft,
  splitParagraphsWithOffsets,
  buildAiRanges,
  splitHighlightAroundAi,
  posClass,
  getHighlightClass,
  getHighlightBadge,
  getArticleSelectionDraft,
} from "../_lib/text-processing";

interface ArticleContentProps {
  content: string;
  annotatedCandidates: VocabularyCandidate[];
  highlights: ArticleHighlight[];
  isQuizMode: boolean;
  fontSize?: "sm" | "base" | "lg";
  paperTheme?: "default" | "sepia" | "night";
  onCandidateClick: (candidate: VocabularyCandidate) => void;
  onHighlightDelete: (highlightId: string) => void;
  onHighlightNoteSave: (highlightId: string, note: string) => void;
  savingHighlightNoteId: string | null;
  onSelectionChange: (draft: SelectionDraft | null) => void;
  onDoubleClickWord: (event: React.MouseEvent<HTMLDivElement>) => void;
}

const FONT_SIZE_CLASSES = {
  sm: "text-[0.98rem] leading-[1.72] sm:text-[1.03rem]",
  base: "text-[1.08rem] leading-[1.8] sm:text-[1.16rem]",
  lg: "text-[1.22rem] leading-[1.86] sm:text-[1.3rem]",
} as const;

const PAPER_TEXT_CLASSES = {
  default: "text-[#1c1711] dark:text-[#e6edf3]",
  sepia: "text-[#3b2f21]",
  night: "text-[#e6edf3]",
} as const;

export const ArticleContent = React.memo(({
  content,
  annotatedCandidates,
  highlights,
  isQuizMode,
  fontSize = "base",
  paperTheme = "default",
  onCandidateClick,
  onHighlightDelete,
  onHighlightNoteSave,
  savingHighlightNoteId,
  onSelectionChange,
  onDoubleClickWord,
}: ArticleContentProps) => {
  const paragraphs = useMemo(() => {
    return splitParagraphsWithOffsets(content);
  }, [content]);

  const captureArticleSelection = () => {
    window.setTimeout(() => {
      onSelectionChange(getArticleSelectionDraft(content));
    }, 0);
  };

  return (
    <article
      className={`relative z-0 mx-auto max-w-3xl space-y-8 font-reader ${FONT_SIZE_CLASSES[fontSize]} ${PAPER_TEXT_CLASSES[paperTheme]}`}
      onMouseUp={!isQuizMode ? captureArticleSelection : undefined}
      onKeyUp={!isQuizMode ? captureArticleSelection : undefined}
      onDoubleClick={!isQuizMode ? onDoubleClickWord : undefined}
    >
      {paragraphs.map((paragraph) => (
        <div key={paragraph.startOffset} data-article-start={paragraph.startOffset}>
          {renderAnnotatedText(
            paragraph,
            annotatedCandidates,
            highlights,
            !isQuizMode ? onCandidateClick : () => {},
            (highlight) => !isQuizMode && onHighlightDelete(highlight.id),
            (highlight, note) => !isQuizMode && onHighlightNoteSave(highlight.id, note),
            savingHighlightNoteId,
          )}
        </div>
      ))}
    </article>
  );
});

ArticleContent.displayName = "ArticleContent";

type LocalAiTextRange = AiTextRange & { highlight?: ArticleHighlight };
type TextRange = LocalAiTextRange | UserTextRange;

function renderAnnotatedText(
  paragraph: ParagraphSlice,
  candidates: VocabularyCandidate[],
  highlights: ArticleHighlight[],
  onCandidateClick: (candidate: VocabularyCandidate) => void,
  onHighlightDelete: (highlight: ArticleHighlight) => void,
  onHighlightNoteSave: (highlight: ArticleHighlight, note: string) => void,
  savingHighlightNoteId: string | null,
): React.ReactNode[] {
  const paragraphStart = paragraph.startOffset;
  const paragraphEnd = paragraph.startOffset + paragraph.text.length;
  const aiRanges = buildAiRanges(paragraph.text, paragraphStart, candidates);
  
  // Associate overlapping user highlights with AI ranges
  const aiRangesWithHighlight = aiRanges.map((aiRange) => {
    const overlappingHighlight = highlights.find((h) =>
      rangesOverlap(h.start_offset, h.end_offset, aiRange.start, aiRange.end)
    );
    return { ...aiRange, highlight: overlappingHighlight };
  });

  const userRanges = highlights.flatMap((highlight) =>
    splitHighlightAroundAi(highlight, paragraphStart, paragraphEnd, aiRanges),
  );
  const ranges: TextRange[] = [...aiRangesWithHighlight, ...userRanges].sort((a, b) => {
    if (a.start !== b.start) {
      return a.start - b.start;
    }
    return a.type === "ai" ? -1 : 1;
  });
  const nodes: React.ReactNode[] = [];
  let cursor = paragraphStart;

  ranges.forEach((range, index) => {
    if (range.end <= cursor) {
      return;
    }
    if (range.start > cursor) {
      nodes.push(
        <span key={`text-${cursor}`} data-article-start={cursor}>
          {paragraph.text.slice(cursor - paragraphStart, range.start - paragraphStart)}
        </span>,
      );
    }

    const start = Math.max(range.start, cursor);
    const label = paragraph.text.slice(start - paragraphStart, range.end - paragraphStart);
    if (range.type === "ai") {
      const aiRange = range as LocalAiTextRange;
      nodes.push(
        <VocabularyHover
          key={`ai-${range.start}-${range.end}-${index}`}
          label={label}
          startOffset={start}
          candidate={range.candidate}
          onClick={() => onCandidateClick(range.candidate)}
          highlight={aiRange.highlight}
          onHighlightDelete={
            aiRange.highlight ? () => onHighlightDelete(aiRange.highlight!) : undefined
          }
          onHighlightNoteSave={
            aiRange.highlight
              ? (note) => onHighlightNoteSave(aiRange.highlight!, note)
              : undefined
          }
          savingHighlightNote={
            aiRange.highlight ? savingHighlightNoteId === aiRange.highlight.id : false
          }
        />,
      );
    } else {
      nodes.push(
        <UserHighlight
          key={`user-${range.highlight.id}-${range.start}-${range.end}`}
          label={label}
          startOffset={start}
          highlight={range.highlight}
          onDelete={() => onHighlightDelete(range.highlight)}
          onSaveNote={(note) => onHighlightNoteSave(range.highlight, note)}
          savingNote={savingHighlightNoteId === range.highlight.id}
        />,
      );
    }
    cursor = range.end;
  });

  if (cursor < paragraphEnd) {
    nodes.push(
      <span key={`text-${cursor}`} data-article-start={cursor}>
        {paragraph.text.slice(cursor - paragraphStart)}
      </span>,
    );
  }

  return nodes.length ? nodes : [paragraph.text];
}

function rangesOverlap(startA: number, endA: number, startB: number, endB: number): boolean {
  return startA < endB && startB < endA;
}

// Sub component: VocabularyHover
function VocabularyHover({
  label,
  startOffset,
  candidate,
  onClick,
  highlight,
  onHighlightDelete,
  onHighlightNoteSave,
  savingHighlightNote,
}: {
  label: string;
  startOffset: number;
  candidate: VocabularyCandidate;
  onClick: () => void;
  highlight?: ArticleHighlight;
  onHighlightDelete?: () => void;
  onHighlightNoteSave?: (note: string) => void;
  savingHighlightNote?: boolean;
}) {
  const [noteDraft, setNoteDraft] = useState(highlight?.note ?? "");

  useEffect(() => {
    setNoteDraft(highlight?.note ?? "");
  }, [highlight?.note]);

  return (
    <span className="group/vocab relative inline" data-article-start={startOffset}>
      <mark
        role="button"
        tabIndex={0}
        data-article-start={startOffset}
        className={`inline cursor-pointer px-1.5 py-0.5 font-semibold transition duration-200 ease-out hover:-translate-y-0.5 hover:scale-[1.04] hover:shadow-[0_0_18px_rgba(20,184,166,0.28)] focus:outline-none focus:ring-2 focus:ring-primary/35 ${
          highlight
            ? `rounded-[3px] border-b-2 ${getHighlightClass(highlight.color)}`
            : posClass(candidate, "mark")
        }`}
        onClick={onClick}
        onKeyDown={(event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            onClick();
          }
        }}
      >
        {label}
      </mark>
      <span className="absolute left-1/2 top-full z-50 mt-2 hidden w-80 -translate-x-1/2 rounded-md border bg-popover p-3 text-left text-sm leading-5 text-popover-foreground shadow-lg group-hover/vocab:block">
        <span className="block font-extrabold">{candidate.word_or_phrase}</span>
        <span className="mt-1 flex flex-wrap gap-1">
          {candidate.part_of_speech ? (
            <span className={`rounded-sm px-1.5 py-0.5 text-xs font-semibold ${posClass(candidate, "chip")}`}>
              {candidate.part_of_speech}
            </span>
          ) : null}
          {candidate.cefr_level ? (
            <span className="rounded-sm border px-1.5 py-0.5 text-xs font-semibold">
              {candidate.cefr_level}
            </span>
          ) : null}
          <span className="rounded-sm border px-1.5 py-0.5 text-xs font-semibold">
            {candidate.priority_score}/10
          </span>
        </span>
        {candidate.simple_explanation ? (
          <span className="mt-2 block text-muted-foreground">{candidate.simple_explanation}</span>
        ) : null}

        {highlight ? (
          <span className="block mt-3 border-t pt-2.5" onMouseUp={(e) => e.stopPropagation()}>
            <span className="flex items-center justify-between gap-2">
              <span className="text-[10px] font-extrabold uppercase tracking-wider text-muted-foreground">Highlight Type</span>
              {getHighlightBadge(highlight.color)}
            </span>
            <Textarea
              value={noteDraft}
              onChange={(e) => setNoteDraft(e.target.value)}
              onBlur={() => {
                const val = noteDraft.trim();
                if (val !== (highlight.note ?? "").trim()) {
                  onHighlightNoteSave?.(val);
                }
              }}
              placeholder="Why did you highlight this?"
              className="mt-1.5 bg-background text-xs h-14 min-h-0 resize-none p-1.5"
              onClick={(e) => e.stopPropagation()}
            />
            <span className="mt-2 flex items-center justify-between gap-2">
              <span className="text-[10px] text-muted-foreground">{noteDraft.length}/1000</span>
              {noteDraft.trim() !== (highlight.note ?? "").trim() && (
                <Button
                  type="button"
                  size="sm"
                  className="h-6 px-2 text-[10px]"
                  onClick={(e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    onHighlightNoteSave?.(noteDraft.trim());
                  }}
                  disabled={savingHighlightNote}
                >
                  {savingHighlightNote && <Loader2 className="size-3 animate-spin mr-1" />}
                  Save Note
                </Button>
              )}
            </span>
            <button
              type="button"
              className="mt-2 inline-flex h-7 w-full items-center justify-center gap-1.5 rounded bg-red-50 text-[11px] font-extrabold text-red-900 hover:bg-red-100 dark:bg-red-950/40 dark:text-red-200 dark:hover:bg-red-950/60 transition animate-fade-in"
              onClick={(e) => {
                e.preventDefault();
                e.stopPropagation();
                onHighlightDelete?.();
              }}
            >
              <Trash2 className="size-3" />
              Remove Highlight
            </button>
          </span>
        ) : null}
      </span>
    </span>
  );
}

// Sub component: UserHighlight
function UserHighlight({
  label,
  startOffset,
  highlight,
  onDelete,
  onSaveNote,
  savingNote,
}: {
  label: string;
  startOffset: number;
  highlight: ArticleHighlight;
  onDelete: () => void;
  onSaveNote: (note: string) => void;
  savingNote: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [noteDraft, setNoteDraft] = useState(highlight.note ?? "");
  const closeTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    setNoteDraft(highlight.note ?? "");
  }, [highlight.note]);

  useEffect(
    () => () => {
      if (closeTimer.current) {
        clearTimeout(closeTimer.current);
      }
    },
    [],
  );

  function showPopup() {
    if (closeTimer.current) {
      clearTimeout(closeTimer.current);
      closeTimer.current = null;
    }
    setOpen(true);
  }

  function scheduleClosePopup() {
    if (closeTimer.current) {
      clearTimeout(closeTimer.current);
    }
    closeTimer.current = setTimeout(() => setOpen(false), 140);
  }

  return (
    <span
      className="relative inline"
      data-article-start={startOffset}
      onMouseEnter={showPopup}
      onMouseLeave={scheduleClosePopup}
      onFocus={showPopup}
      onBlur={scheduleClosePopup}
    >
      <mark
        data-article-start={startOffset}
        tabIndex={0}
        className={`rounded-[3px] border-b-2 ${getHighlightClass(highlight.color)} inline px-1 py-0.5 shadow-[0_0_0_1px_rgba(0,0,0,0.03)] transition duration-150 hover:shadow-[0_0_16px_rgba(0,0,0,0.1)]`}
      >
        {label}
        {highlight.note ? <span className="sr-only"> Note: {highlight.note}</span> : null}
      </mark>
      <span
        className={`absolute left-1/2 top-full z-[70] w-80 -translate-x-1/2 pt-2 ${open ? "block" : "hidden"}`}
        onMouseEnter={showPopup}
        onMouseLeave={scheduleClosePopup}
        onMouseUp={(event) => event.stopPropagation()}
        onKeyUp={(event) => event.stopPropagation()}
      >
        <span className="block rounded-md border border-amber-300 bg-popover p-2 text-left text-sm leading-5 text-popover-foreground shadow-xl">
          <span className="flex items-start gap-2">
            <span className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-md bg-amber-100 text-amber-900">
              <Highlighter className="size-4" aria-hidden={true} />
            </span>
            <span className="min-w-0 flex-1">
              <span className="block font-extrabold">Saved highlight</span>
              <span className="mt-1 line-clamp-2 block text-xs text-muted-foreground">
                {highlight.selected_text}
              </span>
            </span>
          </span>
          <span className="block mt-2 rounded-md border bg-background/70 p-2">
            <span className="mb-1 flex items-center justify-between gap-2">
              <span className="text-xs font-extrabold uppercase text-muted-foreground">Highlight Type</span>
              {getHighlightBadge(highlight.color)}
            </span>
            <Textarea
              value={noteDraft}
              onChange={(event) => setNoteDraft(event.target.value)}
              rows={3}
              maxLength={1000}
              placeholder="Why did this line matter?"
              className="bg-background text-sm"
            />
            <span className="mt-2 flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-muted-foreground">{noteDraft.length}/1000</span>
              <span className="flex gap-2">
                {highlight.note ? (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    className="h-8"
                    onClick={(event) => {
                      event.preventDefault();
                      event.stopPropagation();
                      setNoteDraft("");
                      onSaveNote("");
                    }}
                    disabled={savingNote}
                  >
                    <X className="size-3.5" aria-hidden={true} />
                    Clear
                  </Button>
                ) : null}
                <Button
                  type="button"
                  size="sm"
                  className="h-8"
                  onClick={(event) => {
                    event.preventDefault();
                    event.stopPropagation();
                    onSaveNote(noteDraft);
                  }}
                  disabled={savingNote || noteDraft.trim() === (highlight.note ?? "").trim()}
                >
                  {savingNote ? (
                    <Loader2 className="size-3.5 animate-spin" aria-hidden={true} />
                  ) : (
                    <Save className="size-3.5" aria-hidden={true} />
                  )}
                  Save
                </Button>
              </span>
            </span>
          </span>
          <button
            type="button"
            className="mt-2 inline-flex h-8 w-full items-center justify-center gap-2 rounded-md border border-red-200 bg-red-50 px-2 text-xs font-extrabold text-red-900 transition hover:bg-red-100 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-200 dark:hover:bg-red-950/60"
            onMouseDown={(event) => event.preventDefault()}
            onClick={(event) => {
              event.preventDefault();
              event.stopPropagation();
              onDelete();
              setOpen(false);
            }}
          >
            <Trash2 className="size-3.5" aria-hidden={true} />
            Remove highlight
          </button>
        </span>
      </span>
    </span>
  );
}
