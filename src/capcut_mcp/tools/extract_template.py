"""Tool: extract_template — Extract animation signature from a CapCut project."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from capcut_mcp.models.keyframe import (
    ControlPoint,
    CurveType,
    KeyframeEntry,
    KeyframeGroup,
    KFPropertyType,
)
from capcut_mcp.models.template import AnimationTemplate, ShadowParams
from capcut_mcp.utils.json_io import read_json


def extract_template(
    project_path: str,
    template_name: str = "extracted",
    track_index: int | None = None,
    segment_index: int = 0,
) -> AnimationTemplate:
    """Extract an animation template from an existing CapCut project.

    Args:
        project_path: Path to CapCut project folder (containing draft_info.json).
        template_name: Name for the extracted template.
        track_index: Specific text track index. If None, uses the first text track.
        segment_index: Segment index within the track.

    Returns:
        AnimationTemplate with all extracted parameters.
    """
    draft_path = Path(project_path) / "draft_info.json"
    data = read_json(draft_path)

    # Find text tracks
    text_tracks = [
        (i, t) for i, t in enumerate(data["tracks"])
        if t.get("type") == "text"
    ]
    if not text_tracks:
        raise ValueError("No text tracks found in project")

    if track_index is not None:
        track = data["tracks"][track_index]
    else:
        _, track = text_tracks[0]

    if segment_index >= len(track["segments"]):
        raise ValueError(f"Segment {segment_index} not found (track has {len(track['segments'])} segments)")

    seg = track["segments"][segment_index]

    # Extract keyframe groups
    kf_groups = _extract_keyframes(seg.get("common_keyframes", []))

    # Extract text material for styling info
    mat_id = seg["material_id"]
    text_mat = _find_material(data, "texts", mat_id)

    # Extract shadow from rich text content
    shadow = _extract_shadow(text_mat)

    # Extract entrance animation if present
    entrance_id = ""
    entrance_name = ""
    entrance_dur = 500_000
    entrance_path = ""
    for ref_id in seg.get("extra_material_refs", []):
        anim_mat = _find_material(data, "material_animations", ref_id)
        if anim_mat and anim_mat.get("animations"):
            a = anim_mat["animations"][0]
            entrance_id = a.get("resource_id", "")
            entrance_name = a.get("name", "")
            entrance_dur = a.get("duration", 500_000)
            entrance_path = a.get("path", "")
            break

    # Calculate animation duration and y_offset from keyframes
    anim_dur = 666_666
    y_offset = 0.32
    for kg in kf_groups:
        if kg.property_type == KFPropertyType.POSITION_Y and len(kg.keyframe_list) >= 2:
            anim_dur = kg.keyframe_list[-1].time_offset
            y_offset = abs(kg.keyframe_list[-1].values[0] - kg.keyframe_list[0].values[0])
            break

    # Calculate Y spacing from adjacent tracks (if stacked text exists)
    y_spacing = _calculate_y_spacing(data, text_tracks)

    return AnimationTemplate(
        name=template_name,
        description=f"Extracted from {Path(project_path).name}, track {track_index}, segment {segment_index}",
        anim_duration_us=anim_dur,
        y_offset=y_offset,
        keyframe_groups=kf_groups,
        entrance_animation_id=entrance_id,
        entrance_animation_name=entrance_name,
        entrance_animation_duration=entrance_dur,
        entrance_animation_path=entrance_path,
        shadow=shadow,
        font_size=text_mat.get("font_size", 22.0) if text_mat else 22.0,
        letter_spacing=text_mat.get("letter_spacing", -0.05) if text_mat else -0.05,
        line_spacing=text_mat.get("line_spacing", 0.02) if text_mat else 0.02,
        line_max_width=text_mat.get("line_max_width", 0.82) if text_mat else 0.82,
        alignment=text_mat.get("alignment", 1) if text_mat else 1,
        y_spacing=y_spacing,
    )


def _extract_keyframes(raw_kfs: list[dict[str, Any]]) -> list[KeyframeGroup]:
    groups = []
    for raw in raw_kfs:
        try:
            prop_type = KFPropertyType(raw["property_type"])
        except ValueError:
            continue  # skip unknown property types

        entries = []
        for k in raw.get("keyframe_list", []):
            entries.append(KeyframeEntry(
                curveType=CurveType(k.get("curveType", "Line")),
                graphID=k.get("graphID", ""),
                id=k.get("id", ""),
                left_control=ControlPoint(**k.get("left_control", {})),
                right_control=ControlPoint(**k.get("right_control", {})),
                string_value=k.get("string_value", ""),
                time_offset=k.get("time_offset", 0),
                values=k.get("values", [0.0]),
            ))

        groups.append(KeyframeGroup(
            id=raw.get("id", ""),
            keyframe_list=entries,
            material_id=raw.get("material_id", ""),
            property_type=prop_type,
        ))

    return groups


def _find_material(data: dict, material_type: str, material_id: str) -> dict | None:
    for mat in data.get("materials", {}).get(material_type, []):
        if mat.get("id") == material_id:
            return mat
    return None


def _extract_shadow(text_mat: dict | None) -> ShadowParams:
    if not text_mat:
        return ShadowParams()
    try:
        content = json.loads(text_mat.get("content", "{}"))
        styles = content.get("styles", [])
        if styles and "shadows" in styles[0] and styles[0]["shadows"]:
            s = styles[0]["shadows"][0]
            return ShadowParams(
                distance=s.get("distance", 10.07),
                angle=s.get("angle", -70),
                alpha=s.get("alpha", 0.31),
                diffuse=s.get("diffuse", 0.0448),
                color=s.get("content", {}).get("solid", {}).get("color", [0, 0, 0]),
            )
    except (json.JSONDecodeError, KeyError, IndexError):
        pass
    return ShadowParams()


def _calculate_y_spacing(data: dict, text_tracks: list[tuple[int, dict]]) -> float:
    """Estimate Y spacing between stacked text lines by comparing overlapping segments."""
    if len(text_tracks) < 2:
        return 0.156  # default

    y_positions: list[float] = []
    for _, track in text_tracks:
        for seg in track.get("segments", []):
            y = seg.get("clip", {}).get("transform", {}).get("y", 0.0)
            y_positions.append(y)

    if len(y_positions) < 2:
        return 0.156

    y_positions.sort()
    spacings = [y_positions[i + 1] - y_positions[i] for i in range(len(y_positions) - 1)]
    # Filter out near-zero spacings (same position) and very large ones (different groups)
    valid = [s for s in spacings if 0.05 < s < 0.5]
    if valid:
        return sum(valid) / len(valid)
    return 0.156
