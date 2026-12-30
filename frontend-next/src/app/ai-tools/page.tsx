"use client";

import { FormEvent, useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Bot, Copy, Loader2, WandSparkles, Check, Info, ArrowRight, Sparkles } from "lucide-react";
import { runtimeApiClient } from "@/lib/api/runtime";
import type { JsonObject } from "@/lib/api/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

type ToolId = "sentence" | "examples" | "paraphrases" | "simplify" | "writing";

const tools: { id: ToolId; label: string; desc: string }[] = [
  { id: "sentence", label: "Sentence Explorer", desc: "Break down complex sentence structures, clauses, and grammar." },
  { id: "examples", label: "Example Generator", desc: "Generate IELTS-style context sentences and common collocations." },
  { id: "paraphrases", label: "Paraphrase Builder", desc: "Rewrite sentences with equivalent vocabulary to recognize reading patterns." },
  { id: "simplify", label: "Text Simplifier", desc: "Translate academic, dense text into plain English with key vocabulary." },
  { id: "writing", label: "Writing Coach", desc: "Grade IELTS Writing Task 1 or Task 2 essays with band scores and upgrades." },
];

export default function AIToolsPage() {
  const [active, setActive] = useState<ToolId>("sentence");
  const [providerOverride, setProviderOverride] = useState<string | null>(null);
  const [modelOverride, setModelOverride] = useState<string | null>(null);
  const [customModels, setCustomModels] = useState<Record<string, string>>({});
  const [resultTab, setResultTab] = useState<"formatted" | "raw">("formatted");

  const [sentence, setSentence] = useState("");
  const [sentenceContext, setSentenceContext] = useState("");
  const [word, setWord] = useState("");
  const [examplesContext, setExamplesContext] = useState("");
  const [text, setText] = useState("");
  const [paraphraseContext, setParaphraseContext] = useState("");
  const [paragraph, setParagraph] = useState("");
  const [writingTaskType, setWritingTaskType] = useState<"Task 1" | "Task 2">("Task 2");
  const [writingPrompt, setWritingPrompt] = useState("");
  const [writingEssay, setWritingEssay] = useState("");

  const modelsQuery = useQuery({
    queryKey: ["ai-models"],
    queryFn: () => runtimeApiClient().aiModels(),
    staleTime: 60_000,
  });

  const models = useMemo(() => modelsQuery.data ?? {}, [modelsQuery.data]);
  const defaultProvider = useMemo(
    () =>
      Object.entries(models).find(([, item]) => item.configured)?.[0] ??
      Object.keys(models)[0] ??
      "groq",
    [models],
  );
  const provider = providerOverride ?? defaultProvider;
  const model = modelOverride ?? models[provider]?.default_model ?? "";

  const providerOptions = useMemo(() => Object.entries(models), [models]);
  const modelOptions = models[provider]?.options ?? [];
  const customModel = customModels[provider] ?? "";
  const selectedModel = customModel.trim() || model;

  const analyzeMutation = useMutation({
    mutationFn: async (tool: ToolId) => {
      const client = runtimeApiClient();
      const options = { provider, model: selectedModel };
      if (tool === "sentence") {
        return client.explainSentence({ sentence, context: sentenceContext }, options);
      }
      if (tool === "examples") {
        return client.generateExamples({ word_or_phrase: word, context: examplesContext }, options);
      }
      if (tool === "paraphrases") {
        return client.paraphrases({ text, context: paraphraseContext }, options);
      }
      if (tool === "writing") {
        return client.writingFeedback(
          { task_type: writingTaskType, prompt_question: writingPrompt, essay: writingEssay },
          options,
        );
      }
      return client.simplifyParagraph({ paragraph }, options);
    },
  });

  const result: JsonObject | null = analyzeMutation.data ?? null;
  const loading = analyzeMutation.isPending;
  const error = analyzeMutation.error instanceof Error ? analyzeMutation.error.message : analyzeMutation.error ? "AI request failed" : null;

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    analyzeMutation.mutate(active);
  }

  return (
    <div className="space-y-6 max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8">
      {/* Header section with modern gradient styling */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-primary/10 via-primary/5 to-transparent p-6 sm:p-8 border border-primary/10 shadow-sm">
        <div className="absolute top-0 right-0 p-6 opacity-10">
          <Sparkles className="size-24 text-primary animate-pulse" />
        </div>
        <div className="relative z-10 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div className="space-y-2">
            <Badge variant="outline" className="border-primary/20 bg-primary/5 text-primary text-xs font-semibold uppercase tracking-wider px-3 py-1">
              IELTS Study Coach
            </Badge>
            <h1 className="text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl bg-gradient-to-r from-primary to-foreground bg-clip-text text-transparent">
              AI Reading Assistant
            </h1>
            <p className="max-w-2xl text-muted-foreground text-sm sm:text-base leading-relaxed">
              Supercharge your reading comprehension. Analyze complex sentence structures, generate contextual examples, simplify dense academic prose, and learn equivalent phrasing.
            </p>
          </div>

          {/* Model selection bar using Shadcn Select components */}
          <div className="flex flex-wrap items-center gap-2 mt-4 md:mt-0 bg-background/60 backdrop-blur-md p-2 rounded-xl border shadow-sm">
            <Select
              value={provider}
              onValueChange={(val) => {
                setProviderOverride(val);
                setModelOverride(null);
              }}
            >
              <SelectTrigger className="w-[140px] h-9 text-xs font-semibold bg-transparent border-0 focus:ring-0">
                <SelectValue placeholder="Provider" />
              </SelectTrigger>
              <SelectContent>
                {providerOptions.length ? (
                  providerOptions.map(([name, item]) => (
                    <SelectItem key={name} value={name} className="text-xs">
                      {name} {!item.configured && "(off)"}
                    </SelectItem>
                  ))
                ) : (
                  <SelectItem value="groq" className="text-xs">groq</SelectItem>
                )}
              </SelectContent>
            </Select>

            <div className="h-4 w-px bg-border hidden sm:block" />

            <Select value={model} onValueChange={(val) => setModelOverride(val)}>
              <SelectTrigger className="w-[180px] h-9 text-xs font-semibold bg-transparent border-0 focus:ring-0">
                <SelectValue placeholder="Select model" />
              </SelectTrigger>
              <SelectContent>
                {(modelOptions.length ? modelOptions : [model]).filter(Boolean).map((item) => (
                  <SelectItem key={item} value={item} className="text-xs">
                    {item}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <div className="h-4 w-px bg-border hidden lg:block" />

            <Input
              value={customModel}
              onChange={(event) =>
                setCustomModels((current) => ({
                  ...current,
                  [provider]: event.target.value,
                }))
              }
              placeholder={`Custom ${provider} model`}
              className="h-8 text-xs bg-transparent border-0 focus-visible:ring-0 focus-visible:ring-offset-0 w-[150px] hidden lg:block"
            />
          </div>
        </div>
      </div>

      {/* Main interface layout split */}
      <div className="grid gap-6 lg:grid-cols-[1fr_400px] xl:grid-cols-[1fr_450px]">
        {/* Left Side: Form and Tool selector */}
        <div className="space-y-6">
          <Tabs value={active} onValueChange={(v) => {
            setActive(v as ToolId);
            analyzeMutation.reset();
          }} className="w-full">
            <TabsList className="grid w-full grid-cols-2 h-auto gap-2 bg-muted/50 p-1.5 rounded-xl md:grid-cols-5 border">
              {tools.map((tool) => (
                <TabsTrigger
                  key={tool.id}
                  value={tool.id}
                  className="rounded-lg py-2.5 text-xs font-bold transition-all data-[state=active]:bg-background data-[state=active]:text-primary data-[state=active]:shadow-sm"
                >
                  {tool.label}
                </TabsTrigger>
              ))}
            </TabsList>

            <Card className="mt-4 border shadow-sm">
              <CardHeader className="pb-4">
                <CardTitle className="text-lg font-bold flex items-center gap-2">
                  <span className="p-1.5 rounded-md bg-primary/10 text-primary">
                    <Bot className="size-4" />
                  </span>
                  {tools.find(t => t.id === active)?.label}
                </CardTitle>
                <CardDescription className="text-xs">
                  {tools.find(t => t.id === active)?.desc}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={onSubmit} className="space-y-5">
                  {active === "sentence" && (
                    <>
                      <div className="space-y-2">
                        <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Sentence to analyze</label>
                        <Textarea
                          value={sentence}
                          onChange={(e) => setSentence(e.target.value)}
                          rows={3}
                          required
                          placeholder="e.g., Despite the daunting complexity of the neurological pathways involved, recent research suggests that cognitive decline is not an inevitable consequence of aging."
                          className="bg-card leading-relaxed border focus-visible:ring-primary"
                        />
                      </div>
                      <div className="space-y-2">
                        <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Passage context (optional)</label>
                        <Textarea
                          value={sentenceContext}
                          onChange={(e) => setSentenceContext(e.target.value)}
                          rows={3}
                          placeholder="Insert surrounding sentences to help the AI capture precise context..."
                          className="bg-card leading-relaxed border focus-visible:ring-primary"
                        />
                      </div>
                    </>
                  )}

                  {active === "examples" && (
                    <>
                      <div className="space-y-2">
                        <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Word or phrase</label>
                        <Input
                          value={word}
                          onChange={(e) => setWord(e.target.value)}
                          required
                          placeholder="e.g., cognitive decline, tackle, inevitable"
                          className="bg-card border focus-visible:ring-primary h-11"
                        />
                      </div>
                      <div className="space-y-2">
                        <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Contextual topic (optional)</label>
                        <Textarea
                          value={examplesContext}
                          onChange={(e) => setExamplesContext(e.target.value)}
                          rows={3}
                          placeholder="e.g., aging, neurology, medical science..."
                          className="bg-card leading-relaxed border focus-visible:ring-primary"
                        />
                      </div>
                    </>
                  )}

                  {active === "paraphrases" && (
                    <>
                      <div className="space-y-2">
                        <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Text to paraphrase</label>
                        <Textarea
                          value={text}
                          onChange={(e) => setText(e.target.value)}
                          rows={4}
                          required
                          placeholder="Enter a clause, sentence, or passage you want to rewrite..."
                          className="bg-card leading-relaxed border focus-visible:ring-primary"
                        />
                      </div>
                      <div className="space-y-2">
                        <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Context (optional)</label>
                        <Textarea
                          value={paraphraseContext}
                          onChange={(e) => setParaphraseContext(e.target.value)}
                          rows={3}
                          placeholder="Provide additional details or paragraph background..."
                          className="bg-card leading-relaxed border focus-visible:ring-primary"
                        />
                      </div>
                    </>
                  )}

                  {active === "simplify" && (
                    <div className="space-y-2">
                      <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Academic Paragraph</label>
                      <Textarea
                        value={paragraph}
                        onChange={(e) => setParagraph(e.target.value)}
                        rows={7}
                        required
                        placeholder="Paste a complex paragraph here (e.g., from an IELTS Reading passage)..."
                        className="bg-card leading-relaxed border focus-visible:ring-primary"
                      />
                    </div>
                  )}

                  {active === "writing" && (
                    <div className="space-y-4">
                      <div className="grid gap-3 sm:grid-cols-[140px_1fr]">
                        <div className="space-y-2">
                          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Task Type</label>
                          <Select value={writingTaskType} onValueChange={(v) => setWritingTaskType(v as "Task 1" | "Task 2")}>
                            <SelectTrigger className="bg-card h-11">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="Task 1">Task 1</SelectItem>
                              <SelectItem value="Task 2">Task 2</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                        <div className="space-y-2">
                          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Essay Prompt (optional)</label>
                          <Input
                            value={writingPrompt}
                            onChange={(e) => setWritingPrompt(e.target.value)}
                            placeholder="e.g., Some people believe governments should invest more in public transport..."
                            className="bg-card h-11"
                          />
                        </div>
                      </div>
                      <div className="space-y-2">
                        <div className="flex items-center justify-between">
                          <label className="text-xs font-bold text-muted-foreground uppercase tracking-wider">Your Essay</label>
                          <span className="text-xs font-semibold text-muted-foreground">
                            {writingEssay.trim() ? writingEssay.trim().split(/\s+/).length : 0} words
                          </span>
                        </div>
                        <Textarea
                          value={writingEssay}
                          onChange={(e) => setWritingEssay(e.target.value)}
                          rows={9}
                          required
                          minLength={30}
                          placeholder="Paste your IELTS Writing response (at least 30 characters)..."
                          className="bg-card leading-relaxed border focus-visible:ring-primary"
                        />
                      </div>
                    </div>
                  )}

                  <div className="flex items-center justify-between pt-2 border-t">
                    <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                      <Info className="size-3.5" />
                      Running on {provider} ({selectedModel})
                    </p>
                    <Button
                      type="submit"
                      disabled={loading}
                      className="px-5 h-11 font-semibold flex items-center gap-2 transition hover:opacity-90 shadow-sm"
                    >
                      {loading ? (
                        <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                      ) : (
                        <WandSparkles className="size-4" aria-hidden="true" />
                      )}
                      Analyze with AI
                    </Button>
                  </div>
                </form>
              </CardContent>
            </Card>
          </Tabs>
        </div>

        {/* Right Side: Visual Output Panel */}
        <Card className="border shadow-sm flex flex-col h-fit lg:sticky lg:top-6 max-h-[calc(100vh-8rem)]">
          <CardHeader className="border-b pb-4 flex flex-row items-center justify-between space-y-0">
            <div>
              <CardTitle className="text-md font-bold flex items-center gap-2">
                <span className="p-1 rounded-md bg-primary/10 text-primary">
                  <Sparkles className="size-4" />
                </span>
                Coach Insights
              </CardTitle>
            </div>
            {result && (
              <div className="flex gap-1 bg-muted p-0.5 rounded-lg border">
                <button
                  type="button"
                  onClick={() => setResultTab("formatted")}
                  className={cn(
                    "text-xs px-2.5 py-1 font-semibold rounded-md transition",
                    resultTab === "formatted" ? "bg-background text-foreground shadow-xs" : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  Formatted
                </button>
                <button
                  type="button"
                  onClick={() => setResultTab("raw")}
                  className={cn(
                    "text-xs px-2.5 py-1 font-semibold rounded-md transition",
                    resultTab === "raw" ? "bg-background text-foreground shadow-xs" : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  JSON
                </button>
              </div>
            )}
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto p-5 leading-relaxed">
            {error ? (
              <div className="rounded-xl border border-destructive/20 bg-destructive/5 px-4 py-3 text-sm text-destructive font-medium flex gap-2">
                <Info className="size-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            ) : loading ? (
              <div className="flex flex-col items-center justify-center py-20 text-center space-y-4">
                <div className="relative">
                  <div className="absolute inset-0 rounded-full bg-primary/20 blur-md size-12 animate-pulse" />
                  <Loader2 className="size-12 text-primary animate-spin relative" />
                </div>
                <div className="space-y-1">
                  <p className="text-sm font-bold">Generating Insights...</p>
                  <p className="text-xs text-muted-foreground max-w-[240px]">Analyzing structure and crafting high-yield learning explanations.</p>
                </div>
              </div>
            ) : result ? (
              resultTab === "formatted" ? (
                <div className="space-y-6">
                  {/* Semantic rendering of specific AI tools output */}
                  {active === "sentence" && (
                    <div className="space-y-5">
                      {Boolean(result.main_idea) && (
                        <div className="space-y-1.5">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Main Idea</h4>
                          <div className="rounded-xl bg-primary/5 border border-primary/10 p-3.5 text-sm font-medium leading-relaxed">
                            {String(result.main_idea)}
                          </div>
                        </div>
                      )}

                      {Boolean(result.simpler_version) && (
                        <div className="space-y-1.5">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Simpler English Version</h4>
                          <div className="rounded-xl bg-emerald-500/5 border border-emerald-500/10 p-3.5 text-sm font-medium leading-relaxed text-emerald-800 dark:text-emerald-300">
                            {String(result.simpler_version)}
                          </div>
                        </div>
                      )}

                      {Array.isArray(result.clauses) && result.clauses.length > 0 && (
                        <div className="space-y-2">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Clause Breakdown</h4>
                          <div className="space-y-2">
                            {result.clauses.map((clause, idx) => (
                              <div key={idx} className="flex gap-2 text-sm">
                                <span className="flex size-5 items-center justify-center rounded-full bg-primary/10 text-primary text-[10px] font-bold shrink-0 mt-0.5">
                                  {idx + 1}
                                </span>
                                <span>{String(clause)}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {Array.isArray(result.connectors) && result.connectors.length > 0 && (
                        <div className="space-y-2">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Connectors & Cohesion</h4>
                          <div className="flex flex-wrap gap-1.5">
                            {result.connectors.map((conn, idx) => (
                              <Badge key={idx} variant="secondary" className="px-2.5 py-1 text-xs font-semibold">
                                {String(conn)}
                              </Badge>
                            ))}
                          </div>
                        </div>
                      )}

                      {Array.isArray(result.difficult_vocabulary) && result.difficult_vocabulary.length > 0 && (
                        <div className="space-y-2.5 pt-2 border-t">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Key Vocabulary</h4>
                          <div className="space-y-2">
                            {result.difficult_vocabulary.map((vocab: { word?: string; meaning?: string }, idx) => (
                              <div key={idx} className="p-2.5 rounded-lg bg-muted/50 border text-xs">
                                <span className="font-bold text-primary block mb-0.5">{vocab.word}</span>
                                <span className="text-muted-foreground leading-relaxed">{vocab.meaning}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {active === "examples" && (
                    <div className="space-y-5">
                      {Boolean(result.word_or_phrase) && (
                        <div className="border-b pb-3 flex items-center justify-between">
                          <span className="text-xl font-extrabold text-primary">{String(result.word_or_phrase)}</span>
                          <Badge variant="outline" className="border-primary/20 bg-primary/5 text-primary">IELTS target</Badge>
                        </div>
                      )}

                      {Array.isArray(result.examples) && result.examples.length > 0 && (
                        <div className="space-y-2.5">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Target Examples</h4>
                          <div className="space-y-3">
                            {result.examples.map((ex, idx) => (
                              <div key={idx} className="p-3 rounded-xl bg-background border flex gap-2.5 shadow-2xs">
                                <span className="size-5 shrink-0 rounded bg-primary/10 text-primary flex items-center justify-center font-bold text-[10px] mt-0.5">
                                  {idx + 1}
                                </span>
                                <span className="text-sm italic font-medium leading-relaxed">&ldquo;{String(ex)}&rdquo;</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {Array.isArray(result.common_collocations) && result.common_collocations.length > 0 && (
                        <div className="space-y-2 pt-2 border-t">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Common Collocations</h4>
                          <div className="flex flex-wrap gap-1.5">
                            {result.common_collocations.map((col, idx) => (
                              <Badge key={idx} variant="secondary" className="px-2.5 py-1 text-xs font-bold border">
                                {String(col)}
                              </Badge>
                            ))}
                          </div>
                        </div>
                      )}

                      {Boolean(result.notes) && (
                        <div className="space-y-1.5 pt-2 border-t">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Usage Notes</h4>
                          <div className="rounded-xl bg-amber-500/5 border border-amber-500/10 p-3.5 text-xs text-amber-800 dark:text-amber-300 leading-relaxed font-medium flex gap-2">
                            <Info className="size-4 shrink-0 mt-0.5" />
                            <span>{String(result.notes)}</span>
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {active === "paraphrases" && (
                    <div className="space-y-5">
                      {Boolean(result.original) && (
                        <div className="space-y-1">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Original Sentence</h4>
                          <p className="text-sm text-muted-foreground font-medium">{String(result.original)}</p>
                        </div>
                      )}

                      {Array.isArray(result.paraphrases) && result.paraphrases.length > 0 && (
                        <div className="space-y-3 pt-3 border-t">
                          <h4 className="text-xs font-extrabold text-primary uppercase tracking-wider">IELTS Equivalent Rewrites</h4>
                          <div className="space-y-2.5">
                            {result.paraphrases.map((para, idx) => (
                              <div key={idx} className="p-3.5 rounded-xl bg-primary/5 border border-primary/10 flex gap-3">
                                <ArrowRight className="size-4 text-primary shrink-0 mt-1" />
                                <span className="text-sm font-semibold leading-relaxed">{String(para)}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {active === "simplify" && (
                    <div className="space-y-5">
                      {Boolean(result.main_idea) && (
                        <div className="space-y-1.5">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Paragraph Core Idea</h4>
                          <div className="rounded-xl bg-primary/5 border border-primary/10 p-3.5 text-sm font-medium leading-relaxed">
                            {String(result.main_idea)}
                          </div>
                        </div>
                      )}

                      {Boolean(result.simplified_paragraph) && (
                        <div className="space-y-1.5 pt-1">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Simplified Text</h4>
                          <div className="rounded-xl bg-emerald-500/5 border border-emerald-500/10 p-3.5 text-sm font-semibold leading-relaxed text-emerald-800 dark:text-emerald-300">
                            {String(result.simplified_paragraph)}
                          </div>
                        </div>
                      )}

                      {Array.isArray(result.key_vocabulary) && result.key_vocabulary.length > 0 && (
                        <div className="space-y-2.5 pt-3 border-t">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Academic Words Explained</h4>
                          <div className="space-y-2">
                            {result.key_vocabulary.map((item: { word?: string; meaning?: string }, idx) => (
                              <div key={idx} className="p-3 rounded-xl bg-muted/50 border flex flex-col gap-0.5 text-xs">
                                <span className="font-extrabold text-primary">{item.word}</span>
                                <span className="text-muted-foreground leading-relaxed">{item.meaning}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {active === "writing" && (
                    <div className="space-y-5">
                      {result.estimated_band !== undefined && (
                        <div className="flex items-center justify-between rounded-xl bg-primary/10 border border-primary/20 p-4">
                          <span className="text-sm font-extrabold text-foreground">Estimated Band Score</span>
                          <Badge className="text-base px-3 py-1 font-extrabold">{String(result.estimated_band)}</Badge>
                        </div>
                      )}

                      {Boolean(result.criteria && typeof result.criteria === "object") && (
                        <div className="grid gap-2.5">
                          {Object.entries(result.criteria as Record<string, { band?: number; comment?: string }>).map(
                            ([name, info]) => (
                              <div key={name} className="rounded-xl border bg-muted/30 p-3 text-xs space-y-1">
                                <div className="flex items-center justify-between">
                                  <span className="font-extrabold uppercase tracking-wider text-primary">
                                    {name.replace(/_/g, " ")}
                                  </span>
                                  {info?.band !== undefined && (
                                    <Badge variant="outline" className="font-bold">Band {info.band}</Badge>
                                  )}
                                </div>
                                {info?.comment && <p className="text-muted-foreground leading-relaxed">{info.comment}</p>}
                              </div>
                            ),
                          )}
                        </div>
                      )}

                      {Array.isArray(result.strengths) && result.strengths.length > 0 && (
                        <div className="space-y-1.5">
                          <h4 className="text-xs font-extrabold text-emerald-700 dark:text-emerald-400 uppercase tracking-wider">Strengths</h4>
                          <ul className="space-y-1.5 text-xs list-disc pl-4 text-foreground">
                            {result.strengths.map((s, idx) => (
                              <li key={idx}>{String(s)}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {Array.isArray(result.improvements) && result.improvements.length > 0 && (
                        <div className="space-y-1.5">
                          <h4 className="text-xs font-extrabold text-amber-700 dark:text-amber-400 uppercase tracking-wider">Improvements</h4>
                          <ul className="space-y-1.5 text-xs list-disc pl-4 text-foreground">
                            {result.improvements.map((imp, idx) => (
                              <li key={idx}>{String(imp)}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {Array.isArray(result.vocabulary_upgrades) && result.vocabulary_upgrades.length > 0 && (
                        <div className="space-y-2 pt-2 border-t">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Lexical Upgrades</h4>
                          {result.vocabulary_upgrades.map(
                            (up: { original?: string; upgraded?: string; reason?: string }, idx) => (
                              <div key={idx} className="rounded-xl border bg-muted/40 p-3 text-xs space-y-1">
                                <div className="flex flex-wrap items-center gap-1.5 font-bold">
                                  <span className="line-through text-muted-foreground">{up.original}</span>
                                  <ArrowRight className="size-3 text-primary" />
                                  <span className="text-primary">{up.upgraded}</span>
                                </div>
                                {up.reason && <p className="text-muted-foreground">{up.reason}</p>}
                              </div>
                            ),
                          )}
                        </div>
                      )}

                      {Boolean(result.rewritten_sample_sentence) && (
                        <div className="space-y-1.5 pt-2 border-t">
                          <h4 className="text-xs font-extrabold text-muted-foreground uppercase tracking-wider">Band 8+ Rewrite Example</h4>
                          <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/20 p-3 text-xs italic leading-relaxed">
                            {String(result.rewritten_sample_sentence)}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ) : (
                <div className="space-y-3 relative">
                  <div className="absolute right-0 top-0 z-10">
                    <CopyButton value={JSON.stringify(result, null, 2)} />
                  </div>
                  <pre className="rounded-xl bg-muted p-4 text-[11px] font-mono leading-relaxed overflow-x-auto max-h-[500px]">
                    {JSON.stringify(result, null, 2)}
                  </pre>
                </div>
              )
            ) : (
              <div className="rounded-xl border border-dashed border-muted-foreground/25 bg-muted/20 px-4 py-16 text-center space-y-3">
                <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-muted">
                  <Bot className="size-6 text-muted-foreground/80" />
                </div>
                <div className="space-y-1 max-w-[260px] mx-auto">
                  <p className="text-sm font-bold text-muted-foreground">Ready for Inputs</p>
                  <p className="text-xs text-muted-foreground/80">Configure options, insert your text, and click Run to start analyzing with AI.</p>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function CopyButton({ value }: { value: string }) {
  const [copied, setCopied] = useState(false);

  return (
    <Button
      type="button"
      variant="outline"
      size="sm"
      onClick={async () => {
        await navigator.clipboard.writeText(value);
        setCopied(true);
        window.setTimeout(() => setCopied(false), 1200);
      }}
      className="h-8 text-[11px] font-semibold flex items-center gap-1.5"
    >
      {copied ? <Check className="size-3 text-emerald-500" /> : <Copy className="size-3" />}
      {copied ? "Copied" : "Copy JSON"}
    </Button>
  );
}
