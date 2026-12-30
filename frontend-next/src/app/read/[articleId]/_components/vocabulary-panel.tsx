"use client";

import React, { useState, useMemo } from "react";
import { Loader2 } from "lucide-react";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import type { VocabularyRead, VocabularyCandidate, VocabularyCandidateNote } from "@/lib/api/types";
import {
  vocabularyToCandidate,
  candidateAnchorId,
  candidateKey,
  noteKey,
  posClass,
  renderExampleSentence,
  filterArticleVocabulary,
  filterCandidateVocabulary,
  articleVocabularyPosOptions,
} from "../_lib/text-processing";
import { CandidateCard } from "./candidate-card";

interface VocabularyPanelProps {
  vocabularies: VocabularyRead[];
  candidates: VocabularyCandidate[];
  articleContent: string;
  candidateNotesByKey: Map<string, VocabularyCandidateNote>;
  savingCandidateKey: string | null;
  savedCandidateKeys: Set<string>;
  savedVocabularyCandidates: VocabularyCandidate[];
  saveMutationPending: boolean;
  candidateNoteMutationPending: boolean;
  candidateNoteMutationVariables: { candidate: VocabularyCandidate; note: string } | undefined;
  deleteCandidateNoteMutationPending: boolean;
  deleteCandidateNoteMutationVariables: VocabularyCandidate | undefined;
  onSaveCandidate: (candidate: VocabularyCandidate) => void;
  onSaveCandidateNote: (candidate: VocabularyCandidate, note: string) => void;
  onDeleteCandidateNote: (candidate: VocabularyCandidate) => void;
  aiProvider: string;
  aiModel: string;
  onSaveVocabNote: (item: VocabularyRead, note: string) => void;
  savingVocabNoteId: string | null;
  onConfirmError: (message: string) => void;
}

export const VocabularyPanel = React.memo(({
  vocabularies,
  candidates,
  articleContent,
  candidateNotesByKey,
  savingCandidateKey,
  savedCandidateKeys,
  savedVocabularyCandidates,
  saveMutationPending,
  candidateNoteMutationPending,
  candidateNoteMutationVariables,
  deleteCandidateNoteMutationPending,
  deleteCandidateNoteMutationVariables,
  onSaveCandidate,
  onSaveCandidateNote,
  onDeleteCandidateNote,
  aiProvider,
  aiModel,
  onSaveVocabNote,
  savingVocabNoteId,
  onConfirmError,
}: VocabularyPanelProps) => {
  const [search, setSearch] = useState("");
  const [posFilter, setPosFilter] = useState("all");
  const [sourceFilter, setSourceFilter] = useState("all");

  const posOptions = useMemo(() => {
    return articleVocabularyPosOptions([...savedVocabularyCandidates, ...candidates]);
  }, [candidates, savedVocabularyCandidates]);

  const filteredVocabularies = useMemo(() => {
    return filterArticleVocabulary(vocabularies, search, posFilter, sourceFilter);
  }, [vocabularies, search, posFilter, sourceFilter]);

  const filteredCandidates = useMemo(() => {
    return filterCandidateVocabulary(candidates, search, posFilter, sourceFilter);
  }, [candidates, search, posFilter, sourceFilter]);

  return (
    <div className="space-y-4">
      <ArticleVocabularyFilters
        search={search}
        posFilter={posFilter}
        sourceFilter={sourceFilter}
        posOptions={posOptions}
        onSearchChange={setSearch}
        onPosFilterChange={setPosFilter}
        onSourceFilterChange={setSourceFilter}
      />

      {vocabularies.length > 0 && (
        <div className="rounded-md border border-primary/15 bg-primary/[0.03] p-3 space-y-3">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h3 className="font-extrabold text-foreground text-sm">Saved from this article</h3>
              <p className="text-xs font-semibold text-muted-foreground">
                Manual picks and saved vocabulary tied to this reading.
              </p>
            </div>
            <Badge variant="outline" className="bg-background font-bold">
              {vocabularies.length}
            </Badge>
          </div>
          
          {filteredVocabularies.length > 0 ? (
            <div className="grid gap-3 lg:grid-cols-2">
              {filteredVocabularies.map((item) => (
                <SavedVocabularyCard
                  key={item.id}
                  item={item}
                  savingNote={savingVocabNoteId === item.id}
                  onSaveNote={(note) => onSaveVocabNote(item, note)}
                />
              ))}
            </div>
          ) : (
            <p className="rounded-md bg-background px-3 py-4 text-xs font-semibold text-muted-foreground border border-dashed">
              No saved words match these filters.
            </p>
          )}
        </div>
      )}

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-sm text-foreground">AI Vocabulary Candidates</h3>
          <Badge variant="outline" className="bg-background">
            {filteredCandidates.length}
          </Badge>
        </div>

        {candidates.length > 0 ? (
          filteredCandidates.length > 0 ? (
            <div className="grid gap-3 lg:grid-cols-2">
              {filteredCandidates.map((candidate) => {
                const key = candidateKey(candidate);
                const isSaving = saveMutationPending && savingCandidateKey === key;
                const isSaved = savedCandidateKeys.has(key) ||
                  savedVocabularyCandidates.some((item) => noteKey(item.word_or_phrase) === noteKey(candidate.word_or_phrase));

                const isSavingNote = candidateNoteMutationPending &&
                  candidateNoteMutationVariables?.candidate.word_or_phrase === candidate.word_or_phrase;

                const isDeletingNote = deleteCandidateNoteMutationPending &&
                  deleteCandidateNoteMutationVariables?.word_or_phrase === candidate.word_or_phrase;

                return (
                  <CandidateCard
                    key={candidate.id || candidate.word_or_phrase}
                    candidate={candidate}
                    articleContent={articleContent}
                    note={candidateNotesByKey.get(noteKey(candidate.word_or_phrase)) ?? null}
                    saving={isSaving}
                    saved={isSaved}
                    onSave={() => onSaveCandidate(candidate)}
                    savingNote={isSavingNote}
                    deletingNote={isDeletingNote}
                    onSaveNote={(note) => onSaveCandidateNote(candidate, note)}
                    onDeleteNote={() => onDeleteCandidateNote(candidate)}
                    aiProvider={aiProvider}
                    aiModel={aiModel}
                    onError={onConfirmError}
                  />
                );
              })}
            </div>
          ) : (
            <p className="rounded-md bg-background/50 border border-dashed px-3 py-4 text-xs font-semibold text-muted-foreground text-center">
              No AI candidates match these filters.
            </p>
          )
        ) : (
          <p className="rounded-md bg-background/50 border border-dashed px-3 py-4 text-xs font-semibold text-muted-foreground text-center">
            No candidates yet. Run Analyze to generate vocabulary.
          </p>
        )}
      </div>
    </div>
  );
});

