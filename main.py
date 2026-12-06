#!/usr/bin/env python3
"""
Draw the Cutest Puppy — make.fun bounty
u-aff-the-assassin-draw-the-cutest-puppy-06560d63

A single-file program that draws ONE cute golden puppy with code —
shapes, gradients and procedural drawing only. No photos, no copied
artwork, no network, no randomness, no third-party packages.

Pure Python standard library only (zlib / struct / binascii for the
PNG encoder). This is deliberate: the grader runs
    python3 -P -s /bot/main.py
in a pinned stock-python sandbox with --network none, so Pillow or any
pip package cannot be relied on. Everything here runs on stdlib alone.

The grader expects exactly one file: /output/entry.png
(output dir comes from $MAKEFUN_OUTPUT_DIR, default /output).

Local run:  python3 main.py        -> writes ./output/entry.png
"""

import binascii
import math
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- constants
W, H = 1024, 1024          # final image size
SS = 2                     # supersample factor (draw at 2048, downscale)
S = W * SS                 # working canvas size

GOLD = (232, 178, 96)
GOLD_DARK = (205, 141, 62)
GOLD_EAR_IN = (222, 164, 90)
GOLD_LIGHT = (246, 205, 140)
CREAM_FUR = (250, 228, 186)
BROWN = (92, 58, 32)
EYE = (46, 28, 18)
PINK = (255, 150, 168)
PINK_DARK = (240, 110, 135)
TONGUE = (255, 138, 158)
COLLAR = (235, 87, 87)
GOLD_TAG = (255, 209, 102)
WHITE = (255, 255, 255)


