"""TTS service miễn phí dùng Microsoft Edge TTS (không cần API key)."""

from __future__ import annotations

import io
from collections.abc import AsyncGenerator

import av
import edge_tts
from loguru import logger
from pipecat.frames.frames import ErrorFrame, Frame
from pipecat.services.settings import TTSSettings
from pipecat.services.tts_service import TTSService

EDGE_SAMPLE_RATE = 24000
DEFAULT_EDGE_VOICE = "vi-VN-HoaiMyNeural"


def format_rate(speed: float) -> str:
    """Chuyển hệ số tốc độ (vd 1.0, 1.2, 0.8) sang chuỗi phần trăm của edge-tts."""
    pct = round((speed - 1.0) * 100)
    return f"{pct:+d}%"


def decode_mp3_to_pcm(
    mp3_bytes: bytes, sample_rate: int = EDGE_SAMPLE_RATE, tempo: float = 1.0
) -> bytes:
    """Giải mã MP3 sang PCM s16le mono bằng PyAV (giảm clipping và chỉnh tốc độ nếu cần)."""
    if not mp3_bytes:
        return b""
    clamped_tempo = max(0.5, min(2.0, tempo))
    pcm = bytearray()
    with av.open(io.BytesIO(mp3_bytes), format="mp3") as container:
        stream = container.streams.audio[0]
        graph = av.filter.Graph()
        prev = graph.add_abuffer(template=stream)
        if abs(clamped_tempo - 1.0) >= 0.02:
            atempo = graph.add("atempo", f"{clamped_tempo:.2f}")
            prev.link_to(atempo)
            prev = atempo
        volume = graph.add("volume", "0.85")
        prev.link_to(volume)
        aformat = graph.add(
            "aformat", f"sample_fmts=s16:channel_layouts=mono:sample_rates={sample_rate}"
        )
        volume.link_to(aformat)
        abuffersink = graph.add("abuffersink")
        aformat.link_to(abuffersink)
        graph.configure()

        def _drain() -> None:
            while True:
                try:
                    out = graph.pull()
                    pcm.extend(bytes(out.planes[0]))
                except (av.BlockingIOError, av.EOFError):
                    break

        for frame in container.decode(audio=0):
            graph.push(frame)
            _drain()
        graph.push(None)
        _drain()
    return bytes(pcm)


class EdgeTTSService(TTSService):
    """Pipecat TTSService sử dụng edge-tts."""

    def __init__(self, *, voice: str = DEFAULT_EDGE_VOICE, speed: float = 1.0, **kwargs):
        resolved_voice = voice or DEFAULT_EDGE_VOICE
        super().__init__(
            push_start_frame=True,
            push_stop_frames=True,
            sample_rate=EDGE_SAMPLE_RATE,
            settings=TTSSettings(model=None, voice=resolved_voice, language=None),
            **kwargs,
        )
        self._voice = resolved_voice
        self._rate = format_rate(speed)

    def can_generate_metrics(self) -> bool:
        return True

    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame | None, None]:
        try:
            await self.start_ttfb_metrics()
            await self.start_tts_usage_metrics(text)

            communicate = edge_tts.Communicate(text, self._voice, rate=self._rate)
            mp3_buf = bytearray()
            async for chunk in communicate.stream():
                if chunk.get("type") == "audio":
                    mp3_buf.extend(chunk["data"])

            pcm = decode_mp3_to_pcm(bytes(mp3_buf), EDGE_SAMPLE_RATE)

            async def _pcm_iter():
                if pcm:
                    yield pcm

            async for frame in self._stream_audio_frames_from_iterator(
                _pcm_iter(),
                in_sample_rate=EDGE_SAMPLE_RATE,
                context_id=context_id,
            ):
                await self.stop_ttfb_metrics()
                yield frame
        except Exception as exc:
            logger.error(f"EdgeTTSService error: {exc}")
            yield ErrorFrame(error=str(exc))

