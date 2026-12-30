"use client";

import React, { useState } from "react";
import { Sparkles, ChevronUp, ChevronDown } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";

interface SummaryCardProps {
  summary: string | null;
  englishSummary: string | null;
  vietnameseSummary: string | null;
}

export const SummaryCard = React.memo(({
  summary,
  englishSummary,
  vietnameseSummary,
}: SummaryCardProps) => {
  const [isSummaryExpanded, setIsSummaryExpanded] = useState(false);
  const [summaryLanguage, setSummaryLanguage] = useState<"en" | "vi">("en");

  if (!summary) return null;

  const hasTranslations = !!(englishSummary && vietnameseSummary);

  return (
    <Card className="border-amber-500/30 bg-amber-500/5 shadow-sm overflow-hidden transition-all duration-300">
      <CardHeader className="pb-2 flex flex-row items-center justify-between space-y-0 gap-2">
        <button
          type="button"
          onClick={() => setIsSummaryExpanded(!isSummaryExpanded)}
          className="flex flex-1 items-center gap-2 text-left focus:outline-none"
        >
          <CardTitle className="text-lg flex items-center gap-2">
            <Sparkles className="size-5 text-amber-500 animate-pulse" />
            <span>Article Summary</span>
            {isSummaryExpanded ? (
              <ChevronUp className="size-4 text-muted-foreground ml-1" />
            ) : (
              <ChevronDown className="size-4 text-muted-foreground ml-1" />
            )}
          </CardTitle>
        </button>
        {isSummaryExpanded && hasTranslations && (
          <div className="flex items-center gap-1 rounded-lg bg-primary/10 p-0.5 text-muted-foreground border border-primary/20">
            <button
              type="button"
              onClick={() => setSummaryLanguage("en")}
              className={`flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold transition-all duration-200 ${
                summaryLanguage === "en"
                  ? "bg-background text-foreground shadow-sm scale-105"
                  : "hover:text-foreground/80 opacity-70 hover:opacity-100"
              }`}
            >
              🇬🇧 EN
            </button>
            <button
              type="button"
              onClick={() => setSummaryLanguage("vi")}
              className={`flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold transition-all duration-200 ${
                summaryLanguage === "vi"
                  ? "bg-background text-foreground shadow-sm scale-105"
                  : "hover:text-foreground/80 opacity-70 hover:opacity-100"
              }`}
            >
              🇻🇳 VI
            </button>
          </div>
        )}
      </CardHeader>
      {isSummaryExpanded && (
        <CardContent className="animate-in fade-in duration-300">
          <div className="whitespace-pre-wrap text-[0.95rem] leading-relaxed text-muted-foreground font-medium transition-all duration-300">
            {hasTranslations
              ? summaryLanguage === "en"
                ? englishSummary
                : vietnameseSummary
              : summary}
          </div>
        </CardContent>
      )}
    </Card>
  );
});

SummaryCard.displayName = "SummaryCard";
