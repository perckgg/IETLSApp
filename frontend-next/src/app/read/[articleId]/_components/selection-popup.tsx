"use client";

import React from "react";
import { Sparkles, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { SelectionDraft } from "../_lib/text-processing";

interface SelectionPopupProps {
  draft: SelectionDraft;
  saving: boolean;
  onSave: (color: string) => void;
  onLearn: () => void;
  onClear: () => void;
}

export const SelectionPopup = React.memo(({
  draft,
  saving,
  onSave,
  onLearn,
  onClear,
}: SelectionPopupProps) => {
  return (
    <div
      className="fixed z-[80] flex items-center gap-2 rounded-full border border-primary/20 bg-popover/95 p-1 text-popover-foreground shadow-xl backdrop-blur-sm animate-in zoom-in-95 duration-150"
      style={{ left: draft.position.x, top: draft.position.y }}
      onMouseDown={(event) => event.stopPropagation()}
      onMouseUp={(event) => event.stopPropagation()}
    >
      <div className="flex items-center gap-1.5 px-2">
        <button
          type="button"
          onClick={() => onSave("yellow")}
          disabled={saving}
          className="size-5 rounded-full bg-amber-300 hover:scale-110 active:scale-90 transition-all border border-amber-500/50 shadow-xs flex items-center justify-center text-[9px] font-extrabold text-amber-950"
          title="Evidence (Yellow)"
        >
          Y
        </button>
        <button
          type="button"
          onClick={() => onSave("green")}
          disabled={saving}
          className="size-5 rounded-full bg-emerald-300 hover:scale-110 active:scale-90 transition-all border border-emerald-500/50 shadow-xs flex items-center justify-center text-[9px] font-extrabold text-emerald-950"
          title="Paraphrase (Green)"
        >
          G
        </button>
        <button
          type="button"
          onClick={() => onSave("red")}
          disabled={saving}
          className="size-5 rounded-full bg-rose-300 hover:scale-110 active:scale-90 transition-all border border-rose-500/50 shadow-xs flex items-center justify-center text-[9px] font-extrabold text-rose-950"
          title="Tricky (Red)"
        >
          R
        </button>
      </div>
      <div className="h-4 w-px bg-border" />
      <Button
        type="button"
        size="sm"
        variant="ghost"
        className="h-8 rounded-full px-3 text-xs font-semibold flex items-center gap-1.5 hover:bg-purple-50 hover:text-purple-700 dark:hover:bg-purple-950/50 dark:hover:text-purple-400"
        onClick={onLearn}
      >
        <Sparkles className="size-3.5 text-purple-500 animate-pulse" />
        <span>Learn with AI</span>
      </Button>
      <div className="h-4 w-px bg-border" />
      <Button
        type="button"
        size="icon"
        variant="ghost"
        className="size-8 rounded-full text-muted-foreground hover:text-foreground"
        onClick={onClear}
      >
        <X className="size-3.5" />
      </Button>
    </div>
  );
});

SelectionPopup.displayName = "SelectionPopup";
