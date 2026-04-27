# Decision Log

Records architectural and technical decisions with rationale.

---

### DEC-001: MCP SDK over FastAPI for primary server
**Date:** 2026-04-22
**Status:** Accepted

**Context:** Need the server accessible from both GitHub Copilot (VS Code) and Claude Desktop.

**Decision:** Use the official `mcp` Python SDK with stdio transport as the primary interface. Optionally add FastAPI later for REST access.

**Rationale:**
- GitHub Copilot in VS Code supports MCP servers via stdio (configured in `.vscode/mcp.json`)
- Claude Desktop supports MCP servers via stdio (configured in `claude_desktop_config.json`)
- No need to manage HTTP ports, CORS, or process lifecycle
- FastAPI can be added as a secondary transport if needed for web UIs or other clients

---

### DEC-002: Automated diff-based reverse engineering
**Date:** 2026-04-22
**Status:** Accepted

**Context:** Manually reading CapCut's JSON is error-prone and tedious.

**Decision:** Build a `diff_projects` tool that compares before/after snapshots.

**Rationale:**
- Precise — shows exactly what CapCut changed
- Repeatable for any new animation style
- Can be run as an MCP tool by the agent itself

---

### DEC-003: Pin-Stretch-Pin keyframe scaling
**Date:** 2026-04-22
**Status:** Accepted

**Context:** Template animations are authored at a fixed duration but must apply to text of varying lengths.

**Decision:** Divide each animation timeline into three zones:
1. **Intro** (pinned) — first N frames, never scaled
2. **Hold** (stretchable) — middle section, scales to fill remaining duration
3. **Outro** (pinned) — last M frames, never scaled

**Rationale:**
- Preserves the feel of the original animation
- Bezier curves in intro/outro are normalized (0→1) so they don't need recalculation
- Only the hold duration changes, which has no keyframe interpolation
