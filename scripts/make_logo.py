"""Draw the Monte-Neo icon in the neozork.github.io style: SVG for the site, PNG for avatars.

Geometry lives here once. Run: python scripts/make_logo.py
"""

from __future__ import annotations

from pathlib import Path

from neo_style import BG, BG2, BLUE, CYAN, GREEN, gradient
from PIL import Image, ImageDraw, ImageFilter

ASSETS = Path(__file__).resolve().parents[1] / "docs" / "assets"
SIZE, SS = 512, 4

# Simulated price paths leaving one point (cubic Bezier segments).
FAN = [
    ((100, 366), (180, 366), (230, 318), (300, 288), (375, 250), (400, 200), (428, 132)),
    ((100, 366), (180, 366), (240, 352), (310, 330), (385, 306), (405, 278), (428, 242)),
    ((100, 366), (170, 352), (250, 286), (320, 232), (385, 182), (400, 130), (428, 92)),
    ((100, 366), (190, 374), (260, 372), (320, 366), (385, 360), (400, 330), (428, 306)),
]
M = [(112, 376), (112, 150), (256, 296), (400, 150), (400, 318)]
NODE = (400, 374)


def _bezier(p, steps=60):
    pts = []
    for i in range(0, len(p) - 1, 3):
        a, b, c, d = p[i : i + 4]
        for s in range(steps + 1):
            t = s / steps
            u = 1 - t
            pts.append(tuple(u**3 * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t**3 * d[k] for k in (0, 1)))
    return pts


def _stroke(mask, pts, width, fill=255):
    d = ImageDraw.Draw(mask)
    scaled = [(x * SS, y * SS) for x, y in pts]
    d.line(scaled, fill=fill, width=width * SS, joint="curve")
    r = width * SS / 2
    for x, y in (scaled[0], scaled[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def png(side: int) -> Image.Image:
    """Full-bleed square, safe for the round crop of avatars."""
    n = SIZE * SS
    img = Image.new("RGBA", (n, n), BG + (255,))
    for cx, cy, color, alpha in ((0.1, 0.05, BLUE, 80), (0.98, 0.12, GREEN, 48), (0.6, 1.05, CYAN, 36)):
        glow = Image.new("RGBA", (n, n), color + (0,))
        mask = Image.new("L", (n, n), 0)
        r = 0.45 * n
        ImageDraw.Draw(mask).ellipse([cx * n - r, cy * n - r, cx * n + r, cy * n + r], fill=alpha)
        glow.putalpha(mask.filter(ImageFilter.GaussianBlur(n // 8)))
        img.alpha_composite(glow)
    ink = gradient(n, n).convert("RGBA")

    def paint(mask, opacity=1.0):
        layer = ink.copy()
        layer.putalpha(mask.point(lambda v: int(v * opacity)))
        img.alpha_composite(layer)

    fan = Image.new("L", (n, n), 0)
    for path in FAN:
        _stroke(fan, _bezier(path), 4)
    paint(fan, 0.55)
    main = Image.new("L", (n, n), 0)
    _stroke(main, M, 44)
    paint(main.filter(ImageFilter.GaussianBlur(14 * SS)), 0.8)
    paint(main)

    d = ImageDraw.Draw(img)
    x, y = NODE[0] * SS, NODE[1] * SS
    d.ellipse([x - 40 * SS, y - 40 * SS, x + 40 * SS, y + 40 * SS], fill=BG2 + (255,), outline=GREEN, width=8 * SS)
    tick = Image.new("L", (n, n), 0)
    _stroke(tick, [(NODE[0] - 17, NODE[1]), (NODE[0] - 4, NODE[1] + 13), (NODE[0] + 19, NODE[1] - 13)], 10)
    d.bitmap((0, 0), tick, fill=GREEN + (255,))
    return img.convert("RGB").resize((side, side), Image.LANCZOS)


def svg() -> str:
    def hex_(c):
        return "#{:02X}{:02X}{:02X}".format(*c)

    def curve(p):
        rest = " ".join(
            f"C {p[i][0]} {p[i][1]}, {p[i + 1][0]} {p[i + 1][1]}, {p[i + 2][0]} {p[i + 2][1]}"
            for i in range(1, len(p), 3)
        )
        return f'    <path d="M{p[0][0]} {p[0][1]} {rest}"/>'

    fan = "\n".join(curve(p) for p in FAN)
    m = "M" + " L".join(f"{x} {y}" for x, y in M)
    x, y = NODE
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512" role="img" aria-label="Monte-Neo">
  <title>Monte-Neo</title>
  <defs>
    <linearGradient id="ink" x1="96" y1="400" x2="430" y2="100" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{hex_(BLUE)}"/>
      <stop offset="0.52" stop-color="{hex_(CYAN)}"/>
      <stop offset="1" stop-color="{hex_(GREEN)}"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.15" cy="0.05" r="0.9">
      <stop offset="0" stop-color="{hex_(BLUE)}" stop-opacity="0.35"/>
      <stop offset="1" stop-color="{hex_(BLUE)}" stop-opacity="0"/>
    </radialGradient>
    <filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="12"/></filter>
  </defs>
  <rect width="512" height="512" rx="116" fill="{hex_(BG)}"/>
  <rect width="512" height="512" rx="116" fill="url(#glow)"/>
  <rect x="3" y="3" width="506" height="506" rx="113" fill="none" stroke="#8CC8E6" stroke-opacity="0.16" stroke-width="2"/>
  <g fill="none" stroke="url(#ink)" stroke-linecap="round" stroke-width="4" opacity="0.55">
{fan}
  </g>
  <g fill="none" stroke="url(#ink)" stroke-linecap="round" stroke-linejoin="round" stroke-width="44">
    <path d="{m}" filter="url(#soft)" opacity="0.8"/>
    <path d="{m}"/>
  </g>
  <circle cx="{x}" cy="{y}" r="36" fill="{hex_(BG2)}" stroke="{hex_(GREEN)}" stroke-width="8"/>
  <path d="M{x - 17} {y} l13 13 l23 -26" fill="none" stroke="{hex_(GREEN)}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def main() -> None:
    (ASSETS / "logo-icon.svg").write_text(svg(), encoding="utf-8")
    png(1024).save(ASSETS / "avatar.png", optimize=True)


if __name__ == "__main__":
    main()
