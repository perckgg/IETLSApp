"use client";

import React, { useState, useEffect } from "react";
import { BookOpen, NotebookPen, Loader2, Save, Trash2 } from "lucide-react";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type { VocabularyRead, VocabularyUpdateRequest } from "@/lib/api/types";
import {
  VocabularyDetailDraft,
  detailDraftFromItem,
  detailPayloadFromDraft,
} from "../_lib/vocabulary-helpers";

interface DetailDialogProps {
  selectedVocabulary: VocabularyRead | null;
  isOpen: boolean;
  onClose: () => void;
  disabled: boolean;
  onSave: (id: string, payload: VocabularyUpdateRequest) => void;
  onDelete: (item: VocabularyRead) => void;
}

export const DetailDialog = React.memo(({
  selectedVocabulary,
  isOpen,
  onClose,
  disabled,
  onSave,
  onDelete,
}: DetailDialogProps) => {
  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[92vh] max-w-3xl overflow-y-auto p-0 border border-primary/10 shadow-2xl">
        <DialogHeader className="sr-only">
          <DialogTitle>Vocabulary Card</DialogTitle>
          <DialogDescription>Review and edit the selected vocabulary item.</DialogDescription>
        </DialogHeader>
        <VocabularyDetailCard
          item={selectedVocabulary}
          disabled={disabled}
          onSave={onSave}
          onDelete={onDelete}
        />
      </DialogContent>
    </Dialog>
  );
});

DetailDialog.displayName = "DetailDialog";

// Sub component: VocabularyDetailCard
function VocabularyDetailCard({
  item,
  disabled,
  onSave,
  onDelete,
}: {
  item: VocabularyRead | null;
  disabled: boolean;
  onSave: (id: string, payload: VocabularyUpdateRequest) => void;
  onDelete: (item: VocabularyRead) => void;
}) {
  const [draft, setDraft] = useState<VocabularyDetailDraft>(() => detailDraftFromItem(item));

  useEffect(() => {
    setDraft(detailDraftFromItem(item));
  }, [item]);

  if (!item) {
    return (
      <aside className="rounded-md border bg-muted/40 p-6 text-center text-sm font-semibold text-muted-foreground">
        Select a vocabulary item to see its full card.
      </aside>
    );
  }

  const payload = detailPayloadFromDraft(draft);

  return (
    <aside className="bg-card p-6">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-xs font-bold uppercase tracking-wide text-primary">Vocabulary Card</p>
          <h3 className="mt-1 break-words text-2xl font-extrabold text-foreground">{item.word_or_phrase}</h3>
          <div className="mt-3 flex flex-wrap gap-2">
            {item.lemma && item.lemma !== item.word_or_phrase ? (
              <Badge variant="secondary">lemma: {item.lemma}</Badge>
            ) : null}
            {item.part_of_speech ? <Badge variant="outline">{item.part_of_speech}</Badge> : null}
            <Badge variant="secondary">{item.ielts_topic || "Uncategorized"}</Badge>
          </div>
        </div>
        <Button
          type="button"
          variant="outline"
          size="icon"
          onClick={() => onDelete(item)}
          disabled={disabled}
          className="mr-8 shrink-0 hover:bg-destructive/10 hover:text-destructive hover:border-destructive/30"
        >
          <Trash2 className="size-4" aria-hidden={true} />
        </Button>
      </div>

      <div className="mt-5 grid gap-3 sm:grid-cols-2">
        <label className="block">
          <span className="text-sm font-bold text-muted-foreground">Status</span>
          <Select
            value={draft.status}
            onValueChange={(value) => setDraft((current) => ({ ...current, status: value }))}
            disabled={disabled}
          >
            <SelectTrigger className="mt-2">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="new">new</SelectItem>
              <SelectItem value="learning">learning</SelectItem>
              <SelectItem value="mastered">mastered</SelectItem>
            </SelectContent>
          </Select>
        </label>
        <label className="block">
          <span className="text-sm font-bold text-muted-foreground">Difficulty</span>
          <Select
            value={draft.difficulty}
            onValueChange={(value) => setDraft((current) => ({ ...current, difficulty: value }))}
            disabled={disabled}
          >
            <SelectTrigger className="mt-2">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {[1, 2, 3, 4, 5].map((value) => (
                <SelectItem key={value} value={String(value)}>
                  {value}/5
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </label>
      </div>

      <div className="mt-4 space-y-4">
        <label className="block">
          <span className="text-sm font-bold text-muted-foreground">Topic</span>
          <Input
            value={draft.ielts_topic}
            onChange={(event) => setDraft((current) => ({ ...current, ielts_topic: event.target.value }))}
            placeholder="Topic"
            className="mt-2"
          />
        </label>
        <label className="block">
          <span className="text-sm font-bold text-muted-foreground">Definition EN</span>
          <Textarea
            rows={3}
            value={draft.definition_en}
            onChange={(event) => setDraft((current) => ({ ...current, definition_en: event.target.value }))}
            placeholder="English definition"
            className="mt-2 text-sm"
          />
        </label>
        <label className="block">
          <span className="text-sm font-bold text-muted-foreground">Definition VI</span>
          <Textarea
            rows={3}
            value={draft.definition_vi}
            onChange={(event) => setDraft((current) => ({ ...current, definition_vi: event.target.value }))}
            placeholder="Vietnamese meaning"
            className="mt-2 text-sm font-semibold border-amber-200 dark:border-amber-950 focus:border-amber-400"
          />
        </label>
        <label className="block">
          <span className="flex items-center gap-2 text-sm font-bold text-muted-foreground">
            <BookOpen className="size-4 text-primary" aria-hidden={true} />
            Sentence from Read
          </span>
          <Textarea
            rows={4}
            value={draft.saved_sentence}
            onChange={(event) => setDraft((current) => ({ ...current, saved_sentence: event.target.value }))}
            placeholder="Sentence where this word appeared"
            className="mt-2 text-sm font-medium font-reader"
          />
        </label>
        <label className="block">
          <span className="flex items-center gap-2 text-sm font-bold text-muted-foreground">
            <NotebookPen className="size-4 text-primary" aria-hidden={true} />
            Personal note
          </span>
          <Textarea
            rows={4}
            value={draft.personal_note}
            onChange={(event) => setDraft((current) => ({ ...current, personal_note: event.target.value }))}
            placeholder="Your own note for this word"
            className="mt-2 text-sm font-medium"
          />
        </label>
      </div>

      <div className="mt-5 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
        <DialogClose asChild>
          <Button type="button" variant="outline" disabled={disabled}>
            Close
          </Button>
        </DialogClose>
        <Button type="button" onClick={() => onSave(item.id, payload)} disabled={disabled} className="font-bold">
          {disabled ? (
            <Loader2 className="size-4 animate-spin mr-1.5" aria-hidden={true} />
          ) : (
            <Save className="size-4 mr-1.5" aria-hidden={true} />
          )}
          Save Card
        </Button>
      </div>
    </aside>
  );
}
