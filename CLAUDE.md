# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

MCP server (Python, stdio transport) that programmatically injects animated captions into CapCut Desktop projects by editing `draft_info.json` directly — no UI automation. Targets multilingual (English/Malayalam) captions with reusable animation templates.

## Commands

```bash
# Install (editable + dev deps)
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pip install -e ".[whisper]"   # optional: enables Whisper transcription

# Run the MCP server (stdio)
capcut-mcp
# or: python -m capcut_mcp.server

# Tests
pytest
pytest tests/path/to/test_file.py::test_name   # single test
```

Python ≥ 3.11 is required. The server is auto-wired for VS Code Copilot via `.vscode/mcp.json`; for Claude Desktop, see `README.md` for the `claude_desktop_config.json` snippet.

**Important runtime constraint:** the target CapCut project must be **closed in the CapCut app** before any tool that writes to `draft_info.json` runs (`inject_captions`, `inject_manual_captions`, `full_pipeline`).

## Architecture

The server exposes ~11 MCP tools from a single `FastMCP` instance in `src/capcut_mcp/server.py`. Each tool is a thin wrapper that:
1. Parses/validates inputs into Pydantic models (`models/`)
2. Delegates to a pure function in `tools/`
3. Returns a JSON string (errors are returned as `{"error": "..."}` JSON, not raised)

### Layered modules
- `models/` — Pydantic types: `CaptionPlan`/`CaptionGroup`/`CaptionLine` (plan IR), `AnimationTemplate`/`ShadowParams` (extracted style), `keyframe.py` (easing curves + animation generators).
- `tools/` — One file per MCP tool. `inject_captions.py` is the write path; `extract_template.py` is the read path; `diff_projects.py` powers reverse-engineering of new animations.
- `utils/` — `json_io.py` (orjson + auto-backup before overwrite), `id_gen.py` (CapCut-compatible UUIDs), `font_router.py` (language → font/color), `keyframe_scaler.py` (pin-stretch-pin duration scaling).
- `templates/` — Saved `AnimationTemplate` JSON files (`smooth_pop`, `ease_both`, `delayed_pop`). `TEMPLATES_DIR` in `server.py` resolves to repo-root `templates/`.

### Key design patterns

**Template diffing for reverse-engineering animations.** To learn a new CapCut animation style: snapshot `draft_info.json`, add the animation in the CapCut UI, snapshot again, run `diff_projects` — output identifies the exact JSON nodes that encode the animation. This is the intended workflow for extending the template library.

**Pin-stretch-pin keyframe scaling** (`utils/keyframe_scaler.py`). When applying a template to text with a different duration, the intro and outro keyframe ranges are pinned (never stretched); only the static middle hold is stretched/compressed. Bezier curves are stored normalized 0→1 so they scale naturally.

**Font routing by language** (`utils/font_router.py`). `lang="en"` → Helvetica asset ID, `lang="ml"` → Malabar asset ID, `lang="mixed"` → script-detected per-character-range rich-text style array (split by Unicode range).

**Validation bracketing.** `full_pipeline` and `inject_manual_captions` validate the project both before and after writing, with `dry_run` available to skip the write. Always go through this validation path when modifying projects rather than writing JSON directly.

**Two captioning entry points:**
- `full_pipeline` — transcribe (CapCut ASR) → auto-plan → inject → validate, in one call.
- `inject_manual_captions` — accepts `[MM:SS.CC - MM:SS.CC] text` lines for user-authored captions; FPS is auto-detected from the project.

### Transcription
`transcribe_audio` has three modes: `capcut` (extract existing CapCut ASR data — instant, no GPU), `whisper` (run OpenAI Whisper locally — requires `[whisper]` extra), `auto` (try CapCut, fall back to Whisper). Prefer `capcut` mode when the project already has captions baked in.

## Further reading
`docs/memory/` contains the project's longer-form knowledge base: `architecture.md`, `capcut-json-schema.md`, `decisions.md`, `roadmap.md`, `tech-stack.md`, `session-log.md`. Consult `capcut-json-schema.md` before editing fields in `draft_info.json` you don't recognize.
