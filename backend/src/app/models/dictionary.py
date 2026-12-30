from pydantic import BaseModel, Field


class DictionarySense(BaseModel):
    definition_en: str
    example_en: str | None = None
    synonyms: list[str] = Field(default_factory=list)
    antonyms: list[str] = Field(default_factory=list)


class DictionaryLookupResult(BaseModel):
    word: str
    lemma: str
    part_of_speech: str | None = None
    phonetic: str | None = None
    audio_url: str | None = None
    definitions: list[DictionarySense] = Field(default_factory=list)
    source_provider: str = "dictionaryapi_dev"
    cached: bool = False
    raw: object | None = None