def lerp(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def blend(fg, bg, alpha):
    """fg over bg with alpha 0..1 (both RGB tuples)."""
    return (int(fg[0] * alpha + bg[0] * (1 - alpha)),
            int(fg[1] * alpha + bg[1] * (1 - alpha)),
            int(fg[2] * alpha + bg[2] * (1 - alpha)))


class Canvas:
    """RGB pixel buffer with span-based shape drawing."""

    def __init__(self, size):
        self.s = size
        self.buf = bytearray(size * size * 3)

    def span(self, y, x0, x1, color):
        """Fill a horizontal run of pixels on row y (clipped)."""
        s = self.s
        if y < 0 or y >= s:
            return
        x0 = max(0, int(x0))
        x1 = min(s, int(x1))
        if x1 <= x0:
            return
        n = x1 - x0
        row = y * s * 3
        self.buf[row + x0 * 3: row + x1 * 3] = bytes(color) * n

    def ellipse(self, cx, cy, rx, ry, fill, outline=None, ow=0):
        """Filled ellipse, optionally with an outline of width ow."""
        cx, cy, rx, ry = int(cx), int(cy), int(rx), int(ry)
        for y in range(cy - ry, cy + ry + 1):
            t = (y - cy) / ry
            v = 1.0 - t * t
            if v < 0:
                continue
            dx = rx * math.sqrt(v)
            if outline is not None and ow > 0:
                self.span(y, cx - dx, cx + dx, outline)
                irx, iry = rx - ow, ry - ow
                if irx > 0 and iry > 0:
                    t2 = (y - cy) / iry
                    v2 = 1.0 - t2 * t2
                    if v2 > 0:
                        dx2 = irx * math.sqrt(v2)
                        self.span(y, cx - dx2, cx + dx2, fill)
            else:
                self.span(y, cx - dx, cx + dx, fill)

    def disc(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1)):
            self.span(y, x0, x1, color)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=None, ow=0):
        """Rounded rectangle. Outline via a slightly larger outer shape."""
        if outline is not None and ow > 0:
            self.rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, outline)
        x0, y0, x1, y1, r = int(x0), int(y0), int(x1), int(y1), int(r)
        # middle band (full width)
        self.rect(x0, y0 + r, x1, y1 - r, fill)
        # top and bottom strips between the corner circles
        self.rect(x0 + r, y0, x1 - r, y0 + r, fill)
        self.rect(x0 + r, y1 - r, x1 - r, y1, fill)
        # four corner quarter-discs
        for (ccx, ccy) in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                           (x0 + r, y1 - r), (x1 - r, y1 - r)):
            for y in range(ccy - r, ccy + r + 1):
                t = (y - ccy) / r
                v = 1.0 - t * t
                if v < 0:
                    continue
                dx = r * math.sqrt(v)
                if ccx < (x0 + x1) / 2:
                    self.span(y, ccx - dx, ccx, fill)
                else:
                    self.span(y, ccx, ccx + dx, fill)

    def polygon(self, points, color):
        """Scanline even-odd polygon fill."""
        pts = [(int(x), int(y)) for x, y in points]
        if len(pts) < 3:
            return
        ymin = max(0, min(y for _, y in pts))
        ymax = min(self.s - 1, max(y for _, y in pts))
        edges = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if y0 != y1:
                edges.append((x0, y0, x1, y1))
        for y in range(ymin, ymax + 1):
            xs = []
            for x0, y0, x1, y1 in edges:
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], color)

    def thick_line(self, x0, y0, x1, y1, w, color):
        """Line drawn as a chain of discs (round caps)."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / max(1, w * 0.4)))
        r = w / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, w, color):
        """Elliptical arc, angles in degrees, drawn as a chain of discs."""
        steps = max(8, int(abs(a1 - a0) / 3))
        r = w / 2.0
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            self.disc(cx + rx * math.cos(a), cy + ry * math.sin(a), r, color)

    def heart(self, cx, cy, r, color):
        self.disc(cx - r * 0.55, cy - r * 0.35, r * 0.55, color)
        self.disc(cx + r * 0.55, cy - r * 0.35, r * 0.55, color)
        self.polygon([(cx - r * 1.05, cy - r * 0.15),
                      (cx + r * 1.05, cy - r * 0.15),
                      (cx, cy + r * 1.05)], color)

    def sparkle(self, cx, cy, r, color):
        pts = []
        for i in range(8):
            ang = math.pi / 2 + i * math.pi / 4
            rr = r if i % 2 == 0 else r * 0.28
            pts.append((cx + rr * math.cos(ang), cy - rr * math.sin(ang)))
        self.polygon(pts, color)

    def downscale2(self):
        """2x2 box-average downscale to (S/2)x(S/2). Returns bytes."""
        s = self.s
        out = bytearray((s // 2) * (s // 2) * 3)
        buf = self.buf
        w2 = s // 2
        for oy in range(w2):
            y0 = (oy * 2) * s * 3
            y1 = (oy * 2 + 1) * s * 3
            orow = oy * w2 * 3
            for ox in range(w2):
                x = ox * 2 * 3
                i00, i01 = y0 + x, y0 + x + 3
                i10, i11 = y1 + x, y1 + x + 3
                o = orow + ox * 3
                out[o] = (buf[i00] + buf[i01] + buf[i10] + buf[i11] + 2) // 4
                out[o + 1] = (buf[i00 + 1] + buf[i01 + 1] +
                              buf[i10 + 1] + buf[i11 + 1] + 2) // 4
                out[o + 2] = (buf[i00 + 2] + buf[i01 + 2] +
                              buf[i10 + 2] + buf[i11 + 2] + 2) // 4
        return bytes(out)


def write_png(path, width, height, rgb_bytes):
    """Minimal PNG encoder (filter 0 scanlines, zlib)."""
    def chunk(ctype, data):
        c = struct.pack(">I", len(data)) + ctype + data
        return c + struct.pack(">I", binascii.crc32(ctype + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb_bytes[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


# ------------------------------------------------------------------- drawing
def draw_puppy(c):
    s = S
    u = s / 1024.0  # unit: 1 unit = 1 px in the final 1024 image

    EAR_OUT = (216, 154, 72)      # floppy ear, slightly darker than head
    EAR_IN = (232, 176, 100)      # inner ear
    EYE_BROWN = (58, 34, 20)      # soft dark-brown eye (not pure black)
    MOUTH_DARK = (96, 52, 38)     # open-mouth interior
    FUR_LINE = blend(GOLD_DARK, GOLD, 0.45)

    # ---- background: warm peach vertical gradient
    top, bot = (255, 230, 200), (255, 206, 180)
    for y in range(s):
        c.span(y, 0, s, lerp(top, bot, y / s))

    # ---- faint polka dots (soft white, blended with the gradient)
    for (fx, fy, fr) in [(0.09, 0.15, 0.016), (0.90, 0.13, 0.018),
                         (0.07, 0.58, 0.014), (0.93, 0.55, 0.016),
                         (0.15, 0.84, 0.013), (0.87, 0.85, 0.014)]:
        bg = lerp(top, bot, fy)
        c.disc(fx * s, fy * s, fr * s, blend(WHITE, bg, 0.45))

    # ---- ground shadow
    c.ellipse(0.50 * s, 0.895 * s, 0.30 * s, 0.028 * s,
              blend((190, 120, 80), lerp(top, bot, 0.895), 0.55))

    # ---- tail peeking out on the right (adds dog-ness)
    c.ellipse(0.795 * s, 0.795 * s, 0.055 * s, 0.042 * s,
              GOLD, outline=GOLD_DARK, ow=3 * u)
    c.ellipse(0.81 * s, 0.78 * s, 0.03 * s, 0.026 * s, CREAM_FUR)

    # ---- body (sitting) — big, and overlapping the head so the
    # puppy reads as one connected animal, not head + separate ball
    c.ellipse(0.50 * s, 0.74 * s, 0.295 * s, 0.18 * s,
              GOLD, outline=GOLD_DARK, ow=3 * u)
    # haunches
    c.ellipse(0.265 * s, 0.83 * s, 0.075 * s, 0.065 * s,
              GOLD, outline=GOLD_DARK, ow=3 * u)
    c.ellipse(0.735 * s, 0.83 * s, 0.075 * s, 0.065 * s,
              GOLD, outline=GOLD_DARK, ow=3 * u)
    # fluffy cream chest
    c.ellipse(0.50 * s, 0.74 * s, 0.155 * s, 0.13 * s, CREAM_FUR)
    # subtle chest fur arcs
    c.arc(0.44 * s, 0.76 * s, 0.032 * s, 0.02 * s, 0, 180, 3 * u, FUR_LINE)
    c.arc(0.56 * s, 0.76 * s, 0.032 * s, 0.02 * s, 0, 180, 3 * u, FUR_LINE)

    # front legs + paws (connected to the body)
    for cx in (0.385, 0.615):
        c.rrect((cx - 0.07) * s, 0.68 * s, (cx + 0.07) * s, 0.875 * s,
                0.065 * s, GOLD, outline=GOLD_DARK, ow=3 * u)
        c.ellipse(cx * s, 0.86 * s, 0.082 * s, 0.038 * s,
                  CREAM_FUR, outline=GOLD_DARK, ow=3 * u)
        # toe separators
        for dx in (-0.026, 0.026):
            c.thick_line((cx + dx) * s, 0.838 * s, (cx + dx) * s,
                         0.878 * s, 3 * u, GOLD_DARK)
        # pink toe beans
        c.disc(cx * s, 0.858 * s, 0.013 * s, PINK)
        c.disc((cx - 0.032) * s, 0.864 * s, 0.009 * s, PINK)
        c.disc((cx + 0.032) * s, 0.864 * s, 0.009 * s, PINK)

    def ear_poly(pts, color):
        c.polygon([(x * s, y * s) for x, y in pts], color)

    # ---- floppy ears (BEHIND the head): tapered polygons that droop
    # down beside the cheeks and overlap the head, not flat side ovals.
    # Left ear: outer (dark outline layer) then inner (lighter) layer.
    ear_poly([(0.30, 0.16), (0.22, 0.18), (0.16, 0.26),
               (0.14, 0.36), (0.15, 0.47), (0.19, 0.52),
               (0.24, 0.51), (0.28, 0.44), (0.30, 0.32),
               (0.295, 0.21)], GOLD_DARK)
    ear_poly([(0.285, 0.19), (0.235, 0.21), (0.20, 0.28),
               (0.19, 0.38), (0.20, 0.46), (0.23, 0.48),
               (0.26, 0.42), (0.275, 0.31), (0.27, 0.22)], EAR_IN)
    c.disc(0.195 * s, 0.50 * s, 0.042 * s, GOLD_DARK)
    c.disc(0.205 * s, 0.475 * s, 0.028 * s, EAR_IN)
    # Right ear (mirror of left)
    ear_poly([(0.70, 0.16), (0.78, 0.18), (0.84, 0.26),
               (0.86, 0.36), (0.85, 0.47), (0.81, 0.52),
               (0.76, 0.51), (0.72, 0.44), (0.70, 0.32),
               (0.705, 0.21)], GOLD_DARK)
    ear_poly([(0.715, 0.19), (0.765, 0.21), (0.80, 0.28),
               (0.81, 0.38), (0.80, 0.46), (0.77, 0.48),
               (0.74, 0.42), (0.725, 0.31), (0.73, 0.22)], EAR_IN)
    c.disc(0.805 * s, 0.50 * s, 0.042 * s, GOLD_DARK)
    c.disc(0.795 * s, 0.475 * s, 0.028 * s, EAR_IN)
    # ear fur lines
    c.arc(0.21 * s, 0.33 * s, 0.03 * s, 0.05 * s, 200, 340, 3 * u, FUR_LINE)
    c.arc(0.79 * s, 0.33 * s, 0.03 * s, 0.05 * s, 200, 340, 3 * u, FUR_LINE)

    # ---- head: wider than tall (NOT a perfect circle), overlapping
    # the body below so neck and head connect.
    c.ellipse(0.50 * s, 0.35 * s, 0.255 * s, 0.23 * s,
              GOLD, outline=GOLD_DARK, ow=3 * u)
    # cheek fluff — widens the lower face, softens the circle
    c.ellipse(0.305 * s, 0.44 * s, 0.062 * s, 0.055 * s, GOLD)
    c.ellipse(0.695 * s, 0.44 * s, 0.062 * s, 0.055 * s, GOLD)
    # forehead tuft: three overlapping tufts, not one round bump
    for (tx, ty, trx, try_) in [(0.465, 0.135, 0.026, 0.036),
                                (0.50, 0.12, 0.028, 0.042),
                                (0.535, 0.135, 0.026, 0.036)]:
        c.ellipse(tx * s, ty * s, trx * s, try_ * s,
                  GOLD, outline=GOLD_DARK, ow=2 * u)
    # forehead fur arcs
    c.arc(0.50 * s, 0.225 * s, 0.035 * s, 0.018 * s, 0, 180, 3 * u, FUR_LINE)

    # muzzle — smaller and wider than before, so it does not
    # dominate the face; the nose/mouth/tongue all sit inside it.
    c.ellipse(0.50 * s, 0.47 * s, 0.15 * s, 0.085 * s,
              CREAM_FUR, outline=GOLD_DARK, ow=3 * u)
    # blush (soft, larger, on the cheeks outside the muzzle)
    blush = blend(PINK, GOLD, 0.5)
    c.ellipse(0.295 * s, 0.395 * s, 0.048 * s, 0.032 * s, blush)
    c.ellipse(0.705 * s, 0.395 * s, 0.048 * s, 0.032 * s, blush)

    # eyes — big and glossy, soft dark brown, with a thin lid line
    # on top and lashes only on the outer upper corner.
    for (ex, ey, lash_angs) in [(0.385, 0.295, (200, 230, 260)),
                                (0.615, 0.295, (280, 310, 340))]:
        cx, cy, r = ex * s, ey * s, 0.055 * s
        c.disc(cx, cy, r, EYE_BROWN)
        # upper lid line (softens the hard disc edge)
        c.arc(cx, cy, r * 0.96, r * 0.96, 180, 360, 5 * u, GOLD_DARK)
        # big + small white highlights
        c.disc(cx - r * 0.32, cy - r * 0.35, r * 0.38, WHITE)
        c.disc(cx + r * 0.45, cy + r * 0.38, r * 0.16, WHITE)
        # lashes
        for ang in lash_angs:
            rad = math.radians(ang)
            c.thick_line(cx + r * 0.85 * math.cos(rad),
                         cy + r * 0.85 * math.sin(rad),
                         cx + r * 1.16 * math.cos(rad),
                         cy + r * 1.16 * math.sin(rad), 4 * u, BROWN)
        # soft eyebrow arc above the eye
        c.arc(cx, (ey - 0.075) * s, 0.038 * s, 0.016 * s,
              180, 360, 4 * u, FUR_LINE)

    # nose — small, rounded, with a highlight (not a flat trapezoid)
    nx, ny = 0.50 * s, 0.41 * s
    c.ellipse(nx, ny - 0.008 * s, 0.052 * s, 0.028 * s, BROWN)
    c.polygon([(nx - 0.052 * s, ny - 0.01 * s),
               (nx + 0.052 * s, ny - 0.01 * s),
               (nx, ny + 0.038 * s)], BROWN)
    c.disc(nx - 0.02 * s, ny - 0.012 * s, 0.012 * s, WHITE)
    # philtrum line from nose down to the mouth
    c.thick_line(nx, ny + 0.03 * s, nx, 0.455 * s, 4 * u, BROWN)

    # open smiling mouth — dark interior, with the tongue INSIDE
    # the mouth (not a separate rectangle sticking out below it).
    c.ellipse(0.50 * s, 0.485 * s, 0.072 * s, 0.038 * s, MOUTH_DARK)
    c.rrect((0.50 - 0.038) * s, 0.485 * s, (0.50 + 0.038) * s,
            0.545 * s, 0.036 * s, TONGUE, outline=PINK_DARK, ow=3 * u)
    c.thick_line(nx, 0.495 * s, nx, 0.535 * s, 3 * u, PINK_DARK)

    # ---- collar — sits on the neck junction where head meets body,
    # drawn after the head so it lies naturally across the join.
    c.arc(0.50 * s, 0.58 * s, 0.20 * s, 0.075 * s, 20, 160, 18 * u, COLLAR)
    c.heart(0.50 * s, 0.66 * s, 0.038 * s, GOLD_TAG)
    c.disc(0.50 * s, 0.65 * s, 0.013 * s, WHITE)

    # ---- hearts + sparkles (fewer, smaller — the puppy is the star)
    c.heart(0.12 * s, 0.28 * s, 0.024 * s, (255, 120, 140))
    c.heart(0.885 * s, 0.30 * s, 0.02 * s, (255, 120, 140))
    c.heart(0.85 * s, 0.68 * s, 0.016 * s, (255, 140, 155))
    for (sx, sy, sr) in [(0.90, 0.62, 0.016), (0.10, 0.68, 0.014),
                         (0.20, 0.12, 0.012), (0.80, 0.10, 0.011)]:
        c.sparkle(sx * s, sy * s, sr * s, (255, 215, 120))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        probe = os.path.join(out_dir, ".probe")
        with open(probe, "w") as f:
            f.write("x")
        os.remove(probe)
    except OSError:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "output")
        os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")

    canvas = Canvas(S)
    draw_puppy(canvas)
    rgb = canvas.downscale2()
    write_png(out_path, W, H, rgb)
    print(f"Wrote {out_path} ({W}x{H})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
