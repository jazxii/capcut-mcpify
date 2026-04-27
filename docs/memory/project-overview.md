# CapCut MCPify — Project Overview

**Created:** 2026-04-22
**Status:** Phase 0 — Planning & Documentation

## Mission
Build an MCP (Model Context Protocol) server that programmatically injects animated, multilingual captions into CapCut Desktop projects by directly manipulating the `draft_content.json` file — no UI automation required.

## Core Insight
CapCut Desktop stores all project data (timeline, text tracks, fonts, keyframes, easing curves) in a local JSON file called `draft_content.json`. By treating this as a headless data layer, an AI agent can read, modify, and write back the file to produce fully animated text overlays.

## Target Workflow
1. User provides: target CapCut project path + audio file + style prompt
2. Agent transcribes audio → plans captions → retrieves animation template → injects into project JSON
3. User opens CapCut — animated captions are on the timeline

## Languages & Fonts
| Language   | Font       | Use Case           |
|------------|------------|--------------------|
| English    | Helvetica  | Primary text       |
| Malayalam  | Malabar    | Regional text      |
| Mixed      | Both       | Inline rich-text   |

## Key Animation Properties
- **Transform**: Slide-up Y-axis (-100 → 0)
- **Opacity**: Fade-in (0% → 100%)
- **Easing**: Quad Ease bezier `[0.25, 0.46, 0.45, 0.94]`
- **Shadow**: Distance 10, Angle -70, Opacity 25%, Blur 23
- **Stagger**: 4-frame delay between stacked lines
