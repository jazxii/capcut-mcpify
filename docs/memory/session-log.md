# Session Log

## Session 001 — 2026-04-22
**Focus:** Project initialization and architecture planning

### What Happened
- Defined project mission and architecture
- Chose MCP Python SDK over FastAPI for primary transport (stdio-based, native Copilot/Claude compatibility)
- Identified 5 MCP tools needed: `extract_template`, `inject_captions`, `validate_project`, `diff_projects`, `transcribe_audio`
- Created docs/memory system as project second brain
- Established 5-phase roadmap

### Key Decisions
1. **MCP SDK (stdio) as primary, FastAPI as optional HTTP layer** — ensures GitHub Copilot and Claude Desktop both work out of the box
2. **Automated template diffing** — avoids error-prone manual JSON reverse engineering
3. **Pin-stretch-pin keyframe scaling** — intro/outro animations are fixed duration, only the hold period scales
4. **Unicode-range script detection** for mixed Malayalam/English text routing

### Open Questions
- [ ] What CapCut version are we targeting? (JSON schema may vary between versions)
- [ ] Where does CapCut store `draft_content.json` on this macOS system? (typically `~/Movies/CapCut/User Data/Projects/...`)
- [ ] Do we need to handle CapCut's resource/asset management (fonts must be pre-installed)?
- [ ] What Whisper model size to use? (large-v3 for Malayalam accuracy vs. speed tradeoff)

### Next Session Goals
- Scaffold the MCP server project structure (Phase 2)
- Build the `extract_template` tool using the mapped schema
- Test injecting a single text segment into Project 41

---

## Session 002 — 2026-04-22
**Focus:** Phase 1 reverse engineering of Project 41

### What Happened
- Located real project at `~/Movies/CapCut/User Data/Projects/com.lveditor.draft/41/`
- **Key discovery:** Main file is `draft_info.json`, NOT `draft_content.json`
- Fully mapped: text segment structure, keyframe system, font assets, shadow params, stacking pattern
- Backed up `draft_info.json` to `tests/fixtures/`
- Updated `capcut-json-schema.md` with complete findings

### Key Findings
1. **Time unit:** Microseconds (1s = 1,000,000)
2. **IDs:** UUID v4, uppercase
3. **The "Smooth Pop" easing:** `curveType: "FreeCurveOut"` with `left_control: {x: -494914, y: 0.0208}`
4. **Animation duration:** 666,666μs (20 frames @30fps)
5. **Y-axis slide offset:** ~0.32 normalized units
6. **Font routing confirmed:** Helvetica (`7194715314397909505`) = English/yellow, Malabar (`7617159126262582536`) = Malayalam/white
7. **Rich text:** JSON string nested inside JSON — per-character font/color via `styles[].range`
8. **Stacking:** Separate tracks with overlapping time ranges, ~0.156 Y-spacing
9. **Blur entrance animation** linked via `extra_material_refs` → `material_animations[]`
10. **`-494914` constant** appears in all easing bezier controls — needs further investigation

### Next Session Goals
- Scaffold MCP server with `mcp` Python SDK
- Implement `extract_template` tool using the mapped schema
- Test injecting a single text segment into Project 41

---

## Session 003 — 2026-04-22
**Focus:** Phase 2 (MCP Server Core) + Phase 3 (Transcription & Caption Planning)

### What Happened
- Built complete MCP server with 8 tools using `mcp` Python SDK
- Built Pydantic models: caption.py, keyframe.py, template.py
- Built utilities: json_io.py, font_router.py, keyframe_scaler.py, id_gen.py
- Implemented all 4 core tools: extract_template, inject_captions, validate_project, diff_projects
- Added bonus tools: list_templates, get_project_info
- Tested all against real Project 41 — validate ✅, extract ✅, inject dry-run ✅
- Saved `smooth_pop` template to `templates/smooth_pop.json`
- Built transcribe_audio tool (dual-mode: CapCut extraction + Whisper)
- Built plan_captions tool (auto rule-based + LLM prompt generation)
- Extracted transcript from Project 41: 14 utterances, 54 words
- Auto-planned 9 caption groups with 2-stack layout
- Generated LLM planning prompt (3321 chars) for creative caption decisions
- Fixed FastMCP constructor (no `version` kwarg in current SDK)

### Key Decisions
- **Dual transcription mode**: CapCut's own ASR data is available in `config.subtitle_taskinfo` — use it first (instant), fall back to Whisper
- **Auto + prompt planning**: Rule-based is fast/deterministic; LLM prompt mode gives creative control
- **emphasis_words parameter**: Triggers multi-stack display for key terms

### Next Session Goals
- Phase 4: Template engine refinement + extract more animation styles
- Phase 5: Full end-to-end pipeline test (live injection into Project 41)

---

## Session 004 — 2026-04-22
**Focus:** Phase 4 (Template Engine) + Phase 5 (Integration & Polish)

### What Happened — Phase 4
- Surveyed all 23 text segments for unique animation patterns
- Discovered 3 distinct curve patterns: FreeCurveOut-only, FreeCurveIn+Out, delayed start
- Fixed `CurveType` enum (added `FreeCurveIn`)
- Fixed `ShadowParams.angle` type (int → float, some segments use -70.34°)
- Extracted 3 templates: `smooth_pop`, `ease_both`, `delayed_pop`
- Added `get_template` tool
- Added `apply_template_keyframes()` for cloning any template to new Y positions
- Updated `inject_captions` to use template keyframes when available

### What Happened — Phase 5
- Ran full end-to-end pipeline on fresh Project 41 copy: transcribe → plan → inject → validate
  - Result: 18 segments added across 2 tracks, project valid before AND after
- Added `full_pipeline` one-call convenience tool (11 tools total)
- Wrapped all 11 tools with try/except error handling
- Tested error cases: bad paths, bad JSON, missing templates — all handled gracefully
- Updated README with complete tool list, template table, Claude Desktop config
- Updated roadmap — all 5 phases complete

### Final Tool Count: 11
1. `extract_template` 2. `inject_captions` 3. `validate_project` 4. `diff_projects`
5. `list_templates` 6. `get_template` 7. `get_project_info` 8. `transcribe_audio`
9. `plan_captions` 10. `full_pipeline`

### Key Test Results
| Test | Result |
|------|--------|
| `full_pipeline` live write | ✅ 18 segments, 2 tracks, 36 materials, project valid |
| Bad project path | ✅ Graceful error with message |
| Bad captions JSON | ✅ Graceful error with parse details |
| Missing template | ✅ Error with list of available templates |

### 🎉 Project Complete
All 5 phases done. The MCP server is production-ready for GitHub Copilot and Claude Desktop.
