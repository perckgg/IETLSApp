import React from "react";

export default function VocabularyLoading() {
  return (
    <div className="space-y-7 animate-pulse">
      {/* Header */}
      <div>
        <div className="h-4 w-28 rounded bg-muted"></div>
        <div className="mt-2 h-8 w-48 rounded bg-muted"></div>
      </div>

      {/* Search Input Box */}
      <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
        <div className="h-12 rounded-md bg-muted"></div>
        <div className="h-12 w-24 rounded-md bg-muted"></div>
      </div>

      {/* Grid Container */}
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
        {/* Left: Word card */}
        <div className="rounded-md border bg-card p-6 shadow-sm space-y-6">
          <div className="flex justify-between items-center">
            <div className="h-6 w-36 rounded bg-muted"></div>
            <div className="h-6 w-16 rounded-full bg-muted"></div>
          </div>
          <div className="space-y-2">
            <div className="h-12 w-64 rounded bg-muted"></div>
            <div className="flex gap-2">
              <div className="h-4 w-20 rounded bg-muted"></div>
              <div className="h-6 w-16 rounded-full bg-muted"></div>
            </div>
          </div>
          <div className="h-16 rounded bg-muted"></div>
        </div>

        {/* Right: Manual save/recent list */}
        <div className="rounded-md border bg-card p-6 shadow-sm space-y-4">
          <div className="h-6 w-32 rounded bg-muted"></div>
          <div className="space-y-2">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-10 rounded bg-muted"></div>
            ))}
          </div>
        </div>
      </div>

      {/* Deck section */}
      <div className="rounded-md border bg-card p-6 shadow-sm space-y-6">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between border-b pb-4">
          <div className="h-6 w-40 rounded bg-muted"></div>
          <div className="grid gap-2 grid-cols-2 md:grid-cols-4 w-full md:w-auto">
            <div className="h-10 w-full md:w-32 rounded bg-muted"></div>
            <div className="h-10 w-full md:w-32 rounded bg-muted"></div>
            <div className="h-10 w-full md:w-32 rounded bg-muted"></div>
            <div className="h-10 w-full md:w-32 rounded bg-muted"></div>
          </div>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="h-36 rounded-md border bg-card p-4 space-y-3">
              <div className="flex justify-between">
                <div className="h-6 w-24 rounded bg-muted"></div>
                <div className="h-5 w-12 rounded bg-muted"></div>
              </div>
              <div className="h-4 w-full rounded bg-muted"></div>
              <div className="h-4 w-5/6 rounded bg-muted"></div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
