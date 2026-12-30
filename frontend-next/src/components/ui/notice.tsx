import React from "react";

export interface NoticeProps {
  tone: "error" | "success";
  message: string;
}

export function Notice({ tone, message }: NoticeProps) {
  return (
    <div
      className={
        tone === "error"
          ? "rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900"
          : "rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900"
      }
    >
      {message}
    </div>
  );
}
