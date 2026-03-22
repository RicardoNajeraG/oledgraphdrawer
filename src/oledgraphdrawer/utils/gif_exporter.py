"""Export animation frames as animated GIF using Pillow."""

from __future__ import annotations

import numpy as np
from PIL import Image

from oledgraphdrawer.models.frame import Frame


def export_gif(
    frames: list[Frame],
    width: int,
    height: int,
    fps: int,
    path: str,
):
    """Export frames as animated GIF.

    Each frame's visible layers are composited, then saved as a 1-bit GIF.
    Raises OSError on write failure.
    """
    if not frames:
        raise ValueError("No hay frames para exportar")

    fps = max(1, fps)
    duration_ms = 1000 // fps
    images: list[Image.Image] = []

    for frame in frames:
        composite = np.zeros((height, width), dtype=np.uint8)
        for layer in frame.layers:
            if layer.visible:
                composite = np.maximum(composite, layer.bitmap)

        img = Image.fromarray(composite * 255, mode="L").convert("1")
        images.append(img)

    images[0].save(
        path,
        save_all=True,
        append_images=images[1:] if len(images) > 1 else [],
        duration=duration_ms,
        loop=0,
    )
