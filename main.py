#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry.

Draws one adorable orange tabby kitten, mid-reach for a dangling yarn
ball, in warm golden light on a soft knitted blanket. Pure stdlib:
the rasterizer and the PNG encoder are written here by hand.
Deterministic output: the same bytes on every run.
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            self.buf[o:o + 3] = bytes(rgb)

    def blend(self, x, y, rgb, a):
        """Blend rgb over the pixel with alpha a (0..1)."""
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            b = self.buf
            b[o] = int(b[o] * (1 - a) + rgb[0] * a)
            b[o + 1] = int(b[o + 1] * (1 - a) + rgb[1] * a)
            b[o + 2] = int(b[o + 2] * (1 - a) + rgb[2] * a)

    def hline(self, x0, x1, y, rgb):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        o = self._off(x0, y)
        self.buf[o:o + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)

    def ellipse(self, cx, cy, rx, ry, rgb, outline=None, ow=0):
        """Filled ellipse; optional outline ring of width ow."""
        for y in range(max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)):
            dy = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            self.hline(int(cx - dx), int(cx + dx), y, rgb)
            if outline is not None and ow > 0:
                dx2 = (rx - ow) * math.sqrt(max(0.0, 1.0 - dy * dy))
                self.hline(int(cx - dx2), int(cx + dx2), y, outline)

    def circle(self, cx, cy, r, rgb, outline=None, ow=0):
        self.ellipse(cx, cy, r, r, rgb, outline, ow)

    def disc(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def polygon(self, pts, rgb):
        """Scanline fill of a simple polygon."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) >= 2:
                xs.sort()
                self.hline(int(xs[0]), int(xs[-1]), y, rgb)

    def thick_line(self, x0, y0, x1, y1, rgb, width):
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.disc(int(x), int(y), max(1, int(r)), rgb)

    def arc_points(self, cx, cy, rx, ry, a0, a1, n=48):
        pts = []
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        return pts

    def soft_disc(self, cx, cy, r, rgb, alpha):
        """A disc with a soft (feathered) edge."""
        for y in range(max(0, int(cy - r)), min(self.h, int(cy + r) + 1)):
            dy = (y - cy) / r
            dx = r * math.sqrt(max(0.0, 1.0 - dy * dy))
            for x in range(max(0, int(cx - dx)), min(self.w, int(cx + dx) + 1)):
                d = math.hypot(x - cx, y - cy) / r
                a = alpha * max(0.0, 1.0 - d * d)
                if a > 0.01:
                    self.blend(x, y, rgb, a)


# ------------------------------------------------------------- PNG writer
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------- palette
CREAM_TOP = (255, 243, 214)
CREAM_BOT = (247, 212, 164)
GLOW = (255, 226, 170)
BOKEH = (255, 232, 190)
BLANKET = (232, 122, 108)
BLANKET_DARK = (203, 92, 84)
BLANKET_LIGHT = (244, 158, 138)
STITCH = (255, 226, 196)
FUR = (232, 155, 74)
FUR_DARK = (196, 118, 44)
FUR_LIGHT = (251, 226, 182)
FUR_PALE = (253, 238, 205)
PINK = (245, 160, 150)
NOSE = (238, 120, 120)
EYE_AMBER = (226, 152, 30)
EYE_DARK = (58, 36, 18)
YARN = (214, 69, 65)
YARN_DARK = (178, 44, 48)
YARN_LIGHT = (240, 120, 110)
STRING = (170, 52, 48)


def draw_background(cv):
    # Warm vertical gradient, cream at the top to soft peach at the bottom.
    for y in range(H):
        t = y / (H - 1)
        r = int(CREAM_TOP[0] * (1 - t) + CREAM_BOT[0] * t)
        g = int(CREAM_TOP[1] * (1 - t) + CREAM_BOT[1] * t)
        b = int(CREAM_TOP[2] * (1 - t) + CREAM_BOT[2] * t)
        cv.hline(0, W - 1, y, (r, g, b))
    # Golden glow from the upper left, like late afternoon sun.
    cv.soft_disc(240, 180, 520, GLOW, 0.55)
    cv.soft_disc(880, 120, 300, (255, 240, 205), 0.35)
    # Soft bokeh circles, out of focus, warm and unobtrusive.
    rng = random.Random(11)
    for _ in range(14):
        x = rng.randint(40, W - 40)
        y = rng.randint(30, 620)
        r = rng.randint(18, 64)
        cv.soft_disc(x, y, r, BOKEH, rng.uniform(0.10, 0.22))
    # Gentle vignette so the eye stays on the middle of the frame.
    for cx, cy, r, a in ((512, 512, 760, 0.10),):
        for y in range(max(0, int(cy - r)), min(H, int(cy + r) + 1)):
            dy = (y - cy) / r
            dx = r * math.sqrt(max(0.0, 1.0 - dy * dy))
            for x in range(max(0, int(cx - dx)), min(W, int(cx + dx) + 1)):
                d = math.hypot(x - cx, y - cy) / r
                if d > 0.72:
                    cv.blend(x, y, (150, 95, 45), a * (d - 0.72) / 0.28 * 0.35)


def draw_blanket(cv):
    # A soft rose knitted blanket the kitten sits on, wavy top edge.
    top = []
    for x in range(0, W + 1, 8):
        top.append((x, 770 + int(14 * math.sin(x / 130.0)) +
                    int(6 * math.sin(x / 47.0))))
    poly = [(0, H)] + top + [(W, H)]
    cv.polygon(poly, BLANKET)
    # Fold shading: a few soft horizontal bands.
    for i, (fy, fa) in enumerate(((830, 0.16), (900, 0.20), (968, 0.16))):
        for x in range(0, W, 4):
            y = fy + int(8 * math.sin(x / 160.0 + i))
            cv.thick_line(x, y, x + 4, y, BLANKET_DARK, 10)
    # Knit stitches: rows of small V stitches in a lighter cream.
    rng = random.Random(23)
    for row_y in range(800, 1010, 26):
        for x in range(14, W - 10, 26):
            jx = x + rng.randint(-3, 3)
            jy = row_y + rng.randint(-3, 3)
            cv.thick_line(jx - 6, jy - 5, jx, jy + 4, STITCH, 3)
            cv.thick_line(jx + 6, jy - 5, jx, jy + 4, STITCH, 3)
    # A loose curl of yarn resting on the blanket.
    cv.thick_line(120, 940, 190, 920, YARN, 7)
    cv.thick_line(190, 920, 250, 945, YARN, 7)
    cv.thick_line(250, 945, 300, 930, YARN, 7)


def draw_yarn_ball(cv):
    # String coming down from the top of the frame, slightly swaying.
    pts = []
    for i in range(21):
        t = i / 20
        x = 800 + 26 * math.sin(t * 1.6) - 14 * t
        y = int(t * 268)
        pts.append((x, y))
    for i in range(len(pts) - 1):
        cv.thick_line(int(pts[i][0]), int(pts[i][1]),
                      int(pts[i + 1][0]), int(pts[i + 1][1]), STRING, 4)
    # The ball itself, red yarn with wound strands, low enough for the
    # kitten to reach.
    bx, by, br = 775, 330, 62
    cv.disc(bx, by, br, YARN)
    cv.soft_disc(bx - 18, by - 20, 44, YARN_LIGHT, 0.5)
    cv.soft_disc(bx + 20, by + 22, 40, YARN_DARK, 0.45)
    rng = random.Random(5)
    for _ in range(26):
        a0 = rng.uniform(0, 2 * math.pi)
        a1 = a0 + rng.uniform(0.7, 1.8)
        pts = cv.arc_points(bx, by, br * rng.uniform(0.55, 0.95),
                            br * rng.uniform(0.55, 0.95), a0, a1, 24)
        for i in range(len(pts) - 1):
            cv.thick_line(int(pts[i][0]), int(pts[i][1]),
                          int(pts[i + 1][0]), int(pts[i + 1][1]),
                          YARN_DARK if rng.random() < 0.5 else YARN_LIGHT, 3)
    # A loose strand trailing from the ball down to the kitten's paw.
    cv.thick_line(bx - 30, by + 52, 720, 440, YARN, 4)
    cv.thick_line(720, 440, 706, 500, YARN, 4)


# ---------------------------------------------------------------- kitten
def fur_strokes(cv, cx, cy, rx, ry, rng, n, dark=True):
    """Short curved fur strokes inside an ellipse region."""
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.random())
        x = cx + rx * rr * math.cos(a)
        y = cy + ry * rr * math.sin(a)
        ang = a + math.pi / 2 + rng.uniform(-0.4, 0.4)
        ln = rng.uniform(6, 14)
        col = FUR_DARK if (dark and rng.random() < 0.6) else FUR_LIGHT
        cv.thick_line(int(x), int(y),
                      int(x + ln * math.cos(ang)), int(y + ln * math.sin(ang)),
                      col, 2)


def draw_tail(cv):
    # Fluffy tail curled around the kitten's right side, clear of the body.
    pts = []
    for i in range(25):
        t = i / 24
        x = 700 + 95 * math.sin(t * 1.9) + 30 * t
        y = 930 - 130 * t + 40 * t * t
        pts.append((x, y))
    for i in range(len(pts) - 1):
        cv.thick_line(int(pts[i][0]), int(pts[i][1]),
                      int(pts[i + 1][0]), int(pts[i + 1][1]), FUR, 38)
    # Dark tabby rings on the tail.
    for t in (0.25, 0.5, 0.75):
        i = int(t * 24)
        cv.disc(int(pts[i][0]), int(pts[i][1]), 18, FUR_DARK)
        cv.disc(int(pts[i][0]), int(pts[i][1]), 12, FUR)
    # Pale fluffy tip.
    cv.disc(int(pts[-1][0]), int(pts[-1][1]), 20, FUR_PALE)
    cv.disc(int(pts[-1][0]) - 4, int(pts[-1][1]) - 4, 12, FUR_LIGHT)


def draw_body(cv, rng):
    # Soft shadow under the kitten on the blanket.
    cv.soft_disc(470, 930, 250, (120, 60, 40), 0.35)
    # Sitting body, plump and round, cream belly patch.
    cv.ellipse(470, 800, 215, 175, FUR)
    cv.ellipse(470, 830, 150, 130, FUR_LIGHT)
    cv.ellipse(470, 860, 105, 95, FUR_PALE)
    # Tabby stripes on the back and sides.
    for sx, sy, ln, ang in ((300, 700, 46, 0.5), (330, 760, 52, 0.3),
                            (640, 700, 46, -0.5), (610, 770, 52, -0.3),
                            (290, 830, 40, 0.9), (650, 830, 40, -0.9)):
        cv.thick_line(sx, sy, sx + int(ln * math.cos(ang)),
                      sy + int(ln * math.sin(ang)), FUR_DARK, 9)
    fur_strokes(cv, 470, 800, 205, 165, rng, 340)
    # Left front paw resting on the blanket, toes showing.
    cv.ellipse(350, 895, 62, 48, FUR)
    cv.ellipse(350, 905, 46, 34, FUR_LIGHT)
    for dx in (-22, 0, 22):
        cv.thick_line(350 + dx, 915, 350 + dx, 935, FUR_DARK, 3)
    # Raised right paw reaching up toward the yarn ball, clear of the head.
    cv.ellipse(688, 652, 44, 82, FUR)
    cv.ellipse(706, 572, 54, 48, FUR)
    cv.ellipse(706, 566, 40, 34, FUR_LIGHT)
    # Tiny pink toe beans on the raised paw.
    for dx, dy in ((-18, -12), (0, -20), (18, -12), (0, 2)):
        cv.disc(706 + dx, 566 + dy, 7, PINK)
    fur_strokes(cv, 470, 800, 150, 120, rng, 120, dark=False)


def draw_head(cv, rng):
    hx, hy = 470, 500
    # Ears: tall triangles with pink inner ears and dark tips.
    cv.polygon([(330, 400), (372, 300), (440, 380)], FUR)
    cv.polygon([(610, 400), (568, 300), (500, 380)], FUR)
    cv.polygon([(352, 386), (376, 322), (420, 372)], PINK)
    cv.polygon([(588, 386), (564, 322), (520, 372)], PINK)
    cv.polygon([(366, 312), (372, 300), (384, 306)], FUR_DARK)
    cv.polygon([(574, 312), (568, 300), (556, 306)], FUR_DARK)
    # Big round head, slightly wider than tall, cream muzzle patch.
    cv.ellipse(hx, hy, 190, 178, FUR)
    cv.ellipse(hx, hy + 62, 118, 92, FUR_LIGHT)
    cv.ellipse(hx, hy + 78, 88, 62, FUR_PALE)
    # Forehead tabby stripes: a little crown of stripes.
    for dx, ang in ((-52, 0.35), (-18, 0.12), (18, -0.12), (52, -0.35)):
        cv.thick_line(hx + dx, hy - 138, hx + dx + int(26 * math.sin(ang)),
                      hy - 108, FUR_DARK, 8)
    # Cheek stripes.
    for sx, sy, ex, ey in ((300, 520, 332, 536), (296, 556, 330, 566),
                           (640, 520, 608, 536), (644, 556, 610, 566)):
        cv.thick_line(sx, sy, ex, ey, FUR_DARK, 7)
    fur_strokes(cv, hx, hy, 185, 172, rng, 420)
    # Huge amber eyes, the heart of the picture.
    for ex in (398, 542):
        cv.disc(ex, hy - 18, 46, (255, 250, 238))          # eye white
        cv.disc(ex, hy - 18, 40, EYE_AMBER)                # iris
        cv.disc(ex, hy - 18, 40, EYE_AMBER)
        cv.ellipse(ex, hy - 18, 13, 30, EYE_DARK)          # tall pupil
        cv.disc(ex - 13, hy - 34, 10, (255, 255, 255))     # sparkle
        cv.disc(ex + 12, hy - 4, 5, (255, 255, 255))
        # Upper lash line.
        pts = cv.arc_points(ex, hy - 18, 44, 44, math.pi * 1.08, math.pi * 1.92, 20)
        for i in range(len(pts) - 1):
            cv.thick_line(int(pts[i][0]), int(pts[i][1]),
                          int(pts[i + 1][0]), int(pts[i + 1][1]),
                          FUR_DARK, 4)
    # Tiny pink nose and mouth.
    cv.polygon([(hx - 20, hy + 58), (hx + 20, hy + 58), (hx, hy + 82)], NOSE)
    cv.thick_line(hx, hy + 82, hx, hy + 96, FUR_DARK, 3)
    cv.thick_line(hx, hy + 96, hx - 22, hy + 108, FUR_DARK, 3)
    cv.thick_line(hx, hy + 96, hx + 22, hy + 108, FUR_DARK, 3)
    # Blush spots on the cheeks.
    cv.soft_disc(hx - 96, hy + 62, 26, (244, 150, 130), 0.45)
    cv.soft_disc(hx + 96, hy + 62, 26, (244, 150, 130), 0.45)
    # Whiskers, long and fine, three a side.
    for wy, spread in ((hy + 52, 1.0), (hy + 68, 1.15), (hy + 84, 1.3)):
        cv.thick_line(hx - 92, wy, hx - 210, wy - int(26 * spread),
                      (250, 244, 230), 3)
        cv.thick_line(hx + 92, wy, hx + 210, wy - int(26 * spread),
                      (250, 244, 230), 3)


def add_grain(cv, rng):
    """A whisper of grain so the picture reads as a photograph, not a
    flat sketch. Kept tiny so the PNG stays well under the 1 MiB cap."""
    for _ in range(60000):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        d = rng.randint(-9, 9)
        o = (y * W + x) * 3
        b = cv.buf
        b[o] = max(0, min(255, b[o] + d))
        b[o + 1] = max(0, min(255, b[o + 1] + d))
        b[o + 2] = max(0, min(255, b[o + 2] + d))


def main():
    rng = random.Random(20261206)
    cv = Canvas(W, H)
    draw_background(cv)
    draw_blanket(cv)
    draw_yarn_ball(cv)
    draw_tail(cv)
    draw_body(cv, rng)
    draw_head(cv, rng)
    add_grain(cv, rng)
    size = write_png(cv, OUT)
    print(f"wrote {OUT}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
