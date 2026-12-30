"""
Unit tests for piper_service.py.

All tests mock asyncio.create_subprocess_exec so the real Piper binary is
never required during CI.
"""
from __future__ import annotations

import asyncio
import struct
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.exceptions import PiperUnavailableError
from app.services.piper_service import PiperService, _pcm_to_wav


# ---------------------------------------------------------------------------
# _pcm_to_wav helpers
# ---------------------------------------------------------------------------

class TestPcmToWav:
    def test_header_is_44_bytes(self):
        wav = _pcm_to_wav(b"")
        assert len(wav) == 44

    def test_riff_magic(self):
        wav = _pcm_to_wav(b"\x00" * 100)
        assert wav[:4] == b"RIFF"
        assert wav[8:12] == b"WAVE"

    def test_fmt_chunk(self):
        wav = _pcm_to_wav(b"\x00" * 100)
        assert wav[12:16] == b"fmt "

    def test_data_chunk_marker(self):
        wav = _pcm_to_wav(b"\x00" * 100)
        assert wav[36:40] == b"data"

    def test_file_size_field(self):
        pcm = b"\x00" * 200
        wav = _pcm_to_wav(pcm)
        # Bytes 4-8: RIFF chunk size = 36 + data_size
        file_size = struct.unpack_from("<I", wav, 4)[0]
        assert file_size == 36 + len(pcm)

    def test_data_size_field(self):
        pcm = b"\xAB" * 500
        wav = _pcm_to_wav(pcm)
        data_size = struct.unpack_from("<I", wav, 40)[0]
        assert data_size == len(pcm)

    def test_sample_rate_field(self):
        wav = _pcm_to_wav(b"", sample_rate=22050)
        sample_rate = struct.unpack_from("<I", wav, 24)[0]
        assert sample_rate == 22050

    def test_channels_field(self):
        wav = _pcm_to_wav(b"", channels=1)
        channels = struct.unpack_from("<H", wav, 22)[0]
        assert channels == 1

    def test_bits_per_sample_field(self):
        wav = _pcm_to_wav(b"", bits_per_sample=16)
        bits = struct.unpack_from("<H", wav, 34)[0]
        assert bits == 16

    def test_pcm_data_appended_verbatim(self):
        pcm = bytes(range(256))
        wav = _pcm_to_wav(pcm)
        assert wav[44:] == pcm

    def test_total_length(self):
        pcm = b"\x00" * 1000
        wav = _pcm_to_wav(pcm)
        assert len(wav) == 44 + len(pcm)


# ---------------------------------------------------------------------------
# PiperService.synthesise
# ---------------------------------------------------------------------------

def _make_mock_proc(returncode: int = 0, stdout: bytes = b"", stderr: bytes = b""):
    """Return a mock subprocess that behaves like asyncio.create_subprocess_exec."""
    proc = MagicMock()
    proc.returncode = returncode
    proc.communicate = AsyncMock(return_value=(stdout, stderr))
    proc.kill = MagicMock()
    proc.wait = AsyncMock()
    return proc


@pytest.mark.asyncio
class TestPiperServiceSynthesise:
    async def test_returns_wav_bytes_on_success(self):
        pcm = b"\x01\x02" * 50
        mock_proc = _make_mock_proc(returncode=0, stdout=pcm)

        with patch("app.services.piper_service.asyncio.create_subprocess_exec", AsyncMock(return_value=mock_proc)):
            svc = PiperService()
            result = await svc.synthesise("Hello world")

        assert result[:4] == b"RIFF"
        assert result[44:] == pcm

    async def test_raises_on_nonzero_returncode(self):
        mock_proc = _make_mock_proc(returncode=1, stderr=b"model not found")

        with patch("app.services.piper_service.asyncio.create_subprocess_exec", AsyncMock(return_value=mock_proc)):
            svc = PiperService()
            with pytest.raises(PiperUnavailableError) as exc_info:
                await svc.synthesise("test")

        assert "model not found" in str(exc_info.value)

    async def test_raises_on_timeout(self):
        mock_proc = MagicMock()
        mock_proc.communicate = AsyncMock(side_effect=asyncio.TimeoutError())
        mock_proc.kill = MagicMock()
        mock_proc.wait = AsyncMock()

        with patch("app.services.piper_service.asyncio.create_subprocess_exec", AsyncMock(return_value=mock_proc)):
            with patch("app.services.piper_service.asyncio.wait_for", AsyncMock(side_effect=asyncio.TimeoutError())):
                svc = PiperService()
                with pytest.raises(PiperUnavailableError) as exc_info:
                    await svc.synthesise("test")

        assert "timed out" in str(exc_info.value).lower()

    async def test_raises_when_executable_not_found(self):
        with patch(
            "app.services.piper_service.asyncio.create_subprocess_exec",
            AsyncMock(side_effect=FileNotFoundError("No such file")),
        ):
            svc = PiperService()
            with pytest.raises(PiperUnavailableError) as exc_info:
                await svc.synthesise("test")

        assert "piper" in str(exc_info.value).lower()

    async def test_text_encoded_as_utf8(self):
        """The text must be passed to Piper's stdin as UTF-8 bytes."""
        pcm = b"\x00" * 10
        mock_proc = _make_mock_proc(returncode=0, stdout=pcm)

        with patch("app.services.piper_service.asyncio.create_subprocess_exec", AsyncMock(return_value=mock_proc)):
            svc = PiperService()
            result = await svc.synthesise("café")

        # Result must still be a valid WAV
        assert result[:4] == b"RIFF"
        # Verify communicate was called with UTF-8 encoded bytes
        call_args = mock_proc.communicate.call_args
        assert call_args[0][0] == "café".encode("utf-8")
