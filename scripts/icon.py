"""Trace docs/brand/icon.svg into the dockhand:logo icon.

Renders the drawing black on white, traces it with potrace into one path,
fits it to 22 units centred on Material Design's 24 by 24 grid, and writes
it to docs/brand/icon-24.svg and the integration's icon set
(custom_components/dockhand/static/dockhand-icons.js).

Needs rsvg-convert, Pillow, numpy and potracer (pip install potracer).
"""

import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import potrace
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "brand" / "icon.svg"
PREVIEW = ROOT / "docs" / "brand" / "icon-24.svg"
ICON_SET = ROOT / "custom_components" / "dockhand" / "static" / "dockhand-icons.js"


def trace(png: Path) -> str:
    ink = np.array(Image.open(png).convert("L")) < 128
    # potracer fills the False side of the bitmap, so the ink goes in inverted.
    curves = potrace.Bitmap(~ink).trace(
        turdsize=20, alphamax=1.0, opticurve=True, opttolerance=0.2
    )
    height, width = ink.shape
    scale = 22.0 / max(width, height)
    dx, dy = (24 - width * scale) / 2, (24 - height * scale) / 2

    def point(p: Any) -> str:
        return f"{p.x * scale + dx:.2f} {p.y * scale + dy:.2f}"

    parts = []
    for curve in curves:
        parts.append(f"M{point(curve.start_point)}")
        for seg in curve.segments:
            if seg.is_corner:
                parts.append(f"L{point(seg.c)}L{point(seg.end_point)}")
            else:
                parts.append(f"C{point(seg.c1)} {point(seg.c2)} {point(seg.end_point)}")
        parts.append("Z")
    return "".join(parts).replace(" -", "-")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "icon.png"
        subprocess.run(
            ["rsvg-convert", "-w", "976", "-b", "white", str(SOURCE), "-o", str(png)],
            check=True,
        )
        path = trace(png)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    PREVIEW.write_text(f'{svg}<path d="{path}"/></svg>\n')
    script = ICON_SET.read_text()
    ICON_SET.write_text(
        re.sub(r"const PATH = '[^']*';", f"const PATH = '{path}';", script)
    )
    print(f"{len(path)} characters")


if __name__ == "__main__":
    main()
