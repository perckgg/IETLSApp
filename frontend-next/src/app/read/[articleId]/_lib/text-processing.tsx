import React from "react";
import { Badge } from "@/components/ui/badge";
import type {
  VocabularyCandidate,
  VocabularyRead,
  Article,
  ArticleHighlight,
} from "@/lib/api/types";

export type AiTextRange = {
  type: "ai";
  start: number;
  end: number;
  candidate: VocabularyCandidate;
};

export type UserTextRange = {
  type: "user";
  start: number;
  end: number;
  highlight: ArticleHighlight;
};

// Types used by text selection
export type SelectionDraft = {
  startOffset: number;
  endOffset: number;
  selectedText: string;
  position: { x: number; y: number };
  note: string;
};

export type ManualVocabDraft = {
  text: string;
  sentence: string;
  position: { x: number; y: number };
  startOffset: number;
  endOffset: number;
  lemma: string;
  partOfSpeech: string;
  definitionEn: string;
  definitionVi: string;
  note: string;
  difficulty: number;
};

export type ParagraphSlice = {
  text: string;
  startOffset: number;
};

export type VocabularyExplanation = {
  word_or_phrase?: string;
  lemma?: string;
  part_of_speech?: string;
  definition_en?: string;
  definition_vi?: string;
  difficulty?: number;
  usage_note?: string;
  example_sentence?: string;
};


export function buildAiRanges(
  text: string,
  paragraphStart: number,
  candidates: VocabularyCandidate[],
): AiTextRange[] {
  const matchTerms = buildVocabularyMatchTerms(candidates);
  if (!matchTerms.length) {
    return [];
  }

  const pattern = new RegExp(`\\b(${matchTerms.map(({ term }) => escapeRegex(term)).join("|")})\\b`, "gi");
  const ranges: AiTextRange[] = [];
  let match: RegExpExecArray | null;

  while ((match = pattern.exec(text)) !== null) {
    const label = match[0];
    const candidate = matchTerms.find(({ term }) => term.toLowerCase() === label.toLowerCase())?.candidate;
    if (!candidate) {
      continue;
    }
    const start = paragraphStart + match.index;
    const end = start + label.length;
    if (!ranges.some((range) => rangesOverlap(range.start, range.end, start, end))) {
      ranges.push({ type: "ai", start, end, candidate });
    }
  }

  return ranges;
}

export function splitHighlightAroundAi(
  highlight: ArticleHighlight,
  paragraphStart: number,
  paragraphEnd: number,
  aiRanges: AiTextRange[],
): UserTextRange[] {
  const start = Math.max(highlight.start_offset, paragraphStart);
  const end = Math.min(highlight.end_offset, paragraphEnd);
  if (end <= start) {
    return [];
  }

  let segments = [{ start, end }];
  for (const aiRange of aiRanges) {
    segments = segments.flatMap((segment) => subtractRange(segment, aiRange));
  }

  return segments
    .filter((segment) => segment.end > segment.start)
    .map((segment) => ({ type: "user", ...segment, highlight }));
}

export function subtractRange(
  segment: { start: number; end: number },
  blocker: { start: number; end: number },
): Array<{ start: number; end: number }> {
  if (!rangesOverlap(segment.start, segment.end, blocker.start, blocker.end)) {
    return [segment];
  }
  return [
    { start: segment.start, end: Math.min(segment.end, blocker.start) },
    { start: Math.max(segment.start, blocker.end), end: segment.end },
  ].filter((item) => item.end > item.start);
}

export function rangesOverlap(startA: number, endA: number, startB: number, endB: number): boolean {
  return startA < endB && startB < endA;
}

export function buildVocabularyMatchTerms(candidates: VocabularyCandidate[]): Array<{
  term: string;
  candidate: VocabularyCandidate;
}> {
  const seen = new Set<string>();
  const terms: Array<{ term: string; candidate: VocabularyCandidate }> = [];

  for (const candidate of candidates.slice(0, 80)) {
    const candidateTerms = candidateSurfaceForms(candidate);
    for (const term of candidateTerms) {
      const normalized = term.toLowerCase();
      if (normalized.length < 3 || seen.has(normalized)) {
        continue;
      }
      seen.add(normalized);
      terms.push({ term, candidate });
    }
  }

  return terms.sort((a, b) => b.term.length - a.term.length);
}

