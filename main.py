#!/usr/bin/env python3
"""Render one 1024x1024 picture: a cat who definitely didn't touch the sofa.

Procedural, deterministic, standard library only. A big orange cat sits in
the foreground with both front paws raised in a hands-up alibi, eyes rolled
away in complete innocence -- while stuffing is still stuck to one raised
paw, a thread runs from that paw back to the torn sofa arm, the seat
cushion holds a cat-shaped dent thick with orange fur, claw slashes spill
stuffing, a cushion lies toppled on the floor, and paw prints in stuffing
dust lead straight back to the cat. No text anywhere.
"""
import math
import os
import struct
import zlib

SIZE = 1024
SS = 2                      # supersampling factor, box-downsampled at the end
W = SIZE * SS


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * W * 3)

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, col):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, x * SS, (x + w) * SS - 1, col)

    def ellipse(self, cx, cy, rx, ry, col):
        y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
        for yy in range(y0, y1 + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, (cx - dx) * SS, (cx + dx) * SS, col)

    def poly(self, pts, col):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, xs[i] * SS, xs[i + 1] * SS, col)

    def rrect(self, x, y, w, h, r, col):
        self.rect(x + r, y, w - 2 * r, h, col)
        self.rect(x, y + r, w, h - 2 * r, col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.ellipse(cx, cy, r, r, col)

    def line(self, x1, y1, x2, y2, width, col):
        n = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
        for i in range(n + 1):
            t = i / n
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                          width / 2, width / 2, col)

    def curve(self, pts, width, col):
        """Thick polyline through pts (Catmull-Rom smoothed)."""
        p = [pts[0]] + list(pts) + [pts[-1]]
        for i in range(len(p) - 3):
            for j in range(24):
                t = j / 24
                x = 0.5 * ((2 * p[i + 1][0]) + (-p[i][0] + p[i + 2][0]) * t +
                           (2 * p[i][0] - 5 * p[i + 1][0] + 4 * p[i + 2][0] - p[i + 3][0]) * t * t +
                           (-p[i][0] + 3 * p[i + 1][0] - 3 * p[i + 2][0] + p[i + 3][0]) * t ** 3)
                y = 0.5 * ((2 * p[i + 1][1]) + (-p[i][1] + p[i + 2][1]) * t +
                           (2 * p[i][1] - 5 * p[i + 1][1] + 4 * p[i + 2][1] - p[i + 3][1]) * t * t +
                           (-p[i][1] + 3 * p[i + 1][1] - 3 * p[i + 2][1] + p[i + 3][1]) * t ** 3)
                self.ellipse(x, y, width / 2, width / 2, col)

    def outline_ellipse(self, cx, cy, rx, ry, width, col):
        steps = 90
        prev = None
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], pt[0], pt[1], width, col)
            prev = pt

    def downsample(self):
        out = bytearray(SIZE * SIZE * 3)
        for y in range(SIZE):
            for x in range(SIZE):
                i = ((y * SS) * W + x * SS) * 3
                j = (y * SIZE + x) * 3
                for c in range(3):
                    out[j + c] = (self.px[i + c] + self.px[i + 3 + c] +
                                  self.px[i + W * 3 + c] +
                                  self.px[i + W * 3 + 3 + c]) // 4
        return bytes(out)


def png_bytes(rgb, size=SIZE):
    raw = b"".join(b"\x00" + rgb[y * size * 3:(y + 1) * size * 3]
                   for y in range(size))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


class Rng:
    """Tiny deterministic LCG so fur/stuffing speckle never changes."""
    def __init__(self, seed=20261228):
        self.s = seed

    def next(self):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s / 0x7FFFFFFF

    def between(self, a, b):
        return a + (b - a) * self.next()


# palette
WALL_T, WALL_B = (250, 226, 190), (240, 205, 160)
FLOOR_T, FLOOR_B = (176, 118, 74), (140, 88, 52)
TEAL, TEAL_D, TEAL_L = (24, 128, 134), (15, 92, 100), (46, 158, 160)
CREAM = (255, 246, 226)
ORANGE, ORANGE_D, ORANGE_L = (238, 140, 44), (205, 105, 26), (252, 176, 92)
PINK = (244, 150, 150)
DARK = (52, 36, 30)
WHITE = (255, 253, 248)