VocabularyPanel.displayName = "VocabularyPanel";

// Sub component: ArticleVocabularyFilters
function ArticleVocabularyFilters({
  search,
  posFilter,
  sourceFilter,
  posOptions,
  onSearchChange,
  onPosFilterChange,
  onSourceFilterChange,
}: {
  search: string;
  posFilter: string;
  sourceFilter: string;
  posOptions: string[];
  onSearchChange: (value: string) => void;
  onPosFilterChange: (value: string) => void;
  onSourceFilterChange: (value: string) => void;
}) {
  return (
    <div className="grid gap-3 rounded-md border bg-muted/25 p-3 md:grid-cols-[minmax(0,1fr)_11rem_10rem]">
      <Input
        value={search}
        onChange={(event) => onSearchChange(event.target.value)}
        placeholder="Filter vocabulary in this article..."
        className="bg-background"
      />
      <Select value={posFilter} onValueChange={onPosFilterChange}>
        <SelectTrigger className="bg-background">
          <SelectValue placeholder="Part of speech" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">All types</SelectItem>
          {posOptions.map((item) => (
            <SelectItem key={item} value={item}>
              {item}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <Select value={sourceFilter} onValueChange={onSourceFilterChange}>
        <SelectTrigger className="bg-background">
          <SelectValue placeholder="Source" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">All sources</SelectItem>
          <SelectItem value="saved">Saved only</SelectItem>
          <SelectItem value="ai">AI only</SelectItem>
        </SelectContent>
      </Select>
    </div>
  );
}

// Sub component: SavedVocabularyCard
function SavedVocabularyCard({
  item,
  savingNote,
  onSaveNote,
}: {
  item: VocabularyRead;
  savingNote: boolean;
  onSaveNote: (note: string) => void;
}) {
  const candidate = vocabularyToCandidate(item);
  const [noteDraft, setNoteDraft] = useState(item.personal_note ?? "");

  React.useEffect(() => {
    setNoteDraft(item.personal_note ?? "");
  }, [item.personal_note]);

  return (
    <div id={candidateAnchorId(candidate)} className="scroll-mt-24 rounded-md border bg-background p-4 shadow-sm hover:shadow-md transition-shadow duration-200">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="break-words text-lg font-extrabold">{item.word_or_phrase}</h3>
          <div className="mt-1 flex flex-wrap gap-2">
            {item.part_of_speech ? (
              <Badge variant="outline" className={posClass(candidate, "badge")}>
                {item.part_of_speech}
              </Badge>
            ) : null}
            <Badge variant="outline">difficulty {item.difficulty}/5</Badge>
          </div>
        </div>
        <Badge variant="outline" className="border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200 font-bold">
          saved
        </Badge>
      </div>
      {item.definition_vi || item.definition_en ? (
        <p className="mt-3 text-sm leading-6 text-muted-foreground">
          {item.definition_vi || item.definition_en}
        </p>
      ) : null}
      {item.saved_sentence ? (
        <blockquote className="mt-3 rounded-md bg-muted p-3 text-xs leading-5 text-foreground border-l-2 border-primary/30 font-medium font-reader">
          {renderExampleSentence(item.saved_sentence, candidate)}
        </blockquote>
      ) : null}
      <div className="mt-3 rounded-md border border-primary/15 bg-primary/[0.03] p-3">
        <div className="flex items-center justify-between gap-3">
          <p className="text-xs font-bold uppercase text-muted-foreground">Personal note</p>
          {item.personal_note ? (
            <Badge variant="outline" className="border-primary/25 bg-background text-primary font-bold">
              noted
            </Badge>
          ) : null}
        </div>
        <Textarea
          value={noteDraft}
          onChange={(event) => setNoteDraft(event.target.value)}
          rows={3}
          maxLength={1000}
          placeholder="Your memory hook, Vietnamese meaning, or personal example..."
          className="mt-2 bg-background text-sm font-medium"
        />
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold text-muted-foreground">{noteDraft.length}/1000</span>
          <Button
            type="button"
            size="sm"
            onClick={() => onSaveNote(noteDraft)}
            disabled={savingNote || noteDraft.trim() === (item.personal_note ?? "").trim()}
            className="h-8 text-xs font-bold"
          >
            {savingNote ? <Loader2 className="size-3.5 animate-spin mr-1" aria-hidden={true} /> : null}
            Save Note
          </Button>
        </div>
      </div>
    </div>
  );
}
