"use client";

import React from "react";
import { UseFormReturn } from "react-hook-form";
import { z } from "zod";
import { BookmarkPlus, Loader2, Save } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

export const manualSchema = z.object({
  word_or_phrase: z.string().min(1, "Word is required").max(200),
  lemma: z.string().optional(),
  part_of_speech: z.string().optional(),
  definition_en: z.string().optional(),
  definition_vi: z.string().optional(),
  saved_sentence: z.string().optional(),
  personal_note: z.string().optional(),
  ielts_topic: z.string().optional(),
  difficulty: z.number().min(1).max(5),
});

export type ManualFormValues = z.infer<typeof manualSchema>;

interface ManualSaveCardProps {
  onSubmit: (values: ManualFormValues) => void;
  pending: boolean;
  form: UseFormReturn<ManualFormValues>;
}

export const ManualSaveCard = React.memo(({
  onSubmit,
  pending,
  form,
}: ManualSaveCardProps) => {
  const difficultyValue = form.watch("difficulty") || 3;

  return (
    <Card className="rounded-md shadow-sm xl:sticky xl:top-6 border-border/80 bg-card">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-lg font-bold text-foreground">
          <BookmarkPlus className="size-5 text-primary" aria-hidden={true} />
          Save Manually
        </CardTitle>
      </CardHeader>
      <CardContent>
        <form
          className="space-y-4"
          onSubmit={form.handleSubmit(onSubmit)}
        >
          <FieldError message={form.formState.errors.word_or_phrase?.message} />
          
          <div className="space-y-3">
            <Input 
              placeholder="Word" 
              className="h-10 border-input bg-background focus:ring-1 focus:ring-primary focus:border-primary"
              {...form.register("word_or_phrase")} 
            />
            
            <div className="grid gap-3 grid-cols-2">
              <Input 
                placeholder="Lemma" 
                className="h-10 border-input bg-background focus:ring-1 focus:ring-primary focus:border-primary"
                {...form.register("lemma")} 
              />
              <Input 
                placeholder="Part of speech" 
                className="h-10 border-input bg-background focus:ring-1 focus:ring-primary focus:border-primary"
                {...form.register("part_of_speech")} 
              />
            </div>
            
            <Input 
              placeholder="Topic" 
              className="h-10 border-input bg-background focus:ring-1 focus:ring-primary focus:border-primary"
              {...form.register("ielts_topic")} 
            />

            <Textarea 
              rows={2} 
              placeholder="Definition EN" 
              className="border-input bg-background text-sm resize-none focus:ring-1 focus:ring-primary focus:border-primary"
              {...form.register("definition_en")} 
            />
            <Textarea 
              rows={2} 
              placeholder="Definition VI" 
              className="border-amber-200 dark:border-amber-950 bg-background text-sm resize-none focus:ring-1 focus:ring-primary focus:border-primary"
              {...form.register("definition_vi")} 
            />
            <Textarea 
              rows={3} 
              placeholder="Sentence from article" 
              className="border-input bg-background text-sm resize-none focus:ring-1 focus:ring-primary focus:border-primary"
              {...form.register("saved_sentence")} 
            />
            <Textarea 
              rows={3} 
              placeholder="Personal note" 
              className="border-input bg-background text-sm resize-none focus:ring-1 focus:ring-primary focus:border-primary"
              {...form.register("personal_note")} 
            />

            <div className="space-y-2 pt-1">
              <div className="flex justify-between items-center">
                <span className="text-xs font-semibold text-muted-foreground">Difficulty Rating</span>
                <span className="text-xs font-bold text-primary">{difficultyValue}/5</span>
              </div>
              <div className="flex items-center gap-1.5">
                {[1, 2, 3, 4, 5].map((level) => (
                  <button
                    key={level}
                    type="button"
                    onClick={() => form.setValue("difficulty", level)}
                    className={`flex-1 py-2 rounded-md border text-xs font-bold transition-all duration-200 ${
                      difficultyValue === level
                        ? "bg-primary text-primary-foreground border-primary shadow-sm"
                        : "bg-background text-muted-foreground border-input hover:bg-muted hover:text-foreground"
                    }`}
                  >
                    {level}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <Button type="submit" className="w-full h-10 font-bold mt-2" disabled={pending}>
            {pending ? (
              <Loader2 className="size-4 animate-spin" aria-hidden={true} />
            ) : (
              <Save className="size-4" aria-hidden={true} />
            )}
            Save Entry
          </Button>
        </form>
      </CardContent>
    </Card>
  );
});

ManualSaveCard.displayName = "ManualSaveCard";

function FieldError({ message }: { message?: string }) {
  if (!message) return null;
  return <p className="text-sm font-semibold text-red-700">{message}</p>;
}
