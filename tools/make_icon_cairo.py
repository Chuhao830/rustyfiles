"""Builds crates/rf-app/assets/rustyfiles.ico (and rustyfiles.png) from the SVG logo on Linux.

Same idea as tools/make_icon.py (which needs Chrome or Edge): every size is rendered from the vector, never downscaled
from another size. rustyfiles.svg is used for 32 px and up, rustyfiles-small.svg (lighter body, larger bolt, no glow) for
16-24 px, which is what the taskbar and Explorer show. This one draws with cairosvg, supersampled 8x and reduced with
Lanczos, so it runs where no browser is installed:

    pip install cairosvg pillow
    python tools/make_icon_cairo.py
"""
import io
import os

import cairosvg
from PIL import Image

ASSETS = os.path.join(os.path.dirname(__file__), "..", "crates", "rf-app", "assets")
BIG = os.path.join(ASSETS, "rustyfiles.svg")
SMALL = os.path.join(ASSETS, "rustyfiles-small.svg")
SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]
SMALL_MAX = 24


def render(svg, size):
    ss = 4 if size >= 256 else 8
    png = cairosvg.svg2png(url=svg, output_width=size * ss, output_height=size * ss)
    return Image.open(io.BytesIO(png)).convert("RGBA").resize((size, size), Image.LANCZOS)


def main():
    images = [render(SMALL if s <= SMALL_MAX else BIG, s) for s in SIZES]
    images[-1].save(os.path.join(ASSETS, "rustyfiles.png"))
    images[-1].save(os.path.join(ASSETS, "rustyfiles.ico"), sizes=[(s, s) for s in SIZES])
    print("rustyfiles.ico and rustyfiles.png written:", ", ".join(f"{s}px" for s in SIZES))


if __name__ == "__main__":
    main()
