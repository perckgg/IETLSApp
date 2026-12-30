"use client";

import React, { useEffect } from "react";
import { AlertCircle, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function AiToolsError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("AI tools error:", error);
  }, [error]);

  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center p-6 text-center">
      <div className="flex size-16 items-center justify-center rounded-full bg-red-50 text-red-600 dark:bg-red-950/20 dark:text-red-400">
        <AlertCircle className="size-8" />
      </div>
      <h2 className="mt-6 text-2xl font-bold tracking-tight text-foreground">
        Không thể tải công cụ AI
      </h2>
      <p className="mt-2 max-w-md text-sm text-muted-foreground">
        {error.message || "Đã xảy ra lỗi khi khởi chạy giao diện công cụ hỗ trợ AI."}
      </p>
      <div className="mt-8">
        <Button onClick={() => reset()} className="flex items-center gap-2">
          <RotateCcw className="size-4" />
          Thử lại
        </Button>
      </div>
    </div>
  );
}
