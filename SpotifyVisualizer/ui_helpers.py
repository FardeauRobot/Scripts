from typing import Tuple

Color = Tuple[int, int, int]


def color_to_hex(color: Color) -> str:
    r, g, b = (max(0, min(255, int(channel))) for channel in color)
    return f'#{r:02x}{g:02x}{b:02x}'


def blend_colors(c1: Color, c2: Color, ratio: float) -> Color:
    ratio = max(0.0, min(1.0, ratio))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * ratio) for i in range(3))


def format_time(ms_value: float) -> str:
    minutes = int(ms_value // 60000)
    seconds = int((ms_value % 60000) // 1000)
    return f"{minutes}:{seconds:02d}"
