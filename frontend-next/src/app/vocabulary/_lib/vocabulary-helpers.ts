import { useState, useEffect } from "react";
import type { VocabularyRead, DictionaryLookupResult, VocabularyUpdateRequest } from "@/lib/api/types";

export interface VocabularyDetailDraft {
  status: string;
  difficulty: string;
  definition_en: string;
  definition_vi: string;
  saved_sentence: string;
  ielts_topic: string;
  personal_note: string;
}

export function wordOfDayFromVocabulary(vocabulary: VocabularyRead[]): DictionaryLookupResult {
  const item = vocabulary[0];

  if (item) {
    return {
      word: item.word_or_phrase,
      lemma: item.lemma || item.word_or_phrase,
      part_of_speech: item.part_of_speech || "word",
      phonetic: null,
      audio_url: null,
      definitions: [
        {
          definition_en: item.definition_en || "A useful word saved from your reading.",
          example_en: item.saved_sentence,
          synonyms: [],
          antonyms: [],
        },
      ],
      source_provider: "saved_vocabulary",
      cached: false,
      raw: null,
    };
  }

  return {
    word: "ubiquitous",
    lemma: "ubiquitous",
    part_of_speech: "adjective",
    phonetic: "/juːˈbɪkwɪtəs/",
    audio_url: null,
    definitions: [
      {
        definition_en: "Present, appearing, or found everywhere at the same time.",
        example_en: "His ubiquitous influence was felt by all the family.",
        synonyms: [],
        antonyms: [],
      },
    ],
    source_provider: "sample",
    cached: false,
    raw: null,
  };
}

export function cleanManualPayload(values: {
  word_or_phrase: string;
  lemma?: string;
  part_of_speech?: string;
  definition_en?: string;
  definition_vi?: string;
  saved_sentence?: string;
  personal_note?: string;
  ielts_topic?: string;
  difficulty: number;
}) {
  return {
    word_or_phrase: values.word_or_phrase.trim(),
    lemma: values.lemma?.trim() || null,
    part_of_speech: values.part_of_speech?.trim() || null,
    definition_en: values.definition_en?.trim() || null,
    definition_vi: values.definition_vi?.trim() || null,
    saved_sentence: values.saved_sentence?.trim() || null,
    personal_note: values.personal_note?.trim() || null,
    ielts_topic: values.ielts_topic?.trim() || null,
    difficulty: values.difficulty,
  };
}

export function detailDraftFromItem(item: VocabularyRead | null): VocabularyDetailDraft {
  return {
    status: item?.status || "new",
    difficulty: String(item?.difficulty ?? 3),
    definition_en: item?.definition_en || "",
    definition_vi: item?.definition_vi || "",
    saved_sentence: item?.saved_sentence || "",
    ielts_topic: item?.ielts_topic || "",
    personal_note: item?.personal_note || "",
  };
}

export function detailPayloadFromDraft(draft: VocabularyDetailDraft): VocabularyUpdateRequest {
  return {
    status: draft.status,
    difficulty: Number(draft.difficulty),
    definition_en: draft.definition_en.trim() || null,
    definition_vi: draft.definition_vi.trim() || null,
    saved_sentence: draft.saved_sentence.trim() || null,
    ielts_topic: draft.ielts_topic.trim() || null,
    personal_note: draft.personal_note.trim() || null,
  };
}

export function toCsv(rows: VocabularyRead[]): string {
  const headers = [
    "word_or_phrase",
    "lemma",
    "part_of_speech",
    "definition_en",
    "definition_vi",
    "saved_sentence",
    "personal_note",
    "ielts_topic",
    "difficulty",
    "status",
  ];
  const lines = rows.map((row) =>
    headers.map((header) => csvCell(row[header as keyof VocabularyRead])).join(","),
  );

  return [headers.join(","), ...lines].join("\r\n");
}

function csvCell(value: unknown): string {
  const text = value === null || value === undefined ? "" : String(value);
  return `"${text.replace(/"/g, '""')}"`;
}

export function useDebounce<T>(value: T, delay: number): T {
  const [debouncedValue, setDebouncedValue] = useState<T>(value);

  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    return () => {
      clearTimeout(handler);
    };
  }, [value, delay]);

  return debouncedValue;
}
