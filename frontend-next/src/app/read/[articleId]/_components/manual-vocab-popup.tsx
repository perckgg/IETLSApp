"use client";

import React from "react";
import { Loader2, Sparkles, Save, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ManualVocabDraft } from "../_lib/text-processing";

interface ManualVocabularyPopupProps {
  draft: ManualVocabDraft;
  enriching: boolean;
  saving: boolean;
  onChange: (patch: Partial<ManualVocabDraft>) => void;
  onExplain: () => void;
  onSave: () => void;
  onClose: () => void;
}

export const ManualVocabularyPopup = React.memo(({
  draft,
  enriching,
  saving,
  onChange,
  onExplain,
  onSave,
  onClose,
}: ManualVocabularyPopupProps) => {
  return (
    <div
      className="fixed inset-0 z-[85] bg-black/40 backdrop-blur-sm animate-in fade-in duration-200"
      onMouseUp={(event) => event.stopPropagation()}
      onKeyUp={(event) => event.stopPropagation()}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div
        className="fixed inset-y-0 right-0 z-[90] flex h-full w-full flex-col bg-background shadow-2xl animate-in slide-in-from-right duration-300 sm:max-w-md md:max-w-lg border-l border-primary/10"
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b px-5 py-4 bg-muted/20">
          <div className="flex items-center gap-2.5">
            <span className="flex size-9 items-center justify-center rounded-lg bg-purple-100 text-purple-800 dark:bg-purple-950/50 dark:text-purple-400">
              <Sparkles className="size-5 animate-pulse" aria-hidden={true} />
            </span>
            <div>
              <h2 className="text-base font-extrabold text-foreground">AI Vocabulary Assistant</h2>
              <p className="text-xs font-semibold text-muted-foreground">Learn and explain vocabulary with AI</p>
            </div>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="size-8 rounded-full text-muted-foreground hover:text-foreground"
            onClick={onClose}
          >
            <X className="size-4" aria-hidden={true} />
          </Button>
        </div>

        {/* Content Area (Scrollable) */}
        <div className="flex-1 overflow-y-auto px-5 py-6 space-y-6 [scrollbar-width:thin]">
          {/* Sentence Context */}
          {draft.sentence && (
            <div className="space-y-1.5">
              <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Context Sentence</span>
              <blockquote className="rounded-lg border-l-4 border-amber-500 bg-amber-50/50 dark:bg-amber-950/20 px-4 py-3 text-sm italic text-foreground leading-relaxed">
                &ldquo;{draft.sentence}&rdquo;
              </blockquote>
            </div>
          )}

          {/* Word/Phrase & Explain Button */}
          <div className="space-y-4 rounded-xl border border-purple-200/50 bg-gradient-to-br from-purple-50/30 to-indigo-50/20 p-4 dark:border-purple-900/30 dark:from-purple-950/10 dark:to-indigo-950/10">
            <div className="space-y-1.5">
              <label className="text-[10px] font-bold uppercase tracking-wider text-purple-800 dark:text-purple-300">Word or phrase to explain</label>
              <Input
                value={draft.text}
                onChange={(event) => onChange({ text: event.target.value })}
                className="bg-background font-extrabold text-base border-purple-200 focus:border-purple-400 focus:ring-purple-400 focus-visible:ring-purple-400 dark:border-purple-950"
              />
            </div>

            {/* Premium AI Explain Button */}
            <Button
              type="button"
              onClick={onExplain}
              disabled={enriching || !draft.text.trim()}
              className="w-full bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white font-extrabold h-10 shadow-md transition-all duration-300 hover:shadow-lg active:scale-98 flex items-center justify-center gap-2"
            >
              {enriching ? (
                <>
                  <Loader2 className="size-4 animate-spin" />
                  <span>AI is thinking...</span>
                </>
              ) : (
                <>
                  <Sparkles className="size-4 text-purple-200 animate-pulse" />
                  <span>Explain with Gemini AI</span>
                </>
              )}
            </Button>
          </div>

          {/* AI Result Fields / Inputs */}
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Lemma (Base form)</label>
                <Input
                  value={draft.lemma}
                  onChange={(event) => onChange({ lemma: event.target.value })}
                  className="bg-background text-sm font-medium"
                  placeholder="e.g. run"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Part of speech</label>
                <Input
                  value={draft.partOfSpeech}
                  onChange={(event) => onChange({ partOfSpeech: event.target.value })}
                  className="bg-background text-sm font-medium"
                  placeholder="e.g. verb"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">English Definition</label>
              <Textarea
                value={draft.definitionEn}
                onChange={(event) => onChange({ definitionEn: event.target.value })}
                rows={2}
                maxLength={1000}
                className="bg-background text-sm"
                placeholder="Simple English definition..."
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Vietnamese Meaning</label>
              <Textarea
                value={draft.definitionVi}
                onChange={(event) => onChange({ definitionVi: event.target.value })}
                rows={2}
                maxLength={1000}
                className="bg-background text-sm font-semibold border-amber-200 dark:border-amber-950 focus:border-amber-400 focus-visible:ring-amber-400"
                placeholder="Vietnamese meaning..."
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Personal Note / Usage Note</label>
              <Textarea
                value={draft.note}
                onChange={(event) => onChange({ note: event.target.value })}
                rows={2}
                maxLength={1000}
                className="bg-background text-sm"
                placeholder="Memory hooks, idioms, usage note..."
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Difficulty Level</label>
              <Select
                value={String(draft.difficulty)}
                onValueChange={(value) => onChange({ difficulty: Number(value) })}
              >
                <SelectTrigger className="bg-background">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">⭐ Easy (1)</SelectItem>
                  <SelectItem value="2">⭐⭐ (2)</SelectItem>
                  <SelectItem value="3">⭐⭐⭐ Normal (3)</SelectItem>
                  <SelectItem value="4">⭐⭐⭐⭐ (4)</SelectItem>
                  <SelectItem value="5">⭐⭐⭐⭐⭐ Hard (5)</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>

        {/* Sticky Footer */}
        <div className="border-t px-5 py-4 bg-muted/30 flex items-center gap-3">
          <Button
            type="button"
            variant="outline"
            className="flex-1 h-11 text-sm font-bold"
            onClick={onClose}
          >
            Cancel
          </Button>
          <Button
            type="button"
            className="flex-[2] h-11 text-sm font-bold bg-primary hover:bg-primary/90"
            onClick={onSave}
            disabled={saving || !draft.text.trim()}
          >
            {saving ? (
              <>
                <Loader2 className="size-4 animate-spin mr-1.5" />
                Saving...
              </>
            ) : (
              <>
                <Save className="size-4 mr-1.5" />
                Save to Vocabulary
              </>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
});

ManualVocabularyPopup.displayName = "ManualVocabularyPopup";
