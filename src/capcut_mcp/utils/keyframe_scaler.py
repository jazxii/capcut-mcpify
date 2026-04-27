"""Keyframe scaling: pin intro/outro, stretch middle hold duration."""

from __future__ import annotations

from capcut_mcp.models.keyframe import KeyframeGroup, KeyframeEntry


def scale_keyframes(
    template_groups: list[KeyframeGroup],
    template_total_us: int,
    target_total_us: int,
) -> list[KeyframeGroup]:
    """Scale keyframe timing from template duration to target duration.

    Strategy (pin-stretch-pin):
    - Intro keyframes (time_offset from 0 to anim_end) are preserved as-is
    - The static 'hold' period in the middle stretches/compresses
    - Outro keyframes (offset from end) are preserved relative to new end

    For the smooth-pop style, there is no outro — only an intro animation
    followed by a hold. So we just keep the intro keyframes unchanged
    and the hold naturally extends to fill the target duration.
    """
    if template_total_us == target_total_us or template_total_us <= 0:
        return template_groups

    # Find the max animation keyframe offset (end of intro)
    max_anim_offset = 0
    for group in template_groups:
        for kf in group.keyframe_list:
            if kf.time_offset > max_anim_offset:
                max_anim_offset = kf.time_offset

    # If target is shorter than the animation itself, compress proportionally
    if target_total_us < max_anim_offset:
        ratio = target_total_us / max_anim_offset
        scaled = []
        for group in template_groups:
            new_kfs = []
            for kf in group.keyframe_list:
                new_kf = kf.model_copy(
                    update={"time_offset": int(kf.time_offset * ratio)}
                )
                new_kfs.append(new_kf)
            scaled.append(group.model_copy(update={"keyframe_list": new_kfs}))
        return scaled

    # Otherwise, intro stays pinned — hold extends naturally
    # (no keyframe changes needed since CapCut holds the last keyframe value)
    return [g.model_copy(deep=True) for g in template_groups]
