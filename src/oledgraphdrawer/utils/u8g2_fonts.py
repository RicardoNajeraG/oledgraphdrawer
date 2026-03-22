"""Minimal u8g2 font catalog rendered via PIL for bitmap text placement."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

U8G2_FONTS = {
    "u8g2_font_6x10_tf": {"label": "6x10", "size": 10},
    "u8g2_font_7x13_tf": {"label": "7x13", "size": 13},
    "u8g2_font_8x13_tf": {"label": "8x13", "size": 13},
    "u8g2_font_9x15_tf": {"label": "9x15", "size": 15},
    "u8g2_font_10x20_tf": {"label": "10x20", "size": 20},
    "u8g2_font_5x7_tf": {"label": "5x7", "size": 7},
    "u8g2_font_4x6_tf": {"label": "4x6", "size": 6},
}

_MONOSPACE_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "/System/Library/Fonts/Menlo.ttc",
]


def _find_monospace_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in _MONOSPACE_CANDIDATES:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except (IOError, OSError):
                continue
    return ImageFont.load_default()


def get_font_names() -> list[str]:
    return list(U8G2_FONTS.keys())


def render_text_to_bitmap(
    text: str,
    font_name: str,
    max_width: int,
    max_height: int,
) -> np.ndarray:
    """Render text as a 1-bit numpy bitmap (uint8 HxW, values 0 or 1).

    Uses a monospace system font at the approximate size.
    The result is cropped to max_width x max_height.
    """
    info = U8G2_FONTS.get(font_name)
    size = info["size"] if info else 10

    font = _find_monospace_font(size)

    img = Image.new("1", (max_width, max_height), 0)
    draw = ImageDraw.Draw(img)
    draw.text((0, 0), text, fill=1, font=font)

    arr = np.array(img, dtype=np.uint8)
    return arr[:max_height, :max_width]
