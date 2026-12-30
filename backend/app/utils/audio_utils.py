"""
Audio file validation utilities.

Provides MIME type detection from raw file bytes and UploadFile validation
against size and MIME type constraints.
"""
from __future__ import annotations

from fastapi import UploadFile

from app.core.exceptions import AudioValidationError

# ---------------------------------------------------------------------------
# Magic byte signatures for common audio formats
# ---------------------------------------------------------------------------

_MAGIC: list[tuple[bytes, int, bytes | None, str]] = [
    # (prefix, offset, secondary_check_bytes_at_offset_8, mime)
    # WAV: "RIFF" at 0, "WAVE" at offset 8
    (b"RIFF", 0, b"WAVE", "audio/wav"),
    # OGG: "OggS" at 0
    (b"OggS", 0, None, "audio/ogg"),
    # WebM / MKV: EBML magic 0x1A 0x45 0xDF 0xA3
    (b"\x1a\x45\xdf\xa3", 0, None, "audio/webm"),
    # MP3: ID3 tag
    (b"ID3", 0, None, "audio/mpeg"),
    # MP3: sync word 0xFF 0xFB (MPEG1 Layer3, no copyright)
    (b"\xff\xfb", 0, None, "audio/mpeg"),
    # MP3: sync word 0xFF 0xF3
    (b"\xff\xf3", 0, None, "audio/mpeg"),
    # MP3: sync word 0xFF 0xF2
    (b"\xff\xf2", 0, None, "audio/mpeg"),
    # FLAC
    (b"fLaC", 0, None, "audio/flac"),
    # MP4 / M4A: "ftyp" at offset 4
    (b"ftyp", 4, None, "audio/mp4"),
]


def detect_mime(file_bytes: bytes) -> str:
    """Return a MIME type string detected from *file_bytes* header magic.

    Tries python-magic first (libmagic binding) for accuracy; falls back to
    a hand-written magic-byte table when python-magic is not installed or
    libmagic is unavailable.

    Returns ``"application/octet-stream"`` when the format cannot be
    identified.
    """
    if not file_bytes:
        return "application/octet-stream"

    # --- python-magic path ---------------------------------------------------
    try:
        import magic  # type: ignore[import]

        mime: str = magic.from_buffer(file_bytes[:2048], mime=True)
        return mime
    except Exception:
        pass  # fall through to manual detection

    # --- manual magic-byte path ----------------------------------------------
    for prefix, offset, secondary, mime_type in _MAGIC:
        end = offset + len(prefix)
        if file_bytes[offset:end] == prefix:
            if secondary is None:
                return mime_type
            # secondary check (e.g. "WAVE" at byte 8 for WAV)
            sec_end = 8 + len(secondary)
            if len(file_bytes) >= sec_end and file_bytes[8:sec_end] == secondary:
                return mime_type

    return "application/octet-stream"


# ---------------------------------------------------------------------------
# UploadFile validator
# ---------------------------------------------------------------------------

async def validate_audio(
    file: UploadFile,
    max_mb: int,
    allowed_mime: list[str],
) -> None:
    """Validate *file* against size and MIME type constraints.

    Reads the file content, performs all checks, then seeks back to position 0
    so the caller can still read the file.

    Raises:
        AudioValidationError: with a descriptive message on any validation
            failure (empty file, oversized file, disallowed MIME type).
    """
    max_bytes = max_mb * 1024 * 1024

    # Read one byte more than the limit so we can distinguish "exactly at
    # limit" from "over limit" without loading the entire file into memory.
    content = await file.read(max_bytes + 1)

    # Seek back unconditionally so the file is usable by the caller.
    await file.seek(0)

    if len(content) == 0:
        raise AudioValidationError("Empty audio file")

    if len(content) > max_bytes:
        raise AudioValidationError(f"File size exceeds {max_mb} MB limit")

    mime = detect_mime(content)
    if mime not in allowed_mime:
        allowed_str = ", ".join(allowed_mime)
        raise AudioValidationError(
            f"Unsupported audio format '{mime}'. Allowed types: {allowed_str}"
        )
