# Architecture

**Updated:** 2026-04-22

## System Components

```
┌─────────────────────────────────────────────────────┐
│                  AI Orchestrator                     │
│         (GitHub Copilot / Claude Desktop)            │
│                                                      │
│  Connects via MCP protocol to local server           │
└──────────────┬───────────────────────┬──────────────┘
               │                       │
        MCP Tool Calls          MCP Tool Calls
               │                       │
               ▼                       ▼
┌──────────────────────┐  ┌──────────────────────────┐
│  Transcription Tools │  │  CapCut Manipulation     │
│                      │  │  Tools                   │
│  • transcribe_audio  │  │  • extract_template      │
│  • plan_captions     │  │  • inject_captions       │
│                      │  │  • validate_project      │
│                      │  │  • diff_projects         │
└──────────┬───────────┘  └──────────┬───────────────┘
           │                         │
           ▼                         ▼
┌──────────────────────┐  ┌──────────────────────────┐
│  Whisper / ASR       │  │  draft_content.json      │
│  (word-level times)  │  │  (CapCut project file)   │
└──────────────────────┘  └──────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────────────┐
│              Template Memory Store                    │
│         ./templates/*.json                           │
│  Stores extracted animation signatures               │
└──────────────────────────────────────────────────────┘
```

## Design Decisions

### 1. MCP SDK over FastAPI
Use the official `mcp` Python SDK (`pip install mcp`) instead of wrapping FastAPI.
- **Why**: Native compatibility with GitHub Copilot (VS Code MCP support), Claude Desktop, and any MCP client. No HTTP overhead. Stdio transport is simplest.
- FastAPI is only needed if you also want a standalone REST API (optional addition later).

### 2. Validation Layer
Every JSON modification passes through a validation step before writing:
- Structural integrity check (required keys present)
- ID uniqueness check (no duplicate track/segment IDs)
- Timeline consistency (no overlapping segments on same track)
- Backup original file before overwrite

### 3. Template Diffing (Automated Reverse Engineering)
Instead of manually reading JSON:
- Save project **before** adding text → `before.json`
- Add text with desired animation in CapCut UI → `after.json`
- Run `diff_projects` tool → outputs the exact JSON nodes that represent the animation
- This is repeatable for any new animation style

### 4. Font Routing Strategy
```
lang == "ml"    → font_id = Malabar asset ID
lang == "en"    → font_id = Helvetica asset ID
lang == "mixed" → split by script detection (Unicode range),
                   apply inline rich-text style array with
                   per-character-range font mapping
```

### 5. Keyframe Scaling Logic
When applying a template animation to text of different duration:
- **Pin** intro animation (first N frames) — never stretch
- **Pin** outro animation (last M frames) — never stretch
- **Stretch/compress** only the static middle hold duration
- Bezier curves are normalized (0→1) so they scale naturally
