from dataclasses import dataclass
from typing import List, Optional, Tuple

Color = Tuple[int, int, int]


def _clamp(value: float) -> int:
    return max(0, min(255, int(round(value))))


def _scale(color: Color, factor: float) -> Color:
    return tuple(_clamp(channel * factor) for channel in color)


def _mix(color: Color, other: Color, ratio: float) -> Color:
    return tuple(_clamp(channel + (other_channel - channel) * ratio)
                 for channel, other_channel in zip(color, other))


@dataclass(frozen=True)
class Theme:
    name: str
    background_gradient: Tuple[Color, Color]
    bar_gradient: Tuple[Color, Color]
    progress_fill: Color
    progress_bg: Color
    progress_outline: Color
    info_color: Color
    meta_color: Color
    panel_bg: Color
    panel_inner: Color
    accent: Color
    use_cover_palette: bool = False


PRESET_THEMES: List[Theme] = [
    Theme(
        name="Neon Night",
        background_gradient=((23, 5, 41), (5, 2, 11)),
        bar_gradient=((132, 94, 247), (255, 110, 198)),
        progress_fill=(255, 94, 198),
        progress_bg=(20, 11, 38),
        progress_outline=(40, 21, 70),
        info_color=(255, 94, 198),
        meta_color=(184, 146, 248),
        panel_bg=(5, 2, 11),
        panel_inner=(13, 6, 25),
        accent=(255, 94, 198)
    ),
    Theme(
        name="Gruvbox",
        background_gradient=((60, 56, 54), (29, 32, 33)),
        bar_gradient=((215, 153, 33), (204, 36, 29)),
        progress_fill=(250, 189, 47),
        progress_bg=(40, 40, 40),
        progress_outline=(80, 73, 69),
        info_color=(235, 219, 178),
        meta_color=(189, 174, 147),
        panel_bg=(40, 40, 40),
        panel_inner=(50, 48, 47),
        accent=(214, 93, 14)
    ),
    Theme(
        name="Lunar Pink",
        background_gradient=((38, 38, 45), (16, 16, 24)),
        bar_gradient=((121, 224, 226), (230, 33, 175)),
        progress_fill=(230, 33, 175),
        progress_bg=(48, 48, 56),
        progress_outline=(72, 74, 92),
        info_color=(230, 33, 175),
        meta_color=(121, 224, 226),
        panel_bg=(32, 32, 40),
        panel_inner=(44, 44, 56),
        accent=(9, 228, 230)
    ),
    Theme(
        name="Mono Noir",
        background_gradient=((35, 35, 35), (5, 5, 5)),
        bar_gradient=((235, 235, 235), (90, 90, 90)),
        progress_fill=(220, 220, 220),
        progress_bg=(30, 30, 30),
        progress_outline=(70, 70, 70),
        info_color=(240, 240, 240),
        meta_color=(180, 180, 180),
        panel_bg=(12, 12, 12),
        panel_inner=(28, 28, 28),
        accent=(250, 250, 250)
    ),
    Theme(
        name="Sky Pastel",
        background_gradient=((142, 190, 255), (213, 180, 255)),
        bar_gradient=((90, 180, 255), (255, 170, 210)),
        progress_fill=(255, 190, 210),
        progress_bg=(120, 160, 220),
        progress_outline=(80, 120, 190),
        info_color=(30, 70, 120),
        meta_color=(70, 100, 150),
        panel_bg=(225, 235, 255),
        panel_inner=(200, 220, 255),
        accent=(90, 170, 255)
    ),
    Theme(
        name="Cover Glow",
        background_gradient=((30, 30, 30), (8, 8, 8)),
        bar_gradient=((200, 200, 200), (80, 80, 80)),
        progress_fill=(220, 220, 220),
        progress_bg=(25, 25, 25),
        progress_outline=(50, 50, 50),
        info_color=(245, 245, 245),
        meta_color=(200, 200, 200),
        panel_bg=(12, 12, 12),
        panel_inner=(25, 25, 25),
        accent=(255, 255, 255),
        use_cover_palette=True
    ),
]


def build_cover_theme(base_color: Optional[Color]) -> Theme:
    fallback = (140, 90, 200)
    color = base_color if base_color else fallback
    light = _mix(color, (255, 255, 255), 0.45)
    dark = _mix(color, (0, 0, 0), 0.65)
    pastel = _mix(color, (255, 255, 255), 0.25)
    accent = _mix(color, (255, 255, 255), 0.35)
    return Theme(
        name="Cover Glow",
        background_gradient=(light, dark),
        bar_gradient=(accent, color),
        progress_fill=accent,
        progress_bg=_mix(color, (0, 0, 0), 0.75),
        progress_outline=_mix(color, (0, 0, 0), 0.65),
        info_color=accent,
        meta_color=pastel,
        panel_bg=_mix(color, (0, 0, 0), 0.8),
        panel_inner=_mix(color, (0, 0, 0), 0.6),
        accent=accent
    )

__all__ = ["Theme", "PRESET_THEMES", "build_cover_theme"]
