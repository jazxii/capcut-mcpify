# CapCut JSON Schema Reference

**Status:** 🟢 Phase 1 — Reverse-engineered from Project 41
**Source file:** `draft_info.json` (NOT `draft_content.json` as initially assumed)
**Backup:** `tests/fixtures/draft_info_project41_backup.json`

---

## Key Discovery: File is `draft_info.json`

CapCut Desktop (macOS, containerized as `com.lemon.lvoverseas`) stores the main project data in **`draft_info.json`**, not `draft_content.json`. The file is ~683KB for a moderately complex project.

**Project path pattern:**
```
~/Movies/CapCut/User Data/Projects/com.lveditor.draft/{project_number}/draft_info.json
```

---

## Top-Level Structure

```json
{
  "canvas_config": { "height": 1920, "width": 1080, "ratio": "original" },
  "color_space": 0,
  "config": { ... },
  "cover": "...",
  "create_time": 0,
  "duration": 0,
  "fps": 30.0,
  "id": "...",
  "keyframe_graph_list": [],
  "keyframes": { ... },
  "materials": { ... },
  "tracks": [ ... ],
  "version": 0
}
```

---

## Track Structure

| Type | Flag | Meaning |
|------|------|---------|
| `video` | `0` | Main video track |
| `video` | `2` | Overlay / PIP |
| `text` | `0` | Text overlay |
| `audio` | `0` | Audio track |
| `effect` | `0` | Effect track |

**Project 41:** 17 tracks total, 7 text tracks (indices 6–12).

### Segment Structure

```json
{
  "id": "F268544D-...",                 // UUID v4 uppercase
  "material_id": "6B48EF14-...",        // → materials.texts[].id
  "extra_material_refs": ["4AB94DFE-..."], // → material_animations[].id
  "target_timerange": {
    "start": 0,           // microseconds
    "duration": 1783333   // microseconds
  },
  "clip": {
    "alpha": 1.0,
    "flip": { "horizontal": false, "vertical": false },
    "rotation": 0.0,
    "scale": { "x": 1.0, "y": 1.0 },
    "transform": {
      "x": 0.0,
      "y": -0.439        // normalized (-1 to 1, center=0)
    }
  },
  "common_keyframes": [ ... ]
}
```

**Time unit:** Microseconds (1s = 1,000,000)
**Position unit:** Normalized (-1.0 to 1.0). Negative Y = upper half.
**ID format:** UUID v4, uppercase, hyphens

---

## Keyframe System (`common_keyframes`)

| `property_type` | Purpose | Values |
|---|---|---|
| `KFTypePositionX` | Horizontal pos | 0.0 (centered) |
| `KFTypePositionY` | Vertical pos (slide) | -0.76 → -0.44 |
| `KFTypeScaleX` | Scale | 1.0 |
| `KFTypeRotation` | Rotation | 0.0 |
| `KFTypeGlobalAlpha` | Opacity | 0.0 → 1.0 |

### Keyframe Entry

```json
{
  "curveType": "FreeCurveOut",
  "graphID": "",
  "id": "8703B609-...",
  "left_control": { "x": -494914.0, "y": 0.0208 },
  "right_control": { "x": 0.0, "y": 0.0 },
  "string_value": "",
  "time_offset": 666666,
  "values": [-0.439]
}
```

### Curve Types
- `"Line"` — Linear (no easing)
- `"FreeCurveOut"` — Custom bezier ease-out (the smooth slide)

### The "Smooth Pop" Animation Pattern

**KFTypePositionY** (slide up):
- t=0: Y = target - 0.32, curve=Line
- t=666666 (0.667s / 20 frames @30fps): Y = target, curve=FreeCurveOut
  - left_control: { x: -494914, y: 0.0208 } ← THE easing curve

**KFTypeGlobalAlpha** (fade in):
- t=666666: alpha=1.0, curve=Line
  - left_control: { x: -494914, y: -0.05 }

