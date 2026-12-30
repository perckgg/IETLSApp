"use client";

import React from "react";
import { Search, Loader2, Star, Volume2, BookmarkPlus, History } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { DictionaryLookupResult } from "@/lib/api/types";

interface LookupSectionProps {
  lookupWord: string;
  onLookupWordChange: (value: string) => void;
  onSubmitLookup: (event: React.FormEvent<HTMLFormElement>) => void;
  lookupPending: boolean;
  wordCard: DictionaryLookupResult;
  firstDefinition: { definition_en: string; example_en?: string | null } | undefined;
  lookupResult: DictionaryLookupResult | null;
  onSaveLookup: () => void;
  saveLookupPending: boolean;
  recentLookups: DictionaryLookupResult[];
  onSelectRecent: (item: DictionaryLookupResult) => void;
  audioPlaying: boolean;
  onPlayAudio: (url: string) => void;
}

export const LookupSection = React.memo(({
  lookupWord,
  onLookupWordChange,
  onSubmitLookup,
  lookupPending,
  wordCard,
  firstDefinition,
  lookupResult,
  onSaveLookup,
  saveLookupPending,
  recentLookups,
  onSelectRecent,
  audioPlaying,
  onPlayAudio,
}: LookupSectionProps) => {
  const getRecentItemStyle = (pos: string | null | undefined) => {
    const cleanPos = pos?.trim().toLowerCase() || "";
    switch (cleanPos) {
      case "noun":
        return "bg-blue-50/15 border-blue-100 hover:border-blue-300 dark:bg-blue-950/10 dark:border-blue-900/30 text-blue-700 dark:text-blue-400";
      case "verb":
        return "bg-rose-50/15 border-rose-100 hover:border-rose-300 dark:bg-rose-950/10 dark:border-rose-900/30 text-rose-700 dark:text-rose-400";
      case "adjective":
      case "adj":
        return "bg-emerald-50/15 border-emerald-100 hover:border-emerald-300 dark:bg-emerald-950/10 dark:border-emerald-900/30 text-emerald-700 dark:text-emerald-400";
      case "adverb":
      case "adv":
        return "bg-purple-50/15 border-purple-100 hover:border-purple-300 dark:bg-purple-950/10 dark:border-purple-900/30 text-purple-700 dark:text-purple-400";
      case "phrase":
      case "idiom":
        return "bg-amber-50/15 border-amber-100 hover:border-amber-300 dark:bg-amber-950/10 dark:border-amber-900/30 text-amber-700 dark:text-amber-400";
      default:
        return "bg-background border-border/60 hover:bg-muted text-foreground";
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={onSubmitLookup} className="flex gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-4 top-1/2 size-5 -translate-y-1/2 text-muted-foreground" aria-hidden={true} />
          <Input
            value={lookupWord}
            onChange={(event) => onLookupWordChange(event.target.value)}
            placeholder="Look up new words in dictionary..."
            className="pl-11 h-12 bg-card border-border/80 focus:ring-1 focus:ring-primary focus:border-primary shadow-sm rounded-xl text-base"
          />
        </div>
        <Button type="submit" className="h-12 px-6 rounded-xl font-bold shadow-sm gap-2" disabled={lookupPending}>
          {lookupPending ? (
            <Loader2 className="size-4 animate-spin" aria-hidden={true} />
          ) : (
            <Search className="size-4" aria-hidden={true} />
          )}
          Search
        </Button>
      </form>

      <section className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
        {/* Main word card */}
        <Card className="overflow-hidden rounded-2xl border-none bg-gradient-to-br from-[#124d44] via-[#1a6256] to-[#0f3d36] text-primary-foreground shadow-lg relative before:absolute before:-right-20 before:-top-20 before:size-80 before:rounded-full before:bg-white/5 before:blur-3xl">
          <CardHeader className="pb-4 relative z-10">
            <div className="flex items-center justify-between gap-3">
              <CardTitle className="flex items-center gap-2 text-lg font-bold text-emerald-100/90">
                <Star className="size-5 text-emerald-300" aria-hidden={true} />
                {lookupResult ? "Lookup Result" : "Word of the Day"}
              </CardTitle>
              {wordCard.cached ? (
                <Badge variant="secondary" className="bg-emerald-500/20 text-emerald-200 border-none hover:bg-emerald-500/20 font-semibold text-xs">
                  cached
                </Badge>
              ) : null}
            </div>
          </CardHeader>
          <CardContent className="space-y-6 pb-8 relative z-10">
            <div>
              <h2 className="break-words text-5xl font-extrabold leading-tight tracking-tight">{wordCard.word}</h2>
              <div className="mt-3 flex flex-wrap items-center gap-2.5 text-sm text-emerald-200/95 font-medium">
                {wordCard.phonetic ? <span className="font-mono text-base">{wordCard.phonetic}</span> : null}
                {wordCard.audio_url ? (
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="size-8 rounded-full bg-white/10 text-white hover:bg-white/20 flex items-center justify-center p-0 transition-colors"
                    onClick={() => onPlayAudio(wordCard.audio_url!)}
                    disabled={audioPlaying}
                  >
                    <Volume2 className={`size-4.5 ${audioPlaying ? "animate-pulse" : ""}`} />
                    <span className="sr-only">Play pronunciation</span>
                  </Button>
                ) : null}
                <Badge variant="outline" className="bg-white/15 text-white hover:bg-white/15 border-none capitalize font-bold px-2.5 py-0.5 text-xs">
                  {wordCard.part_of_speech || "word"}
                </Badge>
              </div>
            </div>
            <p className="max-w-3xl text-lg md:text-xl leading-relaxed text-emerald-50/90 font-reader font-medium">
              {firstDefinition?.definition_en || "No definition yet."}
            </p>
            {firstDefinition?.example_en ? (
              <blockquote className="rounded-xl border-l-4 border-emerald-400 bg-black/15 p-4 text-emerald-100/90 font-medium leading-relaxed italic">
                &ldquo;{firstDefinition.example_en}&rdquo;
              </blockquote>
            ) : null}
            {lookupResult ? (
              <Button
                type="button"
                variant="secondary"
                onClick={onSaveLookup}
                disabled={saveLookupPending}
                className="bg-white text-[#124d44] hover:bg-white/90 hover:scale-[1.02] active:scale-[0.98] font-bold shadow-md transition-all rounded-xl h-11 px-5 gap-2"
              >
                <BookmarkPlus className="size-4" aria-hidden={true} />
                Add to Flashcards
              </Button>
            ) : null}
          </CardContent>
        </Card>

        {/* Recent Searches */}
        <Card className="rounded-2xl border border-border/80 bg-card shadow-sm">
          <CardHeader className="pb-4">
            <CardTitle className="flex items-center gap-2 text-lg font-bold text-foreground">
              <History className="size-5 text-primary" aria-hidden={true} />
              Recent Searches
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {recentLookups.length ? (
              recentLookups.slice(0, 5).map((item) => {
                const itemStyle = getRecentItemStyle(item.part_of_speech);
                return (
                  <button
                    type="button"
                    key={`${item.word}-${item.part_of_speech}`}
                    onClick={() => onSelectRecent(item)}
                    className={`w-full rounded-xl border p-3.5 text-left transition-all duration-200 hover:shadow-sm focus:outline-none focus:ring-1 focus:ring-primary/40 ${itemStyle}`}
                  >
                    <div className="flex items-center justify-between gap-3">
                      <span className="font-bold text-foreground text-sm">{item.word}</span>
                      <span className="text-[10px] font-bold uppercase tracking-wider opacity-85">{item.part_of_speech || "word"}</span>
                    </div>
                    <p className="mt-1.5 line-clamp-2 text-xs text-muted-foreground leading-relaxed font-medium">
                      {item.definitions[0]?.definition_en || "No definition yet."}
                    </p>
                  </button>
                );
              })
            ) : (
              <div className="rounded-xl bg-muted px-4 py-8 text-center text-xs font-semibold text-muted-foreground">
                No recent lookups.
              </div>
            )}
          </CardContent>
        </Card>
      </section>
    </div>
  );
});

LookupSection.displayName = "LookupSection";