def speckle(cv, rng, cx, cy, rx, ry, n, col, rmin=2.0, rmax=5.0):
    for _ in range(n):
        a = rng.next() * 2 * math.pi
        d = math.sqrt(rng.next())
        cv.ellipse(cx + rx * d * math.cos(a), cy + ry * d * math.sin(a),
                   rng.between(rmin, rmax), rng.between(rmin, rmax) * 0.6, col)


def stuffing(cv, rng, cx, cy, scale=1.0):
    for dx, dy, r in ((-26, 4, 26), (0, -14, 32), (28, 6, 24), (-6, 14, 28),
                      (16, -22, 20)):
        cv.ellipse(cx + dx * scale, cy + dy * scale, r * scale, r * 0.78 * scale,
                   (244, 238, 224))
    speckle(cv, rng, cx, cy, 44 * scale, 30 * scale, 26, WHITE, 2, 5)


def claw_slashes(cv, rng, x, y, length=150, angle=0.9, gap=34):
    """Three tapered, frayed gashes with stuffing bursting along them."""
    dx, dy = math.cos(angle), math.sin(angle)
    px, py = -dy, dx
    for k in (-1, 0, 1):
        ox, oy = x + px * gap * k, y + py * gap * k
        ex, ey = ox + dx * length, oy + dy * length
        mx, my = ox + dx * length * 0.5, oy + dy * length * 0.5
        # pale torn fabric: a lens shape, fat in the middle, pointed ends
        cv.poly([(ox, oy), (mx + px * 19, my + py * 19), (ex, ey),
                 (mx - px * 19, my - py * 19)], (250, 240, 214))
        # dark slit down the middle
        cv.line(ox + dx * length * 0.14, oy + dy * length * 0.14,
                ox + dx * length * 0.86, oy + dy * length * 0.86,
                6, (10, 66, 72))
    for t in (0.35, 0.65):
        stuffing(cv, rng, x + dx * length * t, y + dy * length * t, 0.42)


def draw_sofa(cv, rng):
    # shadow + legs
    cv.ellipse(660, 838, 360, 42, (120, 76, 46))
    for x in (392, 902):
        cv.rect(x, 782, 26, 58, (92, 58, 36))
    # backrest
    cv.rrect(348, 268, 624, 360, 56, TEAL_D)
    cv.rrect(366, 284, 588, 330, 48, TEAL)
    # back cushions
    cv.rrect(392, 306, 262, 268, 40, TEAL_L)
    cv.rrect(672, 306, 262, 268, 40, TEAL_L)
    # seat base + cushions
    cv.rrect(348, 596, 624, 196, 44, TEAL_D)
    cv.rrect(392, 560, 262, 118, 34, (58, 170, 168))
    cv.rrect(672, 560, 262, 118, 34, (58, 170, 168))
    # arms
    cv.rrect(322, 452, 104, 330, 46, TEAL_D)
    cv.rrect(894, 452, 104, 330, 46, TEAL_D)
    cv.rrect(336, 452, 76, 300, 38, TEAL)
    cv.rrect(908, 452, 76, 300, 38, TEAL)

    # --- the cat-shaped dent: a darker cat silhouette pressed into the
    # left back cushion and seat, dusted thick with orange fur
    dent = (18, 104, 110)
    cv.ellipse(523, 486, 96, 74, dent)                 # curled body
    cv.ellipse(462, 412, 56, 52, dent)                 # head
    cv.poly([(424, 386), (432, 336), (464, 372)], dent)   # ears
    cv.poly([(478, 368), (510, 332), (514, 384)], dent)
    cv.curve([(600, 520), (640, 470), (618, 420)], 30, dent)  # tail curl
    speckle(cv, rng, 520, 470, 105, 95, 210, ORANGE_L, 2, 5)
    speckle(cv, rng, 462, 412, 48, 44, 60, ORANGE, 2, 4)
    speckle(cv, rng, 523, 618, 110, 40, 90, ORANGE_L, 2, 5)

    # --- claw slashes across the right back cushion and seat
    claw_slashes(cv, rng, 742, 340, length=170, angle=1.05)
    claw_slashes(cv, rng, 726, 586, length=140, angle=0.55, gap=30)

    # --- torn left armrest: gash + stuffing, the thread's anchor point
    claw_slashes(cv, rng, 352, 500, length=64, angle=1.25, gap=26)
    stuffing(cv, rng, 374, 540, 0.8)


