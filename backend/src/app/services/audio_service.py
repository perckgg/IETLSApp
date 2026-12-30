import hashlib
import os
from pathlib import Path
from typing import AsyncGenerator
import anyio
import edge_tts

# Default cache directory inside project root data folder
CACHE_DIR = Path(__file__).parent.parent.parent.parent / "data" / "audio_cache"


class AudioService:
    @staticmethod
    def get_supported_voices() -> list[dict[str, str]]:
        return [
            {"id": "en-US-AriaNeural", "name": "American (Female - Aria)"},
            {"id": "en-US-GuyNeural", "name": "American (Male - Guy)"},
            {"id": "en-GB-SoniaNeural", "name": "British (Female - Sonia)"},
            {"id": "en-GB-RyanNeural", "name": "British (Male - Ryan)"},
            {"id": "en-AU-NatashaNeural", "name": "Australian (Female - Natasha)"},
            {"id": "en-AU-WilliamNeural", "name": "Australian (Male - William)"},
            {"id": "en-IN-NeerjaNeural", "name": "Indian (Female - Neerja)"},
            {"id": "en-IN-PrabhatNeural", "name": "Indian (Male - Prabhat)"},
        ]

    async def generate_speech_stream(
        self, text: str, voice: str = "en-US-AriaNeural", speed: float = 1.0
    ) -> AsyncGenerator[bytes, None]:
        # Validate voice
        supported_ids = [v["id"] for v in self.get_supported_voices()]
        if voice not in supported_ids:
            voice = "en-US-AriaNeural"

        # Format speed/rate for edge-tts
        # e.g., 1.0 -> "+0%", 0.8 -> "-20%", 1.25 -> "+25%"
        rate_percent = int((speed - 1.0) * 100)
        rate_str = f"+{rate_percent}%" if rate_percent >= 0 else f"{rate_percent}%"

        # Create md5 hash of text + options for the cache file key
        hash_input = f"{text}_{voice}_{rate_str}".encode("utf-8")
        cache_key = hashlib.md5(hash_input).hexdigest()

        # Ensure cache directory exists
        from functools import partial
        await anyio.to_thread.run_sync(partial(os.makedirs, CACHE_DIR, exist_ok=True))

        cache_file = CACHE_DIR / f"{cache_key}.mp3"
        temp_cache_file = CACHE_DIR / f"{cache_key}.tmp"

        # If cache exists, serve immediately
        if await anyio.to_thread.run_sync(cache_file.exists):
            chunk_size = 64 * 1024  # 64KB chunks
            try:
                async with await anyio.open_file(cache_file, mode="rb") as f:
                    while True:
                        chunk = await f.read(chunk_size)
                        if not chunk:
                            break
                        yield chunk
                return
            except Exception:
                # If reading cache fails for any reason, fallback to edge-tts stream
                pass

        # Generate fresh stream and write to cache
        communicate = edge_tts.Communicate(text, voice, rate=rate_str)
        try:
            async with await anyio.open_file(temp_cache_file, mode="wb") as f:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        data = chunk["data"]
                        await f.write(data)
                        yield data

            # Atomic rename once complete
            await anyio.to_thread.run_sync(temp_cache_file.rename, cache_file)
        except Exception as e:
            # Cleanup temp file on error
            if await anyio.to_thread.run_sync(temp_cache_file.exists):
                await anyio.to_thread.run_sync(temp_cache_file.unlink)
            raise e
