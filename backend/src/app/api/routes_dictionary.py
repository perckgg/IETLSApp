from fastapi import APIRouter, Depends

from backend.src.app.api.deps import dictionary_repo, to_http_error
from backend.src.app.db.repositories.dictionary_repo import DictionaryRepository
from backend.src.app.models.dictionary import DictionaryLookupResult
from backend.src.app.services.dictionary_service import DictionaryService

router = APIRouter(prefix="/dictionary", tags=["dictionary"])


@router.get("/lookup", response_model=DictionaryLookupResult)
async def lookup_dictionary(
    word: str,
    repo: DictionaryRepository = Depends(dictionary_repo),
) -> DictionaryLookupResult:
    try:
        return await DictionaryService(repo).lookup(word)
    except Exception as exc:
        raise to_http_error(exc) from exc
