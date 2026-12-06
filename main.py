"""Draw the Cutest Puppy.

Pure-stdlib Python. Draws ONE cute puppy with code (shapes and pixels
only, no copied photo or artwork) and writes it to /output/entry.png.

Run:  python3 main.py
Output: $MAKEFUN_OUTPUT_DIR/entry.png, or /output/entry.png
        800 x 800 PNG, deterministic, no network, no extra files.
"""

import math
import os
import struct
import zlib

W = 800
H = 800

# ---- colours -----------------------------------------------------------
CREAM = (255, 248, 236)
TAN = (242, 190, 126)
TAN_DARK = (224, 163, 92)
BROWN = (122, 74, 33)
BROWN_LIGHT = (169, 113, 63)
DARK = (58, 35, 20)
PINK = (255, 143, 163)
PINK_LIGHT = (255, 178, 190)
PINK_DEEP = (255, 107, 157)
WHITE = (255, 255, 255)

pixels = bytearray(W * H * 3)


def set_px(x, y, colour):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        pixels[i], pixels[i + 1], pixels[i + 2] = colour


def fill_ellipse(cx, cy, rx, ry, colour, angle=0.0):
    """Filled ellipse, optionally rotated by angle degrees."""
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    r = int(max(rx, ry)) + 2
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            dx, dy = x - cx, y - cy
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                set_px(x, y, colour)


def fill_circle(cx, cy, r, colour):
    fill_ellipse(cx, cy, r, r, colour)


def fill_triangle(p1, p2, p3, colour):
    xs = [p1[0], p2[0], p3[0]]
    ys = [p1[1], p2[1], p3[1]]

    def sign(ax, ay, bx, by, cx, cy):
        return (ax - cx) * (by - cy) - (bx - cx) * (ay - cy)

    for y in range(min(ys), max(ys) + 1):
        for x in range(min(xs), max(xs) + 1):
            d1 = sign(x, y, p1[0], p1[1], p2[0], p2[1])
            d2 = sign(x, y, p2[0], p2[1], p3[0], p3[1])
            d3 = sign(x, y, p3[0], p3[1], p1[0], p1[1])
            if (d1 >= 0 and d2 >= 0 and d3 >= 0) or (d1 <= 0 and d2 <= 0 and d3 <= 0):
                set_px(x, y, colour)


def draw_line(x1, y1, x2, y2, width, colour):
    steps = int(max(abs(x2 - x1), abs(y2 - y1))) * 2 + 1
    for i in range(steps + 1):
        t = i / steps
        fill_circle(int(x1 + (x2 - x1) * t), int(y1 + (y2 - y1) * t),
                    max(1, width // 2), colour)


def draw_polyline(points, width, colour):
    for a, b in zip(points, points[1:]):
        draw_line(a[0], a[1], b[0], b[1], width, colour)


def heart(cx, cy, s, colour):
    fill_circle(cx - int(s * 0.36), cy - int(s * 0.22), int(s * 0.40), colour)
    fill_circle(cx + int(s * 0.36), cy - int(s * 0.22), int(s * 0.40), colour)
    fill_triangle((cx - int(s * 0.72), cy + int(s * 0.05)),
                  (cx + int(s * 0.72), cy + int(s * 0.05)),
                  (cx, cy + s), colour)


def draw():
    # Soft peach-to-pink sky.
    top = (255, 243, 228)
    bottom = (255, 211, 226)
    for y in range(H):
        t = y / (H - 1)
        row = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(W):
            set_px(x, y, row)

    # Faint clouds.
    fill_ellipse(130, 130, 110, 42, (255, 255, 255))
    fill_ellipse(670, 110, 100, 38, (255, 255, 255))
    fill_ellipse(700, 690, 120, 40, (255, 235, 240))

    # Floating hearts.
    heart(118, 300, 26, PINK_LIGHT)
    heart(688, 290, 24, PINK_LIGHT)
    heart(96, 560, 20, PINK)
    heart(706, 560, 22, PINK)
    heart(640, 120, 16, PINK_DEEP)

    # Ground shadow, chest and paws (behind the head).
    fill_ellipse(400, 742, 225, 34, (240, 200, 168))
    fill_ellipse(400, 650, 195, 135, TAN)
    fill_ellipse(400, 655, 180, 122, CREAM)

    # Floppy ears, behind the head.
    fill_ellipse(208, 360, 72, 128, BROWN, angle=20)
    fill_ellipse(592, 360, 72, 128, BROWN, angle=-20)
    fill_ellipse(216, 378, 38, 82, BROWN_LIGHT, angle=20)
    fill_ellipse(584, 378, 38, 82, BROWN_LIGHT, angle=-20)

    # Head: darker rim, then the face.
    fill_ellipse(400, 430, 214, 188, TAN_DARK)
    fill_ellipse(400, 430, 205, 180, TAN)

    # A soft patch over the top of the head.
    fill_ellipse(492, 302, 78, 52, BROWN_LIGHT, angle=14)
    fill_ellipse(312, 312, 66, 46, CREAM, angle=-14)

    # Muzzle.
    fill_ellipse(400, 512, 128, 90, CREAM)

    # Big round eyes with sparkles.
    for ex in (325, 475):
        fill_ellipse(ex, 408, 47, 53, DARK)
        fill_circle(ex - 15, 388, 16, WHITE)
        fill_circle(ex + 16, 428, 7, WHITE)
    # Lashes.
    draw_line(292, 362, 272, 342, 6, DARK)
    draw_line(308, 356, 296, 332, 6, DARK)
    draw_line(508, 362, 528, 342, 6, DARK)
    draw_line(492, 356, 504, 332, 6, DARK)

    # Blush.
    fill_ellipse(282, 498, 34, 20, PINK_LIGHT)
    fill_ellipse(518, 498, 34, 20, PINK_LIGHT)

    # Nose with a shine.
    fill_ellipse(400, 494, 45, 32, DARK)
    fill_ellipse(384, 484, 13, 8, WHITE)

    # Tongue sticking out, then the smile over it.
    fill_ellipse(400, 578, 37, 44, PINK)
    fill_line = None
    draw_line(400, 578, 400, 612, 4, (214, 92, 122))
    draw_line(400, 524, 400, 546, 6, BROWN)
    draw_polyline([(400, 546), (368, 576), (338, 556)], 6, BROWN)
    draw_polyline([(400, 546), (432, 576), (462, 556)], 6, BROWN)

    # Freckles on the muzzle.
    for fx, fy in ((352, 520), (368, 534), (448, 520), (432, 534)):
        fill_circle(fx, fy, 4, BROWN_LIGHT)

    # Front paws with toe lines.
    fill_ellipse(298, 698, 78, 48, CREAM)
    fill_ellipse(502, 698, 78, 48, CREAM)
    for px in (278, 298, 318, 482, 502, 522):
        draw_line(px, 682, px, 712, 4, TAN_DARK)

    # A little pink bow on the right ear.
    fill_triangle((566, 246), (592, 226), (592, 268), PINK_DEEP)
    fill_triangle((618, 246), (592, 226), (592, 268), PINK_DEEP)
    fill_circle(592, 247, 11, PINK)

    # One more heart, right by the puppy.
    heart(668, 640, 18, PINK_DEEP)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(pixels[y * W * 3:(y + 1) * W * 3])
                     for y in range(H))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "entry.png")
        size = write_png(out_path)
    except OSError:
        out_path = "entry.png"
        size = write_png(out_path)
    print("Wrote %s (%dx%d, %d bytes)" % (out_path, W, H, size))


if __name__ == "__main__":
    main()
