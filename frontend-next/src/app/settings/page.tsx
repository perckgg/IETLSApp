"use client";

import type React from "react";
import { FormEvent, useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, PlugZap, Save, ShieldCheck, Trophy, BookOpen, Lock, Loader2 } from "lucide-react";
import {
  DEFAULT_RUNTIME_API_BASE_URL,
  getStoredApiBaseUrl,
  saveApiBaseUrl,
  runtimeApiClient,
} from "@/lib/api/runtime";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Notice } from "@/components/ui/notice";

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const [apiBaseUrl, setApiBaseUrl] = useState(DEFAULT_RUNTIME_API_BASE_URL);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setApiBaseUrl(getStoredApiBaseUrl());
  }, []);

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: () => runtimeApiClient().health(),
    staleTime: 60_000,
  });

  const modelsQuery = useQuery({
    queryKey: ["ai-models"],
    queryFn: () => runtimeApiClient().aiModels(),
    staleTime: 60_000,
  });

  const profileQuery = useQuery({
    queryKey: ["profile"],
    queryFn: () => runtimeApiClient().getProfile(),
    staleTime: 60_000,
  });

  const [displayName, setDisplayName] = useState("");
  const [targetBand, setTargetBand] = useState("8.5");
  const [currentBand, setCurrentBand] = useState("");
  const [dailyWordGoal, setDailyWordGoal] = useState("10");
  const [profileSaved, setProfileSaved] = useState(false);

  useEffect(() => {
    const p = profileQuery.data;
    if (!p) return;
    setDisplayName(p.display_name ?? "");
    setTargetBand(String(p.target_band ?? 8.5));
    setCurrentBand(p.current_band != null ? String(p.current_band) : "");
    setDailyWordGoal(String(p.daily_word_goal ?? 10));
  }, [profileQuery.data]);

  const updateProfileMutation = useMutation({
    mutationFn: () =>
      runtimeApiClient().updateProfile({
        display_name: displayName.trim() || null,
        target_band: Number(targetBand) || 8.5,
        current_band: currentBand.trim() ? Number(currentBand) : null,
        daily_word_goal: Number(dailyWordGoal) || 10,
      }),
    onSuccess: async () => {
      setProfileSaved(true);
      window.setTimeout(() => setProfileSaved(false), 1600);
      await queryClient.invalidateQueries({ queryKey: ["profile"] });
    },
  });

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    saveApiBaseUrl(apiBaseUrl);
    setSaved(true);
    window.setTimeout(() => setSaved(false), 1400);
    void queryClient.invalidateQueries();
  }

  const health = healthQuery.data ?? null;
  const models = modelsQuery.data ?? {};
  const error =
    (healthQuery.error as Error | null)?.message ||
    (modelsQuery.error as Error | null)?.message ||
    null;
  const isHealthy = health?.status === "ok";

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="border-b pb-5">
        <p className="text-sm font-semibold text-primary">Workspace</p>
        <h1 className="mt-1 text-3xl font-bold tracking-tight">Settings</h1>
      </div>

      {error ? <Notice tone="error" message={error} /> : null}

      <Card className="rounded-xl border-border/80 shadow-sm">
        <CardHeader className="pb-4">
          <CardTitle className="flex items-center gap-2 text-lg font-bold">
            <PlugZap className="size-5 text-primary" aria-hidden={true} />
            FastAPI Connection
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={onSubmit} className="space-y-3">
            <div className="space-y-2">
              <label htmlFor="apiBaseUrl" className="text-sm font-semibold text-muted-foreground">
                API Base URL
              </label>
              <div className="flex flex-col gap-3 sm:flex-row">
                <div className="relative flex-1">
                  <PlugZap
                    className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
                    aria-hidden={true}
                  />
                  <Input
                    id="apiBaseUrl"
                    value={apiBaseUrl}
                    onChange={(event) => setApiBaseUrl(event.target.value)}
                    className="h-11 pl-9"
                  />
                </div>
                <Button type="submit" className="h-11 shrink-0 px-5 font-bold">
                  {saved ? <Check className="size-4" aria-hidden={true} /> : <Save className="size-4" aria-hidden={true} />}
                  {saved ? "Saved" : "Save"}
                </Button>
              </div>
            </div>
          </form>

          <div className="flex items-center justify-between rounded-lg border bg-muted/30 px-4 py-3 text-sm">
            <div className="flex items-center gap-2">
              <span className="relative flex h-2 w-2">
                {isHealthy && (
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
                )}
                <span
                  className={`relative inline-flex h-2 w-2 rounded-full ${
                    isHealthy ? "bg-emerald-500" : "bg-red-500"
                  }`}
                />
              </span>
              <span className="font-semibold text-foreground">Status</span>
            </div>
            <span className="font-medium text-muted-foreground">
              {healthQuery.isLoading
                ? "Checking..."
                : health
                  ? `${health.status} · ${health.app}`
                  : "Not checked"}
            </span>
          </div>
        </CardContent>
      </Card>

      <Card className="rounded-xl border-border/80 shadow-sm">
        <CardHeader className="pb-4">
          <CardTitle className="flex items-center gap-2 text-lg font-bold">
            <ShieldCheck className="size-5 text-primary" aria-hidden={true} />
            AI Providers
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 sm:grid-cols-2">
            {Object.entries(models).map(([name, item]) => {
              const isConfigured = item.configured;
              return (
                <div
                  key={name}
                  className={`rounded-xl border p-5 transition-all duration-200 ${
                    isConfigured
                      ? "border-emerald-200/60 bg-emerald-50/10 shadow-sm dark:border-emerald-900/50"
                      : "border-border/60 bg-background opacity-60"
                  }`}
                >
                  <div className="flex items-center justify-between gap-3">
                    <h3 className="font-bold capitalize text-foreground">{name}</h3>
                    <Badge
                      variant={isConfigured ? "secondary" : "outline"}
                      className={
                        isConfigured
                          ? "border-emerald-200/40 bg-emerald-50 text-emerald-700 dark:border-emerald-900/50 dark:bg-emerald-950/30 dark:text-emerald-400"
                          : "text-muted-foreground"
                      }
                    >
                      {isConfigured ? "Active" : "Disabled"}
                    </Badge>
                  </div>
                  <div className="mt-4">
                    <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                      Default Model
                    </p>
                    <p className="mt-1 break-all font-mono text-sm font-semibold text-foreground/80">
                      {item.default_model}
                    </p>
                  </div>
                </div>
              );
            })}
            {!Object.keys(models).length ? (
              <div className="rounded-md bg-muted px-4 py-8 text-center text-sm font-semibold text-muted-foreground sm:col-span-2">
                {modelsQuery.isLoading ? "Loading providers..." : "No provider data."}
              </div>
            ) : null}
          </div>
        </CardContent>
      </Card>

      <Card className="rounded-xl border-border/80 shadow-sm">
        <CardHeader className="pb-4">
          <CardTitle className="flex items-center gap-2 text-lg font-bold">
            <Trophy className="size-5 text-primary" aria-hidden={true} />
            Study Profile
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-5">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              updateProfileMutation.mutate();
            }}
            className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
          >
            <div className="space-y-1.5">
              <label htmlFor="displayName" className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                Display Name
              </label>
              <Input
                id="displayName"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Learner name"
              />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="targetBand" className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                Target Band
              </label>
              <Input
                id="targetBand"
                type="number"
                step="0.5"
                min="4"
                max="9"
                value={targetBand}
                onChange={(e) => setTargetBand(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="currentBand" className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                Current Band
              </label>
              <Input
                id="currentBand"
                type="number"
                step="0.5"
                min="1"
                max="9"
                value={currentBand}
                onChange={(e) => setCurrentBand(e.target.value)}
                placeholder="e.g. 6.5"
              />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="dailyWordGoal" className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                Daily Word Goal
              </label>
              <Input
                id="dailyWordGoal"
                type="number"
                min="1"
                max="200"
                value={dailyWordGoal}
                onChange={(e) => setDailyWordGoal(e.target.value)}
              />
            </div>
            <div className="sm:col-span-2 lg:col-span-4 flex items-center justify-between gap-3">
              <span className="text-xs font-semibold text-muted-foreground">
                Account Role: <span className="uppercase text-foreground">{profileQuery.data?.role ?? "student"}</span>
              </span>
              <Button type="submit" disabled={updateProfileMutation.isPending} className="font-bold gap-2">
                {updateProfileMutation.isPending ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : profileSaved ? (
                  <Check className="size-4" />
                ) : (
                  <Save className="size-4" />
                )}
                {profileSaved ? "Profile Saved" : "Save Study Profile"}
              </Button>
            </div>
          </form>

          <div className="grid gap-4 sm:grid-cols-3 border-t border-border/50 pt-4">
            <StudyInfoCard
              label="Target Band"
              value={String(profileQuery.data?.target_band ?? targetBand)}
              icon={Trophy}
            />
            <StudyInfoCard label="Dictionary" value="dictionaryapi.dev" icon={BookOpen} />
            <StudyInfoCard label="Secrets" value="Backend only" icon={Lock} />
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

function StudyInfoCard({
  label,
  value,
  icon: Icon,
}: {
  label: string;
  value: string;
  icon: React.ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
}) {
  return (
    <div className="flex items-center justify-between gap-4 rounded-xl border border-border/60 bg-muted/20 p-5">
      <div className="min-w-0">
        <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">{label}</p>
        <p className="mt-2 truncate text-lg font-extrabold text-foreground">{value}</p>
      </div>
      <div className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-secondary text-primary">
        <Icon className="size-6" aria-hidden={true} />
      </div>
    </div>
  );
}
