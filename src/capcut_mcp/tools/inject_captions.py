"""Tool: inject_captions — Inject animated text layers into a CapCut project."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from capcut_mcp.models.caption import CaptionGroup, CaptionLine, CaptionPlan, Language
from capcut_mcp.models.keyframe import apply_template_keyframes, smooth_pop_keyframes
from capcut_mcp.models.template import AnimationTemplate, ShadowParams
from capcut_mcp.utils.font_router import (
    build_fonts_array,
    build_rich_text_content,
    detect_language,
    get_font_for_language,
)
from capcut_mcp.utils.id_gen import new_id
from capcut_mcp.utils.json_io import read_json, write_json
from capcut_mcp.utils.keyframe_scaler import scale_keyframes


def inject_captions(
    project_path: str,
    caption_plan: CaptionPlan,
    template: AnimationTemplate | None = None,
    base_y: float = -0.50,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Inject caption text layers into a CapCut project's draft_info.json.

    Args:
        project_path: Path to CapCut project folder.
        caption_plan: The planned captions with timing and stacks.
        template: Animation template to apply. Uses smooth_pop defaults if None.
        base_y: Base Y position for single-line or center of stack.
        dry_run: If True, return the modified data without writing to disk.

    Returns:
        Summary dict with counts of injected segments, tracks, and materials.
    """
    draft_path = Path(project_path) / "draft_info.json"
    data = read_json(draft_path)

    if template is None:
        template = AnimationTemplate(name="smooth_pop_default")

    stats = {"segments_added": 0, "tracks_added": 0, "materials_added": 0}

    # Determine how many new text tracks we need (max stack depth across all groups)
    max_stacks = max((len(g.stacks) for g in caption_plan.groups), default=1)

    # Create new text tracks (one per stack layer)
    new_tracks: list[dict[str, Any]] = []
    for _ in range(max_stacks):
        track = _new_track()
        new_tracks.append(track)
        stats["tracks_added"] += 1

    # Process each caption group
    for group in caption_plan.groups:
        stack_count = len(group.stacks)
        stagger_us = caption_plan.stagger_us

        for layer_idx, line in enumerate(group.stacks):
            # Calculate Y position for this layer in the stack
            y_pos = _calculate_stack_y(
                base_y=base_y,
                layer_index=layer_idx,
                total_layers=stack_count,
                y_spacing=template.y_spacing,
            )

            # Calculate staggered start time
            stagger_offset = layer_idx * stagger_us
            line_start = group.start_time_us + stagger_offset
            line_duration = group.duration_us - stagger_offset

            if line_duration <= 0:
                continue

            # Build text material
            lang = line.lang if line.lang != Language.MIXED else detect_language(line.text)
            text_material = _build_text_material(
                text=line.text,
                lang=lang,
                template=template,
            )
            data["materials"]["texts"].append(text_material)
            stats["materials_added"] += 1

            # Build entrance animation material (if template has one)
            anim_material_id = None
            if template.entrance_animation_id:
                anim_material = _build_animation_material(template)
                data["materials"]["material_animations"].append(anim_material)
                anim_material_id = anim_material["id"]
                stats["materials_added"] += 1

            # Build keyframes — use template keyframes if available, else smooth_pop
            if template.keyframe_groups:
                kf_groups = apply_template_keyframes(template.keyframe_groups, target_y=y_pos)
            else:
                kf_groups = smooth_pop_keyframes(
                    target_y=y_pos,
                    y_offset=template.y_offset,
                    anim_duration_us=template.anim_duration_us,
                )
            # Scale if needed
            kf_groups = scale_keyframes(
                kf_groups,
                template_total_us=template.anim_duration_us,
                target_total_us=min(line_duration, template.anim_duration_us),
            )

            # Build segment
            segment = _build_segment(
                material_id=text_material["id"],
                start_us=line_start,
                duration_us=line_duration,
                y_pos=y_pos,
                keyframe_groups=kf_groups,
                anim_material_id=anim_material_id,
            )

            new_tracks[layer_idx]["segments"].append(segment)
            stats["segments_added"] += 1

    # Insert new tracks into the project data
    # Find insertion point: after the last existing text track
    insert_idx = len(data["tracks"])
    for i, t in enumerate(data["tracks"]):
        if t.get("type") == "text":
            insert_idx = i + 1
    for i in range(len(data["tracks"]) - 1, -1, -1):
        if data["tracks"][i].get("type") == "text":
            insert_idx = i + 1
            break

    for track in new_tracks:
        if track["segments"]:  # only add tracks that have segments
            data["tracks"].insert(insert_idx, track)
            insert_idx += 1

    if not dry_run:
        write_json(draft_path, data)

    return stats