export function candidateSurfaceForms(candidate: VocabularyCandidate): string[] {
  const baseTerms = [candidate.word_or_phrase, candidate.lemma || ""]
    .map((item) => item.trim())
    .filter((item, index, list) => item.length >= 3 && list.indexOf(item) === index);
  const forms = new Set<string>();

  for (const term of baseTerms) {
    forms.add(term);
    if (/^[a-zA-Z]+$/.test(term)) {
      for (const form of englishInflections(term)) {
        forms.add(form);
      }
    }
  }

  return Array.from(forms);
}

export function englishInflections(base: string): string[] {
  const lower = base.toLowerCase();
  const forms = new Set<string>();

  forms.add(`${lower}s`);
  forms.add(`${lower}ed`);
  forms.add(`${lower}ing`);

  if (lower.endsWith("e") && lower.length > 3) {
    forms.add(`${lower.slice(0, -1)}ing`);
    forms.add(`${lower}d`);
  }
  if (lower.endsWith("y") && lower.length > 3 && !isVowel(lower.at(-2) || "")) {
    forms.add(`${lower.slice(0, -1)}ies`);
    forms.add(`${lower.slice(0, -1)}ied`);
  }
  if (/(s|x|z|ch|sh)$/.test(lower)) {
    forms.add(`${lower}es`);
  }
  if (shouldDoubleFinalConsonant(lower)) {
    const doubled = `${lower}${lower.at(-1)}`;
    forms.add(`${doubled}ed`);
    forms.add(`${doubled}ing`);
  }

  return Array.from(forms);
}

export function shouldDoubleFinalConsonant(value: string): boolean {
  if (value.length < 3 || value.length > 8) {
    return false;
  }
  const last = value.at(-1) || "";
  const middle = value.at(-2) || "";
  const first = value.at(-3) || "";
  if (!/[bcdfghjklmnpqrstvwxyz]/.test(last) || ["w", "x", "y"].includes(last)) {
    return false;
  }
  return !isVowel(first) && isVowel(middle);
}

export function isVowel(value: string): boolean {
  return /^[aeiou]$/i.test(value);
}

export function splitParagraphsWithOffsets(content: string): ParagraphSlice[] {
  const parts = content.split(/(\r?\n\s*\r?\n)/);
  const paragraphs: ParagraphSlice[] = [];
  let offset = 0;

  for (const part of parts) {
    const firstContentIndex = part.search(/\S/);
    if (firstContentIndex >= 0) {
      let endIndex = part.length;
      while (endIndex > firstContentIndex && /\s/.test(part[endIndex - 1])) {
        endIndex -= 1;
      }
      paragraphs.push({
        text: part.slice(firstContentIndex, endIndex),
        startOffset: offset + firstContentIndex,
      });
    }
    offset += part.length;
  }

  return paragraphs;
}

export function splitParagraphs(content: string): string[] {
  return splitParagraphsWithOffsets(content).map((paragraph) => paragraph.text);
}

export function getArticleSelectionDraft(content: string): SelectionDraft | null {
  const selection = window.getSelection();
  if (!selection) {
    return null;
  }
  if (selection.isCollapsed) {
    return null;
  }
  if (!selection.anchorNode || !selection.focusNode) {
    return null;
  }
  if (selection.rangeCount < 1) {
    return null;
  }

  const anchorOffset = selectionPointToArticleOffset(selection.anchorNode, selection.anchorOffset);
  const focusOffset = selectionPointToArticleOffset(selection.focusNode, selection.focusOffset);
  if (anchorOffset === null || focusOffset === null) {
    return null;
  }

  let startOffset = Math.min(anchorOffset, focusOffset);
  let endOffset = Math.max(anchorOffset, focusOffset);
  while (startOffset < endOffset && /\s/.test(content[startOffset] ?? "")) {
    startOffset += 1;
  }
  while (endOffset > startOffset && /\s/.test(content[endOffset - 1] ?? "")) {
    endOffset -= 1;
  }

  const selectedText = content.slice(startOffset, endOffset);
  if (selectedText.length < 2) {
    return null;
  }

  const rect = selection.getRangeAt(0).getBoundingClientRect();
  if (!rect.width && !rect.height) {
    return null;
  }

  return {
    startOffset,
    endOffset,
    selectedText,
    position: selectionPopupPosition(rect),
    note: "",
  };
}

export function selectionPopupPosition(rect: DOMRect): { x: number; y: number } {
  return {
    x: rect.left + rect.width / 2 - 140,
    y: rect.top - 48,
  };
}

