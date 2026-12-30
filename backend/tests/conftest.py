import pytest
from backend.src.app.main import app
from backend.src.app.api.deps import get_current_user_id

@pytest.fixture(autouse=True)
def mock_auth_dependency():
    # Provide a default user ID for all API endpoints during tests
    app.dependency_overrides[get_current_user_id] = lambda: "00000000-0000-0000-0000-000000000000"
    yield
    if get_current_user_id in app.dependency_overrides:
        del app.dependency_overrides[get_current_user_id]
