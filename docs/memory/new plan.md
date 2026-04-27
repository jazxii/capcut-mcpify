# Plan: `generate_reel_script` MCP Tool (Malayalam Reel Copywriter Prompt)

## Context

The user wants to expose the "Malayalam Reel Copywriter" prompt (4-step: corrected transcription → reel text-on-screen sequence → automated stacked text with timelines → pro-tips) as a first-class MCP tool. The tool wraps a raw, software-generated Malayalam transcript and returns a structured prompt that the calling Claude chat processes inline — producing output whose Step 3 block is directly compatible with the existing `inject_manual_captions` parser (`[MM:SS.CC - MM:SS.CC] text`).

This mirrors the existing prompt-only pattern in `plan_captions` (mode=`"prompt"`): no Anthropic SDK dep, no API key, no new runtime cost. The chat-side Claude reads the tool result and replies in the required format; the user can then feed Step 3 verbatim into `inject_manual_captions`.

## Approach

Add one new MCP tool: `generate_reel_script`. It accepts the raw transcript (and optionally an audio source path or an existing `Transcript` JSON), assembles the user-supplied prompt template with the transcript embedded, and returns it as a JSON tool result. No LLM call is made by the server.

### Tool signature

```python
@mcp.tool()
def generate_reel_script(
    transcript_text: str,
    audio_source: str | None = None,    # optional: path to audio or .draft project
    transcribe_mode: str = "auto",      # "capcut" | "whisper" | "auto" — only if audio_source given
    format_type: str = "Educational/Informative",  # filled into "([Insert Format Type])"
    reel_goal: str = "",                # optional one-liner for the italicized goal blurb
) -> str
```

Behavior:
1. If `transcript_text` is non-empty → use as-is.
2. Else if `audio_source` is given → call existing `_transcribe_audio()` (`tools/transcribe_audio.py`) with `transcribe_mode`, take `Transcript.full_text`.
3. Else → return `{"error": "Provide transcript_text or audio_source"}`.
4. Render the prompt template (verbatim from the user's spec, including all four steps and the strict output format) with the transcript embedded under `**Here is the content to process:**`.
5. Return `json.dumps({"prompt": <rendered>, "word_count": <int>, "transcript_chars": <int>, "next_step": "Reply to this tool result in the exact format specified; then pass the Step 3 block to inject_manual_captions."})`.

### Files to add / modify

- **Add** `src/capcut_mcp/tools/generate_reel_script.py`
  - Function `generate_reel_script(...)` that builds the prompt string (kept as a module-level constant `REEL_SCRIPT_PROMPT_TEMPLATE` with a single `{transcript}`, `{format_type}`, `{reel_goal}` substitution).
  - Reuses `from capcut_mcp.tools.transcribe_audio import transcribe_audio as _transcribe_audio` for the optional audio path.
- **Modify** `src/capcut_mcp/server.py`
  - Add `from capcut_mcp.tools.generate_reel_script import generate_reel_script as _generate_reel_script`.
  - Register `@mcp.tool()` wrapper following the existing pattern at `server.py:357` (`plan_captions`) — thin wrapper, JSON return, `_error()` on exception.
- **No changes** to `pyproject.toml` (no new deps), `models/`, `parse_manual_captions.py`, or `inject_manual_captions.py`.

### Why prompt-only (not Anthropic SDK)

The user confirmed: "Can the claude chat process those according to the prompt with the mcp server?" — yes, that is exactly the prompt-only flow. The chat-side Claude is the LLM. The server only needs to deliver the assembled prompt as a tool result. This matches the precedent in `plan_captions.py:156–228` (`generate_planning_prompt`) and avoids adding `anthropic` to dependencies / requiring an API key.

### Output contract for the chat-side LLM

The prompt already mandates Step 3 lines in `[MM:SS.CC - MM:SS.CC] text` form. That format matches `_TIME_RE` in `parse_manual_captions.py:11–13` exactly, so the user can copy the Step 3 block straight into `inject_manual_captions(captions_text=...)`. The plan file does **not** need a new parser.

## Critical files

- `src/capcut_mcp/server.py` (register tool, ~line 357 region for placement next to `plan_captions`)
- `src/capcut_mcp/tools/generate_reel_script.py` (new)
- `src/capcut_mcp/tools/transcribe_audio.py` (reused for optional audio path)
- `src/capcut_mcp/tools/parse_manual_captions.py:11–13` (downstream consumer — no edits, just confirming format compatibility)

## Verification

1. **Unit-style smoke test**: from a Python shell, `from capcut_mcp.tools.generate_reel_script import generate_reel_script; print(generate_reel_script(transcript_text="ഇത് ഒരു ടെസ്റ്റ് ആണ്."))` — confirm the returned JSON contains the full 4-step template and the Malayalam text appears under "Here is the content to process:".
2. **MCP integration**: restart the MCP server (`capcut-mcp`); in the Claude chat, call the tool with a real Malayalam transcript; confirm Claude replies in the four required sections and that Step 3 lines match `[MM:SS.CC - MM:SS.CC] …`.
3. **End-to-end**: copy the Step 3 block, close the target CapCut project, call `inject_manual_captions(project_path=..., captions_text=<Step 3 block>, template_name="smooth_pop", dry_run=True)` — confirm it parses without error and reports the expected number of stacked caption groups.
4. **Regression**: run `pytest` to confirm existing tests still pass (the change is additive).