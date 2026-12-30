import React from "react";

export default function ArticleLoading() {
  return (
    <div className="space-y-6 animate-pulse">
      {/* Header Skeleton */}
      <div className="flex flex-col gap-4 border-b pb-5 lg:flex-row lg:items-end lg:justify-between">
        <div className="flex-1 space-y-2">
          <div className="h-4 w-24 rounded bg-muted"></div>
          <div className="mt-2 h-9 w-3/4 max-w-4xl rounded bg-muted"></div>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <div className="h-6 w-24 rounded-full bg-muted"></div>
            <div className="h-4 w-20 rounded bg-muted"></div>
            <div className="h-4 w-16 rounded bg-muted"></div>
          </div>
        </div>

        {/* Top Dropdowns/Controls Mock/Skeleton */}
        <div className="flex flex-wrap items-start gap-2">
          <div className="h-10 w-36 rounded bg-muted"></div>
          <div className="h-10 w-40 rounded bg-muted"></div>
          <div className="h-10 w-48 rounded bg-muted"></div>
        </div>
      </div>

      {/* Action buttons skeleton */}
      <div className="flex flex-wrap gap-2">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="h-10 w-28 rounded bg-muted"></div>
        ))}
      </div>

      {/* Audio Player Card Skeleton */}
      <div className="rounded-lg border bg-card p-5 shadow-sm space-y-4">
        <div className="flex flex-col gap-4 md:flex-row md:items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="size-12 rounded-full bg-muted"></div>
            <div className="space-y-2">
              <div className="h-5 w-32 rounded bg-muted"></div>
              <div className="h-3.5 w-48 rounded bg-muted"></div>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <div className="h-10 w-48 rounded bg-muted"></div>
            <div className="h-10 w-24 rounded bg-muted"></div>
            <div className="size-10 rounded-full bg-muted"></div>
          </div>
        </div>
        <div className="h-2 rounded bg-muted"></div>
      </div>

      {/* Main Grid: Left content, Right side notes/vocabulary */}
      <div className="grid gap-6 lg:grid-cols-[1fr_24rem]">
        {/* Left Side: Article Reading Area */}
        <div className="rounded-lg border bg-card p-6 shadow-sm space-y-4">
          <div className="h-6 w-32 rounded bg-muted"></div>
          <div className="space-y-3 pt-4">
            <div className="h-4 w-full rounded bg-muted"></div>
            <div className="h-4 w-full rounded bg-muted"></div>
            <div className="h-4 w-5/6 rounded bg-muted"></div>
            <div className="h-4 w-full rounded bg-muted"></div>
            <div className="h-4 w-4/5 rounded bg-muted"></div>
          </div>
          <div className="space-y-3 pt-4">
            <div className="h-4 w-full rounded bg-muted"></div>
            <div className="h-4 w-11/12 rounded bg-muted"></div>
            <div className="h-4 w-full rounded bg-muted"></div>
            <div className="h-4 w-3/4 rounded bg-muted"></div>
          </div>
        </div>

        {/* Right Side: Vocabulary/Quiz panel */}
        <div className="space-y-6">
          <div className="rounded-lg border bg-card p-5 shadow-sm">
            <div className="h-5 w-28 rounded bg-muted"></div>
            <div className="mt-4 h-16 rounded bg-muted"></div>
          </div>

          <div className="rounded-lg border bg-card p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div className="h-5 w-36 rounded bg-muted"></div>
              <div className="h-5 w-16 rounded bg-muted"></div>
            </div>
            <div className="h-10 rounded bg-muted"></div>
            <div className="space-y-3">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="h-16 rounded bg-muted"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
