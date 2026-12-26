import io
import time
import uuid
import wave
from pathlib import Path
from typing import Dict, List, Optional

import edge_tts

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.metrics import VOICEOVER_GENERATION_DURATION, VOICEOVER_GENERATION_TOTAL

SUPPORTED_VOICES: List[Dict[str, str]] = [
    {"id": "en-IN-NeerjaNeural", "language": "English", "locale": "en-IN", "gender": "Female", "label": "Neerja (English - India, Female)"},
    {"id": "en-IN-PrabhatNeural", "language": "English", "locale": "en-IN", "gender": "Male", "label": "Prabhat (English - India, Male)"},
    {"id": "en-US-AriaNeural", "language": "English", "locale": "en-US", "gender": "Female", "label": "Aria (English - US, Female)"},
    {"id": "en-US-GuyNeural", "language": "English", "locale": "en-US", "gender": "Male", "label": "Guy (English - US, Male)"},
    {"id": "te-IN-ShrutiNeural", "language": "Telugu", "locale": "te-IN", "gender": "Female", "label": "Shruti (Telugu, Female)"},
    {"id": "te-IN-MohanNeural", "language": "Telugu", "locale": "te-IN", "gender": "Male", "label": "Mohan (Telugu, Male)"},
    {"id": "hi-IN-SwaraNeural", "language": "Hindi", "locale": "hi-IN", "gender": "Female", "label": "Swara (Hindi, Female)"},
    {"id": "hi-IN-MadhurNeural", "language": "Hindi", "locale": "hi-IN", "gender": "Male", "label": "Madhur (Hindi, Male)"},
    {"id": "ta-IN-PallaviNeural", "language": "Tamil", "locale": "ta-IN", "gender": "Female", "label": "Pallavi (Tamil, Female)"},
    {"id": "ta-IN-ValluvarNeural", "language": "Tamil", "locale": "ta-IN", "gender": "Male", "label": "Valluvar (Tamil, Male)"},
    {"id": "kn-IN-SapnaNeural", "language": "Kannada", "locale": "kn-IN", "gender": "Female", "label": "Sapna (Kannada, Female)"},
    {"id": "kn-IN-GaganNeural", "language": "Kannada", "locale": "kn-IN", "gender": "Male", "label": "Gagan (Kannada, Male)"},
    {"id": "ml-IN-SobhanaNeural", "language": "Malayalam", "locale": "ml-IN", "gender": "Female", "label": "Sobhana (Malayalam, Female)"},
    {"id": "ml-IN-MidhunNeural", "language": "Malayalam", "locale": "ml-IN", "gender": "Male", "label": "Midhun (Malayalam, Male)"},
    {"id": "mr-IN-AarohiNeural", "language": "Marathi", "locale": "mr-IN", "gender": "Female", "label": "Aarohi (Marathi, Female)"},
    {"id": "mr-IN-ManoharNeural", "language": "Marathi", "locale": "mr-IN", "gender": "Male", "label": "Manohar (Marathi, Male)"},
    {"id": "bn-IN-TanishaaNeural", "language": "Bengali", "locale": "bn-IN", "gender": "Female", "label": "Tanishaa (Bengali, Female)"},
    {"id": "bn-IN-BashkarNeural", "language": "Bengali", "locale": "bn-IN", "gender": "Male", "label": "Bashkar (Bengali, Male)"},
    {"id": "gu-IN-DhwaniNeural", "language": "Gujarati", "locale": "gu-IN", "gender": "Female", "label": "Dhwani (Gujarati, Female)"},
    {"id": "gu-IN-NiranjanNeural", "language": "Gujarati", "locale": "gu-IN", "gender": "Male", "label": "Niranjan (Gujarati, Male)"},
    {"id": "ur-IN-GulNeural", "language": "Urdu", "locale": "ur-IN", "gender": "Female", "label": "Gul (Urdu, Female)"},
    {"id": "ur-IN-SalmanNeural", "language": "Urdu", "locale": "ur-IN", "gender": "Male", "label": "Salman (Urdu, Male)"},
    {"id": "fr-FR-DeniseNeural", "language": "French", "locale": "fr-FR", "gender": "Female", "label": "Denise (French, Female)"},
    {"id": "fr-FR-HenriNeural", "language": "French", "locale": "fr-FR", "gender": "Male", "label": "Henri (French, Male)"},
    {"id": "es-ES-ElviraNeural", "language": "Spanish", "locale": "es-ES", "gender": "Female", "label": "Elvira (Spanish, Female)"},
    {"id": "es-ES-AlvaroNeural", "language": "Spanish", "locale": "es-ES", "gender": "Male", "label": "Alvaro (Spanish, Male)"},
    {"id": "de-DE-KatjaNeural", "language": "German", "locale": "de-DE", "gender": "Female", "label": "Katja (German, Female)"},
    {"id": "de-DE-ConradNeural", "language": "German", "locale": "de-DE", "gender": "Male", "label": "Conrad (German, Male)"},
    {"id": "ar-SA-ZariyahNeural", "language": "Arabic", "locale": "ar-SA", "gender": "Female", "label": "Zariyah (Arabic, Female)"},
    {"id": "ar-SA-HamedNeural", "language": "Arabic", "locale": "ar-SA", "gender": "Male", "label": "Hamed (Arabic, Male)"},
]

VOICE_IDS = {v["id"] for v in SUPPORTED_VOICES}


