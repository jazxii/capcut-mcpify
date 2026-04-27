"""Pydantic models for CapCut keyframe structures."""

from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field

from capcut_mcp.utils.id_gen import new_id


class CurveType(str, Enum):
    LINE = "Line"
    FREE_CURVE_OUT = "FreeCurveOut"
    FREE_CURVE_IN = "FreeCurveIn"


class KFPropertyType(str, Enum):
    POSITION_X = "KFTypePositionX"
    POSITION_Y = "KFTypePositionY"
    SCALE_X = "KFTypeScaleX"
    ROTATION = "KFTypeRotation"
    GLOBAL_ALPHA = "KFTypeGlobalAlpha"


class ControlPoint(BaseModel):
    x: float = 0.0
    y: float = 0.0


class KeyframeEntry(BaseModel):
    curveType: CurveType = CurveType.LINE
    graphID: str = ""
    id: str = Field(default_factory=new_id)
    left_control: ControlPoint = Field(default_factory=ControlPoint)
    right_control: ControlPoint = Field(default_factory=ControlPoint)
    string_value: str = ""
    time_offset: int = 0  # microseconds
    values: list[float] = Field(default_factory=lambda: [0.0])


class KeyframeGroup(BaseModel):
    id: str = Field(default_factory=new_id)
    keyframe_list: list[KeyframeEntry] = Field(default_factory=list)
    material_id: str = ""
    property_type: KFPropertyType


# ── Pre-built easing constants from Project 41 reverse engineering ──

CAPCUT_EASING_X = -494914.0  # internal constant for bezier control x


def smooth_pop_keyframes(
    target_y: float,
    y_offset: float = 0.32,
    anim_duration_us: int = 666_666,
) -> list[KeyframeGroup]:
    """Generate the 'smooth pop' animation keyframes (slide-up + fade-in).

    Args:
        target_y: Final Y position (normalized, e.g. -0.44).
        y_offset: How far below to start the slide (default 0.32).
        anim_duration_us: Animation duration in microseconds (default 666666 = 20 frames @30fps).

    Returns:
        List of KeyframeGroup objects ready to be serialized into common_keyframes.
    """
    return [
        # ── Position X (static) ──
        KeyframeGroup(
            property_type=KFPropertyType.POSITION_X,
            keyframe_list=[
                KeyframeEntry(time_offset=0, values=[0.0]),
                KeyframeEntry(time_offset=anim_duration_us, values=[0.0]),
            ],
        ),
        # ── Position Y (slide up) ──
        KeyframeGroup(
            property_type=KFPropertyType.POSITION_Y,
            keyframe_list=[
                KeyframeEntry(
                    time_offset=0,
                    values=[target_y - y_offset],
                    curveType=CurveType.LINE,
                ),
                KeyframeEntry(
                    time_offset=anim_duration_us,
                    values=[target_y],
                    curveType=CurveType.FREE_CURVE_OUT,
                    left_control=ControlPoint(x=CAPCUT_EASING_X, y=0.020839443742098715),
                ),
            ],
        ),
        # ── Scale X (static) ──
        KeyframeGroup(
            property_type=KFPropertyType.SCALE_X,
            keyframe_list=[
                KeyframeEntry(time_offset=anim_duration_us, values=[1.0]),
            ],
        ),
        # ── Rotation (static) ──
        KeyframeGroup(
            property_type=KFPropertyType.ROTATION,
            keyframe_list=[
                KeyframeEntry(time_offset=anim_duration_us, values=[0.0]),
            ],
        ),
        # ── Alpha (fade in) ──
        KeyframeGroup(
            property_type=KFPropertyType.GLOBAL_ALPHA,
            keyframe_list=[
                KeyframeEntry(
                    time_offset=anim_duration_us,
                    values=[1.0],
                    curveType=CurveType.LINE,
                    left_control=ControlPoint(x=CAPCUT_EASING_X, y=-0.05),
                ),
            ],
        ),
    ]


def apply_template_keyframes(
    template_groups: list[KeyframeGroup],
    target_y: float,
) -> list[KeyframeGroup]:
    """Clone a template's keyframe groups, adjusting Y positions to target_y.

    This is used when applying an extracted template (e.g. ease_both, delayed_pop)
    to a new text layer. It recalculates the Y values while preserving all
    curve types, easing controls, and timing.
    """
    from capcut_mcp.utils.id_gen import new_id

    result = []
    for group in template_groups:
        new_kfs = []
        for kf in group.keyframe_list:
            new_kf = kf.model_copy(deep=True, update={"id": new_id()})
            new_kfs.append(new_kf)

        new_group = group.model_copy(deep=True, update={
            "id": new_id(),
            "keyframe_list": new_kfs,
        })

        # For PositionY: remap values relative to target_y
        if group.property_type == KFPropertyType.POSITION_Y and len(new_group.keyframe_list) >= 2:
            # Last keyframe is the final resting position
            orig_final = group.keyframe_list[-1].values[0]
            orig_start = group.keyframe_list[0].values[0]
            y_offset = abs(orig_final - orig_start)

            new_group.keyframe_list[0].values = [target_y - y_offset]
            new_group.keyframe_list[-1].values = [target_y]

        result.append(new_group)

    return result
