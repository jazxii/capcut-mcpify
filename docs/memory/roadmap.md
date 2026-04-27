# Development Roadmap

**Updated:** 2026-04-22

## Phase 1: JSON Reverse Engineering ✅ (Complete)
**Goal:** Fully map CapCut's `draft_info.json` schema for text tracks.

- [x] Create a blank CapCut project, export `draft_info.json` as baseline
- [x] Map text segment structure (clip, transform, target_timerange)
- [x] Map keyframe system (common_keyframes, property types, curve types)
- [x] Map font assets (Helvetica = English/yellow, Malabar = Malayalam/white)
- [x] Map shadow parameters (distance, angle, alpha, diffuse)
- [x] Map stacking pattern (separate tracks, Y-spacing, time stagger)
- [x] Map material animations (Blur entrance via extra_material_refs)
- [x] Map rich text content structure (JSON-in-JSON, per-range font/color)
- [x] Document complete schema in `docs/memory/capcut-json-schema.md`
- [x] Backup project JSON to `tests/fixtures/`
- [ ] Build automated diff script (`scripts/diff_projects.py`)

**Deliverable:** Complete JSON schema map ✅ + diff tooling ⬜

## Phase 2: MCP Server Core ✅ (Complete)
**Goal:** Working MCP server with core tools.

- [x] Scaffold MCP server using `mcp` Python SDK
- [x] Implement `extract_template` tool
- [x] Implement `inject_captions` tool
- [x] Implement `validate_project` tool
- [x] Implement `diff_projects` tool
- [x] Add `list_templates` and `get_project_info` bonus tools
- [x] Build Pydantic models (caption, keyframe, template)
- [x] Build utilities (json_io, font_router, keyframe_scaler, id_gen)
- [x] Configure for GitHub Copilot (`.vscode/mcp.json`)
- [x] Test against real Project 41 (validate ✅, extract ✅, inject dry-run ✅)
- [x] Save extracted `smooth_pop` template to `templates/`

**Deliverable:** Functional MCP server ✅

## Phase 3: Transcription & Caption Planning ✅ (Complete)
**Goal:** Audio → timed caption chunks.

- [x] Implement `transcribe_audio` tool (Whisper + CapCut extraction modes)
- [x] Implement `plan_captions` tool (auto rule-based + LLM prompt generation)
- [x] Malayalam/English script detection using Unicode ranges (already in font_router)
- [x] 2-stack / 3-stack decision logic (max_lines_per_group + emphasis_words)
- [x] LLM prompt generator for creative caption planning
- [x] End-to-end test: Project 41 transcript → 9 caption groups with 2-stack layout
- [x] Register new tools in MCP server (total: 8 tools)

**Deliverable:** Audio → structured timed caption payload ✅

## Phase 4: Template Engine & Memory Store ✅ (Complete)
**Goal:** Reusable animation templates.

- [x] Template JSON schema (Pydantic model in `models/template.py`)
- [x] `list_templates` tool (registered in server since Phase 2)
- [x] `get_template` tool (added this phase)
- [x] Extract 3 animation styles from Project 41:
  - `smooth_pop` — FreeCurveOut only, 667ms, slide-up ease-out
  - `ease_both` — FreeCurveIn + FreeCurveOut, 600ms, smooth both ends
  - `delayed_pop` — 100ms delayed start, 750ms total, FreeCurveIn/Out
- [x] Template scaling logic (pin intro/outro, stretch middle) in `keyframe_scaler.py`
- [x] `apply_template_keyframes()` — clone any template's keyframes to new Y position
- [x] `inject_captions` now uses template keyframes when available
- [x] Fixed `CurveType` enum (added `FreeCurveIn`)
- [x] Fixed `ShadowParams.angle` type (int → float)

**Deliverable:** Template library with 3 styles ✅

## Phase 5: Integration & Polish ✅ (Complete)
**Goal:** Full pipeline working end-to-end.

- [x] End-to-end workflow: transcribe → plan → inject → validate (live write test)
- [x] `full_pipeline` one-call tool added (11 tools total)
- [x] Error handling on all tools (try/except, meaningful messages, graceful fallbacks)
- [x] Error-tested: bad paths, bad JSON, missing templates, invalid projects
- [x] Auto-backup before every write (`json_io.py` creates `.bak`)
- [x] Complete README with Copilot + Claude Desktop setup instructions
- [x] Updated docs/memory system with final session log

**Deliverable:** Production-ready system ✅

## 🎉 Project Complete

**Final stats:**
- 11 MCP tools
- 3 animation templates
- 6 Pydantic models
- 4 utility modules
- Tested against real CapCut Project 41
- GitHub Copilot + Claude Desktop ready
