"""Parse user-provided timestamped caption text into a CaptionPlan."""

from __future__ import annotations

import re

from capcut_mcp.models.caption import CaptionGroup, CaptionLine, CaptionPlan, Language
from capcut_mcp.utils.font_router import detect_language


_TIME_RE = re.compile(
    r"\[(\d{2}):(\d{2})\.(\d{2})\s*-\s*(\d{2}):(\d{2})\.(\d{2})\]\s*(.+)"
)

# Matches most emoji Unicode ranges
_EMOJI_RE = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U0001F900-\U0001F9FF"  # supplemental
    "\U0001FA00-\U0001FA6F"  # chess/extended-A
    "\U0001FA70-\U0001FAFF"  # extended-A cont.
    "\U00002702-\U000027B0"  # dingbats
    "\U0000FE00-\U0000FE0F"  # variation selectors
    "\U0000200D"             # ZWJ
    "\U000024C2-\U0001F251"
    "]+",
    flags=re.UNICODE,
)


def _ts_to_us(mm: str, ss: str, cs: str) -> int:
    """Convert MM:SS.CC to microseconds."""
    return (int(mm) * 60 + int(ss)) * 1_000_000 + int(cs) * 10_000


def parse_manual_captions(
    raw_text: str,
    fps: float = 30.0,
    stagger_frames: int = 4,
    template_name: str = "smooth_pop",
) -> CaptionPlan:
    """Parse timestamped caption text into a CaptionPlan.

    Expected format per line:
        [MM:SS.CC - MM:SS.CC] caption text here

    Lines without timestamps (sequence headers, blank) are ignored.

    Overlapping lines are automatically grouped into stacks:
    - If a line starts before the previous line ends, they become
      a multi-line stack (both visible on screen simultaneously).
    - The first line in a stack appears at the bottom, subsequent
      lines stack upward.
    - The group's start time is the earliest start, end time is the
      latest end among the overlapping lines.
    """
    # Step 1: Parse all timestamped lines into raw entries
    raw_entries: list[tuple[int, int, CaptionLine]] = []

    for line in raw_text.strip().splitlines():
        line = line.strip()
        m = _TIME_RE.match(line)
        if not m:
            continue

        start_us = _ts_to_us(m.group(1), m.group(2), m.group(3))
        end_us = _ts_to_us(m.group(4), m.group(5), m.group(6))
        text = m.group(7).strip()
        text = _EMOJI_RE.sub("", text).strip()

        if not text or end_us <= start_us:
            continue

        lang = detect_language(text)
        raw_entries.append((start_us, end_us, CaptionLine(text=text, lang=lang)))

    # Step 2: Group overlapping entries into stacks
    groups: list[CaptionGroup] = []

    i = 0
    while i < len(raw_entries):
        group_start, group_end, first_line = raw_entries[i]
        stacks = [first_line]

        # Look ahead: merge subsequent lines that overlap with the current group
        while i + 1 < len(raw_entries):
            next_start, next_end, next_line = raw_entries[i + 1]
            if next_start < group_end:
                # Overlaps — add to stack
                stacks.append(next_line)
                group_end = max(group_end, next_end)
                i += 1
            else:
                break

        # Cap at 3 stacks (CapCut practical limit)
        if len(stacks) > 3:
            stacks = stacks[:3]

        groups.append(CaptionGroup(
            start_time_us=group_start,
            end_time_us=group_end,
            stacks=stacks,
        ))
        i += 1

    return CaptionPlan(
        groups=groups,
        template_name=template_name,
        stagger_frames=stagger_frames,
        fps=fps,
    )
