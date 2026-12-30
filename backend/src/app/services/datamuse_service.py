import asyncio
import httpx

DATAMUSE_BASE = "https://api.datamuse.com/words"

_client = None
_client_loop = None


def _get_client() -> httpx.AsyncClient:
    global _client, _client_loop
    try:
        current_loop = asyncio.get_running_loop()
    except RuntimeError:
        current_loop = None

    if _client is None or _client_loop is not current_loop:
        from backend.src.app.core.config import get_settings
        settings = get_settings()
        _client = httpx.AsyncClient(
            timeout=10.0,
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=20),
            verify=settings.verify_ssl,
        )
        _client_loop = current_loop
    return _client


class DatamuseResult:
    def __init__(self, synonyms: list[str], collocations: list[str], related: list[str]):
        self.synonyms = synonyms
        self.collocations = collocations
        self.related = related


async def _fetch_words(params: dict) -> list[dict]:
    client = _get_client()
    try:
        resp = await client.get(DATAMUSE_BASE, params=params)
        if resp.status_code == 200:
            return resp.json()
    except (httpx.HTTPError, KeyError):
        pass
    return []


async def lookup_datamuse(word: str, max_results: int = 6) -> DatamuseResult:
    """Fetch synonyms, collocating adjectives/nouns, and related words for a word."""

    syn_task = _fetch_words({"rel_syn": word, "max": max_results})
    coll_task = _fetch_words({"rel_bga": word, "max": max_results})
    rel_task = _fetch_words({"rel_trg": word, "max": max_results})

    syn_raw, coll_raw, rel_raw = await asyncio.gather(syn_task, coll_task, rel_task)

    synonyms = [item["word"] for item in syn_raw if "word" in item]
    collocations = [f"{word} {item['word']}" for item in coll_raw if "word" in item]
    related = [item["word"] for item in rel_raw if "word" in item]

    return DatamuseResult(
        synonyms=synonyms[:max_results],
        collocations=collocations[:4],
        related=related[:max_results],
    )
