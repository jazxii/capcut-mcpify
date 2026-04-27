"""Tool: validate_project — Validate structural integrity of a CapCut project."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from capcut_mcp.utils.json_io import read_json


def validate_project(project_path: str) -> dict[str, Any]:
    """Validate a CapCut project's draft_info.json for structural integrity.

    Checks:
    1. Required top-level keys present
    2. All material IDs referenced by segments exist
    3. No duplicate IDs in materials or segments
    4. Timeline consistency (no negative durations)

    Returns:
        Dict with "valid" bool, "errors" list, and "warnings" list.
    """
    draft_path = Path(project_path) / "draft_info.json"
    result: dict[str, Any] = {"valid": True, "errors": [], "warnings": [], "stats": {}}

    try:
        data = read_json(draft_path)
    except FileNotFoundError:
        return {"valid": False, "errors": [f"File not found: {draft_path}"], "warnings": [], "stats": {}}
    except Exception as e:
        return {"valid": False, "errors": [f"JSON parse error: {e}"], "warnings": [], "stats": {}}

    # 1. Required top-level keys
    required = ["materials", "tracks", "canvas_config"]
    for key in required:
        if key not in data:
            result["errors"].append(f"Missing required key: {key}")
            result["valid"] = False

    if not result["valid"]:
        return result

    # 2. Collect all material IDs
    material_ids: set[str] = set()
    for mat_type, mats in data["materials"].items():
        if isinstance(mats, list):
            for mat in mats:
                if isinstance(mat, dict) and "id" in mat:
                    mid = mat["id"]
                    if mid in material_ids:
                        result["warnings"].append(f"Duplicate material ID: {mid} in {mat_type}")
                    material_ids.add(mid)

    # 3. Check segment references and IDs
    segment_ids: set[str] = set()
    total_segments = 0
    text_segments = 0

    for ti, track in enumerate(data["tracks"]):
        for si, seg in enumerate(track.get("segments", [])):
            total_segments += 1
            seg_id = seg.get("id", "")

            if seg_id in segment_ids:
                result["errors"].append(f"Duplicate segment ID: {seg_id} at track {ti} seg {si}")
                result["valid"] = False
            segment_ids.add(seg_id)

            # Check material reference
            mat_id = seg.get("material_id", "")
            if mat_id and mat_id not in material_ids:
                result["errors"].append(
                    f"Segment {seg_id} references missing material: {mat_id}"
                )
                result["valid"] = False

            # Check extra material refs
            for ref in seg.get("extra_material_refs", []):
                if ref and ref not in material_ids:
                    result["warnings"].append(
                        f"Segment {seg_id} references missing extra material: {ref}"
                    )

            # Timeline check
            tr = seg.get("target_timerange", {})
            if tr.get("duration", 0) <= 0:
                result["warnings"].append(
                    f"Non-positive duration at track {ti} seg {si}: {tr}"
                )
            if tr.get("start", 0) < 0:
                result["errors"].append(
                    f"Negative start time at track {ti} seg {si}: {tr}"
                )
                result["valid"] = False

            if track.get("type") == "text":
                text_segments += 1

    result["stats"] = {
        "tracks": len(data["tracks"]),
        "total_segments": total_segments,
        "text_segments": text_segments,
        "materials": len(material_ids),
    }

    return result
