"""
Piper TTS service.

Runs the Piper binary as an asyncio subprocess, feeds it text via stdin,
and receives raw 16-bit mono PCM on stdout.  The raw PCM is wrapped in a
standard 44-byte RIFF/WAV header before being returned to the caller.

Raises PiperUnavailableError on non-zero exit code or timeout; the caller
should treat this as a soft failure (HTTP 200, tts_audio_url=null).
"""
from __future__ import annotations

import asyncio
import struct

from app.core.config import settings
from app.core.exceptions import PiperUnavailableError


def _pcm_to_wav(
    pcm_bytes: bytes,
    sample_rate: int = 22050,
    channels: int = 1,
    bits_per_sample: int = 16,
) -> bytes:
    """Wrap raw PCM bytes in a standard 44-byte RIFF/WAV header."""
    byte_rate = sample_rate * channels * bits_per_sample // 8
    block_align = channels * bits_per_sample // 8
    data_size = len(pcm_bytes)
    file_size = 36 + data_size  # total RIFF chunk size (excluding the 8-byte RIFF header)

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        file_size,
        b"WAVE",
        b"fmt ",
        16,              # PCM sub-chunk size
        1,               # audio format: PCM
        channels,
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
        b"data",
        data_size,
    )
    return header + pcm_bytes


class PiperService:
    """Thin asyncio wrapper around the Piper TTS binary."""

    async def synthesise(self, text: str) -> bytes:
        """
        Convert *text* to speech and return WAV audio bytes.

        Parameters
        ----------
        text:
            Plain UTF-8 text to synthesise.

        Returns
        -------
        bytes
            44-byte RIFF/WAV header followed by 16-bit mono 22050 Hz PCM.

        Raises
        ------
        PiperUnavailableError
            If the Piper process exits with a non-zero return code or the
            call does not complete within 15 seconds.
        """
        try:
            proc = await asyncio.create_subprocess_exec(
                settings.PIPER_EXECUTABLE,
                "--model", settings.PIPER_VOICE_MODEL,
                "--output_raw",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except (FileNotFoundError, OSError) as exc:
            raise PiperUnavailableError(
                f"Failed to start Piper executable '{settings.PIPER_EXECUTABLE}': {exc}"
            ) from exc

        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(text.encode()), timeout=15.0
            )
        except asyncio.TimeoutError as exc:
            proc.kill()
            await proc.wait()
            raise PiperUnavailableError(
                "Piper TTS timed out after 15 seconds"
            ) from exc

        if proc.returncode != 0:
            raise PiperUnavailableError(
                f"Piper exited with code {proc.returncode}: {stderr.decode(errors='replace')}"
            )

        return _pcm_to_wav(stdout)


# Module-level singleton
piper_service = PiperService()
