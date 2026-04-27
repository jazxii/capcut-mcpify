"""Tool: generate_reel_script — Build a Malayalam Reel copywriter prompt.

Returns a fully-assembled prompt that the calling LLM (the Claude chat the
MCP server is attached to) processes inline. The Step 3 output block is
formatted as `[MM:SS.CC - MM:SS.CC] text` and is directly compatible with
`inject_manual_captions`.
"""

from __future__ import annotations

from capcut_mcp.tools.transcribe_audio import (
    transcribe_from_capcut,
    transcribe_with_whisper,
)


REEL_SCRIPT_PROMPT_TEMPLATE = """Act as an expert Malayalam linguist, viral Reel copywriter, and professional video editor. I will provide you with a raw, software-generated Malayalam transcription (and an audio file, if applicable). The raw transcription often contains phonetic spelling errors, incorrect English-to-Malayalam translations, and context errors.

Your task is to analyze the content and generate a highly engaging, automation-ready Reel text sequence using the strict format below.

**Step 1: Corrected Transcription**

Fix all spelling, grammar, phonetic, and contextual errors in the provided Malayalam text. Ensure the language flows naturally and professionally while retaining the exact core message.

**Step 2: Reel Text-on-Screen Sequence (Creative Copywriting)**

Create a summarized, high-impact text-on-screen script. Break it down into logical sequences (e.g., Sequence 1: The Hook, Sequence 2: The Solution, etc.).

* Include a brief, italicized instruction explaining the "vibe" or pacing for the editor for each sequence.

* Shorten the original text into punchy, highly readable sentences.

* Break the script down into highly engaging, logical sequences

* Under each Sequence title, include a brief, italicized instruction explaining the "vibe", pacing, or visual cues for the editor (e.g., *Fast-paced pop-ins. Energetic and questioning tone.*).

* KEEP TEXT SHORT: Each "Text" line must be punchy and strictly between 3 to 8 words maximum.

* TEXT NUMBERING: Reset the numbering for each sequence (i.e., start with "Text 1:" for every new sequence).

* Use English words seamlessly where required to make it catchy (e.g., Important, Information, Salary, Free, Offers).

* Use appropriate emojis at the end of sentences.

**Step 3: Automated Stacked Text Sequence (With Timelines)**

You must derive this section directly from the "Reel Text-on-Screen Sequence" generated in Step 2. Break down each "Text #:" line into smaller text stacks for video editing automation.

STRICT STACKING & TIMESTAMP RULES:
1. Intelligent Division: Divide each "Text #:" line into exactly 2 or 3 smaller stacks (e.g., a 4-word text = 2 words + 2 words. A 5-word text = 2 + 2 + 1). NEVER exceed 3 divisions per text line.
2. Build-up Effect: The stacks must create a "build-up" effect on screen. Therefore, ALL stacks derived from the same "Text #:" line MUST share the EXACT SAME END TIME.
3. Estimate the timestamps based on a natural Malayalam speaking pace (approx. 2-3 words per second).

**Example of Intelligent Timestamp Logic:**

If "Text 1: കമ്പനിയുടെ VAT Filing Free ആയിട്ട് ചെയ്താലോ? 🤩" takes from 00:00.00 to 00:02.00, intelligently divide it into 3 stacks:

* [00:00.00 - 00:02.00] കമ്പനിയുടെ VAT Filing 🏢 (Stack 1 stays till Stack 3 ends)

* [00:00.80 - 00:02.00] Free ആയിട്ട് 🆓 (Stack 2 stays till Stack 3 ends)

* [00:01.40 - 00:02.00] ചെയ്താലോ? 🤩 (Stack 3 ends)

**Step 4: Pro-Tips for Automation Workflow**

Provide 3 actionable tips for the video editor:
1. CapCut Auto-Captions settings.
2. Animation suggestions for the stacking effect.
3. Specific color-coding suggestions for the key English trigger words used in this specific text.

**Use the following exact output format:**

### Corrected Transcription

[Insert corrected Malayalam text paragraph here]

---

### Reel Text-on-Screen Sequence ({format_type})

*{reel_goal_blurb}*

**Sequence 1: [Name of Sequence]**

*[Italicized editor note about vibe/pacing]*

Text 1: [Punchy Text 3-6 words] [Emoji]
Text 2: [Punchy Text 3-6 words] [Emoji]

**Sequence 2: [Name of Sequence]**

*[Italicized editor note about vibe/pacing]*

Text 1: [Punchy Text 3-6 words] [Emoji]
Text 2: [Punchy Text 3-6 words] [Emoji]
Text 3: [Punchy Text 3-6 words] [Emoji]

[Continue for all sequences...]

---

### Automated Stacked Text Sequence (With Timelines)

*Note: The timestamps provided below map the shortened Text-on-Screen to the exact pacing of the audio. The lines are broken down into 2-3 stacks with cumulative timestamps for a fast-paced text build-up effect.*

**Sequence 1: [Name of Sequence]**

* [Start Time - Same End Time] [Text 1 - Stack 1] [Emoji]
* [Start Time - Same End Time] [Text 1 - Stack 2] [Emoji]
* [Start Time - Same End Time] [Text 1 - Stack 3 (if applicable)] [Emoji]
* [Start Time - New End Time] [Text 2 - Stack 1] [Emoji]
* [Start Time - New End Time] [Text 2 - Stack 2] [Emoji]

[Continue for all sequences...]

---

🎬 **Pro-Tips for Automation Workflow:**

* **CapCut Auto-Captions:** [Instructions]
* **Pop-in Animation:** [Instructions]
* **Color coding in bulk:** [Specific highlight instructions]

**Here is the content to process:**

{transcript}
"""


def generate_reel_script(
    transcript_text: str = "",
    audio_source: str | None = None,
    transcribe_mode: str = "auto",
    whisper_model: str = "large-v3",
    language: str | None = None,
    format_type: str = "Educational/Informative",
    reel_goal: str = "",
) -> dict:
    """Build the Malayalam Reel copywriter prompt with the transcript embedded.

    Provide either `transcript_text` directly, or `audio_source` (a CapCut
    project folder or audio file) to have it transcribed first.
    """
    text = (transcript_text or "").strip()

    if not text and audio_source:
        transcript = None
        if transcribe_mode in ("capcut", "auto"):
            try:
                transcript = transcribe_from_capcut(audio_source)
            except (ValueError, FileNotFoundError):
                if transcribe_mode == "capcut":
                    raise
        if transcript is None:
            transcript = transcribe_with_whisper(
                audio_source, model_name=whisper_model, language=language
            )
        text = transcript.full_text.strip()

    if not text:
        raise ValueError("Provide transcript_text or audio_source")

    blurb = reel_goal.strip() or "[Brief explanation of the reel's goal]"
    rendered = REEL_SCRIPT_PROMPT_TEMPLATE.format(
        format_type=format_type,
        reel_goal_blurb=blurb,
        transcript=text,
    )

    return {
        "prompt": rendered,
        "transcript_chars": len(text),
        "word_count": len(text.split()),
        "next_step": (
            "Reply to this tool result in the exact 4-section format. "
            "Then copy the Step 3 block verbatim into inject_manual_captions(captions_text=...)."
        ),
    }
