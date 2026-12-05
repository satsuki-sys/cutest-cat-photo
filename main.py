#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry.

Draws a tiny cream kitten peeking out of a pastel teacup, one paw on the
rim, in warm morning light. Pure stdlib, deterministic, no network.
Writes /output/entry.png (1024x1024).
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h and alpha > 0:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i], self.px[i + 1], self.px[i + 2] = rgb
            else:
                a = alpha
                self.px[i] = clamp(int(self.px[i] * (1 - a) + rgb[0] * a))
                self.px[i + 1] = clamp(int(self.px[i + 1] * (1 - a) + rgb[1] * a))
                self.px[i + 2] = clamp(int(self.px[i + 2] * (1 - a) + rgb[2] * a))

    def fill_rect(self, x0, y0, x1, y1, rgb):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        row = bytes(rgb) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, rgb, alpha=1.0, edge=1.5):
        """Filled ellipse with a soft antialiased edge."""
        x0 = max(0, int(cx - rx - 2)); x1 = min(self.w, int(cx + rx + 3))
        y0 = max(0, int(cy - ry - 2)); y1 = min(self.h, int(cy + ry + 3))
        for y in range(y0, y1):
            dy = (y - cy) / ry
            for x in range(x0, x1):
                dx = (x - cx) / rx
                d = dx * dx + dy * dy
                if d <= 1.0:
                    a = alpha
                elif d <= (1 + edge / max(rx, ry)) ** 2:
                    a = alpha * clamp(1.0 - (math.sqrt(d) - 1.0) * max(rx, ry) / edge, 0, 1)
                else:
                    continue
                self.set(x, y, rgb, a)

    def disc(self, cx, cy, r, rgb, alpha=1.0):
        self.ellipse(cx, cy, r, r, rgb, alpha)

    def thick_line(self, x0, y0, x1, y1, width, rgb, alpha=1.0):
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        r = width / 2.0
        for s in range(steps + 1):
            t = s / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.ellipse(x, y, r, r, rgb, alpha, edge=0.8)

    def poly(self, pts, rgb, alpha=1.0):
        """Scanline fill of a convex-ish polygon."""
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys))); y1 = min(self.h, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1):
            xs = []
            for i in range(n):
                x0, y0p = pts[i]
                x1, y1p = pts[(i + 1) % n]
                if (y0p <= y < y1p) or (y1p <= y < y0p):
                    t = (y - y0p) / (y1p - y0p)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(xs[k])); xb = min(self.w, int(xs[k + 1]) + 1)
                for x in range(xa, xb):
                    self.set(x, y, rgb, alpha)

    def rounded_poly(self, pts, rgb, alpha=1.0):
        self.poly(pts, rgb, alpha)


