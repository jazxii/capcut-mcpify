# Tech Stack

**Updated:** 2026-04-22

## Core
| Component            | Technology                     | Purpose                          |
|----------------------|--------------------------------|----------------------------------|
| MCP Server           | `mcp` Python SDK (stdio)       | Tool exposure to AI agents       |
| Language             | Python 3.11+                   | JSON manipulation, ASR, glue     |
| Transcription        | OpenAI Whisper (large-v3)      | Word-level timestamps            |
| Agent Clients        | GitHub Copilot, Claude Desktop | AI orchestration                 |

## Python Dependencies (planned)
```
mcp>=1.0
openai-whisper
pydantic>=2.0        # Data validation & JSON schema
deepdiff             # Project diffing
orjson               # Fast JSON read/write for large files
```

## Configuration Files
| File                          | Purpose                              |
|-------------------------------|--------------------------------------|
| `.vscode/mcp.json`           | GitHub Copilot MCP server config     |
| `claude_desktop_config.json` | Claude Desktop MCP server config     |
| `pyproject.toml`             | Python project & dependency config   |
| `templates/*.json`           | Extracted animation templates        |

## Project Structure (planned)
```
capcut-mcpify/
├── docs/
│   └── memory/            ← Second brain (this system)
├── src/
│   └── capcut_mcp/
│       ├── __init__.py
│       ├── server.py      ← MCP server entry point
│       ├── tools/
│       │   ├── extract_template.py
│       │   ├── inject_captions.py
│       │   ├── validate_project.py
│       │   ├── diff_projects.py
│       │   └── transcribe_audio.py
│       ├── models/        ← Pydantic schemas
│       │   ├── caption.py
│       │   ├── template.py
│       │   └── keyframe.py
│       └── utils/
│           ├── json_io.py
│           ├── font_router.py
│           └── keyframe_scaler.py
├── templates/             ← Animation template store
├── tests/
│   └── fixtures/          ← Sample draft_content.json files
├── scripts/
│   └── diff_projects.py   ← Standalone diff utility
├── pyproject.toml
└── README.md
```
