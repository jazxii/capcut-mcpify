# CapCut MCPify

MCP server for programmatic caption injection into CapCut Desktop projects.

## What it does

Manipulates CapCut's `draft_info.json` directly — no UI automation. An AI agent can:

1. **Run the full pipeline** in one call: transcribe → plan → inject → validate
2. **Extract templates** from existing projects (fonts, keyframes, easing curves)
3. **Inject animated captions** with multilingual support (English/Malayalam)
4. **Transcribe audio** via CapCut's built-in ASR data or OpenAI Whisper
5. **Plan captions** with rule-based auto-chunking or LLM prompt generation
6. **Validate** project integrity before and after modifications
7. **Diff** project snapshots to reverse-engineer new animation styles

## Quick Start

```bash
# Install
cd capcut-mcpify
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Run MCP server (stdio)
capcut-mcp
```

### GitHub Copilot (VS Code)

Auto-configured via `.vscode/mcp.json` — just open the workspace and use Copilot agent mode.

### Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "capcut-mcp": {
      "command": "/path/to/capcut-mcpify/.venv/bin/python",
      "args": ["-m", "capcut_mcp.server"],
      "env": { "PYTHONPATH": "/path/to/capcut-mcpify/src" }
    }
  }
}
```

## MCP Tools (11 total)

| Tool | Description |
|------|-------------|
| **`full_pipeline`** | **One-call end-to-end: transcribe → plan → inject → validate** |
| `extract_template` | Extract animation signature from a CapCut project |
| `inject_captions` | Inject animated text layers into a project |
| `validate_project` | Check structural integrity of project JSON |
| `diff_projects` | Compare before/after project snapshots |
| `list_templates` | List saved animation templates |
| `get_template` | Get a specific template's full details |
| `get_project_info` | Get project summary (tracks, text content) |
| `transcribe_audio` | Transcribe audio (CapCut ASR or Whisper) |
| `plan_captions` | Plan caption groups (auto or LLM prompt mode) |

## Animation Templates

| Template | Style | Duration |
|----------|-------|----------|
| `smooth_pop` | Quick snap-up, ease-out stop | 667ms |
| `ease_both` | Smooth start and stop | 600ms |
| `delayed_pop` | 100ms delay, smooth both ends | 750ms |

## Architecture

See [docs/memory/](docs/memory/) for the full project knowledge base.

## Project Structure

```
src/capcut_mcp/
├── server.py              # MCP server (11 tools, stdio transport)
├── models/
│   ├── caption.py         # CaptionPlan, CaptionGroup, CaptionLine
│   ├── keyframe.py        # Keyframes, easing curves, animation generators
│   └── template.py        # AnimationTemplate, ShadowParams
├── tools/
│   ├── extract_template.py
│   ├── inject_captions.py
│   ├── validate_project.py
│   ├── diff_projects.py
│   ├── transcribe_audio.py
│   └── plan_captions.py
└── utils/
    ├── font_router.py     # Language detection → font/color mapping
    ├── id_gen.py          # CapCut-compatible UUID generation
    ├── json_io.py         # Fast JSON I/O with auto-backup
    └── keyframe_scaler.py # Pin-stretch-pin duration scaling
templates/                 # Extracted animation templates
docs/memory/               # Project knowledge base (second brain)
tests/fixtures/            # Backed-up project data for testing
```
    ├── json_io.py     # Fast JSON I/O with backup
    └── keyframe_scaler.py  # Pin-stretch-pin scaling
```