def _new_track() -> dict[str, Any]:
    return {
        "attribute": 0,
        "flag": 0,
        "id": new_id(),
        "is_default_name": True,
        "name": "",
        "segments": [],
        "type": "text",
    }


def _calculate_stack_y(
    base_y: float,
    layer_index: int,
    total_layers: int,
    y_spacing: float,
) -> float:
    """Calculate Y position for a layer in a vertical stack.

    Stack is centered around base_y. Layer 0 = bottom, last = top.
    Remember: more negative Y = higher on screen in CapCut.
    """
    if total_layers == 1:
        return base_y

    # Center the stack around base_y
    total_height = (total_layers - 1) * y_spacing
    # Bottom of stack = most positive Y (lowest on screen)
    bottom_y = base_y + (total_height / 2)
    # Layer 0 is at bottom, layer N-1 is at top
    return bottom_y - (layer_index * y_spacing)


def _build_text_material(
    text: str,
    lang: Language,
    template: AnimationTemplate,
) -> dict[str, Any]:
    """Build a complete text material entry for materials.texts[]."""
    mat_id = new_id()
    font = get_font_for_language(lang)
    content_str = build_rich_text_content(
        text=text,
        lang=lang,
        font_size=template.font_size,
        shadow=template.shadow,
    )
    fonts = build_fonts_array(lang)

    return {
        "add_type": 0,
        "alignment": template.alignment,
        "background_alpha": 1.0,
        "background_color": "",
        "background_fill": "",
        "background_height": 0.14,
        "background_horizontal_offset": 0.0,
        "background_round_radius": 0.0,
        "background_style": 0,
        "background_vertical_offset": 0.0,
        "background_width": 0.14,
        "base_content": "",
        "bold_width": 0.0,
        "border_alpha": 1.0,
        "border_color": "",
        "border_mode": 0,
        "border_width": 0.08,
        "caption_template_info": {
            "category_id": "", "category_name": "", "effect_id": "",
            "is_new": False, "path": "", "request_id": "",
            "resource_id": "", "resource_name": "", "source_platform": 0,
            "third_resource_id": "",
        },
        "check_flag": 39,
        "combo_info": {"text_templates": []},
        "content": content_str,
        "current_words": {"end_time": [], "start_time": [], "text": []},
        "cutoff_postfix": "",
        "enable_path_typesetting": False,
        "fixed_height": -1.0,
        "fixed_width": -1.0,
        "font_category_id": "",
        "font_category_name": "",
        "font_id": "",
        "font_name": "",
        "font_path": font.path,
        "font_resource_id": font.resource_id,
        "font_size": template.font_size,
        "font_source_platform": font.source_platform,
        "font_team_id": "",
        "font_third_resource_id": "",
        "font_title": "none",
        "font_url": "",
        "fonts": fonts,
        "force_apply_line_max_width": False,
        "global_alpha": 0.0,
        "group_id": "",
        "has_shadow": True,
        "id": mat_id,
        "initial_scale": 1.0,
        "inner_padding": -1.0,
        "is_batch_replace": False,
        "is_lyric_effect": False,
        "is_rich_text": True,
        "is_words_linear": False,
        "italic_degree": 0,
        "ktv_color": "",
        "language": "",
        "layer_weight": 1,
        "letter_spacing": template.letter_spacing,
        "line_feed": 1,
        "line_max_width": template.line_max_width,
        "line_spacing": template.line_spacing,
        "lyric_group_id": "",
        "lyrics_template": {
            "category_id": "", "category_name": "", "effect_id": "",
            "panel": "", "path": "", "request_id": "",
            "resource_id": "", "resource_name": "",
        },
        "multi_language_current": "none",
        "name": "",
        "offset_on_path": 0.0,
        "oneline_cutoff": False,
        "operation_type": 0,
        "original_size": [],
        "preset_category": "",
        "preset_category_id": "",
        "preset_has_set_alignment": False,
        "preset_id": "",
        "preset_index": 0,
        "preset_name": "",
        "recognize_type": 0,
        "relevance_segment": [],
        "shadow_alpha": template.shadow.alpha,
        "shadow_angle": template.shadow.angle,
        "shadow_color": "",
        "shadow_distance": template.shadow.distance,
        "shadow_point": {"x": 0.0, "y": 0.0},
        "shadow_smoothing": template.shadow.diffuse,
        "shape_clip_x": False,
        "shape_clip_y": False,
        "style_name": "",
        "sub_type": 0,
        "subtitle_keywords": None,
        "text_alpha": 1.0,
        "text_color": "",
        "text_curve": None,
        "text_preset_resource_id": "",
        "text_size": template.font_size,
        "text_to_audio_ids": [],
        "tts_auto_update": False,
        "type": "text",
        "typesetting": 0,
        "underline": False,
        "underline_offset": 0.22,
        "underline_width": 0.05,
        "use_effect_default_color": True,
        "words": {"end_time": [], "start_time": [], "text": []},
    }


