"""Font routing: maps language tags to CapCut font assets.

Font IDs and paths are extracted from Project 41 reverse engineering.
These must match fonts already cached/installed in CapCut on the target machine.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from capcut_mcp.models.caption import Language
from capcut_mcp.models.template import ShadowParams


@dataclass
class FontAsset:
    title: str
    effect_id: str
    resource_id: str
    path: str
    source_platform: int
    color: list[float] = field(default_factory=lambda: [1.0, 1.0, 1.0])


# ── Default font assets (from Project 41) ──

HELVETICA = FontAsset(
    title="HelveticaLTPro-BlackCond",
    effect_id="7194715314397909505",
    resource_id="7194715314397909505",
    path="/Users/nft_sharedservices/Library/Containers/com.lemon.lvoverseas/Data/Movies/CapCut/User Data/Cache/effect/11588563/f6458c8955ca89b93be690d635a994a1/HelveticaLTPro-BlackCond.ttf",
    source_platform=1,
    color=[1.0, 0.86274510622024536, 0.0],  # yellow
)

MALABAR = FontAsset(
    title="FSLMALABAR-Black.ttf",
    effect_id="7617159126262582536",
    resource_id="7617159126262582536",
    path="/Users/nft_sharedservices/Library/Containers/com.lemon.lvoverseas/Data/Movies/CapCut/User Data/Cache/artistEffect/7617159126262582536/aa099c66fb06d8abc43948df3adc3214/font.ttf",
    source_platform=2,
    color=[1.0, 1.0, 1.0],  # white
)

# Malayalam Unicode range: U+0D00–U+0D7F
_ML_PATTERN = re.compile(r"[\u0D00-\u0D7F]")


def detect_language(text: str) -> Language:
    """Detect if text is English, Malayalam, or mixed."""
    has_ml = bool(_ML_PATTERN.search(text))
    # Strip Malayalam chars and whitespace/punctuation to check for Latin
    latin_only = _ML_PATTERN.sub("", text).strip()
    has_en = bool(re.search(r"[a-zA-Z]", latin_only))

    if has_ml and has_en:
        return Language.MIXED
    elif has_ml:
        return Language.ML
    return Language.EN


def get_font_for_language(lang: Language) -> FontAsset:
    """Return primary font asset for a language."""
    if lang == Language.ML:
        return MALABAR
    return HELVETICA


def build_rich_text_content(
    text: str,
    lang: Language,
    font_size: float = 22.0,
    shadow: ShadowParams | None = None,
) -> str:
    """Build the CapCut rich-text `content` JSON string.

    For mixed text, splits into per-script ranges with appropriate fonts.
    Returns a JSON string (to be embedded as a string value in the material).
    """
    if shadow is None:
        shadow = ShadowParams()

    shadow_obj = {
        "thickness_projection_distance": 0,
        "diffuse": shadow.diffuse,
        "angle": shadow.angle,
        "thickness_projection_enable": False,
        "content": {"solid": {"color": shadow.color}, "render_type": "solid"},
        "distance": shadow.distance,
        "thickness_projection_angle": -45,
        "alpha": shadow.alpha,
    }

    if lang == Language.MIXED:
        styles = _build_mixed_styles(text, font_size, shadow_obj)
    else:
        font = get_font_for_language(lang)
        styles = [
            {
                "range": [0, len(text)],
                "size": font_size,
                "font": {"id": font.effect_id, "path": font.path},
                "fill": {
                    "content": {
                        "solid": {"color": font.color},
                        "render_type": "solid",
                    }
                },
                "shadows": [shadow_obj],
                "useLetterColor": True,
            }
        ]

    return json.dumps({"text": text, "styles": styles}, ensure_ascii=False)


def _build_mixed_styles(
    text: str, font_size: float, shadow_obj: dict
) -> list[dict]:
    """Split mixed text into Malayalam and English ranges with correct fonts."""
    styles: list[dict] = []
    i = 0
    while i < len(text):
        # Determine run of same script
        is_ml = bool(_ML_PATTERN.match(text[i]))
        j = i + 1
        while j < len(text):
            char_is_ml = bool(_ML_PATTERN.match(text[j]))
            # Space characters attach to the previous run
            if text[j] in " \t":
                j += 1
                continue
            if char_is_ml != is_ml:
                break
            j += 1

        font = MALABAR if is_ml else HELVETICA
        styles.append(
            {
                "range": [i, j],
                "size": font_size,
                "font": {"id": font.effect_id, "path": font.path},
                "fill": {
                    "content": {
                        "solid": {"color": font.color},
                        "render_type": "solid",
                    }
                },
                "shadows": [shadow_obj],
                "useLetterColor": True,
            }
        )
        i = j

    return styles


def build_fonts_array(*langs: Language) -> list[dict]:
    """Build the `fonts` array for a text material given needed languages."""
    seen: set[str] = set()
    fonts: list[dict] = []
    from capcut_mcp.utils.id_gen import new_id

    for lang in langs:
        if lang == Language.MIXED:
            for asset in (HELVETICA, MALABAR):
                if asset.effect_id not in seen:
                    seen.add(asset.effect_id)
                    fonts.append(_font_entry(asset, new_id()))
        else:
            asset = get_font_for_language(lang)
            if asset.effect_id not in seen:
                seen.add(asset.effect_id)
                fonts.append(_font_entry(asset, new_id()))

    return fonts


def _font_entry(asset: FontAsset, entry_id: str) -> dict:
    return {
        "category_id": "",
        "category_name": "",
        "effect_id": asset.effect_id,
        "file_uri": "",
        "id": entry_id,
        "path": asset.path,
        "request_id": "",
        "resource_id": asset.resource_id,
        "source_platform": asset.source_platform,
        "team_id": "",
        "third_resource_id": "",
        "title": asset.title,
    }
