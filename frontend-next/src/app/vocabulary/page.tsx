"use client";

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { runtimeApiClient } from "@/lib/api/runtime";
import type { DictionaryLookupResult, VocabularyUpdateRequest } from "@/lib/api/types";
import { downloadText } from "@/lib/download";
import { Notice } from "@/components/ui/notice";
import { ConfirmationDialog } from "@/components/ui/confirmation-dialog";

// Import custom components
import { LookupSection } from "./_components/lookup-section";
import { ManualSaveCard, manualSchema, ManualFormValues } from "./_components/manual-save-card";
import { VocabularyList } from "./_components/vocabulary-list";
import { DetailDialog } from "./_components/detail-dialog";

// Import helpers
import {
  wordOfDayFromVocabulary,
  cleanManualPayload,
  toCsv,
  useDebounce,
} from "./_lib/vocabulary-helpers";

const RECENT_LOOKUPS_KEY = "linguistnews.recentLookups";

export default function VocabularyPage() {
  const queryClient = useQueryClient();
  const [lookupWord, setLookupWord] = useState("");
  const [lookupResult, setLookupResult] = useState<DictionaryLookupResult | null>(null);
  const [recentLookups, setRecentLookups] = useState<DictionaryLookupResult[]>([]);
  const [search, setSearch] = useState("");
  const [topic, setTopic] = useState("");
  const [status, setStatus] = useState("all");
  const [difficulty, setDifficulty] = useState("all");
  const [selectedVocabularyId, setSelectedVocabularyId] = useState<string | null>(null);
  const [audioPlaying, setAudioPlaying] = useState(false);
  const [confirmDialog, setConfirmDialog] = useState<{
    isOpen: boolean;
    title: string;
    description: string;
    onConfirm?: () => void;
    tone?: "default" | "destructive" | "warning";
  }>({ isOpen: false, title: "", description: "" });

  const debouncedSearch = useDebounce(search, 300);
  const debouncedTopic = useDebounce(topic, 300);

  const filters = useMemo(
    () => ({
      search: debouncedSearch,
      topic: debouncedTopic,
      status_filter: status === "all" ? undefined : status,
      difficulty: difficulty === "all" ? undefined : Number(difficulty),
    }),
    [difficulty, debouncedSearch, status, debouncedTopic],
  );

  // Queries
  const vocabularyQuery = useQuery({
    queryKey: ["vocabulary", filters],
    queryFn: () => runtimeApiClient().listVocabulary(filters),
  });

  const vocabulary = useMemo(() => vocabularyQuery.data ?? [], [vocabularyQuery.data]);

  const selectedVocabulary = useMemo(
    () =>
      selectedVocabularyId
        ? vocabulary.find((item) => item.id === selectedVocabularyId) ?? null
        : null,
    [selectedVocabularyId, vocabulary],
  );

  const wordCard = lookupResult ?? wordOfDayFromVocabulary(vocabulary);
  const firstDefinition = wordCard.definitions[0];

  // Sync recent searches from localStorage
  useEffect(() => {
    const stored = window.localStorage.getItem(RECENT_LOOKUPS_KEY);
    if (!stored) return;

    try {
      setRecentLookups(JSON.parse(stored) as DictionaryLookupResult[]);
    } catch {
      window.localStorage.removeItem(RECENT_LOOKUPS_KEY);
    }
  }, []);

  // Sync selected word existence
  useEffect(() => {
    if (!selectedVocabularyId) return;

    if (!vocabulary.some((item) => item.id === selectedVocabularyId)) {
      setSelectedVocabularyId(null);
    }
  }, [selectedVocabularyId, vocabulary]);

  // Form setup
  const manualForm = useForm<ManualFormValues>({
    resolver: zodResolver(manualSchema),
    defaultValues: {
      word_or_phrase: "",
      lemma: "",
      part_of_speech: "",
      definition_en: "",
      definition_vi: "",
      saved_sentence: "",
      personal_note: "",
      ielts_topic: "",
      difficulty: 3,
    },
  });

  // Mutations
  const lookupMutation = useMutation({
    mutationFn: (word: string) => runtimeApiClient().lookupDictionary(word),
    onSuccess: (result) => {
      setLookupResult(result);
      setRecentLookups((current) => {
        const next = [
          result,
          ...current.filter((item) => item.word.toLowerCase() !== result.word.toLowerCase()),
        ].slice(0, 6);
        window.localStorage.setItem(RECENT_LOOKUPS_KEY, JSON.stringify(next));
        return next;
      });
    },
  });

  const saveMutation = useMutation({
    mutationFn: (payload: Parameters<ReturnType<typeof runtimeApiClient>["saveVocabulary"]>[0]) =>
      runtimeApiClient().saveVocabulary(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["vocabulary"] });
      manualForm.reset({
        word_or_phrase: "",
        lemma: "",
        part_of_speech: "",
        definition_en: "",
        definition_vi: "",
        saved_sentence: "",
        personal_note: "",
        ielts_topic: "",
        difficulty: 3,
      });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: VocabularyUpdateRequest }) =>
      runtimeApiClient().updateVocabulary(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["vocabulary"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => runtimeApiClient().deleteVocabulary(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["vocabulary"] });
    },
  });

  // Handlers
  function playAudio(url: string) {
    if (!url) return;
    setAudioPlaying(true);
    const audio = new Audio(url);
    audio.play()
      .catch((err) => console.error("Failed to play audio:", err))
      .finally(() => setAudioPlaying(false));
  }

  function submitLookup(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const word = lookupWord.trim();
    if (word) {
      lookupMutation.mutate(word);
    }
  }

  function saveLookup() {
    if (!lookupResult) return;

    const definition = lookupResult.definitions[0];
    saveMutation.mutate({
      word_or_phrase: lookupResult.word || lookupResult.lemma,
      lemma: lookupResult.lemma,
      part_of_speech: lookupResult.part_of_speech,
      definition_en: definition?.definition_en,
      definition_vi: null,
      saved_sentence: definition?.example_en,
      ielts_topic: "Dictionary",
      difficulty: 3,
    });
  }

  function exportCsv() {
    downloadText(toCsv(vocabulary), "ielts_vocabulary.csv", "text/csv;charset=utf-8");
  }

  return (
    <div className="space-y-6">
      <div className="border-b pb-5">
        <p className="text-sm font-semibold text-primary">Lexical Focus</p>
        <h1 className="mt-1 text-3xl font-bold tracking-tight">Vocabulary</h1>
      </div>

      {/* Lookup search section */}
      <LookupSection
        lookupWord={lookupWord}
        onLookupWordChange={setLookupWord}
        onSubmitLookup={submitLookup}
        lookupPending={lookupMutation.isPending}
        wordCard={wordCard}
        firstDefinition={firstDefinition}
        lookupResult={lookupResult}
        onSaveLookup={saveLookup}
        saveLookupPending={saveMutation.isPending}
        recentLookups={recentLookups}
        onSelectRecent={(item) => {
          setLookupWord(item.word);
          setLookupResult(item);
        }}
        audioPlaying={audioPlaying}
        onPlayAudio={playAudio}
      />

      {/* Notices */}
      {lookupMutation.error ? (
        <Notice tone="error" message={lookupMutation.error.message} />
      ) : saveMutation.error ? (
        <Notice tone="error" message={saveMutation.error.message} />
      ) : saveMutation.isSuccess ? (
        <Notice tone="success" message="Saved to flashcards." />
      ) : null}

      <section className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_22rem] xl:items-start">
        {/* Vocabulary Deck List */}
        <div>
          <VocabularyList
            vocabulary={vocabulary}
            isLoading={vocabularyQuery.isLoading}
            error={vocabularyQuery.error}
            search={search}
            onSearchChange={setSearch}
            topic={topic}
            onTopicChange={setTopic}
            difficulty={difficulty}
            onDifficultyChange={setDifficulty}
            status={status}
            onStatusChange={setStatus}
            onSelectWord={setSelectedVocabularyId}
            onExportCsv={exportCsv}
          />
        </div>

        {/* Save Manually form */}
        <ManualSaveCard
          onSubmit={(values) => saveMutation.mutate(cleanManualPayload(values))}
          pending={saveMutation.isPending}
          form={manualForm}
        />
      </section>

      {/* Detail Card Overlay Dialog */}
      <DetailDialog
        selectedVocabulary={selectedVocabulary}
        isOpen={Boolean(selectedVocabulary)}
        onClose={() => setSelectedVocabularyId(null)}
        disabled={updateMutation.isPending || deleteMutation.isPending}
        onSave={(id, payload) => updateMutation.mutate({ id, payload })}
        onDelete={(item) => {
          setConfirmDialog({
            isOpen: true,
            title: "Delete Word",
            description: `Are you sure you want to delete "${item.word_or_phrase}"? This action cannot be undone.`,
            tone: "destructive",
            onConfirm: () => {
              deleteMutation.mutate(item.id);
              setSelectedVocabularyId(null);
            },
          });
        }}
      />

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
