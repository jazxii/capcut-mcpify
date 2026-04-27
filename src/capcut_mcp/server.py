"""CapCut MCP Server — Exposes tools for programmatic CapCut caption injection.

Run with:  capcut-mcp  (after pip install)
Or:        python -m capcut_mcp.server
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from capcut_mcp.models.caption import CaptionGroup, CaptionLine, CaptionPlan, Language
from capcut_mcp.models.template import AnimationTemplate
from capcut_mcp.tools.diff_projects import diff_projects as _diff_projects
from capcut_mcp.tools.extract_template import extract_template as _extract_template
from capcut_mcp.tools.generate_reel_script import generate_reel_script as _generate_reel_script
from capcut_mcp.tools.inject_captions import inject_captions as _inject_captions
from capcut_mcp.tools.plan_captions import (
    captions_to_json,
    generate_planning_prompt,
    plan_captions_auto,
)
from capcut_mcp.tools.transcribe_audio import (
    transcribe_from_capcut,
    transcribe_with_whisper,
)
from capcut_mcp.tools.parse_manual_captions import parse_manual_captions
from capcut_mcp.tools.validate_project import validate_project as _validate_project

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("capcut-mcp")

mcp = FastMCP(
    "CapCut MCP Server",
    instructions="Programmatic caption injection for CapCut Desktop projects. "
    "Manipulates draft_info.json to add animated, multilingual text overlays.",
)


# ─── Templates directory ───
TEMPLATES_DIR = Path(__file__).parent.parent.parent / "templates"


def _error(msg: str) -> str:
    """Return a JSON error string."""
    logger.error(msg)
    return json.dumps({"error": msg})


@mcp.tool()
def extract_template(
    project_path: str,
    template_name: str = "extracted",
    track_index: int | None = None,
    segment_index: int = 0,
    save: bool = True,
) -> str:
    """Extract an animation template (fonts, keyframes, easing, shadow) from a CapCut project.

    Args:
        project_path: Path to CapCut project folder (e.g. ~/Movies/CapCut/.../41)
        template_name: Name for the template (used as filename if saved)
        track_index: Specific text track index. If omitted, uses first text track.
        segment_index: Segment index within the track (default: 0)
        save: Whether to save the template to the templates/ directory

    Returns:
        JSON string of the extracted AnimationTemplate
    """
    try:
        tmpl = _extract_template(
            project_path=project_path,
            template_name=template_name,
            track_index=track_index,
            segment_index=segment_index,
        )

        if save:
            TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
            out_path = TEMPLATES_DIR / f"{template_name}.json"
            out_path.write_text(tmpl.model_dump_json(indent=2), encoding="utf-8")
            logger.info(f"Template saved to {out_path}")

        return tmpl.model_dump_json(indent=2)
    except FileNotFoundError:
        return _error(f"Project not found: {project_path}. Ensure it contains draft_info.json")
    except Exception as e:
        return _error(f"extract_template failed: {e}")


@mcp.tool()
def inject_captions(
    project_path: str,
    captions_json: str,
    template_name: str | None = None,
    base_y: float = -0.50,
    stagger_frames: int = 4,
    dry_run: bool = False,
) -> str:
    """Inject animated captions into a CapCut project's timeline.

    IMPORTANT: Close the project in CapCut before running this tool.

    Args:
        project_path: Path to CapCut project folder
        captions_json: JSON array of caption groups, each with:
            - start_time_us: start time in microseconds
            - end_time_us: end time in microseconds
            - stacks: array of {text, lang} where lang is "en", "ml", or "mixed"
        template_name: Name of saved template to use (from templates/ dir). Omit for defaults.
        base_y: Base Y position for text (-0.5 = center-upper area)
        stagger_frames: Frame delay between stacked lines (default 4)
        dry_run: If true, validate without writing changes

    Returns:
        JSON summary of injected segments and materials
    """
    try:
        raw_groups = json.loads(captions_json)
    except json.JSONDecodeError as e:
        return _error(f"Invalid captions_json: {e}")

    try:
        groups = []
        for g in raw_groups:
            stacks = [
                CaptionLine(text=s["text"], lang=Language(s.get("lang", "en")))
                for s in g["stacks"]
            ]
            groups.append(CaptionGroup(
                start_time_us=g["start_time_us"],
                end_time_us=g["end_time_us"],
                stacks=stacks,
            ))

        plan = CaptionPlan(groups=groups, stagger_frames=stagger_frames)

        template = None
        if template_name:
            tmpl_path = TEMPLATES_DIR / f"{template_name}.json"
            if tmpl_path.exists():
                template = AnimationTemplate.model_validate_json(tmpl_path.read_text())
            else:
                available = [f.stem for f in TEMPLATES_DIR.glob("*.json")]
                return _error(f"Template '{template_name}' not found. Available: {available}")

        result = _inject_captions(
            project_path=project_path,
            caption_plan=plan,
            template=template,
            base_y=base_y,
            dry_run=dry_run,
        )
        return json.dumps(result, indent=2)
    except FileNotFoundError:
        return _error(f"Project not found: {project_path}")
    except Exception as e:
        return _error(f"inject_captions failed: {e}")


@mcp.tool()
def validate_project(project_path: str) -> str:
    """Validate a CapCut project's structural integrity.

    Checks for: missing materials, duplicate IDs, timeline inconsistencies.

    Args:
        project_path: Path to CapCut project folder

    Returns:
        JSON validation report with errors, warnings, and stats
    """
    try:
        result = _validate_project(project_path)
        return json.dumps(result, indent=2)
    except Exception as e:
        return _error(f"validate_project failed: {e}")


@mcp.tool()
def diff_projects(
    before_path: str,
    after_path: str,
    focus: str = "text",
) -> str:
    """Compare two CapCut project JSON files to identify changes.

    Useful for reverse-engineering: save before adding text, add text in CapCut,
    save again, then diff to see exactly what changed.

    Args:
        before_path: Path to the 'before' draft_info.json
        after_path: Path to the 'after' draft_info.json
        focus: "text" (default) to focus on text/animation changes, or "all"

    Returns:
        JSON diff report showing added tracks, segments, and materials
    """
    try:
        result = _diff_projects(before_path, after_path, focus=focus)
        return json.dumps(result, indent=2, default=str)
    except FileNotFoundError as e:
        return _error(f"File not found: {e}")
    except Exception as e:
        return _error(f"diff_projects failed: {e}")


@mcp.tool()
def list_templates() -> str:
    """List all saved animation templates.

    Returns:
        JSON array of template names and descriptions
    """
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    templates = []
    for f in sorted(TEMPLATES_DIR.glob("*.json")):
        try:
            tmpl = AnimationTemplate.model_validate_json(f.read_text())
            templates.append({
                "name": tmpl.name,
                "file": f.name,
                "description": tmpl.description,
                "anim_duration_ms": tmpl.anim_duration_us / 1000,
            })
        except Exception as e:
            templates.append({"name": f.stem, "file": f.name, "error": str(e)})

    return json.dumps(templates, indent=2)


@mcp.tool()
def get_template(template_name: str) -> str:
    """Get a specific animation template by name.

    Args:
        template_name: Template name (e.g. "smooth_pop", "ease_both", "delayed_pop")

    Returns:
        Full JSON template with keyframes, easing, shadow, font settings
    """
    tmpl_path = TEMPLATES_DIR / f"{template_name}.json"
    if not tmpl_path.exists():
        available = [f.stem for f in TEMPLATES_DIR.glob("*.json")]
        return json.dumps({"error": f"Template '{template_name}' not found", "available": available})

    try:
        tmpl = AnimationTemplate.model_validate_json(tmpl_path.read_text())
        return tmpl.model_dump_json(indent=2)
    except Exception as e:
        return _error(f"Failed to load template: {e}")


@mcp.tool()
def get_project_info(project_path: str) -> str:
    """Get a summary of a CapCut project (tracks, segments, text content).

    Args:
        project_path: Path to CapCut project folder

    Returns:
        JSON summary of the project structure
    """
    try:
        from capcut_mcp.utils.json_io import read_json

        draft_path = Path(project_path) / "draft_info.json"
        data = read_json(draft_path)

        info = {
            "canvas": data.get("canvas_config", {}),
            "fps": data.get("fps", 30),
            "duration_us": data.get("duration", 0),
            "tracks": [],
        }

        for i, track in enumerate(data.get("tracks", [])):
            t_info = {
                "index": i,
                "type": track.get("type"),
                "flag": track.get("flag"),
                "segments": len(track.get("segments", [])),
            }

            if track.get("type") == "text":
                t_info["text_content"] = []
                for seg in track.get("segments", []):
                    mat_id = seg.get("material_id", "")
                    for mat in data.get("materials", {}).get("texts", []):
                        if mat.get("id") == mat_id:
                            try:
                                content = json.loads(mat.get("content", "{}"))
                                t_info["text_content"].append({
                                    "text": content.get("text", ""),
                                    "start_us": seg.get("target_timerange", {}).get("start", 0),
                                    "duration_us": seg.get("target_timerange", {}).get("duration", 0),
                                    "y": seg.get("clip", {}).get("transform", {}).get("y", 0),
                                })
                            except json.JSONDecodeError:
                                pass
                            break

            info["tracks"].append(t_info)

        return json.dumps(info, indent=2, ensure_ascii=False)
    except FileNotFoundError:
        return _error(f"Project not found: {project_path}")
    except Exception as e:
        return _error(f"get_project_info failed: {e}")


@mcp.tool()
def transcribe_audio(
    source: str,
    mode: str = "auto",
    model_name: str = "large-v3",
    language: str | None = None,
) -> str:
    """Transcribe audio and get word-level timestamps.

    Supports two modes:
    - "capcut": Extract existing transcription from a CapCut project (instant, no GPU needed)
    - "whisper": Run OpenAI Whisper on an audio file (accurate, needs model download)
    - "auto": Try CapCut extraction first, fall back to Whisper

    Args:
        source: Path to CapCut project folder (for capcut/auto mode) or audio file (for whisper mode)
        mode: "capcut", "whisper", or "auto"
        model_name: Whisper model size (tiny/base/small/medium/large-v3). Only for whisper mode.
        language: Language hint (e.g. "ml" for Malayalam). Auto-detect if omitted.

    Returns:
        JSON transcript with word-level timestamps
    """
    try:
        transcript = None

        if mode in ("capcut", "auto"):
            try:
                transcript = transcribe_from_capcut(source)
            except (ValueError, FileNotFoundError) as e:
                if mode == "capcut":
                    return _error(str(e))

        if transcript is None:
            transcript = transcribe_with_whisper(source, model_name=model_name, language=language)

        return transcript.model_dump_json(indent=2)
    except Exception as e:
        return _error(f"transcribe_audio failed: {e}")


@mcp.tool()
def plan_captions(
    project_path: str,
    mode: str = "auto",
    max_words_per_line: int = 4,
    max_lines_per_group: int = 2,
    stagger_frames: int = 4,
    emphasis_words: str = "",
    style_notes: str = "",
) -> str:
    """Plan caption groups from a project's audio transcript.

    Two modes:
    - "auto": Rule-based automatic planning (fast, deterministic)
    - "prompt": Generate an LLM prompt for creative caption planning
      (copy the prompt and use it with your LLM for custom results)

    Args:
        project_path: Path to CapCut project folder
        mode: "auto" for rule-based planning, "prompt" for LLM prompt generation
        max_words_per_line: Max words per caption line (default 4)
        max_lines_per_group: Max stacked lines per group (1-3, default 2)
        stagger_frames: Frame delay between stacked lines (default 4)
        emphasis_words: Comma-separated words to emphasize with multi-stack (e.g. "HUGE,FINE,WARNING")
        style_notes: Additional style instructions for LLM prompt mode

    Returns:
        JSON caption plan (auto mode) or LLM prompt string (prompt mode)
    """
    try:
        transcript = transcribe_from_capcut(project_path)

        if mode == "prompt":
            prompt = generate_planning_prompt(transcript, style_notes=style_notes)
            return json.dumps({"prompt": prompt, "word_count": len(transcript.all_words)}, indent=2)

        emph = [w.strip() for w in emphasis_words.split(",") if w.strip()] if emphasis_words else []
        plan = plan_captions_auto(
            transcript=transcript,
            max_words_per_line=max_words_per_line,
            max_lines_per_group=max_lines_per_group,
            stagger_frames=stagger_frames,
            emphasis_words=emph,
        )

        result = {
            "groups": captions_to_json(plan),
            "stats": {
                "total_groups": len(plan.groups),
                "total_lines": sum(len(g.stacks) for g in plan.groups),
                "stagger_us": plan.stagger_us,
            },
        }
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as e:
        return _error(f"plan_captions failed: {e}")


@mcp.tool()
def generate_reel_script(
    transcript_text: str = "",
    audio_source: str = "",
    transcribe_mode: str = "auto",
    whisper_model: str = "large-v3",
    language: str = "",
    format_type: str = "Educational/Informative",
    reel_goal: str = "",
) -> str:
    """Build a Malayalam Reel copywriter prompt with the transcript embedded.

    Returns a JSON object whose `prompt` field is the fully-assembled 4-step
    instruction (corrected transcription → reel text-on-screen → automated
    stacked text with [MM:SS.CC - MM:SS.CC] timelines → pro-tips). The
    calling LLM should reply in the exact format specified; the Step 3 block
    can then be passed verbatim to `inject_manual_captions`.

    Args:
        transcript_text: Raw Malayalam transcript. Provide this OR audio_source.
        audio_source: Path to CapCut project folder or audio file (used if
            transcript_text is empty).
        transcribe_mode: "capcut", "whisper", or "auto" (when audio_source is set).
        whisper_model: Whisper model size if falling back to Whisper.
        language: Language hint for Whisper (e.g. "ml").
        format_type: Fills the "([Insert Format Type])" slot in Step 2.
        reel_goal: One-line italicized blurb explaining the reel's goal.
    """
    try:
        result = _generate_reel_script(
            transcript_text=transcript_text,
            audio_source=audio_source or None,
            transcribe_mode=transcribe_mode,
            whisper_model=whisper_model,
            language=language or None,
            format_type=format_type,
            reel_goal=reel_goal,
        )
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as e:
        return _error(f"generate_reel_script failed: {e}")


@mcp.tool()
def inject_manual_captions(
    project_path: str,
    captions_text: str,
    template_name: str = "smooth_pop",
    base_y: float = -0.35,
    stagger_frames: int = 8,
    dry_run: bool = False,
) -> str:
    """Inject user-provided timestamped captions into a CapCut project.

    IMPORTANT: Close the project in CapCut before running.

    The captions_text should contain lines in this format:
        [MM:SS.CC - MM:SS.CC] caption text here

    Sequence headers, blank lines, etc. are ignored automatically.
    Each timestamped line becomes a single caption on screen.

    Args:
        project_path: Path to CapCut project folder
        captions_text: Raw timestamped caption text
        template_name: Animation template (default "smooth_pop")
        base_y: Y position for captions (-0.35 = upper-center)
        stagger_frames: Frame delay for stacked lines (default 8)
        dry_run: If true, validate without writing

    Returns:
        JSON report of the pipeline execution
    """
    report: dict[str, Any] = {"steps": {}, "success": False}

    try:
        # Step 1: Validate original
        v1 = _validate_project(project_path)
        report["steps"]["1_validate_original"] = {
            "valid": v1["valid"],
            "stats": v1["stats"],
        }
        if not v1["valid"]:
            report["error"] = f"Original project invalid: {v1['errors']}"
            return json.dumps(report, indent=2)

        # Step 2: Detect FPS from project
        draft_path = Path(project_path) / "draft_info.json"
        import orjson
        try:
            data = orjson.loads(draft_path.read_bytes())
        except Exception:
            data = json.loads(draft_path.read_text())
        fps = float(data.get("fps", 30.0))
        report["fps"] = fps

        # Step 3: Parse manual captions
        plan = parse_manual_captions(
            raw_text=captions_text,
            fps=fps,
            stagger_frames=stagger_frames,
            template_name=template_name,
        )
        report["steps"]["2_parse"] = {
            "groups": len(plan.groups),
            "total_lines": sum(len(g.stacks) for g in plan.groups),
        }

        if not plan.groups:
            report["error"] = "No valid timestamped lines found in input"
            return json.dumps(report, indent=2)

        # Step 4: Load template
        tmpl_path = TEMPLATES_DIR / f"{template_name}.json"
        template = None
        if tmpl_path.exists():
            template = AnimationTemplate.model_validate_json(tmpl_path.read_text())
            report["steps"]["3_template"] = {"name": template.name, "loaded": True}
        else:
            report["steps"]["3_template"] = {"name": template_name, "loaded": False}

        # Step 5: Inject
        inject_result = _inject_captions(
            project_path=project_path,
            caption_plan=plan,
            template=template,
            base_y=base_y,
            dry_run=dry_run,
        )
        report["steps"]["4_inject"] = inject_result
        report["steps"]["4_inject"]["dry_run"] = dry_run

        # Step 6: Validate modified
        if not dry_run:
            v2 = _validate_project(project_path)
            report["steps"]["5_validate_modified"] = {
                "valid": v2["valid"],
                "stats": v2["stats"],
                "errors": v2["errors"] if not v2["valid"] else [],
            }

        report["success"] = True
        return json.dumps(report, indent=2)

    except Exception as e:
        report["error"] = str(e)
        return json.dumps(report, indent=2)


@mcp.tool()
def full_pipeline(
    project_path: str,
    template_name: str = "smooth_pop",
    base_y: float = -0.50,
    max_words_per_line: int = 3,
    max_lines_per_group: int = 2,
    stagger_frames: int = 4,
    emphasis_words: str = "",
    dry_run: bool = False,
) -> str:
    """Run the complete captioning pipeline in one call: transcribe → plan → inject → validate.

    IMPORTANT: Close the project in CapCut before running this tool.

    Args:
        project_path: Path to CapCut project folder
        template_name: Animation template to use (default "smooth_pop")
        base_y: Base Y position for text (-0.5 = center-upper area)
        max_words_per_line: Max words per caption line (default 3)
        max_lines_per_group: Max stacked lines per group (1-3, default 2)
        stagger_frames: Frame delay between stacked lines (default 4)
        emphasis_words: Comma-separated words to emphasize with multi-stack
        dry_run: If true, validate without writing changes

    Returns:
        JSON report of the full pipeline execution
    """
    report: dict[str, Any] = {"steps": {}, "success": False}

    try:
        # Step 1: Validate original
        v1 = _validate_project(project_path)
        report["steps"]["1_validate_original"] = {
            "valid": v1["valid"],
            "stats": v1["stats"],
        }
        if not v1["valid"]:
            report["error"] = f"Original project invalid: {v1['errors']}"
            return json.dumps(report, indent=2)

        # Step 2: Transcribe
        transcript = transcribe_from_capcut(project_path)
        report["steps"]["2_transcribe"] = {
            "language": transcript.language,
            "utterances": len(transcript.utterances),
            "words": len(transcript.all_words),
        }

        # Step 3: Plan captions
        emph = [w.strip() for w in emphasis_words.split(",") if w.strip()] if emphasis_words else []
        plan = plan_captions_auto(
            transcript=transcript,
            max_words_per_line=max_words_per_line,
            max_lines_per_group=max_lines_per_group,
            stagger_frames=stagger_frames,
            emphasis_words=emph,
        )
        report["steps"]["3_plan"] = {
            "groups": len(plan.groups),
            "total_lines": sum(len(g.stacks) for g in plan.groups),
        }

        # Step 4: Load template
        tmpl_path = TEMPLATES_DIR / f"{template_name}.json"
        template = None
        if tmpl_path.exists():
            template = AnimationTemplate.model_validate_json(tmpl_path.read_text())
            report["steps"]["4_template"] = {"name": template.name, "loaded": True}
        else:
            report["steps"]["4_template"] = {"name": template_name, "loaded": False, "using_defaults": True}

        # Step 5: Inject
        inject_result = _inject_captions(
            project_path=project_path,
            caption_plan=plan,
            template=template,
            base_y=base_y,
            dry_run=dry_run,
        )
        report["steps"]["5_inject"] = inject_result
        report["steps"]["5_inject"]["dry_run"] = dry_run

        # Step 6: Validate modified
        if not dry_run:
            v2 = _validate_project(project_path)
            report["steps"]["6_validate_modified"] = {
                "valid": v2["valid"],
                "stats": v2["stats"],
                "errors": v2["errors"] if not v2["valid"] else [],
            }
        else:
            report["steps"]["6_validate_modified"] = {"skipped": True, "reason": "dry_run"}

        report["success"] = True
        return json.dumps(report, indent=2)

    except Exception as e:
        report["error"] = str(e)
        return json.dumps(report, indent=2)


def main():
    """Entry point for the MCP server."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
