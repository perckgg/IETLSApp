from unittest.mock import MagicMock, patch
import pytest

from backend.src.app.services.audio_service import AudioService


@pytest.fixture(autouse=True)
def mock_cache_dir(tmp_path):
    with patch("backend.src.app.services.audio_service.CACHE_DIR", tmp_path):
        yield



def test_get_supported_voices() -> None:
    voices = AudioService.get_supported_voices()
    assert isinstance(voices, list)
    assert len(voices) > 0
    assert "id" in voices[0]
    assert "name" in voices[0]


@pytest.mark.asyncio
@patch("backend.src.app.services.audio_service.edge_tts.Communicate")
async def test_generate_speech_stream(mock_communicate_class: MagicMock) -> None:
    # Arrange
    mock_instance = MagicMock()
    mock_communicate_class.return_value = mock_instance

    # Mock the async generator stream() method
    async def mock_stream():
        yield {"type": "audio", "data": b"mock_audio_data"}
        yield {"type": "word", "data": b"ignored_word_data"}

    mock_instance.stream = mock_stream

    service = AudioService()
    
    # Act
    chunks = []
    async for chunk in service.generate_speech_stream("Hello world", "en-US-AriaNeural", 1.0):
        chunks.append(chunk)

    # Assert
    assert chunks == [b"mock_audio_data"]
    mock_communicate_class.assert_called_once_with("Hello world", "en-US-AriaNeural", rate="+0%")


@pytest.mark.asyncio
@patch("backend.src.app.services.audio_service.edge_tts.Communicate")
async def test_generate_speech_stream_custom_speed(mock_communicate_class: MagicMock) -> None:
    # Arrange
    mock_instance = MagicMock()
    mock_communicate_class.return_value = mock_instance

    async def mock_stream():
        yield {"type": "audio", "data": b"audio"}

    mock_instance.stream = mock_stream

    service = AudioService()
    
    # Act & Assert speed fast
    chunks = []
    async for chunk in service.generate_speech_stream("Hello", "en-US-AriaNeural", 1.25):
        chunks.append(chunk)
    mock_communicate_class.assert_called_with("Hello", "en-US-AriaNeural", rate="+25%")

    # Act & Assert speed slow
    mock_communicate_class.reset_mock()
    chunks = []
    async for chunk in service.generate_speech_stream("Hello", "en-US-AriaNeural", 0.85):
        chunks.append(chunk)
    mock_communicate_class.assert_called_with("Hello", "en-US-AriaNeural", rate="-15%")
