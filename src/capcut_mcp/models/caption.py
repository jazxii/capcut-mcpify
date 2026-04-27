"""Pydantic models for caption planning and text injection."""

from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class Language(str, Enum):
    EN = "en"
    ML = "ml"
    MIXED = "mixed"


class CaptionLine(BaseModel):
    """A single line within a stacked caption group."""
    text: str
    lang: Language = Language.EN


class CaptionGroup(BaseModel):
    """A timed group of stacked caption lines (1–3 stack)."""
    start_time_us: int  # microseconds
    end_time_us: int    # microseconds
    stacks: list[CaptionLine] = Field(min_length=1, max_length=3)

    @property
    def duration_us(self) -> int:
        return self.end_time_us - self.start_time_us


class CaptionPlan(BaseModel):
    """Complete caption plan for a project."""
    groups: list[CaptionGroup] = Field(default_factory=list)
    template_name: str = "smooth_pop"
    stagger_frames: int = 4  # frames between stacked lines
    fps: float = 30.0

    @property
    def stagger_us(self) -> int:
        """Stagger delay in microseconds."""
        return int((self.stagger_frames / self.fps) * 1_000_000)