**Animation duration:** 666,666 μs = 0.667s = 20 frames @30fps

---

## Text Material (`materials.texts[]`)

```json
{
  "id": "6B48EF14-...",
  "alignment": 1,
  "is_rich_text": true,
  "font_size": 22.0,
  "letter_spacing": -0.05,
  "line_spacing": 0.02,
  "line_max_width": 0.82,
  "has_shadow": true,
  "global_alpha": 0.0,
  "content": "{\"text\":\"...\",\"styles\":[...]}",
  "fonts": [ ... ]
}
```

### Rich Text Content (JSON string within JSON)

```json
{
  "text": "UAE - യിൽ",
  "styles": [
    {
      "range": [0, 6],
      "size": 22,
      "font": { "id": "7194715314397909505", "path": ".../HelveticaLTPro-BlackCond.ttf" },
      "fill": { "content": { "solid": { "color": [1, 0.862, 0] }, "render_type": "solid" } },
      "shadows": [{
        "distance": 10.07, "angle": -70, "alpha": 0.31, "diffuse": 0.0448,
        "content": { "solid": { "color": [0,0,0] }, "render_type": "solid" },
        "thickness_projection_enable": false
      }],
      "useLetterColor": true
    }
  ]
}
```

---

## Font Assets

### Helvetica (English) — Yellow text
```
title:       HelveticaLTPro-BlackCond
effect_id:   7194715314397909505
resource_id: 7194715314397909505
path:        .../Cache/effect/11588563/.../HelveticaLTPro-BlackCond.ttf
platform:    1
color:       [1, 0.862, 0]  (yellow)
```

### Malabar (Malayalam) — White text
```
title:       FSLMALABAR-Black.ttf
effect_id:   7617159126262582536
resource_id: 7617159126262582536
path:        .../Cache/artistEffect/7617159126262582536/.../font.ttf
platform:    2
color:       [1, 1, 1]  (white)
```

Also: `FSLMALABAR-Bold.ttf` at `~/Library/Containers/com.lemon.lvoverseas/Data/Library/Fonts/`

---

## Material Animation (`materials.material_animations[]`)

```json
{
  "id": "4AB94DFE-...",
  "type": "sticker_animation",
  "animations": [{
    "type": "in",
    "name": "Blur",
    "category_id": "ruchang",
    "category_name": "In",
    "duration": 500000,
    "id": "6923135604519604737",
    "resource_id": "6923135604519604737",
    "material_type": "sticker",
    "start": 0,
    "path": ".../Cache/effect/6923135604519604737/..."
  }]
}
```

Linked via segment's `extra_material_refs`. Custom keyframes layer ON TOP of this preset.

---

## Shadow Parameters (Consistent)

```
distance:  10.07
angle:     -70°
alpha:     0.31 (31%)
diffuse:   0.0448
color:     [0, 0, 0]
```

---

## Stacking Pattern

Stacked text uses **separate tracks** with overlapping time ranges:

| Track | Text | Y Pos | Start (μs) | Duration (μs) |
|-------|------|-------|------------|---------------|
| 11 | "വലിയൊരു\nFINE" | -0.509 | 1,766,666 | 2,950,000 |
| 12 | "കുറിച്ച് പറയാനുണ്ട്!" | -0.665 | 2,766,666 | 1,950,000 |

**Y spacing:** ~0.156 normalized units between stack lines.
**Stagger:** Variable (1s in this example) — likely per creative intent.

---

## Implementation Notes

1. IDs = `uuid.uuid4()`, uppercase, hyphens
2. Time in microseconds
3. Rich text `content` = JSON string inside JSON — double-encode with `json.dumps()`
4. Each text needs: `materials.texts[]` entry + track segment + optionally `material_animations[]`
5. `left_control.x = -494914` appears consistently — CapCut internal easing constant
6. CapCut auto-creates `.bak` file — we should too before modifying

*Reverse-engineered from Project 41 on 2026-04-22.*
