"use client";

import { FormEvent, useEffect, useMemo, useState, useDeferredValue } from "react";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BookOpen,
  CalendarDays,
  ClipboardPaste,
  Compass,
  Download,
  ExternalLink,
  FileText,
  LinkIcon,
  Loader2,
  Newspaper,
  RefreshCw,
  Search,
  Trash2,
  Upload,
  Clock,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { runtimeApiClient } from "@/lib/api/runtime";
import type { ArticleListItem, DiscoveredArticle } from "@/lib/api/types";
import { IELTS_TOPICS } from "@/lib/constants";
import { Notice } from "@/components/ui/notice";
import { ConfirmationDialog } from "@/components/ui/confirmation-dialog";

const DISCOVER_LIMIT = 30;
const DISCOVER_PAGE_SIZE = 5;
const LIBRARY_PAGE_SIZE = 5;
const SOURCE_NETWORKS = [
  "BBC",
  "The Guardian",
  "The Economist",
  "New Scientist",
  "Scientific American",
  "National Geographic",
  "The Conversation",
  "MIT Technology Review",
];

export default function ReadPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState("discover");
  const [topic, setTopic] = useState(IELTS_TOPICS[0]);
  const [source, setSource] = useState("all");
  const [fromDate, setFromDate] = useState(defaultDate(-7));
  const [toDate, setToDate] = useState(defaultDate(0));
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search);
  const [topicFilter, setTopicFilter] = useState("all");
  const [sourceFilter, setSourceFilter] = useState("all");
  const [urlValue, setUrlValue] = useState("");
  const [urlTopic, setUrlTopic] = useState(IELTS_TOPICS[0]);
  const [manualTitle, setManualTitle] = useState("");
  const [manualTopic, setManualTopic] = useState(IELTS_TOPICS[0]);
  const [manualContent, setManualContent] = useState("");
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [pdfTopic, setPdfTopic] = useState(IELTS_TOPICS[0]);
  const [pdfTitleOverride, setPdfTitleOverride] = useState("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [visibleDiscoverCount, setVisibleDiscoverCount] = useState(DISCOVER_PAGE_SIZE);
  const [libraryPage, setLibraryPage] = useState(0);
  const [analyzeAfterImport, setAnalyzeAfterImport] = useState(false);
  const [confirmDialog, setConfirmDialog] = useState<{
    isOpen: boolean;
    title: string;
    description: string;
    onConfirm?: () => void;
    tone?: "default" | "destructive" | "warning";
  }>({ isOpen: false, title: "", description: "" });

  const articlesQuery = useQuery({
    queryKey: ["articles"],
    queryFn: () => runtimeApiClient().listArticles(),
  });

  const assignedArticlesQuery = useQuery({
    queryKey: ["assigned-articles"],
    queryFn: () => runtimeApiClient().listAssignedArticles(),
    staleTime: 60_000,
    retry: 0,
  });
  const assignedArticles = assignedArticlesQuery.data ?? [];

  const discoverQuery = useQuery({
    queryKey: ["discovered-articles", topic, fromDate, toDate],
    queryFn: () =>
      runtimeApiClient().discoverArticles({
        topic,
        limit: DISCOVER_LIMIT,
        from_date: fromDate,
        to_date: toDate,
      }),
    enabled: false,
  });

  const importUrlMutation = useMutation({
    mutationFn: async (payload: { source_url: string; topic: string; analyze?: boolean }) => {
      const article = await runtimeApiClient().importArticleUrl(payload);
      if (payload.analyze) {
        try {
          await runtimeApiClient().analyzeArticle(article.id, {
            extraction_mode: "spacy_hybrid",
            analysis_mode: "standard",
          });
        } catch {
          setStatusMessage("Article imported, but automatic analysis did not start.");
        }
      }
      return article;
    },
    onSuccess: async (article) => {
      await queryClient.invalidateQueries({ queryKey: ["articles"] });
      router.push(`/read/${article.id}`);
    },
  });

  const createArticleMutation = useMutation({
    mutationFn: (payload: { title: string; topic: string; content: string }) =>
      runtimeApiClient().createArticle(payload),
    onSuccess: async (article) => {
      await queryClient.invalidateQueries({ queryKey: ["articles"] });
      router.push(`/read/${article.id}`);
    },
  });

  const importPdfMutation = useMutation({
    mutationFn: async (payload: { file: File; topic: string; title_override?: string; analyze?: boolean }) => {
      const article = await runtimeApiClient().importArticlePdf({
        file: payload.file,
        topic: payload.topic,
        title_override: payload.title_override,
      });
      if (payload.analyze) {
        try {
          await runtimeApiClient().analyzeArticle(article.id, {
            extraction_mode: "spacy_hybrid",
            analysis_mode: "standard",
          });
        } catch {
          setStatusMessage("PDF imported, but automatic analysis did not start.");
        }
      }
      return article;
    },
    onSuccess: async (article) => {
      setPdfFile(null);
      setPdfTitleOverride("");
      await queryClient.invalidateQueries({ queryKey: ["articles"] });
      router.push(`/read/${article.id}`);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => runtimeApiClient().deleteArticle(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["articles"] });
    },
  });

  const articles = useMemo(() => articlesQuery.data ?? [], [articlesQuery.data]);
  const topicOptions = useMemo(
    () => sortedUnique(articles.map((article) => article.topic || "Uncategorized")),
    [articles],
  );
  const sourceOptions = useMemo(
    () => sortedUnique(articles.map((article) => article.source_name || "Unknown source")),
    [articles],
  );
  const filteredArticles = useMemo(
    () =>
      articles.filter((article) => {
        const matchesSearch = article.title.toLowerCase().includes(deferredSearch.trim().toLowerCase());
        const matchesTopic = topicFilter === "all" || (article.topic || "Uncategorized") === topicFilter;
        const matchesSource =
          sourceFilter === "all" || (article.source_name || "Unknown source") === sourceFilter;
        return matchesSearch && matchesTopic && matchesSource;
      }),
    [articles, deferredSearch, sourceFilter, topicFilter],
  );
  const libraryPageCount = Math.max(1, Math.ceil(filteredArticles.length / LIBRARY_PAGE_SIZE));
  const visibleArticles = filteredArticles.slice(
    libraryPage * LIBRARY_PAGE_SIZE,
    (libraryPage + 1) * LIBRARY_PAGE_SIZE,
  );

  const discoveredArticles = useMemo(() => {
    const rows = discoverQuery.data ?? [];
    if (source === "all") {
      return rows;
    }
    return rows.filter((item) => sourceMatches(item.source_name, source));
  }, [discoverQuery.data, source]);
  const visibleDiscoveredArticles = discoveredArticles.slice(0, visibleDiscoverCount);

  useEffect(() => {
    setVisibleDiscoverCount(DISCOVER_PAGE_SIZE);
  }, [discoverQuery.data, source]);

  useEffect(() => {
    setLibraryPage(0);
  }, [deferredSearch, sourceFilter, topicFilter]);

  function importDiscovered(article: DiscoveredArticle) {
    setStatusMessage(null);
    if (article.imported_article_id) {
      router.push(`/read/${article.imported_article_id}`);
      return;
    }
    importUrlMutation.mutate({ source_url: article.url, topic, analyze: analyzeAfterImport });
  }

  function submitUrl(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatusMessage(null);
    importUrlMutation.mutate({ source_url: urlValue.trim(), topic: urlTopic, analyze: analyzeAfterImport });
  }

  function submitManual(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatusMessage(null);
    createArticleMutation.mutate({
      title: manualTitle.trim(),
      topic: manualTopic,
      content: manualContent.trim(),
    });
  }

  function submitPdf(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatusMessage(null);
    if (!pdfFile) {
      return;
    }
    importPdfMutation.mutate({
      file: pdfFile,
      topic: pdfTopic,
      title_override: pdfTitleOverride.trim() || undefined,
      analyze: analyzeAfterImport,
    });
  }

  return (
    <div className="space-y-9">
      <div className="flex flex-col gap-5 border-b pb-7 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-semibold text-primary">Reading workflow</p>
          <h1 className="mt-1 text-4xl font-extrabold tracking-tight">Read</h1>
        </div>
        <Button
          type="button"
          variant="outline"
          className="font-bold rounded-xl gap-2 shadow-sm"
          onClick={() => void articlesQuery.refetch()}
          disabled={articlesQuery.isFetching}
        >
          <RefreshCw className={cn("size-4", articlesQuery.isFetching && "animate-spin")} aria-hidden={true} />
          Refresh
        </Button>
      </div>

      {statusMessage ? <Notice tone="success" message={statusMessage} /> : null}
      {articlesQuery.error ? <Notice tone="error" message={articlesQuery.error.message} /> : null}
      {discoverQuery.error ? <Notice tone="error" message={discoverQuery.error.message} /> : null}
      {importUrlMutation.error ? <Notice tone="error" message={importUrlMutation.error.message} /> : null}
      {importPdfMutation.error ? <Notice tone="error" message={importPdfMutation.error.message} /> : null}
      {createArticleMutation.error ? (
        <Notice tone="error" message={createArticleMutation.error.message} />
      ) : null}
      {deleteMutation.error ? <Notice tone="error" message={deleteMutation.error.message} /> : null}

      <Tabs value={tab} onValueChange={setTab} className="space-y-7">
        <TabsList className="grid h-auto grid-cols-2 gap-1 bg-muted/40 border border-border/50 rounded-xl p-1.5 md:grid-cols-5">
          <TabsTrigger
            value="discover"
            className="gap-2 font-bold rounded-lg data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm"
          >
            <Compass className="size-4" aria-hidden={true} />
            Discover
          </TabsTrigger>
          <TabsTrigger
            value="library"
            className="gap-2 font-bold rounded-lg data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm"
          >
            <BookOpen className="size-4" aria-hidden={true} />
            Library
          </TabsTrigger>
          <TabsTrigger
            value="url"
            className="gap-2 font-bold rounded-lg data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm"
          >
            <LinkIcon className="size-4" aria-hidden={true} />
            Import URL
          </TabsTrigger>
          <TabsTrigger
            value="pdf"
            className="gap-2 font-bold rounded-lg data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm"
          >
            <Upload className="size-4" aria-hidden={true} />
            Upload PDF
          </TabsTrigger>
          <TabsTrigger
            value="manual"
            className="gap-2 font-bold rounded-lg data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm"
          >
            <ClipboardPaste className="size-4" aria-hidden={true} />
            Paste Manual
          </TabsTrigger>
        </TabsList>

        <TabsContent value="discover" className="mt-0">
          <Card className="overflow-hidden rounded-xl border border-border/60 bg-card shadow-sm">
            <CardHeader className="border-b border-border/50 bg-muted/10 px-6 py-5">
              <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                <CardTitle className="flex items-center gap-3 text-lg font-bold text-foreground">
                  <span className="flex size-10 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
                    <Newspaper className="size-5" aria-hidden={true} />
                  </span>
                  Find Articles
                </CardTitle>
                {discoverQuery.data ? (
                  <Badge variant="outline" className="w-fit border-primary/20 bg-primary/5 font-bold text-primary px-3 py-1">
                    {discoveredArticles.length} found
                  </Badge>
                ) : null}
              </div>
            </CardHeader>
            <CardContent className="space-y-6 p-6">
              <div className="rounded-xl border border-border/60 bg-muted/20 p-5 shadow-inner">
                <div className="grid gap-4 md:grid-cols-[1fr_1fr_10rem_10rem_auto] md:items-end">
                  <div className="space-y-1.5">
                    <span className="text-xs font-bold uppercase tracking-wide text-muted-foreground">Topic</span>
                    <Select value={topic} onValueChange={setTopic}>
                      <SelectTrigger className="bg-card">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {IELTS_TOPICS.map((item) => (
                          <SelectItem key={item} value={item}>
                            {item}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-1.5">
                    <span className="text-xs font-bold uppercase tracking-wide text-muted-foreground">Provider</span>
                    <Select value={source} onValueChange={setSource}>
                      <SelectTrigger className="bg-card">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All Providers</SelectItem>
                        {SOURCE_NETWORKS.map((item) => (
                          <SelectItem key={item} value={item}>
                            {item}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-1.5">
                    <span className="text-xs font-bold uppercase tracking-wide text-muted-foreground flex items-center gap-1">
                      <CalendarDays className="size-3.5 text-muted-foreground" />
                      From
                    </span>
                    <Input type="date" value={fromDate} onChange={(event) => setFromDate(event.target.value)} className="bg-card" />
                  </div>
                  <div className="space-y-1.5">
                    <span className="text-xs font-bold uppercase tracking-wide text-muted-foreground flex items-center gap-1">
                      <CalendarDays className="size-3.5 text-muted-foreground" />
                      To
                    </span>
                    <Input type="date" value={toDate} onChange={(event) => setToDate(event.target.value)} className="bg-card" />
                  </div>
                  <Button
                    type="button"
                    className="h-10 px-6 font-bold shadow-sm"
                    onClick={() => void discoverQuery.refetch()}
                    disabled={discoverQuery.isFetching}
                  >
                    {discoverQuery.isFetching ? (
                      <Loader2 className="size-4 animate-spin" aria-hidden={true} />
                    ) : (
                      <Search className="size-4" aria-hidden={true} />
                    )}
                    Find
                  </Button>
                </div>
                <div className="mt-5 flex flex-wrap gap-2 border-t border-border/40 pt-4">
                  {["all", ...SOURCE_NETWORKS].map((item) => {
                    const label = item === "all" ? "All Providers" : item;
                    const active = source === item;
                    return (
                      <button
                        key={item}
                        type="button"
                        onClick={() => setSource(item)}
                        className={cn(
                          "rounded-full px-3.5 py-1 text-xs font-bold transition-all border",
                          active
                            ? "bg-primary text-primary-foreground border-primary shadow-sm"
                            : "bg-card text-muted-foreground border-border/80 hover:text-foreground hover:bg-muted/50"
                        )}
                      >
                        {label}
                      </button>
                    );
                  })}
                </div>
                <label className="mt-4 flex items-center gap-2 text-sm font-semibold text-muted-foreground cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={analyzeAfterImport}
                    onChange={(event) => setAnalyzeAfterImport(event.target.checked)}
                    className="rounded text-primary focus:ring-primary size-4"
                  />
                  Analyze after import
                </label>
              </div>

              <div className="space-y-5">
                {visibleDiscoveredArticles.map((article) => (
                  <article
                    key={article.url}
                    className="group relative rounded-xl border border-border/60 bg-card p-6 shadow-sm transition-all duration-300 hover:-translate-y-0.5 hover:border-primary/30 hover:shadow-md"
                  >
                    <div className="flex flex-col gap-4">
                      <div className="min-w-0 space-y-3">
                        <div className="flex flex-wrap items-center gap-3 text-xs font-bold text-muted-foreground">
                          <Badge variant="secondary" className="px-2.5 py-0.5 font-bold bg-primary/10 text-primary border-none">
                            {topic}
                          </Badge>
                          {article.is_analyzed ? (
                            <Badge variant="outline" className="border-emerald-200 bg-emerald-50 text-emerald-700 px-2.5 py-0.5 font-bold">
                              Analyzed
                            </Badge>
                          ) : article.is_imported ? (
                            <Badge variant="outline" className="border-blue-200 bg-blue-50 text-blue-700 px-2.5 py-0.5 font-bold">
                              Read
                            </Badge>
                          ) : null}
                          <span className="font-extrabold text-foreground">{article.source_name}</span>
                          {article.published_at ? (
                            <span className="inline-flex items-center gap-1">
                              <CalendarDays className="size-3.5" aria-hidden={true} />
                              {parsePublishedDate(article.published_at)}
                            </span>
                          ) : null}
                        </div>
                        <h2 className="break-words text-xl md:text-2xl font-extrabold leading-snug tracking-tight text-foreground group-hover:text-primary transition-colors">
                          {article.title}
                        </h2>
                        {article.summary ? (
                          <p className="line-clamp-3 max-w-4xl text-sm leading-relaxed text-muted-foreground">
                            {article.summary}
                          </p>
                        ) : null}
                      </div>
                      <div className="flex flex-wrap gap-2 border-t border-border/30 pt-4">
                        <Button
                          type="button"
                          variant="outline"
                          className="border-primary/30 font-bold text-primary hover:bg-primary/5 rounded-xl gap-1.5 h-9"
                          onClick={() => window.open(article.url, "_blank", "noopener,noreferrer")}
                        >
                          <ExternalLink className="size-4" aria-hidden={true} />
                          Source
                        </Button>
                        <Button
                          type="button"
                          className="font-bold rounded-xl gap-1.5 h-9 shadow-sm"
                          onClick={() => importDiscovered(article)}
                          disabled={importUrlMutation.isPending}
                        >
                          {article.imported_article_id ? (
                            <BookOpen className="size-4" aria-hidden={true} />
                          ) : (
                            <Download className="size-4" aria-hidden={true} />
                          )}
                          {article.imported_article_id ? "Open" : "Import"}
                        </Button>
                      </div>
                    </div>
                  </article>
                ))}
                {!discoveredArticles.length ? (
                  <EmptyState text="Choose filters and run Find, or import an article manually." />
                ) : null}
                {visibleDiscoverCount < discoveredArticles.length ? (
                  <div className="flex justify-center pt-2">
                    <Button
                      type="button"
                      variant="outline"
                      className="font-bold rounded-xl"
                      onClick={() => setVisibleDiscoverCount((count) => count + DISCOVER_PAGE_SIZE)}
                    >
                      Load more ({discoveredArticles.length - visibleDiscoverCount})
                    </Button>
                  </div>
                ) : null}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="library" className="mt-0 space-y-6">
          {assignedArticles.length > 0 && (
            <Card className="rounded-xl border border-primary/20 bg-primary/[0.03] shadow-sm">
              <CardHeader className="pb-3">
                <CardTitle className="text-base font-bold text-primary">
                  Assigned by Teacher ({assignedArticles.length})
                </CardTitle>
              </CardHeader>
              <CardContent className="divide-y divide-border/40">
                {assignedArticles.map((article) => (
                  <article key={article.id} className="flex items-center justify-between gap-4 py-3">
                    <div className="min-w-0">
                      <Link href={`/read/${article.id}`} className="font-bold hover:text-primary transition-colors">
                        {article.title}
                      </Link>
                      <p className="text-xs text-muted-foreground">
                        {article.topic || "General"} · {article.word_count ?? 0} words
                      </p>
                    </div>
                    <Button asChild size="sm" variant="outline" className="font-bold">
                      <Link href={`/read/${article.id}`}>Read</Link>
                    </Button>
                  </article>
                ))}
              </CardContent>
            </Card>
          )}
          <Card className="rounded-xl border border-border/60 bg-card shadow-sm">
            <CardHeader className="border-b border-border/50 bg-muted/10 px-6 py-5">
              <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2 text-lg font-bold">
                    <BookOpen className="size-5 text-primary" aria-hidden={true} />
                    My Library
                  </CardTitle>
                  <p className="mt-1 text-xs font-semibold text-muted-foreground">
                    Continue reading imported articles and review vocabulary.
                  </p>
                </div>
                <div className="grid gap-2 grid-cols-1 md:grid-cols-3 max-w-2xl w-full">
                  <div className="relative">
                    <Search className="absolute left-3 top-2.5 size-4 text-muted-foreground" />
                    <Input
                      value={search}
                      onChange={(event) => setSearch(event.target.value)}
                      placeholder="Search article title..."
                      className="pl-9 h-9"
                    />
                  </div>
                  <Select value={topicFilter} onValueChange={setTopicFilter}>
                    <SelectTrigger className="h-9">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All topics</SelectItem>
                      {topicOptions.map((item) => (
                        <SelectItem key={item} value={item}>
                          {item}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Select value={sourceFilter} onValueChange={setSourceFilter}>
                    <SelectTrigger className="h-9">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All sources</SelectItem>
                      {sourceOptions.map((item) => (
                        <SelectItem key={item} value={item}>
                          {item}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </CardHeader>
            <CardContent className="p-6">
              {articlesQuery.isLoading ? (
                <EmptyState text="Loading..." />
              ) : filteredArticles.length ? (
                <div className="divide-y divide-border/40">
                  {visibleArticles.map((article) => (
                    <LibraryRow
                      key={article.id}
                      article={article}
                      deleting={deleteMutation.isPending}
                      onDelete={() => {
                        setConfirmDialog({
                          isOpen: true,
                          title: "Delete Article",
                          description: `Are you sure you want to delete "${article.title}"? This action cannot be undone.`,
                          tone: "destructive",
                          onConfirm: () => deleteMutation.mutate(article.id),
                        });
                      }}
                    />
                  ))}
                  <div className="flex items-center justify-between gap-3 py-4">
                    <Button
                      type="button"
                      variant="outline"
                      className="font-bold rounded-xl"
                      disabled={libraryPage <= 0}
                      onClick={() => setLibraryPage((page) => Math.max(0, page - 1))}
                    >
                      Prev
                    </Button>
                    <span className="text-xs font-bold text-muted-foreground">
                      Page {libraryPage + 1} / {libraryPageCount}
                    </span>
                    <Button
                      type="button"
                      variant="outline"
                      className="font-bold rounded-xl"
                      disabled={libraryPage >= libraryPageCount - 1}
                      onClick={() => setLibraryPage((page) => Math.min(libraryPageCount - 1, page + 1))}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              ) : (
                <EmptyState text="No imported articles yet." />
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="url" className="mt-0">
          <Card className="rounded-xl border border-border/60 bg-card p-6 shadow-sm">
            <CardHeader className="px-0 pt-0 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg font-bold">
                <LinkIcon className="size-5 text-primary" aria-hidden={true} />
                Import URL
              </CardTitle>
            </CardHeader>
            <CardContent className="px-0 pb-0">
              <form onSubmit={submitUrl} className="grid gap-4">
                <Input
                  value={urlValue}
                  onChange={(event) => setUrlValue(event.target.value)}
                  placeholder="https://example.com/article"
                  required
                />
                <Select value={urlTopic} onValueChange={setUrlTopic}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {IELTS_TOPICS.map((item) => (
                      <SelectItem key={item} value={item}>
                        {item}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <label className="flex items-center gap-2 text-sm font-semibold text-muted-foreground cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={analyzeAfterImport}
                    onChange={(event) => setAnalyzeAfterImport(event.target.checked)}
                    className="rounded text-primary focus:ring-primary size-4"
                  />
                  Analyze after import
                </label>
                <Button type="submit" className="w-fit font-bold rounded-xl shadow-sm gap-2" disabled={importUrlMutation.isPending}>
                  {importUrlMutation.isPending ? (
                    <Loader2 className="size-4 animate-spin" aria-hidden={true} />
                  ) : null}
                  Import URL
                </Button>
              </form>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="pdf" className="mt-0">
          <Card className="rounded-xl border border-border/60 bg-card p-6 shadow-sm">
            <CardHeader className="px-0 pt-0 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg font-bold">
                <Upload className="size-5 text-primary" aria-hidden={true} />
                Upload PDF
              </CardTitle>
            </CardHeader>
            <CardContent className="px-0 pb-0">
              <form onSubmit={submitPdf} className="grid gap-4">
                <label
                  htmlFor="pdf-file-input"
                  className="flex cursor-pointer flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed border-primary/20 bg-muted/10 px-6 py-10 text-center transition-all duration-300 hover:border-primary/50 hover:bg-muted/20"
                >
                  <Upload className="size-8 text-primary animate-bounce duration-1000" aria-hidden={true} />
                  {pdfFile ? (
                    <>
                      <span className="text-sm font-bold text-foreground">{pdfFile.name}</span>
                      <span className="text-xs text-muted-foreground">
                        {(pdfFile.size / (1024 * 1024)).toFixed(2)} MB · click to choose another file
                      </span>
                    </>
                  ) : (
                    <>
                      <span className="text-sm font-bold text-foreground">Drop a PDF here or click to browse</span>
                      <span className="text-xs text-muted-foreground">PDF with text layer · up to 5 MB</span>
                    </>
                  )}
                  <input
                    id="pdf-file-input"
                    type="file"
                    accept="application/pdf,.pdf"
                    className="sr-only"
                    onChange={(event) => {
                      const file = event.target.files?.[0] ?? null;
                      if (file && file.size > 5 * 1024 * 1024) {
                        setStatusMessage("PDF is larger than 5 MB. Please choose a smaller file.");
                        event.target.value = "";
                        return;
                      }
                      setPdfFile(file);
                    }}
                  />
                </label>
                <Input
                  value={pdfTitleOverride}
                  onChange={(event) => setPdfTitleOverride(event.target.value)}
                  placeholder="Title (optional — auto-detected from PDF metadata)"
                />
                <Select value={pdfTopic} onValueChange={setPdfTopic}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {IELTS_TOPICS.map((item) => (
                      <SelectItem key={item} value={item}>
                        {item}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <label className="flex items-center gap-2 text-sm font-semibold text-muted-foreground cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={analyzeAfterImport}
                    onChange={(event) => setAnalyzeAfterImport(event.target.checked)}
                    className="rounded text-primary focus:ring-primary size-4"
                  />
                  Analyze after import
                </label>
                <Button type="submit" className="w-fit font-bold rounded-xl shadow-sm gap-2" disabled={!pdfFile || importPdfMutation.isPending}>
                  {importPdfMutation.isPending ? (
                    <Loader2 className="size-4 animate-spin" aria-hidden={true} />
                  ) : (
                    <Upload className="size-4" aria-hidden={true} />
                  )}
                  Import PDF
                </Button>
              </form>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="manual" className="mt-0">
          <Card className="rounded-xl border border-border/60 bg-card p-6 shadow-sm">
            <CardHeader className="px-0 pt-0 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg font-bold">
                <FileText className="size-5 text-primary" aria-hidden={true} />
                Paste Manually
              </CardTitle>
            </CardHeader>
            <CardContent className="px-0 pb-0">
              <form onSubmit={submitManual} className="grid gap-4">
                <Input
                  value={manualTitle}
                  onChange={(event) => setManualTitle(event.target.value)}
                  placeholder="Article title"
                  required
                />
                <Select value={manualTopic} onValueChange={setManualTopic}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {IELTS_TOPICS.map((item) => (
                      <SelectItem key={item} value={item}>
                        {item}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Textarea
                  value={manualContent}
                  onChange={(event) => setManualContent(event.target.value)}
                  rows={12}
                  placeholder="Paste article content..."
                  className="leading-relaxed"
                  required
                />
                <Button type="submit" className="w-fit font-bold rounded-xl shadow-sm gap-2" disabled={createArticleMutation.isPending}>
                  {createArticleMutation.isPending ? (
                    <Loader2 className="size-4 animate-spin" aria-hidden={true} />
                  ) : null}
                  Save Article
                </Button>
              </form>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      <ConfirmationDialog
        isOpen={confirmDialog.isOpen}
        onClose={() => setConfirmDialog((prev) => ({ ...prev, isOpen: false }))}
        onConfirm={confirmDialog.onConfirm}
        title={confirmDialog.title}
        description={confirmDialog.description}
        tone={confirmDialog.tone}
        confirmText="Delete"
      />
    </div>
  );
}

function LibraryRow({
  article,
  deleting,
  onDelete,
}: {
  article: ArticleListItem;
  deleting: boolean;
  onDelete: () => void;
}) {
  return (
    <article className="grid gap-4 py-4 lg:grid-cols-[minmax(0,1fr)_8rem_8rem_8rem_9rem] lg:items-center group">
      <div className="min-w-0 space-y-1">
        <Link href={`/read/${article.id}`} className="text-base font-extrabold text-foreground hover:text-primary transition-colors leading-tight">
          {article.title}
        </Link>
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground font-semibold">
          <Badge variant="secondary" className="bg-primary/5 text-primary border-none px-2 py-0.2">{article.topic || "Uncategorized"}</Badge>
          <span>{article.source_name || "Unknown source"}</span>
          <span>•</span>
          {article.created_at ? <span>{articleAge(article.created_at)}</span> : null}
        </div>
      </div>
      <div className="flex items-center gap-1.5 text-xs text-muted-foreground font-semibold">
        <FileText className="size-3.5 text-muted-foreground/80" />
        <span>{article.word_count ?? 0} words</span>
      </div>
      <div className="flex items-center gap-1.5 text-xs text-muted-foreground font-semibold">
        <Clock className="size-3.5 text-muted-foreground/80" />
        <span>{article.reading_time_minutes ?? 0} min read</span>
      </div>
      <div className="flex items-center gap-1.5 text-xs text-muted-foreground font-semibold">
        <Sparkles className="size-3.5 text-amber-500" />
        <span>{article.candidate_count ?? 0} candidates</span>
      </div>
      <div className="flex gap-2 lg:justify-end">
        <Button asChild variant="outline" className="font-bold rounded-xl h-8 px-3.5 hover:bg-primary hover:text-primary-foreground border-primary/20 transition-all text-xs">
          <Link href={`/read/${article.id}`}>Open</Link>
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          onClick={onDelete}
          disabled={deleting}
          className="size-8 rounded-xl text-muted-foreground hover:text-red-600 hover:bg-red-50 border border-transparent hover:border-red-100 transition-colors"
        >
          <Trash2 className="size-4" aria-hidden={true} />
        </Button>
      </div>
    </article>
  );
}

function EmptyState({ text }: { text: string }) {
  return (
    <div className="rounded-md bg-muted px-4 py-12 text-center text-sm font-semibold text-muted-foreground">
      {text}
    </div>
  );
}

function sortedUnique(values: string[]): string[] {
  return Array.from(new Set(values.filter(Boolean))).sort((a, b) => a.localeCompare(b));
}

function sourceMatches(sourceName: string, selected: string): boolean {
  const source = sourceName.toLowerCase();
  const target = selected.toLowerCase();
  if (source === target || source.includes(target)) {
    return true;
  }

  const compactSource = source.replace(/[^a-z]/g, "");
  const compactTarget = target.replace(/[^a-z]/g, "");
  return compactSource.includes(compactTarget) || compactTarget.includes(compactSource);
}

function defaultDate(offsetDays: number): string {
  const date = new Date();
  date.setDate(date.getDate() + offsetDays);
  return date.toISOString().slice(0, 10);
}

function parsePublishedDate(value: string): string {
  const date = new Date(value.replace("GMT", "+0000"));
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("en", { month: "short", day: "numeric", year: "numeric" }).format(date);
}

function articleAge(value: string): string {
  const created = new Date(value);
  if (Number.isNaN(created.getTime())) {
    return "Imported recently";
  }

  const days = Math.floor((Date.now() - created.getTime()) / 86_400_000);
  if (days <= 0) {
    return "Imported today";
  }
  if (days === 1) {
    return "Imported yesterday";
  }
  return `Imported ${days} days ago`;
}
