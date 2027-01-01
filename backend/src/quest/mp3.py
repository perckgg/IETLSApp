"""Length of an MP3 file, by walking its frames. Exact, and needs neither ffmpeg nor a library."""

_BITRATES = {  # kbit/s, by index, for Layer III
    "1": (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),
    "2": (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160),
}
_SAMPLE_RATES = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}
# A file with fewer frames than this is not one of our recordings.
_MIN_FRAMES = 10


def mp3_seconds(data: bytes) -> float | None:
    """None when `data` is not MPEG Layer III audio from start to end."""
    position, end = _after_id3v2(data), len(data)
    if data[-128:-125] == b"TAG":
        end -= 128
    seconds, frames = 0.0, 0
    while position + 4 <= end:
        frame = _frame(data[position : position + 4])
        if frame is None:
            return None
        size, duration = frame
        if position + size > end:  # cut off in the middle
            return None
        position += size
        seconds += duration
        frames += 1
    return seconds if frames >= _MIN_FRAMES else None


def _after_id3v2(data: bytes) -> int:
    if data[:3] != b"ID3" or len(data) < 10:
        return 0
    a, b, c, d = data[6:10]
    return 10 + (a << 21 | b << 14 | c << 7 | d)


def _frame(header: bytes) -> tuple[int, float] | None:
    """Size in bytes and length in seconds."""
    bits = int.from_bytes(header, "big")
    version, layer = bits >> 19 & 3, bits >> 17 & 3
    bitrate_index, rate_index, padding = bits >> 12 & 15, bits >> 10 & 3, bits >> 9 & 1
    if bits >> 21 != 0x7FF or version == 1 or layer != 1:
        return None
    if bitrate_index in (0, 15) or rate_index == 3:
        return None
    rate = _SAMPLE_RATES[version][rate_index]
    bitrate = _BITRATES["1" if version == 3 else "2"][bitrate_index] * 1000
    samples = 1152 if version == 3 else 576
    return samples // 8 * bitrate // rate + padding, samples / rate
