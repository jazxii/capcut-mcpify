"""Tool: plan_captions — Convert transcript to timed, stacked caption groups.

This module provides both:
1. Rule-based planning (fast, no LLM needed)
2. LLM-assisted planning prompt generation (for complex creative decisions)
"""

from __future__ import annotations

import re
from typing import Any

from capcut_mcp.models.caption import CaptionGroup, CaptionLine, CaptionPlan, Language
from capcut_mcp.tools.transcribe_audio import Transcript, Word
from capcut_mcp.utils.font_router import detect_language

# Malayalam Unicode range
_ML_PATTERN = re.compile(r"[\u0D00-\u0D7F]")


def plan_captions_auto(
    transcript: Transcript,
    max_words_per_line: int = 4,
    max_lines_per_group: int = 3,
    min_gap_ms: int = 200,
    stagger_frames: int = 4,
    fps: float = 30.0,
    emphasis_words: list[str] | None = None,
) -> CaptionPlan:
    """Automatically plan captions from a transcript using rule-based chunking.

    Strategy:
    1. Group words into chunks based on natural pauses and word count limits
    2. Detect language per chunk
    3. Decide stacking (1-line for short, 2-3 lines for emphasis or long phrases)

    Args:
        transcript: Word-level transcript
        max_words_per_line: Maximum words per caption line
        max_lines_per_group: Maximum stacked lines (1-3)
        min_gap_ms: Minimum gap between words to force a new group (ms)
        stagger_frames: Frame delay between stacked lines
        fps: Project frame rate
        emphasis_words: Words/phrases that should trigger multi-stack display

    Returns:
        CaptionPlan ready for injection
    """
    if emphasis_words is None:
        emphasis_words = []

    all_words = transcript.all_words
    if not all_words:
        return CaptionPlan(stagger_frames=stagger_frames, fps=fps)

    # Step 1: Group words into chunks based on pauses and word limits
    chunks = _chunk_words(all_words, max_words_per_line, min_gap_ms)

    # Step 2: Merge chunks into display groups with stacking
    groups = _build_groups(chunks, max_lines_per_group, emphasis_words)

    return CaptionPlan(groups=groups, stagger_frames=stagger_frames, fps=fps)


def _chunk_words(
    words: list[Word],
    max_words: int,
    min_gap_ms: int,
) -> list[list[Word]]:
    """Split words into chunks based on pauses and word count."""
    chunks: list[list[Word]] = []
    current: list[Word] = []

    for i, word in enumerate(words):
        # Start new chunk on large gaps
        if current and word.start_ms - current[-1].end_ms >= min_gap_ms:
            chunks.append(current)
            current = []

        current.append(word)

        # Split on max word count
        if len(current) >= max_words:
            chunks.append(current)
            current = []

    if current:
        chunks.append(current)

    return chunks


def _build_groups(
    chunks: list[list[Word]],
    max_lines: int,
    emphasis_words: list[str],
) -> list[CaptionGroup]:
    """Build CaptionGroups from word chunks, deciding on stacking."""
    groups: list[CaptionGroup] = []
    i = 0

    while i < len(chunks):
        chunk = chunks[i]
        chunk_text = " ".join(w.text for w in chunk)
        chunk_lang = detect_language(chunk_text)

        # Check if this chunk should be emphasized (multi-stack)
        is_emphasis = any(
            ew.lower() in chunk_text.lower() for ew in emphasis_words
        )

        # Decide stacking: look ahead for related chunks
        stacks: list[CaptionLine] = []
        group_words: list[Word] = list(chunk)

        stacks.append(CaptionLine(text=chunk_text, lang=chunk_lang))

        # Try to stack with next chunk(s) if they're close in time
        lines_added = 1
        while (
            lines_added < max_lines
            and i + lines_added < len(chunks)
        ):
            next_chunk = chunks[i + lines_added]
            gap = next_chunk[0].start_ms - group_words[-1].end_ms

            # Stack if gap is small (< 500ms) or this is emphasis content
            if gap < 500 or is_emphasis:
                next_text = " ".join(w.text for w in next_chunk)
                next_lang = detect_language(next_text)
                stacks.append(CaptionLine(text=next_text, lang=next_lang))
                group_words.extend(next_chunk)
                lines_added += 1
            else:
                break

        # Determine timing: start from first word, end at last word + small buffer
        start_ms = group_words[0].start_ms
        end_ms = group_words[-1].end_ms + 100  # 100ms buffer

        # Ensure minimum display duration (500ms)
        if end_ms - start_ms < 500:
            end_ms = start_ms + 500

        groups.append(CaptionGroup(
            start_time_us=start_ms * 1000,
            end_time_us=end_ms * 1000,
            stacks=stacks,
        ))

        i += lines_added

    return groups


def generate_planning_prompt(
    transcript: Transcript,
    style_notes: str = "",
) -> str:
    """Generate a prompt for LLM-assisted caption planning.

    Use this when you want the LLM to make creative decisions about:
    - Which words to emphasize
    - How to group words for dramatic effect
    - When to use 2-stack vs 3-stack layouts
    - Mixed-language formatting decisions

    Returns:
        A system prompt + user message for the LLM to produce a JSON caption plan.
    """
    # Format transcript for the prompt
    utterance_lines = []
    for u in transcript.utterances:
        word_timings = ", ".join(
            f'"{w.text}"@{w.start_ms}ms' for w in u.words if w.text.strip()
        )
        utterance_lines.append(f"[{u.start_ms}ms-{u.end_ms}ms] {u.text}\n  Words: {word_timings}")

    transcript_block = "\n".join(utterance_lines)

    return f"""You are a professional video caption editor. Your task is to plan on-screen text captions for a short-form video.

## Input Transcript (with word-level timestamps)
{transcript_block}

## Language Info
- Primary language: {transcript.language}
- The text mixes Malayalam (മലയാളം) and English
- Malayalam text uses white color, English text uses yellow color

## Stacking Rules
- Each caption moment can have 1, 2, or 3 stacked lines
- Use 1 line for simple phrases
- Use 2-3 lines for emphasis, key points, or dramatic reveals
- Each line should be ≤4 words
- Lines pop in with a stagger delay (4 frames apart)
- Top line appears first, then middle, then bottom

## Language Detection
For each line, set `lang` to:
- `"ml"` — if all text is Malayalam script
- `"en"` — if all text is Latin/English
- `"mixed"` — if the line contains both scripts

## Timing Rules
- `start_time_us` and `end_time_us` are in **microseconds** (multiply ms × 1000)
- Each group should display for at least 500ms
- Don't overlap groups — leave a small gap between them

{f"## Style Notes{chr(10)}{style_notes}" if style_notes else ""}

## Output Format
Return ONLY a JSON array (no markdown fences) of caption groups:
```
[
  {{
    "start_time_us": 0,
    "end_time_us": 2600000,
    "stacks": [
      {{"text": "യു എയിൽ", "lang": "ml"}},
      {{"text": "BUSINESS", "lang": "en"}},
      {{"text": "ചെയ്യുന്നവരാണോ", "lang": "ml"}}
    ]
  }}
]
```

Plan the captions now. Be creative with emphasis and stacking for maximum visual impact."""


def captions_to_json(plan: CaptionPlan) -> list[dict[str, Any]]:
    """Convert a CaptionPlan to the JSON format expected by inject_captions."""
    return [
        {
            "start_time_us": g.start_time_us,
            "end_time_us": g.end_time_us,
            "stacks": [
                {"text": s.text, "lang": s.lang.value}
                for s in g.stacks
            ],
        }
        for g in plan.groups
    ]
