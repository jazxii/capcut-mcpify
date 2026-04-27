"""Tool: diff_projects — Compare two CapCut project snapshots."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from capcut_mcp.utils.json_io import read_json


def diff_projects(
    before_path: str,
    after_path: str,
    focus: str = "text",
) -> dict[str, Any]:
    """Diff two draft_info.json files to identify changes.

    Args:
        before_path: Path to the 'before' JSON file.
        after_path: Path to the 'after' JSON file.
        focus: What to focus on — "text", "all", or "tracks".

    Returns:
        Dict with added/removed/changed items.
    """
    before = read_json(before_path)
    after = read_json(after_path)

    result: dict[str, Any] = {
        "tracks_added": [],
        "tracks_removed": [],
        "segments_added": [],
        "materials_added": {},
        "materials_removed": {},
        "summary": "",
    }

    # Compare tracks
    before_track_ids = {t.get("id", f"idx_{i}"): t for i, t in enumerate(before.get("tracks", []))}
    after_track_ids = {t.get("id", f"idx_{i}"): t for i, t in enumerate(after.get("tracks", []))}

    for tid in after_track_ids:
        if tid not in before_track_ids:
            t = after_track_ids[tid]
            result["tracks_added"].append({
                "id": tid,
                "type": t.get("type"),
                "segments": len(t.get("segments", [])),
            })

    for tid in before_track_ids:
        if tid not in after_track_ids:
            result["tracks_removed"].append(tid)

    # Compare segments within matching tracks
    for tid in after_track_ids:
        if tid in before_track_ids:
            before_segs = {s.get("id"): s for s in before_track_ids[tid].get("segments", [])}
            after_segs = {s.get("id"): s for s in after_track_ids[tid].get("segments", [])}

            for sid in after_segs:
                if sid not in before_segs:
                    seg = after_segs[sid]
                    result["segments_added"].append({
                        "track_id": tid,
                        "segment_id": sid,
                        "material_id": seg.get("material_id"),
                        "timerange": seg.get("target_timerange"),
                        "y_pos": seg.get("clip", {}).get("transform", {}).get("y"),
                    })

    # Compare materials (focus on text-related)
    material_types = ["texts", "material_animations"] if focus == "text" else list(
        set(list(before.get("materials", {}).keys()) + list(after.get("materials", {}).keys()))
    )

    for mat_type in material_types:
        before_mats = {m.get("id"): m for m in before.get("materials", {}).get(mat_type, []) if isinstance(m, dict)}
        after_mats = {m.get("id"): m for m in after.get("materials", {}).get(mat_type, []) if isinstance(m, dict)}

        added = [after_mats[mid] for mid in after_mats if mid not in before_mats]
        removed = [mid for mid in before_mats if mid not in after_mats]

        if added:
            result["materials_added"][mat_type] = added
        if removed:
            result["materials_removed"][mat_type] = removed

    # Summary
    n_tracks = len(result["tracks_added"])
    n_segs = len(result["segments_added"])
    n_mats = sum(len(v) for v in result["materials_added"].values())
    result["summary"] = f"Added {n_tracks} tracks, {n_segs} segments, {n_mats} materials"

    return result
