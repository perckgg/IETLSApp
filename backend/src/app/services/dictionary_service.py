import asyncio
from typing import Any, Protocol

import httpx

from backend.src.app.core.config import get_settings
from backend.src.app.core.constants import DICTIONARY_PROVIDER
from backend.src.app.core.errors import ExternalServiceError
from backend.src.app.db.repositories.dictionary_repo import DictionaryRepository
from backend.src.app.models.dictionary import DictionaryLookupResult, DictionarySense

_client = None
_client_loop = None


def _get_client() -> httpx.AsyncClient:
    global _client, _client_loop
    try:
        current_loop = asyncio.get_running_loop()
    except RuntimeError:
        current_loop = None

    if _client is None or _client_loop is not current_loop:
        settings = get_settings()
        _client = httpx.AsyncClient(
            timeout=15.0,
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=20),
            verify=settings.verify_ssl,
        )
        _client_loop = current_loop
    return _client


class DictionaryProvider(Protocol):
    async def lookup(self, word: str) -> Any:
        ...


class DictionaryApiDevProvider:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def lookup(self, word: str) -> Any:
        url = f"{self.settings.dictionary_api_base_url.rstrip('/')}/{word}"
        client = _get_client()
        response = await client.get(url)
        if response.status_code == 404:
            raise ExternalServiceError(f"No dictionary entry found for '{word}'.")
        if response.status_code >= 400:
            raise ExternalServiceError("Dictionary lookup failed. Please try again.")
        return response.json()


def normalize_dictionary_response(word: str, raw: Any, cached: bool = False) -> DictionaryLookupResult:
    if not isinstance(raw, list) or not raw:
        return DictionaryLookupResult(word=word, lemma=word.lower(), cached=cached, raw=raw)

    first_entry = raw[0]
    lemma = str(first_entry.get("word") or word).lower()
    phonetic = first_entry.get("phonetic")
    audio_url = None
    for phonetic_item in first_entry.get("phonetics", []) or []:
        phonetic = phonetic or phonetic_item.get("text")
        audio_url = audio_url or phonetic_item.get("audio") or None

    definitions: list[DictionarySense] = []
    part_of_speech = None
    for meaning in first_entry.get("meanings", []) or []:
        part_of_speech = part_of_speech or meaning.get("partOfSpeech")
        for definition in meaning.get("definitions", []) or []:
            definition_text = definition.get("definition")
            if not definition_text:
                continue
            definitions.append(
                DictionarySense(
                    definition_en=definition_text,
                    example_en=definition.get("example"),
                    synonyms=definition.get("synonyms") or meaning.get("synonyms") or [],
                    antonyms=definition.get("antonyms") or meaning.get("antonyms") or [],
                )
            )
            if len(definitions) >= 5:
                break
        if len(definitions) >= 5:
            break

    return DictionaryLookupResult(
        word=word,
        lemma=lemma,
        part_of_speech=part_of_speech,
        phonetic=phonetic,
        audio_url=audio_url,
        definitions=definitions,
        source_provider=DICTIONARY_PROVIDER,
        cached=cached,
        raw=raw,
    )


class DictionaryService:
    def __init__(self, repo: DictionaryRepository, provider: DictionaryProvider | None = None) -> None:
        self.repo = repo
        self.provider = provider or DictionaryApiDevProvider()

    async def lookup(self, word: str) -> DictionaryLookupResult:
        query = word.strip().lower()
        cached = self.repo.get_cache(DICTIONARY_PROVIDER, query)
        if cached:
            return normalize_dictionary_response(query, cached["response_json"], cached=True)

        raw = await self.provider.lookup(query)
        self.repo.save_cache(DICTIONARY_PROVIDER, query, raw)
        result = normalize_dictionary_response(query, raw, cached=False)
        self._save_normalized(result)
        return result

    def _save_normalized(self, result: DictionaryLookupResult) -> None:
        if not result.definitions:
            return
        entry = {
            "lemma": result.lemma,
            "word": result.word,
            "part_of_speech": result.part_of_speech,
            "phonetic": result.phonetic,
            "audio_url": result.audio_url,
            "short_definition": result.definitions[0].definition_en,
        }
        senses = [
            {
                "sense_order": index,
                "definition_en": sense.definition_en,
                "example_en": sense.example_en,
                "synonyms": sense.synonyms,
                "antonyms": sense.antonyms,
                "source_provider": result.source_provider,
            }
            for index, sense in enumerate(result.definitions, start=1)
        ]
        self.repo.upsert_entry(entry, senses)
