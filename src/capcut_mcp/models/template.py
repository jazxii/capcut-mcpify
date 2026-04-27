"""Pydantic models for animation templates."""

from __future__ import annotations

from pydantic import BaseModel, Field

from capcut_mcp.models.keyframe import KeyframeGroup


class ShadowParams(BaseModel):
    distance: float = 10.0706844329834
    angle: float = -70.0
    alpha: float = 0.310360848903656
    diffuse: float = 0.04482576996088028
    color: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])


class AnimationTemplate(BaseModel):
    """An extracted animation signature that can be applied to new text."""
    name: str
    description: str = ""
    # Timing
    anim_duration_us: int = 666_666
    y_offset: float = 0.32
    # Easing (stored as keyframe groups for the template reference segment)
    keyframe_groups: list[KeyframeGroup] = Field(default_factory=list)
    # Entrance animation preset (optional)
    entrance_animation_id: str = ""
    entrance_animation_name: str = ""
    entrance_animation_duration: int = 500_000
    entrance_animation_path: str = ""
    # Shadow
    shadow: ShadowParams = Field(default_factory=ShadowParams)
    # Text styling
    font_size: float = 22.0
    letter_spacing: float = -0.05
    line_spacing: float = 0.02
    line_max_width: float = 0.82
    alignment: int = 1
    # Stacking
    y_spacing: float = 0.156  # between stacked lines