def _build_animation_material(template: AnimationTemplate) -> dict[str, Any]:
    """Build a material_animations entry for the entrance animation."""
    return {
        "id": new_id(),
        "type": "sticker_animation",
        "multi_language_current": "none",
        "animations": [
            {
                "anim_adjust_params": None,
                "category_id": "ruchang",
                "category_name": "In",
                "duration": template.entrance_animation_duration,
                "id": template.entrance_animation_id,
                "material_type": "sticker",
                "name": template.entrance_animation_name,
                "panel": "",
                "path": template.entrance_animation_path,
                "platform": "all",
                "request_id": "",
                "resource_id": template.entrance_animation_id,
                "source_platform": 1,
                "start": 0,
                "third_resource_id": template.entrance_animation_id,
                "type": "in",
            }
        ],
    }


def _build_segment(
    material_id: str,
    start_us: int,
    duration_us: int,
    y_pos: float,
    keyframe_groups: list,
    anim_material_id: str | None = None,
) -> dict[str, Any]:
    """Build a complete track segment for a text layer."""
    seg = {
        "caption_info": None,
        "cartoon": False,
        "clip": {
            "alpha": 1.0,
            "flip": {"horizontal": False, "vertical": False},
            "rotation": 0.0,
            "scale": {"x": 1.0, "y": 1.0},
            "transform": {"x": 0.0, "y": y_pos},
        },
        "color_correct_alg_result": "",
        "common_keyframes": [
            kg.model_dump() for kg in keyframe_groups
        ],
        "desc": "",
        "enable_adjust": True,
        "enable_color_correct_adjust": False,
        "enable_color_curves": True,
        "enable_color_match_adjust": False,
        "enable_color_wheels": True,
        "enable_lut": True,
        "enable_smart_color_adjust": False,
        "extra_material_refs": [anim_material_id] if anim_material_id else [],
        "group_id": "",
        "hdr_settings": {"environment": 1, "gallery_tone_mapping": 0},
        "id": new_id(),
        "intensifies_audio": False,
        "is_placeholder": False,
        "is_tone_modify": False,
        "keyframe_refs": [],
        "last_nonzero_volume": 1.0,
        "material_id": material_id,
        "render_index": 0,
        "responsive_layout": {
            "enable": False,
            "horizontal_pos_layout": 0,
            "size_layout": 0,
            "target_follow": "",
            "vertical_pos_layout": 0,
        },
        "reverse": False,
        "source_timerange": None,
        "speed": 1.0,
        "target_timerange": {
            "duration": duration_us,
            "start": start_us,
        },
        "template_id": "",
        "template_scene": "default",
        "track_attribute": 0,
        "track_render_index": 0,
        "uniform_scale": {"on": True, "value": 1.0},
        "visible": True,
        "volume": 1.0,
    }

    return seg