def draw_cat(cv, rng):
    cx = 238
    # tail first: sweeps across the floor toward the sofa, tip twitching up
    cv.curve([(330, 880), (470, 930), (620, 922), (726, 884)], 44, ORANGE_D)
    cv.curve([(330, 872), (470, 920), (620, 912), (726, 876)], 34, ORANGE)
    for x, y in ((470, 918), (560, 916), (650, 900)):
        cv.line(x, y - 16, x + 8, y + 16, 13, ORANGE_D)
    cv.ellipse(734, 872, 30, 24, ORANGE_L)

    # haunches + body (sitting upright, prim)
    cv.ellipse(cx - 96, 872, 92, 66, ORANGE_D)
    cv.ellipse(cx + 96, 872, 92, 66, ORANGE_D)
    cv.ellipse(cx, 742, 138, 196, ORANGE)
    cv.ellipse(cx, 782, 88, 138, CREAM)                # belly
    for x, y, ln in ((cx - 122, 660, 44), (cx + 122, 660, 44),
                     (cx - 132, 742, 40), (cx + 132, 742, 40)):
        cv.line(x, y, x + (ln if x < cx else -ln), y + 10, 15, ORANGE_D)
    # feet neatly together
    cv.ellipse(cx - 52, 932, 56, 30, ORANGE_L)
    cv.ellipse(cx + 52, 932, 56, 30, ORANGE_L)
    for s in (-1, 1):
        for k in (-16, 0, 16):
            cv.line(cx + s * 52 + k, 916, cx + s * 52 + k, 934, 5, ORANGE_D)

    # raised front legs: the hands-up alibi
    cv.curve([(cx - 104, 668), (cx - 168, 560), (cx - 172, 452)], 52, ORANGE)
    cv.curve([(cx + 104, 668), (cx + 168, 560), (cx + 172, 452)], 52, ORANGE)
    for s in (-1, 1):                                   # paw pads facing us
        px, py = cx + s * 174, 424
        cv.ellipse(px, py, 44, 50, ORANGE_L)
        cv.ellipse(px, py + 16, 20, 16, PINK)
        for k in (-26, 0, 26):
            cv.ellipse(px + k, py - 26 + abs(k) // 3, 11, 13, PINK)

    # head
    cv.poly([(cx - 118, 402), (cx - 132, 268), (cx - 40, 330)], ORANGE)
    cv.poly([(cx + 118, 402), (cx + 132, 268), (cx + 40, 330)], ORANGE)
    cv.poly([(cx - 104, 384), (cx - 112, 302), (cx - 56, 342)], PINK)
    cv.poly([(cx + 104, 384), (cx + 112, 302), (cx + 56, 342)], PINK)
    cv.ellipse(cx, 452, 148, 132, ORANGE)
    cv.ellipse(cx, 512, 92, 66, CREAM)                  # muzzle
    for k in (-44, 0, 44):                              # forehead stripes
        cv.line(cx + k, 336, cx + k, 378, 14, ORANGE_D)
    for s in (-1, 1):
        cv.line(cx + s * 138, 470, cx + s * 104, 482, 13, ORANGE_D)
        cv.line(cx + s * 132, 512, cx + s * 100, 518, 13, ORANGE_D)

    # huge innocent eyes, rolled up and away from the sofa (to the left)
    for s in (-1, 1):
        ex = cx + s * 62
        cv.ellipse(ex, 448, 40, 48, WHITE)
        cv.ellipse(ex - 16, 424, 21, 27, (64, 140, 92))   # iris up-left
        cv.ellipse(ex - 16, 424, 10, 19, DARK)
        cv.ellipse(ex - 23, 412, 7, 9, WHITE)
        cv.curve([(ex - 38, 416), (ex, 398), (ex + 38, 416)], 9, ORANGE_D)
    # raised brows: pure innocence
    cv.curve([(cx - 104, 384), (cx - 62, 368), (cx - 22, 382)], 10, ORANGE_D)
    cv.curve([(cx + 22, 382), (cx + 62, 368), (cx + 104, 384)], 10, ORANGE_D)
    # tiny nose + small "who, me?" mouth, slightly open
    cv.poly([(cx - 15, 502), (cx + 15, 502), (cx, 520)], (224, 110, 120))
    cv.ellipse(cx, 546, 17, 13, (146, 64, 64))
    cv.ellipse(cx, 552, 11, 7, PINK)
    # whiskers
    for s in (-1, 1):
        for dy, tilt in ((-16, -18), (0, 0), (16, 18)):
            cv.line(cx + s * 62, 514 + dy // 2, cx + s * 196, 514 + tilt,
                    5, (255, 255, 255))
    # a few loose orange hairs on the chest
    speckle(cv, rng, cx, 700, 70, 60, 18, ORANGE_L, 2, 4)


def render():
    cv = Canvas()
    rng = Rng()
    # wall with a soft vertical falloff, skirting, floorboards
    for y in range(0, 768, 8):
        cv.rect(0, y, SIZE, 8, mix(WALL_T, WALL_B, y / 768))
    cv.rect(0, 740, SIZE, 28, (252, 240, 218))
    for y in range(768, SIZE, 8):
        cv.rect(0, y, SIZE, 8, mix(FLOOR_T, FLOOR_B, (y - 768) / 256))
    for y in (824, 884, 944):
        cv.rect(0, y, SIZE, 4, (122, 74, 44))
    # a plain framed picture (no text) and a floor lamp, far left
    cv.rrect(56, 84, 196, 150, 10, (122, 84, 52))
    cv.rrect(70, 98, 168, 122, 6, (196, 224, 232))
    cv.ellipse(190, 140, 30, 30, (250, 204, 92))
    cv.poly([(70, 220), (150, 150), (214, 220)], (120, 168, 120))
    cv.poly([(150, 220), (206, 168), (238, 220)], (96, 146, 104))
    # rug
    cv.ellipse(512, 912, 470, 104, (196, 84, 84))
    cv.ellipse(512, 912, 420, 86, (214, 108, 100))
    cv.outline_ellipse(512, 912, 446, 95, 7, (240, 200, 160))

    draw_sofa(cv, rng)

    # toppled cushion on the floor, fur side up: thick, puffy, piped edge
    cv.poly([(696, 846), (922, 806), (962, 922), (720, 962)], TEAL_D)
    cv.poly([(712, 848), (910, 814), (942, 912), (730, 946)], (58, 170, 168))
    cv.ellipse(826, 880, 104, 48, (76, 186, 182))
    cv.ellipse(826, 880, 16, 10, TEAL_D)                # button
    speckle(cv, rng, 824, 880, 100, 42, 150, ORANGE_L, 2, 5)
    claw_slashes(cv, rng, 786, 842, length=76, angle=0.55, gap=24)

    # stuffing dust + paw prints trailing from sofa to cat
    speckle(cv, rng, 560, 900, 260, 44, 90, (250, 242, 224), 2, 5)
    for x, y, s in ((668, 856, 1), (592, 884, -1), (512, 852, 1),
                    (440, 882, -1), (376, 854, 1)):
        cv.ellipse(x, y, 19, 14, (252, 246, 230))
        for k in (-13, 0, 13):
            cv.ellipse(x + k, y - 16, 6, 7, (252, 246, 230))
    # scattered fur tufts
    for x, y in ((430, 852), (640, 950), (880, 770), (520, 790), (960, 880)):
        speckle(cv, rng, x, y, 34, 14, 22, ORANGE, 2, 5)

    draw_cat(cv, rng)

    # the thread: from the torn armrest to the cat's raised right paw,
    # with a clump of stuffing still stuck to that paw
    cv.curve([(374, 528), (424, 486), (406, 440), (418, 412)], 9,
             (250, 240, 214))
    stuffing(cv, rng, 428, 400, 0.78)
    cv.ellipse(404, 392, 9, 12, PINK)                   # pad peeking through
    return cv.downsample()


def output_path():
    d = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if d:
        return os.path.join(d, "entry.png")
    if os.path.isdir("/output"):
        return "/output/entry.png"
    return os.path.join(os.getcwd(), "entry.png")


def main():
    path = output_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    data = png_bytes(render())
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print(f"wrote {path} ({len(data)} bytes, {SIZE}x{SIZE})")


if __name__ == "__main__":
    main()
