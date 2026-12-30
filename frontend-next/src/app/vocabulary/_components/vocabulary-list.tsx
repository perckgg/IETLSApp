"use client";

import React from "react";
import { LibraryBig, Download, SlidersHorizontal, NotebookPen, Loader2, Search, ChevronLeft, ChevronRight } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Notice } from "@/components/ui/notice";
import type { VocabularyRead } from "@/lib/api/types";

interface VocabularyListProps {
  vocabulary: VocabularyRead[];
  isLoading: boolean;
  error: Error | null;
  search: string;
  onSearchChange: (value: string) => void;
  topic: string;
  onTopicChange: (value: string) => void;
  difficulty: string;
  onDifficultyChange: (value: string) => void;
  status: string;
  onStatusChange: (value: string) => void;
  onSelectWord: (wordId: string) => void;
  onExportCsv: () => void;
}

export const VocabularyList = React.memo(({
  vocabulary,
  isLoading,
  error,
  search,
  onSearchChange,
  topic,
  onTopicChange,
  difficulty,
  onDifficultyChange,
  status,
  onStatusChange,
  onSelectWord,
  onExportCsv,
}: VocabularyListProps) => {
  const [currentPage, setCurrentPage] = React.useState(1);
  const itemsPerPage = 9;

  React.useEffect(() => {
    setCurrentPage(1);
  }, [search, topic, difficulty, status, vocabulary.length]);

  const totalPages = Math.ceil(vocabulary.length / itemsPerPage);

  const displayedVocabulary = React.useMemo(() => {
    const startIndex = (currentPage - 1) * itemsPerPage;
    return vocabulary.slice(startIndex, startIndex + itemsPerPage);
  }, [vocabulary, currentPage]);

  return (
    <Card className="rounded-md shadow-sm">
      <CardHeader>
        <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-lg">
              <LibraryBig className="size-5 text-primary" aria-hidden={true} />
              Saved Vocabulary
            </CardTitle>
            <p className="mt-1 text-sm text-muted-foreground">
              Click a word to open its full vocabulary card.
            </p>
          </div>
          <Button
            type="button"
            variant="outline"
            onClick={onExportCsv}
            disabled={!vocabulary.length}
            className="font-semibold"
          >
            <Download className="size-4" aria-hidden={true} />
            Export CSV
          </Button>
        </div>
        <div className="flex items-center gap-2 pt-4 text-xs font-semibold uppercase text-muted-foreground">
          <SlidersHorizontal className="size-4" aria-hidden={true} />
          Filters
        </div>
        <div className="grid gap-3 pt-2 md:grid-cols-[1fr_10rem_9rem_9rem]">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden={true} />
            <Input
              value={search}
              onChange={(event) => onSearchChange(event.target.value)}
              placeholder="Search words..."
              className="pl-9 h-10 border-input focus:ring-1 focus:ring-primary focus:border-primary"
            />
          </div>
          <Input
            value={topic}
            onChange={(event) => onTopicChange(event.target.value)}
            placeholder="Topic"
            className="h-10 border-input focus:ring-1 focus:ring-primary focus:border-primary"
          />
          <Select value={difficulty} onValueChange={onDifficultyChange}>
            <SelectTrigger className="h-10 border-input focus:ring-1 focus:ring-primary focus:border-primary">
              <SelectValue placeholder="Difficulty" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Difficulty</SelectItem>
              {[1, 2, 3, 4, 5].map((item) => (
                <SelectItem key={item} value={String(item)}>
                  {item}/5 stars
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={status} onValueChange={onStatusChange}>
            <SelectTrigger className="h-10 border-input focus:ring-1 focus:ring-primary focus:border-primary capitalize">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="new">new</SelectItem>
              <SelectItem value="learning">learning</SelectItem>
              <SelectItem value="mastered">mastered</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </CardHeader>
      <CardContent className="space-y-6">
        {isLoading ? (
          <div className="rounded-md bg-muted px-4 py-12 text-center text-sm font-semibold text-muted-foreground">
            <Loader2 className="size-6 animate-spin mx-auto text-primary mb-2" />
            Loading saved vocabulary...
          </div>
        ) : error ? (
          <Notice tone="error" message={error.message || "Failed to load vocabulary"} />
        ) : vocabulary.length ? (
          <>
            <div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">
              {displayedVocabulary.map((item) => (
                <VocabularyDeckCard
                  key={item.id}
                  item={item}
                  onSelect={() => onSelectWord(item.id)}
                />
              ))}
            </div>

            {totalPages > 1 && (
              <div className="flex flex-col sm:flex-row items-center justify-between gap-4 border-t border-border/30 pt-6">
                <p className="text-sm text-muted-foreground order-2 sm:order-1">
                  Showing <span className="font-semibold text-foreground">{Math.min(vocabulary.length, (currentPage - 1) * itemsPerPage + 1)}–{Math.min(vocabulary.length, currentPage * itemsPerPage)}</span> of <span className="font-semibold text-foreground">{vocabulary.length}</span> words
                </p>
                <div className="flex items-center gap-1.5 order-1 sm:order-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="icon"
                    onClick={() => setCurrentPage((prev) => Math.max(1, prev - 1))}
                    disabled={currentPage === 1}
                    className="size-9 p-0 hover:bg-muted"
                  >
                    <ChevronLeft className="size-4" aria-hidden={true} />
                    <span className="sr-only">Previous page</span>
                  </Button>
                  
                  {Array.from({ length: totalPages }).map((_, index) => {
                    const page = index + 1;
                    const isPageVisible =
                      page === 1 ||
                      page === totalPages ||
                      Math.abs(page - currentPage) <= 1;

                    if (!isPageVisible) {
                      if (page === 2 && currentPage > 3) {
                        return <span key="dots-start" className="px-2 text-sm text-muted-foreground select-none">...</span>;
                      }
                      if (page === totalPages - 1 && currentPage < totalPages - 2) {
                        return <span key="dots-end" className="px-2 text-sm text-muted-foreground select-none">...</span>;
                      }
                      return null;
                    }

                    return (
                      <Button
                        key={page}
                        type="button"
                        variant={currentPage === page ? "default" : "outline"}
                        onClick={() => setCurrentPage(page)}
                        className={`size-9 p-0 font-bold ${
                          currentPage === page 
                            ? "bg-primary text-primary-foreground border-primary" 
                            : "hover:bg-muted"
                        }`}
                      >
                        {page}
                      </Button>
                    );
                  })}

                  <Button
                    type="button"
                    variant="outline"
                    size="icon"
                    onClick={() => setCurrentPage((prev) => Math.min(totalPages, prev + 1))}
                    disabled={currentPage === totalPages}
                    className="size-9 p-0 hover:bg-muted"
                  >
                    <ChevronRight className="size-4" aria-hidden={true} />
                    <span className="sr-only">Next page</span>
                  </Button>
                </div>
              </div>
            )}
          </>
        ) : (
          <div className="rounded-md bg-muted px-4 py-12 text-center text-sm font-semibold text-muted-foreground border border-dashed">
            No vocabulary yet.
          </div>
        )}
      </CardContent>
    </Card>
  );
});

VocabularyList.displayName = "VocabularyList";

// Sub component: VocabularyDeckCard
function VocabularyDeckCard({ item, onSelect }: { item: VocabularyRead; onSelect: () => void }) {
  const getStatusBadgeStyle = (status: string) => {
    switch (status.toLowerCase()) {
      case "new":
        return "bg-blue-50/50 text-blue-700 border-blue-200/80 dark:bg-blue-950/20 dark:text-blue-400 dark:border-blue-900/50 hover:bg-blue-50/50";
      case "learning":
        return "bg-amber-50/50 text-amber-700 border-amber-200/80 dark:bg-amber-950/20 dark:text-amber-400 dark:border-amber-900/50 hover:bg-amber-50/50";
      case "mastered":
        return "bg-emerald-50/50 text-emerald-700 border-emerald-200/80 dark:bg-emerald-950/20 dark:text-emerald-400 dark:border-emerald-900/50 hover:bg-emerald-50/50";
      default:
        return "bg-secondary/50 text-secondary-foreground border-transparent";
    }
  };

  const getCardStyleByPos = (pos: string | null | undefined) => {
    const cleanPos = pos?.trim().toLowerCase() || "";
    switch (cleanPos) {
      case "noun":
        return {
          card: "bg-blue-50/25 border-blue-200/60 hover:border-blue-400/60 dark:bg-blue-950/10 dark:border-blue-900/30 dark:hover:border-blue-700/60",
          posBadge: "border-blue-200 text-blue-700 bg-blue-50/40 dark:border-blue-800 dark:text-blue-400 dark:bg-blue-900/20"
        };
      case "verb":
        return {
          card: "bg-rose-50/20 border-rose-200/60 hover:border-rose-400/60 dark:bg-rose-950/10 dark:border-rose-900/30 dark:hover:border-rose-700/60",
          posBadge: "border-rose-200 text-rose-700 bg-rose-50/40 dark:border-rose-800 dark:text-rose-400 dark:bg-rose-900/20"
        };
      case "adjective":
      case "adj":
        return {
          card: "bg-emerald-50/20 border-emerald-200/60 hover:border-emerald-400/60 dark:bg-emerald-950/10 dark:border-emerald-900/30 dark:hover:border-emerald-700/60",
          posBadge: "border-emerald-200 text-emerald-700 bg-emerald-50/40 dark:border-emerald-800 dark:text-emerald-400 dark:bg-emerald-900/20"
        };
      case "adverb":
      case "adv":
        return {
          card: "bg-purple-50/20 border-purple-200/60 hover:border-purple-400/60 dark:bg-purple-950/10 dark:border-purple-900/30 dark:hover:border-purple-700/60",
          posBadge: "border-purple-200 text-purple-700 bg-purple-50/40 dark:border-purple-800 dark:text-purple-400 dark:bg-purple-900/20"
        };
      case "phrase":
      case "idiom":
        return {
          card: "bg-amber-50/25 border-amber-200/50 hover:border-amber-400/60 dark:bg-amber-950/10 dark:border-amber-900/30 dark:hover:border-amber-700/60",
          posBadge: "border-amber-200 text-amber-700 bg-amber-50/40 dark:border-amber-800 dark:text-amber-400 dark:bg-amber-950/20"
        };
      default:
        return {
          card: "bg-card border-border/60 hover:border-primary/40 dark:bg-card dark:border-border/60 dark:hover:border-primary/40",
          posBadge: "border-slate-200/80 text-slate-600 bg-slate-50/40 dark:border-slate-800 dark:text-slate-400 dark:bg-slate-900/20"
        };
    }
  };

  const style = getCardStyleByPos(item.part_of_speech);

  return (
    <button
      type="button"
      className={`group flex min-h-[13rem] flex-col justify-between rounded-xl border p-5 text-left shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-md focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 ${style.card}`}
      onClick={onSelect}
    >
      <div className="w-full">
        <div className="flex items-start justify-between gap-3 w-full">
          <h3 className="break-words text-xl font-bold leading-tight tracking-tight text-foreground group-hover:text-primary transition-colors duration-200">
            {item.word_or_phrase}
          </h3>
          <Badge variant="outline" className={`shrink-0 capitalize px-2 py-0.5 text-xs font-semibold ${getStatusBadgeStyle(item.status)}`}>
            {item.status}
          </Badge>
        </div>
        <p className="mt-3 line-clamp-3 text-sm leading-relaxed text-muted-foreground font-medium font-reader">
          {item.definition_vi || item.definition_en || "No definition"}
        </p>
      </div>
      
      <div className="mt-5 w-full space-y-3">
        <div className="flex flex-wrap items-center gap-1.5">
          {item.part_of_speech ? (
            <Badge variant="outline" className={`px-2 py-0.5 text-xs ${style.posBadge}`}>
              {item.part_of_speech}
            </Badge>
          ) : null}
          <Badge variant="outline" className="px-2 py-0.5 text-xs max-w-[150px] truncate border-teal-100 text-teal-800 bg-teal-50/30 dark:border-teal-900/40 dark:text-teal-400 dark:bg-teal-950/10">
            {item.ielts_topic || "Uncategorized"}
          </Badge>
          {item.personal_note ? (
            <Badge variant="outline" className="px-2 py-0.5 text-xs gap-1 font-bold border-amber-100 text-amber-700 bg-amber-50/40 dark:border-amber-900/40 dark:text-amber-400 dark:bg-amber-950/10">
              <NotebookPen className="size-3" aria-hidden={true} />
              note
            </Badge>
          ) : null}
        </div>
        
        <div className="flex items-center justify-between gap-3 pt-1 border-t border-border/30">
          <span className="text-xs font-medium text-muted-foreground">Difficulty {item.difficulty}/5</span>
          <DifficultyBars value={item.difficulty} />
        </div>
      </div>
    </button>
  );
}

// Sub component: DifficultyBars
function DifficultyBars({ value }: { value: number }) {
  return (
    <span className="flex items-center gap-1" aria-label={`Difficulty ${value} out of 5`}>
      {[1, 2, 3, 4, 5].map((level) => (
        <span
          key={level}
          className={`h-3 w-1.5 rounded-full transition-colors duration-200 ${
            level <= value ? "bg-primary" : "bg-muted"
          }`}
        />
      ))}
    </span>
  );
}
