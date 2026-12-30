"""
Unit tests for app.utils.audio_utils.
"""
from __future__ import annotations

import io
import pytest
from unittest.mock import AsyncMock, MagicMock

from app.utils.audio_utils import detect_mime, validate_audio
from app.core.exceptions import AudioValidationError


# ---------------------------------------------------------------------------
# detect_mime
# ---------------------------------------------------------------------------

class TestDetectMime:
    def test_wav_header(self):
        # RIFF....WAVE magic
        header = b"RIFF\x00\x00\x00\x00WAVEfmt "
        assert detect_mime(header) == "audio/wav"

    def test_mp3_id3(self):
        header = b"ID3\x03\x00\x00\x00\x00\x00\x00"
        assert detect_mime(header) == "audio/mpeg"

    def test_mp3_sync_ffb(self):
        header = b"\xff\xfb\x90\x00" + b"\x00" * 100
        assert detect_mime(header) == "audio/mpeg"

    def test_mp3_sync_fff3(self):
        header = b"\xff\xf3\x90\x00" + b"\x00" * 100
        assert detect_mime(header) == "audio/mpeg"

    def test_mp3_sync_fff2(self):
        header = b"\xff\xf2\x90\x00" + b"\x00" * 100
        assert detect_mime(header) == "audio/mpeg"

    def test_ogg_header(self):
        header = b"OggS\x00\x02\x00\x00\x00\x00\x00\x00\x00\x00"
        assert detect_mime(header) == "audio/ogg"

    def test_webm_header(self):
        header = b"\x1a\x45\xdf\xa3" + b"\x00" * 20
        assert detect_mime(header) == "audio/webm"

    def test_flac_header(self):
        header = b"fLaC" + b"\x00" * 20
        assert detect_mime(header) == "audio/flac"

    def test_unknown_returns_octet_stream(self):
        assert detect_mime(b"\x00\x01\x02\x03") == "application/octet-stream"

    def test_empty_bytes_returns_octet_stream(self):
        assert detect_mime(b"") == "application/octet-stream"

    def test_wav_without_wave_marker_not_matched(self):
        # RIFF header but no WAVE marker — should NOT match audio/wav
        header = b"RIFF\x00\x00\x00\x00AVI " + b"\x00" * 20
        mime = detect_mime(header)
        assert mime != "audio/wav"


# ---------------------------------------------------------------------------
# validate_audio
# ---------------------------------------------------------------------------

def _make_upload_file(content: bytes, filename: str = "test.wav") -> MagicMock:
    """Create a mock UploadFile that behaves like an async file."""
    mock_file = MagicMock()
    mock_file.filename = filename

    # read() returns the full content on first call, simulating a real file
    mock_file.read = AsyncMock(return_value=content)
    mock_file.seek = AsyncMock(return_value=None)
    return mock_file


WAV_HEADER = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 500


@pytest.mark.asyncio
class TestValidateAudio:
    async def test_valid_wav_passes(self):
        f = _make_upload_file(WAV_HEADER)
        # Should not raise
        await validate_audio(f, max_mb=10, allowed_mime=["audio/wav"])

    async def test_seek_called_after_read(self):
        f = _make_upload_file(WAV_HEADER)
        await validate_audio(f, max_mb=10, allowed_mime=["audio/wav"])
        f.seek.assert_called_once_with(0)

    async def test_empty_file_raises(self):
        f = _make_upload_file(b"")
        with pytest.raises(AudioValidationError, match="Empty audio file"):
            await validate_audio(f, max_mb=10, allowed_mime=["audio/wav"])

    async def test_oversized_file_raises(self):
        # 2 MB + 1 byte over a 1 MB limit
        big_content = WAV_HEADER + b"\x00" * (1 * 1024 * 1024)
        f = _make_upload_file(big_content)
        # validate_audio reads max_mb+1 bytes; mock returns all content
        with pytest.raises(AudioValidationError, match="File size exceeds 1 MB limit"):
            await validate_audio(f, max_mb=1, allowed_mime=["audio/wav"])

    async def test_wrong_mime_raises(self):
        f = _make_upload_file(WAV_HEADER)
        with pytest.raises(AudioValidationError, match="Unsupported audio format"):
            await validate_audio(f, max_mb=10, allowed_mime=["audio/mpeg"])

    async def test_seek_called_even_on_empty_file(self):
        f = _make_upload_file(b"")
        with pytest.raises(AudioValidationError):
            await validate_audio(f, max_mb=10, allowed_mime=["audio/wav"])
        f.seek.assert_called_once_with(0)

    async def test_seek_called_even_on_oversized_file(self):
        big_content = WAV_HEADER + b"\x00" * (2 * 1024 * 1024)
        f = _make_upload_file(big_content)
        with pytest.raises(AudioValidationError):
            await validate_audio(f, max_mb=1, allowed_mime=["audio/wav"])
        f.seek.assert_called_once_with(0)

    async def test_multiple_allowed_mimes(self):
        ogg = b"OggS\x00\x02\x00\x00" + b"\x00" * 100
        f = _make_upload_file(ogg)
        # Should pass when ogg is in the list
        await validate_audio(f, max_mb=10, allowed_mime=["audio/wav", "audio/ogg", "audio/mpeg"])

    async def test_error_message_includes_allowed_types(self):
        f = _make_upload_file(WAV_HEADER)
        with pytest.raises(AudioValidationError, match="audio/mpeg"):
            await validate_audio(f, max_mb=10, allowed_mime=["audio/mpeg"])
