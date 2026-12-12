"""TTS service miễn phí dùng gTTS (Google Translate TTS, không cần API key)."""

from __future__ import annotations

import asyncio
import io
from collections.abc import AsyncGenerator

from gtts import gTTS
from loguru import logger
from pipecat.frames.frames import ErrorFrame, Frame
from pipecat.services.settings import TTSSettings
from pipecat.services.tts_service import TTSService

from .edge_tts import EDGE_SAMPLE_RATE, decode_mp3_to_pcm


def _synthesize_mp3(text: str, language: str) -> bytes:
    buf = io.BytesIO()
    gTTS(text=text, lang=language).write_to_fp(buf)
    return buf.getvalue()


class GTTSService(TTSService):
    """Pipecat TTSService sử dụng gTTS."""

    def __init__(self, *, language: str = "vi", speed: float = 1.0, **kwargs):
        lang = language or "vi"
        super().__init__(
            push_start_frame=True,
            push_stop_frames=True,
            sample_rate=EDGE_SAMPLE_RATE,
            settings=TTSSettings(model=None, voice=None, language=lang),
            **kwargs,
        )
        self._lang = lang
        self._speed = speed

    def can_generate_metrics(self) -> bool:
        return True

    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame | None, None]:
        try:
            await self.start_ttfb_metrics()
            await self.start_tts_usage_metrics(text)

            mp3_bytes = await asyncio.to_thread(_synthesize_mp3, text, self._lang)
            pcm = decode_mp3_to_pcm(mp3_bytes, EDGE_SAMPLE_RATE, tempo=self._speed)

            async def _pcm_iter():
                chunk_size = 4800
                for i in range(0, len(pcm), chunk_size):
                    yield pcm[i : i + chunk_size]

            async for frame in self._stream_audio_frames_from_iterator(
                _pcm_iter(),
                in_sample_rate=EDGE_SAMPLE_RATE,
                context_id=context_id,
            ):
                await self.stop_ttfb_metrics()
                yield frame
        except Exception as exc:
            logger.error(f"GTTSService error: {exc}")
            yield ErrorFrame(error=str(exc))