export function selectionPointToArticleOffset(node: Node, offset: number): number | null {
  const element = node.nodeType === Node.TEXT_NODE ? node.parentElement : node instanceof Element ? node : null;
  const marker = element?.closest<HTMLElement>("[data-article-start]");
  if (!marker) {
    return null;
  }

  const base = Number(marker.dataset.articleStart);
  if (!Number.isFinite(base)) {
    return null;
  }

  if (node.nodeType === Node.TEXT_NODE) {
    return base + offset;
  }

  const childNodes = Array.from(marker.childNodes);
  const textBefore = childNodes
    .slice(0, offset)
    .reduce((total, child) => total + (child.textContent?.length ?? 0), 0);
  return base + textBefore;
}

export function escapeRegex(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

export function relatedTerms(candidate: VocabularyCandidate): string[] {
  const items = [...(candidate.paraphrases ?? []), ...(candidate.collocations ?? [])]
    .map((item) => item.trim())
    .filter(Boolean);
  return Array.from(new Set(items)).slice(0, 5);
}

export function candidateAnchorId(candidate: VocabularyCandidate): string {
  return `vocab-card-${candidateKey(candidate)}`;
}

export function candidateKey(candidate: VocabularyCandidate): string {
  const raw = candidate.id || candidate.word_or_phrase;
  const slug = raw.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  return slug || "item";
}

export function noteKey(wordOrPhrase: string): string {
  return wordOrPhrase.toLowerCase().trim().split(/\s+/).join(" ");
}

export function getArticleImageUrl(article: Article): string | null {
  return article.hero_image_url || article.image_url || article.thumbnail_url || null;
}

export function vocabularyToCandidate(item: VocabularyRead): VocabularyCandidate {
  return {
    id: `saved-${item.id}`,
    article_id: item.source_article_id,
    word_or_phrase: item.word_or_phrase,
    lemma: item.lemma,
    part_of_speech: item.part_of_speech,
    cefr_level: null,
    item_type: item.part_of_speech,
    priority_score: Math.max(1, Math.min(10, item.difficulty * 2)),
    reason: item.personal_note,
    ielts_topic: item.ielts_topic,
    simple_explanation: item.definition_vi || item.definition_en,
    original_sentence: item.saved_sentence,
    paragraph_index: null,
    collocations: [],
    example_sentences: item.saved_sentence ? [item.saved_sentence] : [],
    paraphrases: [],
    created_at: item.created_at,
  };
}

export function manualDraftToCandidate(draft: ManualVocabDraft, topic: string | null): VocabularyCandidate {
  return {
    id: `manual-${draft.startOffset}-${draft.endOffset}`,
    article_id: null,
    word_or_phrase: draft.text,
    lemma: draft.lemma || draft.text,
    part_of_speech: draft.partOfSpeech || "word",
    cefr_level: null,
    item_type: draft.partOfSpeech || "word",
    priority_score: Math.max(1, Math.min(10, draft.difficulty * 2)),
    reason: draft.note || null,
    ielts_topic: topic,
    simple_explanation: draft.definitionVi || draft.definitionEn || null,
    original_sentence: draft.sentence,
    paragraph_index: null,
    collocations: [],
    example_sentences: draft.sentence ? [draft.sentence] : [],
    paraphrases: [],
    created_at: null,
  };
}

export function mergeVocabularyCandidates(
  aiCandidates: VocabularyCandidate[],
  savedCandidates: VocabularyCandidate[],
  manualCandidate: VocabularyCandidate | null,
): VocabularyCandidate[] {
  const merged: VocabularyCandidate[] = [];
  const seen = new Set<string>();

  for (const candidate of [manualCandidate, ...savedCandidates, ...aiCandidates]) {
    if (!candidate) {
      continue;
    }
    const key = noteKey(candidate.word_or_phrase);
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);
    merged.push(candidate);
  }

  return merged;
}

export function filterArticleVocabulary(
  items: VocabularyRead[],
  search: string,
  posFilter: string,
  sourceFilter: string,
): VocabularyRead[] {
  if (sourceFilter === "ai") {
    return [];
  }

  const normalizedSearch = normalizeFilterText(search);
  return items.filter((item) => {
    const pos = normalizeFilterText(item.part_of_speech || "word");
    const matchesPos = posFilter === "all" || pos === posFilter;
    const haystack = normalizeFilterText(
      [
        item.word_or_phrase,
        item.lemma,
        item.part_of_speech,
        item.definition_en,
        item.definition_vi,
        item.saved_sentence,
        item.personal_note,
        item.ielts_topic,
      ]
        .filter(Boolean)
        .join(" "),
    );
    return matchesPos && (!normalizedSearch || haystack.includes(normalizedSearch));
  });
}

