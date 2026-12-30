from fastapi import APIRouter, Depends

from backend.src.app.api.deps import get_current_user_id, profile_repo, to_http_error
from backend.src.app.db.repositories.profile_repo import ProfileRepository
from backend.src.app.models.profile import ProfileRead, ProfileUpdateRequest

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileRead)
def get_my_profile(
    repo: ProfileRepository = Depends(profile_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        return repo.get_or_create(user_id)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.patch("", response_model=ProfileRead)
def update_my_profile(
    request: ProfileUpdateRequest,
    repo: ProfileRepository = Depends(profile_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    payload = request.model_dump(exclude_unset=True)
    if "display_name" in payload and payload["display_name"] is not None:
        payload["display_name"] = payload["display_name"].strip() or "Personal learner"
    try:
        return repo.update(user_id, payload)
    except Exception as exc:
        raise to_http_error(exc) from exc
