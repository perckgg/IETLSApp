import React from "react";

export default function DashboardLoading() {
  return (
    <div className="space-y-6 animate-pulse">
      {/* Header Skeleton */}
      <div className="flex flex-col gap-4 border-b pb-5 md:flex-row md:items-end md:justify-between">
        <div>
          <div className="h-4 w-32 rounded bg-muted"></div>
          <div className="mt-2 h-8 w-48 rounded bg-muted"></div>
        </div>
        <div className="h-10 w-36 rounded border bg-card"></div>
      </div>

      {/* Metric Cards Skeleton */}
      <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="rounded-md border bg-card p-5 shadow-sm">
            <div className="flex items-center justify-between gap-3">
              <div className="h-4 w-20 rounded bg-muted"></div>
              <div className="size-10 rounded-md bg-muted"></div>
            </div>
            <div className="mt-4 h-8 w-16 rounded bg-muted"></div>
          </div>
        ))}
      </section>

      {/* Main Content Grid Skeleton */}
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_24rem]">
        {/* Recent Articles */}
        <section className="rounded-md border bg-card p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <div className="h-6 w-36 rounded bg-muted"></div>
            <div className="h-4 w-16 rounded bg-muted"></div>
          </div>

          <div className="mt-6 divide-y">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="grid gap-3 py-4 md:grid-cols-[1fr_auto]">
                <div className="min-w-0 space-y-2">
                  <div className="h-5 w-3/4 rounded bg-muted"></div>
                  <div className="h-4 w-1/2 rounded bg-muted"></div>
                </div>
                <div className="flex gap-2">
                  <div className="h-9 w-20 rounded bg-muted"></div>
                  <div className="h-9 w-16 rounded bg-muted"></div>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Topics */}
        <section className="rounded-md border bg-card p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <div className="h-6 w-20 rounded bg-muted"></div>
            <div className="size-5 rounded-full bg-muted"></div>
          </div>
          <div className="mt-5 space-y-5">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="space-y-2">
                <div className="flex items-center justify-between gap-3">
                  <div className="h-4 w-24 rounded bg-muted"></div>
                  <div className="h-4 w-8 rounded bg-muted"></div>
                </div>
                <div className="h-2 rounded-full bg-muted"></div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