def list_supported_voices(language: Optional[str] = None) -> dict:
    voices = SUPPORTED_VOICES
    if language:
        voices = [v for v in voices if v["language"].lower() == language.lower().strip()]
    return {
        "provider": "edge",
        "supports_speed": True,
        "supports_pitch": True,
        "supports_volume": True,
        "supports_styles": False,
        "voices": voices,
    }


def _format_rate(speed_pct: int) -> str:
    clamped = max(-50, min(50, int(speed_pct)))
    return f"+{clamped}%" if clamped >= 0 else f"{clamped}%"


def _format_pitch(pitch_hz: int) -> str:
    clamped = max(-20, min(20, int(pitch_hz)))
    return f"+{clamped}Hz" if clamped >= 0 else f"{clamped}Hz"


def _format_volume(volume_pct: int) -> str:
    clamped = max(-50, min(50, int(volume_pct)))
    return f"+{clamped}%" if clamped >= 0 else f"{clamped}%"


def _estimate_duration_seconds(text: str, speed_pct: int) -> float:
    words = max(1, len(text.split()))
    wpm = 145.0 * (1.0 + speed_pct / 100.0)
    return round((words / max(60.0, wpm)) * 60.0, 1)


async def generate_voiceover_audio(
    *,
    text: str,
    voice: str,
    output_dir: Path,
    speed_pct: int = 0,
    pitch_hz: int = 0,
    volume_pct: int = 0,
    audio_format: str = "mp3",
) -> dict:
    settings = get_settings()
    if not settings.tts_enabled:
        raise AppError("TTS_DISABLED", "Voiceover generation is disabled in backend configuration.", status_code=400)

    cleaned = (text or "").strip()
    if not cleaned:
        raise AppError("EMPTY_SCRIPT", "Voiceover script text cannot be empty.", status_code=400)
    if len(cleaned) > 5000:
        raise AppError("SCRIPT_TOO_LONG", "Voiceover script must be 5000 characters or fewer.", status_code=400)
    if voice not in VOICE_IDS:
        raise AppError(
            "UNSUPPORTED_VOICE",
            f"Voice '{voice}' is not in the supported voice catalog.",
            status_code=400,
        )

    fmt = (audio_format or "mp3").lower().strip()
    if fmt not in ("mp3", "wav"):
        raise AppError("UNSUPPORTED_AUDIO_FORMAT", "Audio format must be 'mp3' or 'wav'.", status_code=400)

    communicate = edge_tts.Communicate(
        cleaned,
        voice=voice,
        rate=_format_rate(speed_pct),
        pitch=_format_pitch(pitch_hz),
        volume=_format_volume(volume_pct),
    )

    audio_chunks: List[bytes] = []
    start = time.perf_counter()
    try:
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                audio_chunks.append(chunk["data"])
    except Exception as exc:
        VOICEOVER_GENERATION_TOTAL.labels(provider="edge", status="error").inc()
        raise AppError(
            "TTS_PROVIDER_ERROR",
            f"Edge TTS failed to synthesize audio (check network access or voice availability): {str(exc)[:200]}",
            status_code=502,
        ) from exc

    VOICEOVER_GENERATION_TOTAL.labels(provider="edge", status="success").inc()
    VOICEOVER_GENERATION_DURATION.labels(provider="edge").observe(time.perf_counter() - start)

    raw_audio = b"".join(audio_chunks)
    if not raw_audio:
        raise AppError("TTS_EMPTY_AUDIO", "TTS provider returned empty audio.", status_code=502)

    output_dir.mkdir(parents=True, exist_ok=True)
    # Edge TTS streams MP3 frames; if WAV is requested without ffmpeg, return MP3 with a clear note or wrap if needed.
    # For reliability across Windows/Linux without external ffmpeg, we save MP3 bytes directly when mp3,
    # and if wav is requested we check if pydub/av/ffmpeg is available; otherwise inform cleanly.
    if fmt == "wav":
        # Check if ffmpeg is available via shutil.which
        import shutil
        import subprocess
        import tempfile

        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            raise AppError(
                "WAV_CONVERSION_UNAVAILABLE",
                "WAV export requires ffmpeg on PATH; please select MP3 format or install ffmpeg.",
                status_code=400,
            )
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp_in:
            tmp_in.write(raw_audio)
            tmp_in_path = Path(tmp_in.name)
        tmp_out_path = tmp_in_path.with_suffix(".wav")
        try:
            subprocess.run(
                [ffmpeg_bin, "-y", "-i", str(tmp_in_path), str(tmp_out_path)],
                check=True,
                capture_output=True,
            )
            final_bytes = tmp_out_path.read_bytes()
        finally:
            tmp_in_path.unlink(missing_ok=True)
            tmp_out_path.unlink(missing_ok=True)
        mime_type = "audio/wav"
        filename = f"voiceover_{uuid.uuid4().hex[:12]}.wav"
        with wave.open(io.BytesIO(final_bytes), "rb") as w:
            duration = round(w.getnframes() / float(w.getframerate() or 1), 1)
    else:
        final_bytes = raw_audio
        mime_type = "audio/mpeg"
        filename = f"voiceover_{uuid.uuid4().hex[:12]}.mp3"
        duration = _estimate_duration_seconds(cleaned, speed_pct)

    out_path = output_dir / filename
    out_path.write_bytes(final_bytes)

    return {
        "storage_path": str(out_path),
        "mime_type": mime_type,
        "size_bytes": len(final_bytes),
        "filename": filename,
        "duration_seconds": duration,
        "voice": voice,
    }
