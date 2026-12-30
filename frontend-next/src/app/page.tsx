"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { Activity, BookOpen, CheckCircle2, Clock3, Flame, Layers, Trophy } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { runtimeApiClient } from "@/lib/api/runtime";
import { Notice } from "@/components/ui/notice";

export default function DashboardPage() {
  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: () => runtimeApiClient().health(),
    staleTime: 60_000,
  });

  const summaryQuery = useQuery({
    queryKey: ["progress-summary"],
    queryFn: () => runtimeApiClient().progressSummary(),
    staleTime: 30_000,
  });

  const articlesQuery = useQuery({
    queryKey: ["articles-recent"],
    queryFn: () => runtimeApiClient().listArticles(),
    staleTime: 30_000,
  });

  const summary = summaryQuery.data;
  const articles = articlesQuery.data ?? [];

  const dashboardError =
    (healthQuery.error as Error)?.message ||
    (summaryQuery.error as Error)?.message ||
    (articlesQuery.error as Error)?.message;

  // Cache formatter to avoid recreating it on every render
  const dateFormatter = useMemo(
    () => new Intl.DateTimeFormat("en", { month: "short", day: "numeric" }),
    []
  );

  const formatDate = (value: string): string => {
    return dateFormatter.format(new Date(value));
  };

  // Pre-calculate max topic count to avoid calculating it inside the map render loop
  const maxTopicCount = useMemo(() => {
    if (!summary?.topics || summary.topics.length === 0) return 1;
    return Math.max(...summary.topics.map((t) => t.count), 1);
  }, [summary?.topics]);

  // Format today's date for display
  const todayDateStr = useMemo(() => {
    return new Intl.DateTimeFormat("en", { weekday: "long", year: "numeric", month: "long", day: "numeric" }).format(new Date());
  }, []);

  const recentActivity = useMemo(() => summary?.recent_activity ?? [], [summary?.recent_activity]);
  const maxDailyReviews = useMemo(
    () => Math.max(...recentActivity.map((item) => item.reviews_count), 1),
    [recentActivity],
  );
  const breakdown = summary?.vocab_breakdown ?? {
    new: 0,
    learning: 0,
    mastered: summary?.mastered_words_count ?? 0,
  };
  const breakdownTotal = Math.max(1, breakdown.new + breakdown.learning + breakdown.mastered);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 border-b pb-5 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-semibold text-primary">IELTS Reading Coach</p>
          <h1 className="mt-1 text-3xl font-bold tracking-tight text-foreground">Dashboard</h1>
        </div>
        <div className="text-sm font-semibold text-muted-foreground bg-muted/40 border border-border/50 px-4 py-2.5 rounded-xl shrink-0">
          {todayDateStr}
        </div>
      </div>

      {dashboardError ? <Notice tone="error" message={dashboardError} /> : null}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={BookOpen}
          label="Articles Library"
          value={summary?.articles_count ?? articles.length}
          sublabel={`${summary?.completed_articles_count ?? 0} completed`}
          loading={summaryQuery.isLoading && articlesQuery.isLoading}
          colorClass="bg-blue-50 text-blue-700 dark:bg-blue-950/20 dark:text-blue-400"
        />
        <MetricCard
          icon={Layers}
          label="Saved Words"
          value={summary?.saved_words_count ?? 0}
          sublabel={`${breakdown.learning} learning`}
          loading={summaryQuery.isLoading}
          colorClass="bg-purple-50 text-purple-700 dark:bg-purple-950/20 dark:text-purple-400"
        />
        <MetricCard
          icon={Clock3}
          label="Due Today"
          value={summary?.review_due_count ?? 0}
          sublabel={`${summary?.streak ?? 0} day streak`}
          loading={summaryQuery.isLoading}
          colorClass="bg-amber-50 text-amber-700 dark:bg-amber-950/20 dark:text-amber-400"
        />
        <MetricCard
          icon={Trophy}
          label="Mastered Words"
          value={summary?.mastered_words_count ?? 0}
          sublabel={`${Math.round(((summary?.mastered_words_count ?? 0) / Math.max(1, summary?.saved_words_count ?? 1)) * 100)}% mastery`}
          loading={summaryQuery.isLoading}
          colorClass="bg-emerald-50 text-emerald-700 dark:bg-emerald-950/20 dark:text-emerald-400"
        />
      </section>

      {/* Analytics Row: 7-Day Review Activity & Vocabulary Mastery Breakdown */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-border/80 bg-card p-6 shadow-sm">
          <div className="flex items-center justify-between gap-3 border-b border-border/30 pb-4 mb-5">
            <div>
              <h2 className="text-lg font-bold text-foreground">7-Day Review Activity</h2>
              <p className="text-xs text-muted-foreground">Daily spaced repetition cards reviewed</p>
            </div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/10 px-3 py-1 text-xs font-extrabold text-amber-700 dark:text-amber-400">
              <Flame className="size-3.5" />
              {summary?.streak ?? 0}d streak
            </div>
          </div>
          {recentActivity.length > 0 ? (
            <div className="grid grid-cols-7 gap-2 items-end h-36 pt-2">
              {recentActivity.map((day) => {
                const heightPct = day.reviews_count > 0 ? Math.max(12, Math.round((day.reviews_count / maxDailyReviews) * 100)) : 6;
                const label = day.date.slice(5);
                return (
                  <div key={day.date} className="flex flex-col items-center gap-1.5 h-full justify-end">
                    <span className="text-[11px] font-bold text-muted-foreground">
                      {day.reviews_count}
                    </span>
                    <div className="w-full max-w-[2.25rem] flex-1 flex items-end bg-muted/40 rounded-lg overflow-hidden p-0.5">
                      <div
                        className={`w-full rounded-md transition-all duration-500 ${
                          day.reviews_count > 0 ? "bg-primary" : "bg-muted-foreground/20"
                        }`}
                        style={{ height: `${heightPct}%` }}
                      />
                    </div>
                    <span className="text-[10px] font-semibold text-muted-foreground">{label}</span>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="py-10 text-center text-sm font-semibold text-muted-foreground border border-dashed rounded-xl">
              Complete flashcard reviews to see your weekly chart.
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-border/80 bg-card p-6 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between gap-3 border-b border-border/30 pb-4 mb-5">
              <div>
                <h2 className="text-lg font-bold text-foreground">Vocabulary Mastery</h2>
                <p className="text-xs text-muted-foreground">Breakdown across New, Learning, and Mastered</p>
              </div>
              <CheckCircle2 className="size-5 text-emerald-500" />
            </div>
            <div className="space-y-4">
              <div className="flex h-4 overflow-hidden rounded-full bg-muted">
                <div
                  className="h-full bg-blue-500 transition-all duration-500"
                  style={{ width: `${(breakdown.new / breakdownTotal) * 100}%` }}
                  title={`New: ${breakdown.new}`}
                />
                <div
                  className="h-full bg-amber-500 transition-all duration-500"
                  style={{ width: `${(breakdown.learning / breakdownTotal) * 100}%` }}
                  title={`Learning: ${breakdown.learning}`}
                />
                <div
                  className="h-full bg-emerald-500 transition-all duration-500"
                  style={{ width: `${(breakdown.mastered / breakdownTotal) * 100}%` }}
                  title={`Mastered: ${breakdown.mastered}`}
                />
              </div>
              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="rounded-xl border border-border/60 bg-muted/20 p-3">
                  <p className="text-xs font-bold text-blue-600 dark:text-blue-400">New</p>
                  <p className="mt-1 text-2xl font-extrabold">{breakdown.new}</p>
                </div>
                <div className="rounded-xl border border-border/60 bg-muted/20 p-3">
                  <p className="text-xs font-bold text-amber-600 dark:text-amber-400">Learning</p>
                  <p className="mt-1 text-2xl font-extrabold">{breakdown.learning}</p>
                </div>
                <div className="rounded-xl border border-border/60 bg-muted/20 p-3">
                  <p className="text-xs font-bold text-emerald-600 dark:text-emerald-400">Mastered</p>
                  <p className="mt-1 text-2xl font-extrabold">{breakdown.mastered}</p>
                </div>
              </div>
            </div>
          </div>
          <div className="mt-4 flex items-center justify-between text-xs text-muted-foreground border-t border-border/40 pt-3">
            <span>Reading Completion</span>
            <span className="font-bold text-foreground">
              {summary?.completed_articles_count ?? 0} / {summary?.articles_count ?? articles.length} articles finished
            </span>
          </div>
        </div>
      </section>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_24rem]">
        {/* Recent Articles Section */}
        <section className="rounded-2xl border border-border/80 bg-card p-6 shadow-sm">
          <div className="flex items-center justify-between gap-3 border-b border-border/30 pb-4 mb-2">
            <h2 className="text-lg font-bold text-foreground">Recent Articles</h2>
            <span className="text-xs font-bold text-muted-foreground bg-muted px-2.5 py-1 rounded-full">
              {articlesQuery.isLoading ? "..." : `${articles.length} total`}
            </span>
          </div>

          <div className="divide-y divide-border/30">
            {articlesQuery.isLoading ? (
              [...Array(4)].map((_, i) => (
                <div key={i} className="py-4 space-y-2 animate-pulse">
                  <div className="h-4 w-3/4 rounded bg-muted"></div>
                  <div className="h-3.5 w-1/3 rounded bg-muted"></div>
                </div>
              ))
            ) : articles.length ? (
              articles.slice(0, 7).map((article) => (
                <article key={article.id} className="grid gap-4 py-4 md:grid-cols-[1fr_auto] items-center hover:bg-muted/10 transition-colors rounded-lg px-2 -mx-2">
                  <div className="min-w-0">
                    <Link href={`/read/${article.id}`} className="truncate text-base font-bold text-foreground hover:text-primary transition-colors block">
                      {article.title}
                    </Link>
                    <p className="mt-1.5 text-xs font-medium text-muted-foreground flex flex-wrap items-center gap-1.5">
                      <span className="text-primary font-semibold">{article.topic || "Uncategorized"}</span>
                      {article.source_name ? <span>· {article.source_name}</span> : null}
                      {article.created_at ? <span>· {formatDate(article.created_at)}</span> : null}
                    </p>
                  </div>
                  <div className="flex gap-2 text-xs font-bold shrink-0">
                    <span className="rounded-lg border border-border/60 bg-background px-2.5 py-1.5 text-muted-foreground flex items-center justify-center">
                      {article.word_count ?? 0} words
                    </span>
                    <span className="rounded-lg border border-border/60 bg-background px-2.5 py-1.5 text-muted-foreground flex items-center justify-center">
                      {article.reading_time_minutes ?? 0} min
                    </span>
                  </div>
                </article>
              ))
            ) : (
              <div className="py-12 text-center text-sm font-semibold text-muted-foreground border border-dashed rounded-xl mt-4">
                No articles yet.
              </div>
            )}
          </div>
        </section>

        {/* Topics Section */}
        <section className="rounded-2xl border border-border/80 bg-card p-6 shadow-sm">
          <div className="flex items-center justify-between gap-3 border-b border-border/30 pb-4 mb-4">
            <h2 className="text-lg font-bold text-foreground">Topics Strength</h2>
            <Activity className="size-5 text-primary animate-pulse" aria-hidden={true} />
          </div>
          <div className="space-y-4">
            {summaryQuery.isLoading ? (
              [...Array(5)].map((_, i) => (
                <div key={i} className="space-y-2 animate-pulse">
                  <div className="flex justify-between text-sm">
                    <div className="h-4 w-24 rounded bg-muted"></div>
                    <div className="h-4 w-8 rounded bg-muted"></div>
                  </div>
                  <div className="h-2 rounded bg-muted"></div>
                </div>
              ))
            ) : summary?.topics?.length ? (
              summary.topics.slice(0, 8).map((item) => {
                const width = `${Math.max(8, (item.count / maxTopicCount) * 100)}%`;
                return (
                  <div key={item.topic} className="space-y-1.5">
                    <div className="flex items-center justify-between gap-3 text-sm">
                      <span className="font-semibold text-foreground/90">{item.topic}</span>
                      <span className="text-xs font-bold text-muted-foreground bg-muted px-2 py-0.5 rounded-md">{item.count} words</span>
                    </div>
                    <div className="h-2.5 overflow-hidden rounded-full bg-muted/60">
                      <div className="h-full rounded-full bg-gradient-to-r from-primary to-emerald-600 transition-all duration-500" style={{ width }} />
                    </div>
                  </div>
                );
              })
            ) : (
              <div className="py-12 text-center text-sm font-semibold text-muted-foreground border border-dashed rounded-xl">
                No topic data.
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

function MetricCard({
  icon: Icon,
  label,
  value,
  sublabel,
  loading,
  colorClass,
}: {
  icon: React.ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  label: string;
  value: number;
  sublabel?: string;
  loading?: boolean;
  colorClass: string;
}) {
  return (
    <div className="rounded-2xl border border-border/80 bg-card p-5 shadow-sm hover:shadow-md transition-all duration-200">
      <div className="flex items-center justify-between gap-3">
        <span className="text-sm font-semibold text-muted-foreground">{label}</span>
        <span className={`flex size-10 items-center justify-center rounded-xl shrink-0 ${colorClass}`}>
          <Icon className="size-5.5" aria-hidden={true} />
        </span>
      </div>
      {loading ? (
        <div className="mt-4 h-9 w-16 animate-pulse rounded-lg bg-muted" />
      ) : (
        <>
          <div className="mt-3 text-3xl font-extrabold text-foreground">{value}</div>
          {sublabel ? <p className="mt-1 text-xs font-semibold text-muted-foreground">{sublabel}</p> : null}
        </>
      )}
    </div>
  );
}