export function filterCandidateVocabulary(
  items: VocabularyCandidate[],
  search: string,
  posFilter: string,
  sourceFilter: string,
): VocabularyCandidate[] {
  if (sourceFilter === "saved") {
    return [];
  }

  const normalizedSearch = normalizeFilterText(search);
  return items.filter((item) => {
    const pos = normalizeFilterText(item.part_of_speech || item.item_type || "word");
    const matchesPos = posFilter === "all" || pos === posFilter;
    const haystack = normalizeFilterText(
      [
        item.word_or_phrase,
        item.lemma,
        item.part_of_speech,
        item.item_type,
        item.simple_explanation,
        item.original_sentence,
        item.ielts_topic,
        ...(item.collocations ?? []),
        ...(item.paraphrases ?? []),
      ]
        .filter(Boolean)
        .join(" "),
    );
    return matchesPos && (!normalizedSearch || haystack.includes(normalizedSearch));
  });
}

export function articleVocabularyPosOptions(candidates: VocabularyCandidate[]): string[] {
  const options = new Set<string>();
  for (const candidate of candidates) {
    const value = normalizeFilterText(candidate.part_of_speech || candidate.item_type || "");
    if (value) {
      options.add(value);
    }
  }
  return Array.from(options).sort();
}

export function normalizeFilterText(value: string): string {
  return value.toLowerCase().trim().replace(/\s+/g, " ");
}

export function applyManualVocabularyExplanation(
  draft: ManualVocabDraft,
  response: Record<string, unknown>,
): ManualVocabDraft {
  return {
    ...draft,
    text: jsonString(response.word_or_phrase) || draft.text,
    lemma: jsonString(response.lemma) || draft.lemma,
    partOfSpeech: jsonString(response.part_of_speech) || draft.partOfSpeech,
    definitionEn: jsonString(response.definition_en) || draft.definitionEn,
    definitionVi: jsonString(response.definition_vi) || draft.definitionVi,
    note: jsonString(response.usage_note) || draft.note,
    difficulty: clampDifficulty(jsonNumber(response.difficulty) ?? draft.difficulty),
  };
}

export function sentenceForSelection(content: string, startOffset: number, endOffset: number): string {
  const leftBoundary = Math.max(
    content.lastIndexOf(".", startOffset - 1),
    content.lastIndexOf("!", startOffset - 1),
    content.lastIndexOf("?", startOffset - 1),
    content.lastIndexOf("\n", startOffset - 1),
  );
  const rightCandidates = [".", "!", "?", "\n"]
    .map((char) => content.indexOf(char, endOffset))
    .filter((index) => index >= 0);
  const rightBoundary = rightCandidates.length ? Math.min(...rightCandidates) + 1 : content.length;
  const sentence = content
    .slice(leftBoundary >= 0 ? leftBoundary + 1 : 0, rightBoundary)
    .replace(/\s+/g, " ")
    .trim();

  return sentence || content.slice(startOffset, endOffset).trim();
}

export function contextAroundSelection(content: string, startOffset: number, endOffset: number): string {
  const margin = 700;
  return content
    .slice(Math.max(0, startOffset - margin), Math.min(content.length, endOffset + margin))
    .replace(/\s+/g, " ")
    .trim();
}

export function contextAroundSentence(content: string, sentence: string): string {
  const index = content.indexOf(sentence);
  if (index < 0) {
    return sentence;
  }
  return contextAroundSelection(content, index, index + sentence.length);
}

