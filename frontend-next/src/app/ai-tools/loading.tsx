import React from "react";

export default function AiToolsLoading() {
  return (
    <div className="space-y-6 max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8 animate-pulse">
      {/* Header section skeleton */}
      <div className="relative overflow-hidden rounded-2xl border p-6 sm:p-8 space-y-4">
        <div className="h-6 w-32 rounded bg-muted"></div>
        <div className="h-10 w-64 rounded bg-muted"></div>
        <div className="h-16 w-3/4 rounded bg-muted"></div>
      </div>

      {/* Main split grid skeleton */}
      <div className="grid gap-6 lg:grid-cols-[1fr_400px] xl:grid-cols-[1fr_450px]">
        {/* Left Side: Form and Tool selector */}
        <div className="space-y-6">
          {/* Tool tab selection buttons skeleton */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-16 rounded-md bg-muted"></div>
            ))}
          </div>

          {/* Form area card skeleton */}
          <div className="rounded-md border bg-card p-6 space-y-4">
            <div className="h-6 w-36 rounded bg-muted"></div>
            <div className="h-4 w-64 rounded bg-muted"></div>
            <div className="h-32 rounded bg-muted"></div>
            <div className="h-10 w-28 rounded bg-muted"></div>
          </div>
        </div>

        {/* Right Side: Result panel skeleton */}
        <div className="rounded-md border bg-card p-6 space-y-4">
          <div className="flex justify-between items-center pb-2 border-b">
            <div className="h-6 w-24 rounded bg-muted"></div>
            <div className="h-8 w-32 rounded bg-muted"></div>
          </div>
          <div className="h-64 rounded bg-muted"></div>
        </div>
      </div>
    </div>
  );
}
