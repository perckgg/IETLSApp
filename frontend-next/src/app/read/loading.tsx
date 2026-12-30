import React from "react";

export default function ReadLoading() {
  return (
    <div className="space-y-9 animate-pulse">
      {/* Header Skeleton */}
      <div className="flex flex-col gap-5 border-b pb-7 md:flex-row md:items-end md:justify-between">
        <div>
          <div className="h-4 w-32 rounded bg-muted"></div>
          <div className="mt-2 h-9 w-40 rounded bg-muted"></div>
        </div>
        <div className="h-10 w-28 rounded bg-muted"></div>
      </div>

      {/* Tabs Skeleton */}
      <div className="space-y-7">
        <div className="h-12 w-full max-w-2xl rounded-lg bg-muted/50 p-1"></div>

        {/* Discover Tab Default Layout Skeleton */}
        <div className="space-y-6">
          <div className="rounded-md border bg-card p-6 shadow-sm">
            <div className="h-6 w-48 rounded bg-muted"></div>
            
            {/* Filters Form Skeleton */}
            <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[...Array(4)].map((_, i) => (
                <div key={i} className="space-y-2">
                  <div className="h-4 w-16 rounded bg-muted"></div>
                  <div className="h-10 rounded bg-muted"></div>
                </div>
              ))}
            </div>
            
            <div className="mt-6 flex justify-end gap-3">
              <div className="h-10 w-24 rounded bg-muted"></div>
              <div className="h-10 w-32 rounded bg-muted"></div>
            </div>
          </div>

          {/* List of Discovered Articles Skeleton */}
          <div className="space-y-4">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="rounded-md border bg-card p-5 shadow-sm">
                <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                  <div className="min-w-0 space-y-2 flex-1">
                    <div className="h-5 w-3/4 rounded bg-muted"></div>
                    <div className="h-4 w-1/2 rounded bg-muted"></div>
                  </div>
                  <div className="h-10 w-24 rounded bg-muted"></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
