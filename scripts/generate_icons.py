#!/usr/bin/env python3
"""Generate every desktop icon asset from assets/icon-source.png.

Nothing here talks to the upstream checkout: the script only fills
assets/icons, and apply_overlay.py copies the result into AyuGramDesktop.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "assets" / "icon-source.png"
OUT = REPO / "assets" / "icons"

# Icon picker presets inherited from AyuGram. All of them are replaced.
PRESETS = [
    "default",
    "alt",
    "discord",
    "spotify",
    "extera",
    "nothing",
    "bard",
    "yaplus",
    "win95",
    "chibi",
    "chibi2",
    "extera2",
]

# size, whether the file name carries the @2x suffix
PNG_SIZES = [
    (16, False),
    (16, True),
    (32, False),
    (32, True),
    (48, False),
    (48, True),
    (64, False),
    (64, True),
    (128, False),
    (128, True),
    (256, False),
    (256, True),
    (512, False),
    (512, True),
]


def resized(image: Image.Image, size: int) -> Image.Image:
    return image.resize((size, size), Image.Resampling.LANCZOS)


def circular(image: Image.Image, size: int) -> Image.Image:
    base = resized(image, size)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    base.putalpha(mask)
    return base


def save_ico(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(
        path,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


def main() -> int:
    if not SOURCE.is_file():
        print(f"missing source icon: {SOURCE}", file=sys.stderr)
        return 1

    source = Image.open(SOURCE).convert("RGBA")
    if source.width != source.height:
        side = min(source.width, source.height)
        left = (source.width - side) // 2
        top = (source.height - side) // 2
        source = source.crop((left, top, left + side, top + side))

    OUT.mkdir(parents=True, exist_ok=True)

    for size, double in PNG_SIZES:
        actual = size * (2 if double else 1)
        name = f"icon{size}{'@2x' if double else ''}.png"
        resized(source, actual).save(OUT / name)

    save_ico(source, OUT / "icon256.ico")
    circular(source, 1024).save(OUT / "icon_round512@2x.png")
    resized(source, 256).save(OUT / "logo_256.png")
    resized(source, 256).save(OUT / "logo_256_no_margin.png")
    resized(source, 256).save(OUT / "iconbig_green.png")

    for preset in PRESETS:
        directory = OUT / "ayu" / preset
        directory.mkdir(parents=True, exist_ok=True)
        resized(source, 512).save(directory / "app.png")
        save_ico(source, directory / "app_icon.ico")

    # Contact sheet, handy when changing the master artwork.
    thumb = 128
    columns = 6
    rows = (len(PRESETS) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * thumb, rows * thumb), (24, 24, 28))
    for index, preset in enumerate(PRESETS):
        preview = resized(source, thumb)
        sheet.paste(preview, ((index % columns) * thumb, (index // columns) * thumb))
    sheet.save(OUT / "preview.png")

    print(f"generated icons from {SOURCE.name}: {len(PNG_SIZES)} png, "
          f"1 ico, {len(PRESETS)} presets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