def draw():
    c = Canvas(W, H)

    # ---- background: warm morning gradient ----
    top = (255, 238, 205)
    mid = (250, 214, 163)
    bot = (238, 183, 128)
    for y in range(H):
        t = y / (H - 1)
        if t < 0.55:
            f = t / 0.55
            col = tuple(int(lerp(top[i], mid[i], f)) for i in range(3))
        else:
            f = (t - 0.55) / 0.45
            col = tuple(int(lerp(mid[i], bot[i], f)) for i in range(3))
        i = y * W * 3
        c.px[i:i + W * 3] = bytes(col) * W

    # sun glow, upper left: full-canvas radial falloff, no clipped edge
    for y in range(0, H):
        for x in range(0, W):
            dx = (x - 300) / 460.0
            dy = (y - 170) / 460.0
            d2 = dx * dx + dy * dy
            if d2 < 1.0:
                a = (1.0 - d2) * 0.5
                c.set(x, y, (255, 248, 220), a)

    # soft bokeh dots
    for (bx, by, br, col, a) in [
        (120, 300, 26, (255, 240, 200), 0.35),
        (880, 220, 34, (255, 236, 190), 0.30),
        (920, 520, 20, (255, 240, 205), 0.30),
        (90, 640, 18, (255, 238, 200), 0.28),
        (830, 120, 16, (255, 244, 215), 0.30),
    ]:
        c.disc(bx, by, br, col, a)

    # ---- table ----
    table_y = 800
    for y in range(table_y, H):
        f = (y - table_y) / (H - table_y)
        col = tuple(int(lerp((214, 164, 110)[i], (176, 128, 80)[i], f)) for i in range(3))
        i = y * W * 3
        c.px[i:i + W * 3] = bytes(col) * W
    # table edge highlight
    c.fill_rect(0, table_y, W, table_y + 4, (232, 190, 138))

    # soft shadow under saucer
    c.ellipse(512, 872, 330, 42, (120, 78, 45), 0.35, edge=6)

    # ---- saucer ----
    c.ellipse(512, 858, 300, 52, (244, 238, 224))
    c.ellipse(512, 852, 300, 52, (252, 248, 238))
    c.ellipse(512, 850, 210, 36, (226, 214, 196))

    # ---- teacup ----
    # cup body: rounded trapezoid, pastel mint
    cup_top_y = 640
    cup_bot_y = 846
    c.poly([(330, cup_top_y), (694, cup_top_y), (640, cup_bot_y),
            (384, cup_bot_y)], (186, 219, 200))
    # cup shading: right side slightly deeper
    c.poly([(600, cup_top_y), (694, cup_top_y), (640, cup_bot_y),
            (560, cup_bot_y)], (168, 205, 184))
    # cup bottom curve
    c.ellipse(512, cup_bot_y, 128, 26, (186, 219, 200))
    c.ellipse(512, cup_bot_y, 128, 26, (168, 205, 184), 0.0)
    # rim band
    c.ellipse(512, cup_top_y, 186, 26, (240, 244, 232))
    c.ellipse(512, cup_top_y, 186, 26, (214, 232, 214), 0.0)
    c.ellipse(512, cup_top_y, 168, 20, (120, 90, 60), 0.55)  # tea surface hint
    c.ellipse(512, cup_top_y + 2, 168, 18, (150, 108, 66), 0.0)
    # handle
    for ang in range(0, 361, 2):
        t = math.radians(ang)
        x = 700 + 52 * math.cos(t)
        y = 742 + 62 * math.sin(t)
        if x > 690:
            c.disc(x, y, 15, (186, 219, 200))
    for ang in range(0, 361, 2):
        t = math.radians(ang)
        x = 700 + 52 * math.cos(t)
        y = 742 + 62 * math.sin(t)
        if x > 690:
            c.disc(x, y, 7, (250, 214, 163))

    # ---- kitten ----
    # ears behind head: tall, clearly protruding above the head
    c.poly([(388, 420), (330, 212), (478, 340)], (247, 227, 192))  # left ear
    c.poly([(636, 420), (694, 212), (546, 340)], (247, 227, 192))  # right ear
    c.poly([(398, 388), (360, 258), (452, 348)], (244, 178, 178))  # inner L
    c.poly([(626, 388), (664, 258), (572, 348)], (244, 178, 178))  # inner R

    # head
    c.ellipse(512, 470, 198, 182, (250, 232, 198))
    # warm light on upper-left of face
    c.ellipse(470, 420, 150, 130, (255, 244, 216), 0.55, edge=30)
    # forehead tuft
    c.poly([(496, 302), (510, 250), (528, 300)], (250, 232, 198))
    c.poly([(528, 302), (552, 256), (560, 306)], (250, 232, 198))
    # soft tabby stripes on forehead for character
    c.thick_line(478, 318, 470, 348, 7, (232, 200, 160), 0.8)
    c.thick_line(512, 312, 512, 344, 7, (232, 200, 160), 0.8)
    c.thick_line(546, 318, 554, 348, 7, (232, 200, 160), 0.8)

    # cheeks blush
    c.ellipse(392, 560, 42, 26, (248, 190, 178), 0.55, edge=8)
    c.ellipse(632, 560, 42, 26, (248, 190, 178), 0.55, edge=8)

    # eyes: big, round, dark with sparkle
    for ex in (436, 588):
        c.ellipse(ex, 470, 46, 54, (64, 42, 30))
        c.ellipse(ex, 468, 40, 48, (52, 34, 24))
        c.disc(ex - 14, 452, 13, (255, 255, 255))
        c.disc(ex + 12, 486, 6, (255, 255, 255), 0.9)
        # tiny lower glint
        c.disc(ex - 4, 492, 4, (255, 255, 255), 0.7)

    # nose + mouth
    c.poly([(500, 540), (524, 540), (512, 556)], (238, 140, 140))
    c.ellipse(512, 548, 12, 8, (238, 140, 140))
    c.thick_line(512, 556, 512, 570, 3, (150, 105, 80))
    c.thick_line(512, 570, 492, 582, 3, (150, 105, 80))
    c.thick_line(512, 570, 532, 582, 3, (150, 105, 80))

    # whiskers
    for (x0, y0, x1, y1) in [
        (352, 540, 262, 520), (352, 556, 268, 556), (354, 572, 276, 592),
        (672, 540, 762, 520), (672, 556, 756, 556), (670, 572, 748, 592),
    ]:
        c.thick_line(x0, y0, x1, y1, 2, (200, 170, 140), 0.85)

    # ---- paw draped over the cup rim (front left) ----
    c.ellipse(408, 648, 52, 34, (250, 232, 198))
    c.ellipse(408, 640, 52, 30, (255, 244, 216), 0.6, edge=10)
    # toe lines
    c.thick_line(392, 668, 392, 682, 3, (210, 180, 150))
    c.thick_line(410, 672, 410, 686, 3, (210, 180, 150))
    c.thick_line(428, 668, 428, 682, 3, (210, 180, 150))
    # pink toe beans hint
    c.ellipse(408, 684, 10, 6, (244, 178, 178), 0.8)

    # second paw peeking on right rim, smaller
    c.ellipse(620, 652, 34, 22, (250, 232, 198))
    c.ellipse(620, 646, 34, 18, (255, 244, 216), 0.6, edge=8)

    # ---- gentle vignette: darken only near the edges, from the centre ----
    cx0, cy0 = W / 2.0, H / 2.0
    rmax = math.hypot(cx0, cy0)
    for y in range(0, H):
        for x in range(0, W):
            r = math.hypot(x - cx0, y - cy0) / rmax
            if r > 0.72:
                c.set(x, y, (90, 60, 35), (r - 0.72) * 0.55)

    return c


def write_png(path, c):
    raw = bytearray()
    for y in range(c.h):
        raw.append(0)
        raw += c.px[y * c.w * 3:(y + 1) * c.w * 3]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    c = draw()
    size = write_png("/output/entry.png", c)
    print(f"wrote /output/entry.png {size} bytes")


if __name__ == "__main__":
    main()
