import React from "react";

export default function ReviewLoading() {
  return (
    <div className="space-y-6 animate-pulse">
      {/* Header */}
      <div className="flex flex-col gap-4 border-b pb-5 md:flex-row md:items-end md:justify-between">
        <div>
          <div className="h-4 w-16 rounded bg-muted"></div>
          <div className="mt-2 h-8 w-40 rounded bg-muted"></div>
        </div>
        <div className="h-10 w-24 rounded bg-muted"></div>
      </div>

      {/* Grid Layout */}
      <section className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="space-y-5">
          {/* Today Goal Progress */}
          <div className="rounded-md border bg-card p-4 shadow-sm space-y-3">
            <div className="flex items-center justify-between">
              <div className="h-4 w-24 rounded bg-muted"></div>
              <div className="h-4 w-20 rounded bg-muted"></div>
            </div>
            <div className="h-2 rounded-full bg-muted"></div>
          </div>

          {/* Flashcard Skeleton */}
          <div className="flex min-h-[24rem] flex-col items-center justify-center rounded-md border bg-card p-6 text-center shadow-sm space-y-4">
            <div className="size-12 rounded bg-muted"></div>
            <div className="h-10 w-64 rounded bg-muted"></div>
            <div className="h-4 w-40 rounded bg-muted"></div>
            <div className="w-full max-w-md pt-6">
              <div className="h-12 w-full rounded bg-muted"></div>
            </div>
          </div>
        </div>

        {/* Aside Learning Stats */}
        <aside className="rounded-md border bg-card p-5 shadow-sm space-y-5">
          <div className="h-6 w-32 rounded bg-muted"></div>
          <div className="mt-5 space-y-4">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="flex items-center justify-between border-b pb-3">
                <div className="flex items-center gap-3">
                  <div className="size-10 rounded bg-muted"></div>
                  <div className="h-4 w-24 rounded bg-muted"></div>
                </div>
                <div className="h-6 w-16 rounded bg-muted"></div>
              </div>
            ))}
          </div>
        </aside>
      </section>
    </div>
  );
}
