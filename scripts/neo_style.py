"""Shared look of the demo GIFs: the dark style of https://neozork.github.io (tokens of assets/style.css)."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BG, BG2 = (5, 13, 22), (8, 23, 42)
FG, DIM = (232, 243, 245), (116, 142, 156)
BLUE, CYAN, GREEN = (59, 130, 255), (34, 211, 238), (52, 211, 153)
RED, GRN, YEL, BLU = (251, 113, 133), GREEN, (245, 185, 66), CYAN
PANEL, BORDER = (11, 23, 36), (36, 64, 82)
MARGIN, HEADER, FOOTER = 40, 92, 44

Part = tuple[str, tuple[int, int, int], bool]

_DISPLAY = [
    ("/System/Library/Fonts/Avenir Next.ttc", 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 0),
]


def _display(size: int) -> ImageFont.FreeTypeFont:
    for path, index in _DISPLAY:
        if Path(path).exists():
            return ImageFont.truetype(path, size, index=index)
    raise SystemExit("no display font found: add one to _DISPLAY")


def gradient(w: int, h: int) -> Image.Image:
    """The site's blue - cyan - green gradient, left to right."""
    row = Image.new("RGB", (256, 1))
    for i in range(256):
        t = i / 255
        a, b, u = (BLUE, CYAN, t / 0.52) if t < 0.52 else (CYAN, GREEN, (t - 0.52) / 0.48)
        row.putpixel((i, 0), tuple(round(a[k] + (b[k] - a[k]) * u) for k in range(3)))
    return row.resize((max(1, w), max(1, h)))


def _gradient_text(img: Image.Image, xy: tuple[int, int], text: str, font: ImageFont.FreeTypeFont) -> None:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).text(xy, text, font=font, fill=255)
    box = mask.getbbox()
    if box:
        img.paste(gradient(box[2] - box[0], box[3] - box[1]), box[:2], mask.crop(box))


@lru_cache(maxsize=8)
def backdrop(w: int, h: int, title: str) -> Image.Image:
    """Static part of a frame: glows, grid, heading and the empty terminal window."""
    img = Image.new("RGBA", (w, h), BG + (255,))
    glow = Image.new("RGBA", (w // 4, h // 4), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    for cx, cy, r, color, alpha in ((0.04, 0.0, 0.36, BLUE, 105), (1.0, 0.05, 0.32, GREEN, 82),
                                    (0.55, 1.08, 0.4, BLUE, 80)):
        x, y, rr = cx * w / 4, cy * h / 4, r * w / 4
        g.ellipse([x - rr, y - rr * 0.75, x + rr, y + rr * 0.75], fill=color + (alpha,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(w / 4 * 0.09)).resize((w, h)))
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g = ImageDraw.Draw(grid)
    for x in range(0, w, 64):
        g.line([x, 0, x, h], fill=(140, 200, 230, 18))
    for y in range(0, h, 64):
        g.line([0, y, w, y], fill=(140, 200, 230, 18))
    img.alpha_composite(grid)
    img.paste(gradient(34, 3), (MARGIN, 30))
    d = ImageDraw.Draw(img)
    d.text((MARGIN + 46, 22), "MONTE-NEO", font=_display(15), fill=CYAN)
    _gradient_text(img, (MARGIN, 46), title, _display(28))
    d = ImageDraw.Draw(img)
    box = [MARGIN - 16, HEADER, w - MARGIN + 16, h - FOOTER]
    d.rounded_rectangle(box, radius=16, fill=PANEL + (255,), outline=BORDER, width=1)
    for i, color in enumerate((RED, YEL, GREEN)):
        d.ellipse([MARGIN + 2 + i * 22, HEADER + 16, MARGIN + 14 + i * 22, HEADER + 28], fill=color)
    d.text((w - MARGIN, h - 32), "neozork.github.io  ·  open source, MIT", font=_display(13), fill=DIM, anchor="ra")
    return img.convert("RGB")


def frame(lines: list[list[Part]], title: str, fonts: tuple, inner_w: int, inner_h: int) -> Image.Image:
    """One animation frame: the terminal lines inside the styled window."""
    regular, bold = fonts
    img = backdrop(inner_w + 2 * MARGIN, inner_h + HEADER + FOOTER, title).copy()
    d = ImageDraw.Draw(img)
    y = HEADER + 46
    for line in lines:
        x = float(MARGIN + 4)
        limit = img.width - MARGIN - 6
        indent = x + regular.getlength("    ")
        for text, color, is_bold in line:
            font = bold if is_bold else regular
            for word in re.findall(r"\s*\S+|\s+$", text) or [text]:
                if x + d.textlength(word.rstrip(), font=font) > limit:
                    x, y, word = indent, y + 24, word.lstrip()
                d.text((x, y), word, font=font, fill=color)
                x += d.textlength(word, font=font)
        y += 24
    return img


def save_gif(frames: list[Image.Image], durations: list[int], out: Path, colors: int = 256) -> None:
    """One shared palette for every frame: a per-frame palette flickers and merges warning and failure colours."""
    w, h = frames[0].size
    picks = [frames[0], frames[len(frames) // 2], frames[-1]] + frames[::4]
    sample = Image.new("RGB", (w, h * len(picks)))
    for i, f in enumerate(picks):
        sample.paste(f, (0, i * h))
    shared = sample.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = [f.quantize(palette=shared, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=durations, loop=0, optimize=True)
    print(f"wrote {out} ({len(frames)} frames, {out.stat().st_size // 1024} KB)")
