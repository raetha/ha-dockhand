"""Render the integration's brand images from Dockhand's own SVGs.

Home Assistant only reads PNGs from an integration's ``brand/`` folder, so the
SVGs in ``docs/brand/`` are the source and this script makes the PNGs:
``icon`` from the ship alone (the name is unreadable at icon size) and ``logo``
from the full logo, each trimmed to its drawing as Home Assistant's brand
guidelines ask. Needs ``rsvg-convert`` (librsvg) and Pillow.

Usage: python3 scripts/brand.py
"""

from __future__ import annotations

import io
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "brand"
TARGET = ROOT / "custom_components" / "dockhand" / "brand"
# Rendered this much larger than the biggest output, then scaled down, so edges
# are antialiased the same way at every size.
RENDER_WIDTH = 2048


def _render(svg: Path) -> Image.Image:
    png = subprocess.run(
        ["rsvg-convert", "--width", str(RENDER_WIDTH), str(svg)],
        check=True,
        capture_output=True,
    ).stdout
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    return image.crop(image.getbbox())


def _icon(drawing: Image.Image, size: int) -> Image.Image:
    """Fit the drawing in a transparent square, centred."""
    scaled = drawing.copy()
    scaled.thumbnail((size, size), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size))
    canvas.alpha_composite(
        scaled, ((size - scaled.width) // 2, (size - scaled.height) // 2)
    )
    return canvas


def _logo(drawing: Image.Image, longest: int) -> Image.Image:
    scaled = drawing.copy()
    scaled.thumbnail((longest, longest), Image.Resampling.LANCZOS)
    return scaled


def main() -> None:
    """Write icon.png, icon@2x.png, logo.png and logo@2x.png."""
    mark = _render(SOURCE / "mark.svg")
    logo = _render(SOURCE / "logo.svg")
    outputs = {
        "icon.png": _icon(mark, 256),
        "icon@2x.png": _icon(mark, 512),
        "logo.png": _logo(logo, 256),
        "logo@2x.png": _logo(logo, 512),
    }
    for name, image in outputs.items():
        image.save(TARGET / name, optimize=True)
        print(f"{name}: {image.width}x{image.height}")


if __name__ == "__main__":
    main()
