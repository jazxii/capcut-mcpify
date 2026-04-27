"""Tool: transcribe_audio — Transcribe audio with word-level timestamps.

Supports two modes:
1. Whisper: Processes raw audio files using OpenAI Whisper
2. CapCut extraction: Reads existing transcription from draft_info.json (if available)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class Word(BaseModel):
    text: str
    start_ms: int  # milliseconds
    end_ms: int

    @property
    def start_us(self) -> int:
        return self.start_ms * 1000

    @property
    def end_us(self) -> int:
        return self.end_ms * 1000


class Utterance(BaseModel):
    text: str
    start_ms: int
    end_ms: int
    words: list[Word] = Field(default_factory=list)


class Transcript(BaseModel):
    language: str = ""
    utterances: list[Utterance] = Field(default_factory=list)
    source: str = ""  # "whisper" or "capcut"

    @property
    def all_words(self) -> list[Word]:
        """Flatten all words across utterances, excluding whitespace-only."""
        return [w for u in self.utterances for w in u.words if w.text.strip()]

    @property
    def full_text(self) -> str:
        return " ".join(u.text for u in self.utterances)


def transcribe_from_capcut(project_path: str) -> Transcript:
    """Extract existing transcription from a CapCut project's subtitle task data.

    This is the fastest option — CapCut already ran ASR when subtitles were generated.
    """
    from capcut_mcp.utils.json_io import read_json

    draft_path = Path(project_path) / "draft_info.json"
    data = read_json(draft_path)

    tasks = data.get("config", {}).get("subtitle_taskinfo", [])
    if not tasks:
        raise ValueError("No subtitle transcription found in project. Use Whisper mode instead.")

    content = json.loads(tasks[0].get("content", "{}"))
    language = content.get("attribute", {}).get("extra", {}).get("language", "unknown")

    utterances = []
    for u in content.get("utterances", []):
        words = []
        for w in u.get("words", []):
            txt = w.get("text", "")
            if txt.strip():  # skip whitespace-only entries
                words.append(Word(
                    text=txt,
                    start_ms=w.get("start_time", 0),
                    end_ms=w.get("end_time", 0),
                ))

        utterances.append(Utterance(
            text=u.get("text", ""),
            start_ms=u.get("start_time", 0),
            end_ms=u.get("end_time", 0),
            words=words,
        ))

    return Transcript(
        language=language,
        utterances=utterances,
        source="capcut",
    )


def transcribe_with_whisper(
    audio_path: str,
    model_name: str = "large-v3",
    language: str | None = None,
) -> Transcript:
    """Transcribe an audio file using OpenAI Whisper with word-level timestamps.

    Args:
        audio_path: Path to audio file (wav, mp3, m4a, etc.)
        model_name: Whisper model size (tiny, base, small, medium, large-v3)
        language: Language code (e.g. "ml" for Malayalam). Auto-detect if None.

    Returns:
        Transcript with word-level timestamps.
    """
    try:
        import whisper
    except ImportError:
        raise RuntimeError(
            "OpenAI Whisper not installed. Run: pip install openai-whisper"
        )

    model = whisper.load_model(model_name)
    result = model.transcribe(
        audio_path,
        language=language,
        word_timestamps=True,
        verbose=False,
    )

    utterances = []
    for seg in result.get("segments", []):
        words = []
        for w in seg.get("words", []):
            words.append(Word(
                text=w.get("word", "").strip(),
                start_ms=int(w.get("start", 0) * 1000),
                end_ms=int(w.get("end", 0) * 1000),
            ))

        utterances.append(Utterance(
            text=seg.get("text", "").strip(),
            start_ms=int(seg.get("start", 0) * 1000),
            end_ms=int(seg.get("end", 0) * 1000),
            words=words,
        ))

    detected_lang = result.get("language", language or "unknown")

    return Transcript(
        language=detected_lang,
        utterances=utterances,
        source="whisper",
    )