export function normalizeSelectedVocabularyText(value: string): string {
  return value.replace(/\s+/g, " ").trim().replace(/^[`"'([{]+|[`"',.;:!?)]}]+$/g, "");
}

export function jsonString(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

export function jsonNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim()) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

export function clampDifficulty(value: number): number {
  return Math.min(5, Math.max(1, Math.round(value)));
}

export function contextSentenceForCandidate(content: string, candidate: VocabularyCandidate): string {
  const sentences = splitSentences(content);
  const candidateStems = significantStems(candidate.word_or_phrase);

  const exact = sentences.find((sentence) =>
    sentence.toLowerCase().includes(candidate.word_or_phrase.toLowerCase()),
  );
  if (exact) {
    return exact;
  }

  if (candidateStems.length) {
    const stemMatch = sentences.find((sentence) => {
      const sentenceStems = significantStems(sentence);
      return candidateStems.every((stem) => sentenceStems.includes(stem));
    });
    if (stemMatch) {
      return stemMatch;
    }
  }

  const original = candidate.original_sentence?.trim();
  return original || "";
}

export function splitSentences(content: string): string[] {
  return splitParagraphs(content).flatMap((paragraph) =>
    paragraph
      .replace(/\s+/g, " ")
      .split(/(?<=[.!?])\s+(?=[A-Z0-9"'“‘])/)
      .map((sentence) => sentence.trim())
      .filter(Boolean),
  );
}

export function significantStems(value: string): string[] {
  return value
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .map((token) => token.trim())
    .filter((token) => token.length >= 3)
    .map(stemToken);
}

export function stemToken(token: string): string {
  if (token.endsWith("ing") && token.length > 5) {
    return token.slice(0, -3);
  }
  if (token.endsWith("ed") && token.length > 4) {
    return token.slice(0, -2).replace(/e$/, "");
  }
  if (token.endsWith("es") && token.length > 4) {
    return token.slice(0, -2);
  }
  if (token.endsWith("s") && token.length > 3) {
    return token.slice(0, -1);
  }
  return token.replace(/e$/, "");
}

export function posBucket(
  candidate: VocabularyCandidate,
): "noun" | "verb" | "phrasal" | "adjective" | "adverb" | "phrase" | "word" {
  const value = `${candidate.part_of_speech || ""} ${candidate.item_type || ""}`.toLowerCase();
  if (value.includes("phrasal") || value.includes("phrase verb")) {
    return "phrasal";
  }
  if (value.includes("verb")) {
    return "verb";
  }
  if (value.includes("adverb")) {
    return "adverb";
  }
  if (["adjective", "participle", "descriptive"].some((label) => value.includes(label))) {
    return "adjective";
  }
  if (["phrase", "collocation", "signpost"].some((label) => value.includes(label))) {
    return "phrase";
  }
  if (value.includes("noun")) {
    return "noun";
  }
  return "word";
}

export function posClass(candidate: VocabularyCandidate, usage: "mark" | "chip" | "badge" | "example"): string {
  const bucket = posBucket(candidate);
  const classes = {
    noun: {
      mark: "rounded-[3px] border-b-2 border-blue-500/60 bg-blue-50/75 text-blue-950 hover:bg-blue-100",
      chip: "rounded-[3px] border-b border-blue-500/40 bg-blue-50 text-blue-900",
      badge: "rounded-[3px] border-blue-200 bg-blue-50 text-blue-900",
      example: "bg-blue-100 text-blue-950 ring-1 ring-blue-300",
    },
    verb: {
      mark: "rounded-[3px] border-b-2 border-emerald-500/60 bg-emerald-50/75 text-emerald-950 hover:bg-emerald-100",
      chip: "rounded-[3px] border-b border-emerald-500/40 bg-emerald-50 text-emerald-900",
      badge: "rounded-[3px] border-emerald-200 bg-emerald-50 text-emerald-900",
      example: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
    },
    phrasal: {
      mark: "rounded-[3px] border-b-2 border-indigo-500/65 bg-indigo-50/80 text-indigo-950 hover:bg-indigo-100",
      chip: "rounded-[3px] border-b border-indigo-500/45 bg-indigo-50 text-indigo-900",
      badge: "rounded-[3px] border-indigo-200 bg-indigo-50 text-indigo-900",
      example: "bg-indigo-100 text-indigo-950 ring-1 ring-indigo-300",
    },
    adjective: {
      mark: "rounded-[3px] border-b-2 border-orange-600/70 bg-orange-100/85 text-orange-950 hover:bg-orange-200",
      chip: "rounded-[3px] border-b border-orange-600/45 bg-orange-100 text-orange-950",
      badge: "rounded-[3px] border-orange-300 bg-orange-100 text-orange-950",
      example: "bg-orange-200 text-orange-950 ring-1 ring-orange-400",
    },
    adverb: {
      mark: "rounded-[3px] border-b-2 border-violet-500/60 bg-violet-50/80 text-violet-950 hover:bg-violet-100",
      chip: "rounded-[3px] border-b border-violet-500/40 bg-violet-50 text-violet-900",
      badge: "rounded-[3px] border-violet-200 bg-violet-50 text-violet-900",
      example: "bg-violet-100 text-violet-950 ring-1 ring-violet-300",
    },
    phrase: {
      mark: "rounded-[3px] border-b-2 border-rose-500/60 bg-rose-50/80 text-rose-950 hover:bg-rose-100",
      chip: "rounded-[3px] border-b border-rose-500/40 bg-rose-50 text-rose-900",
      badge: "rounded-[3px] border-rose-200 bg-rose-50 text-rose-900",
      example: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
    },
    word: {
      mark: "rounded-[3px] border-b-2 border-slate-500/55 bg-slate-50/85 text-slate-950 hover:bg-slate-100",
      chip: "rounded-[3px] border-b border-slate-500/35 bg-slate-50 text-slate-900",
      badge: "rounded-[3px] border-slate-200 bg-slate-50 text-slate-900",
      example: "bg-slate-200 text-slate-950 ring-1 ring-slate-300",
    },
  };
  return classes[bucket][usage];
}

export function difficultyFromPriority(priority: number): number {
  if (priority >= 8) {
    return 5;
  }
  if (priority >= 6) {
    return 4;
  }
  if (priority >= 4) {
    return 3;
  }
  return 2;
}

export function getHighlightClass(color: string | undefined): string {
  const defaultClass = "border-amber-500 bg-amber-100/70 text-amber-950 hover:bg-amber-200/80";
  if (!color) return defaultClass;
  
  switch (color.toLowerCase()) {
    case "green":
    case "emerald":
      return "border-emerald-500 bg-emerald-100/70 text-emerald-950 hover:bg-emerald-200/80";
    case "red":
    case "rose":
      return "border-rose-500 bg-rose-100/70 text-rose-950 hover:bg-rose-200/80";
    case "yellow":
    case "amber":
    default:
      return defaultClass;
  }
}

export function getHighlightBadge(color: string | undefined) {
  const defaultBadge = (
    <Badge variant="outline" className="h-5 px-1.5 text-[10px] border-amber-200 bg-amber-50 text-amber-950">
      Evidence
    </Badge>
  );
  if (!color) return defaultBadge;
  
  switch (color.toLowerCase()) {
    case "green":
    case "emerald":
      return (
        <Badge variant="outline" className="h-5 px-1.5 text-[10px] border-emerald-200 bg-emerald-50 text-emerald-950">
          Paraphrase
        </Badge>
      );
    case "red":
    case "rose":
      return (
        <Badge variant="outline" className="h-5 px-1.5 text-[10px] border-rose-200 bg-rose-50 text-rose-950">
          Tricky Word
        </Badge>
      );
    case "yellow":
    case "amber":
    default:
      return defaultBadge;
  }
}

export function renderExampleSentence(sentence: string, candidate: VocabularyCandidate): React.ReactNode[] {
  const terms = [candidate.word_or_phrase, candidate.lemma || ""]
    .map((item) => item.trim())
    .filter((item, index, list) => item.length >= 3 && list.indexOf(item) === index)
    .sort((a, b) => b.length - a.length);

  if (terms.length) {
    const pattern = new RegExp(`\\b(${terms.map(escapeRegex).join("|")})\\b`, "gi");
    const parts = sentence.split(pattern);
    const loweredTerms = terms.map((item) => item.toLowerCase());
    if (parts.some((part) => loweredTerms.includes(part.toLowerCase()))) {
      return parts.map((part, index) =>
        loweredTerms.includes(part.toLowerCase()) ? (
          <mark
            key={`${part}-${index}`}
            className={`rounded-sm px-1 py-0.5 font-extrabold ${posClass(candidate, "example")}`}
          >
            {part}
          </mark>
        ) : (
          part
        ),
      );
    }
  }

  const stems = significantStems(candidate.word_or_phrase);
  if (!stems.length) {
    return [sentence];
  }

  return sentence.split(/(\b[\w'-]+\b)/g).map((part, index) =>
    stems.includes(stemToken(part.toLowerCase())) ? (
      <mark
        key={`${part}-${index}`}
        className={`rounded-sm px-1 py-0.5 font-extrabold ${posClass(candidate, "example")}`}
      >
        {part}
      </mark>
    ) : (
      part
    ),
  );
}
