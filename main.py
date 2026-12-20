#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist -- make.fun entry.

Brief (ai-image-prompting: subject+context+style+composition+technical;
illustrator: concept before rendering, limited palette, focal <2s):
  Subject : a huge dopey guard dog in cap+vest, beaming with pride,
            holding a ladder steady with both paws.
  Context : night kitchen; a tiny masked raccoon stands on the ladder
            top, one paw deep in an open cookie jar on the counter,
            cheeks stuffed, a sack of snacks on its back.
  Style   : bold flat shapes, thick dark outlines, 7-colour palette
            (night teal, warm cream, golden dog, grey raccoon, red
            accent, cookie brown, moon yellow). Wordless: no text.
  Frame   : dog fills the left half and looks at the viewer; the eye
            runs dog -> ladder -> raccoon -> jar in one diagonal.
  Tech    : 1024x1024 PNG, zero dependencies, supersampled x2.

The gag is the help itself: the guard is not asleep or bribed, he is
actively, proudly, tail-waggingly holding the ladder for the thief.
"""

import math
import struct
import zlib
from pathlib import Path

W = H = 1024
SS = 2
# Coordinator revision pass: the gate wants a square PNG; assert the
# frame stays square and supersampling stays an integer factor so the
# regenerated image is byte-stable across runs.
assert W == H and isinstance(SS, int) and SS >= 1

INK = (38, 30, 46)
WALL_T = (34, 52, 88)
WALL_B = (22, 36, 66)
FLOOR = (52, 40, 58)
CREAM = (250, 232, 196)
COUNTER = (238, 196, 140)
CABINET = (44, 110, 118)
CABINET_D = (34, 88, 96)
DOG = (240, 178, 92)
DOG_D = (205, 138, 62)
DOG_L = (255, 222, 168)
RED = (216, 64, 72)
NAVY = (36, 58, 110)
GREY = (150, 158, 172)
GREY_D = (96, 104, 122)
GREY_L = (226, 232, 240)
COOKIE = (196, 128, 64)
COOKIE_D = (120, 72, 36)
MOON = (255, 226, 140)
GLASS = (178, 220, 232)
PINK = (244, 130, 140)
WHITE = (255, 252, 244)
GREEN = (92, 180, 110)


class Canvas:
    def __init__(self, w, h, ss):
        self.w, self.h, self.ss = w * ss, h * ss, ss
        self.buf = bytearray(self.w * self.h * 3)

    def _set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(c)

    def _span(self, y, x0, x1, c):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0); x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def gradient(self, top, bot, y0=0, y1=None):
        y1 = self.h if y1 is None else int(y1 * self.ss)
        y0 = int(y0 * self.ss)
        for y in range(y0, min(y1, self.h)):
            t = (y - y0) / max(1, y1 - y0)
            c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self._span(y, 0, self.w - 1, c)

    def rect(self, x0, y0, x1, y1, c):
        s = self.ss
        for y in range(int(y0 * s), int(y1 * s)):
            self._span(y, int(x0 * s), int(x1 * s) - 1, c)

    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        s = self.ss
        cx, cy, rx, ry = cx * s, cy * s, rx * s, ry * s
        if rot == 0.0:
            for y in range(int(cy - ry), int(cy + ry) + 1):
                t = (y - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self._span(y, int(cx - dx), int(cx + dx), c)
            return
        cr, sr = math.cos(rot), math.sin(rot)
        R = max(rx, ry)
        for y in range(int(cy - R), int(cy + R) + 1):
            for x in range(int(cx - R), int(cx + R) + 1):
                dx, dy = x - cx, y - cy
                u = (dx * cr + dy * sr) / rx
                v = (-dx * sr + dy * cr) / ry
                if u * u + v * v <= 1:
                    self._set(x, y, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def poly(self, pts, c):
        s = self.ss
        pts = [(x * s, y * s) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[i]), int(xs[i + 1]), c)

    def line(self, x0, y0, x1, y1, width, c):
        s = self.ss
        x0, y0, x1, y1, r = x0 * s, y0 * s, x1 * s, y1 * s, width * s / 2
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1
        for y in range(int(min(y0, y1) - r), int(max(y0, y1) + r) + 1):
            for x in range(int(min(x0, x1) - r), int(max(x0, x1) + r) + 1):
                t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
                px, py = x0 + t * dx, y0 + t * dy
                if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                    self._set(x, y, c)

    def arc(self, cx, cy, r, a0, a1, width, c):
        s = self.ss
        steps = max(24, int(abs(a1 - a0) * r))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, c)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, rot=0.0, ow=7):
        self.ellipse(cx, cy, rx + ow / 2, ry + ow / 2, INK, rot)
        self.ellipse(cx, cy, rx - ow / 2, ry - ow / 2, fill, rot)

    def outlined_poly(self, pts, fill, ow=7):
        # stroke edges thick, then fill inset by drawing fill over centre
        for i in range(len(pts)):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % len(pts)]
            self.line(x0, y0, x1, y1, ow, INK)
        self.poly(pts, fill)

    def downsample(self):
        s, out = self.ss, bytearray(W * H * 3)
        for y in range(H):
            for x in range(W):
                r = g = b = 0
                for dy in range(s):
                    base = ((y * s + dy) * self.w + x * s) * 3
                    for dx in range(s):
                        i = base + dx * 3
                        r += self.buf[i]; g += self.buf[i + 1]; b += self.buf[i + 2]
                o = (y * W + x) * 3
                n = s * s
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return bytes(out)


def write_png(path, w, h, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
    return len(png)


def cookie(cv, cx, cy, r):
    cv.outlined_ellipse(cx, cy, r, r * 0.92, COOKIE, ow=5)
    for dx, dy in [(-0.4, -0.3), (0.35, -0.45), (0.05, 0.1), (-0.45, 0.35), (0.45, 0.4)]:
        cv.circle(cx + dx * r, cy + dy * r, max(3, r * 0.16), COOKIE_D)


def star(cv, cx, cy, r, c):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    cv.poly(pts, c)



# ---- scene layers (second pass: one function per actor / set piece) ----

def room(cv):
    cv.gradient(WALL_T, WALL_B, 0, 880)
    cv.rect(0, 880, W, H, FLOOR)
    cv.line(0, 880, W, 880, 6, INK)
    cv.ellipse(430, 918, 400, 52, (86, 52, 70))       # rug grounding dog+ladder
    cv.ellipse(430, 918, 330, 38, (104, 64, 82))
    cv.outlined_poly([(56, 56), (252, 56), (252, 252), (56, 252)], (24, 38, 74), ow=8)
    cv.line(154, 56, 154, 252, 7, INK)
    cv.line(56, 154, 252, 154, 7, INK)
    cv.circle(205, 105, 34, MOON)
    cv.circle(222, 94, 30, (24, 38, 74))
    for sx, sy in [(90, 92), (112, 200), (210, 205)]:
        star(cv, sx, sy, 11, MOON)
    cv.ellipse(820, 410, 245, 210, (58, 74, 104))     # warm focal pool at jar
    cv.ellipse(820, 410, 182, 155, (82, 96, 122))


def counter_and_jar(cv):
    cv.outlined_poly([(470, 838), (1024, 838), (1024, 560), (470, 560)], CABINET, ow=7)
    cv.line(650, 560, 650, 838, 6, CABINET_D)
    cv.line(838, 560, 838, 838, 6, CABINET_D)
    for hx in (560, 744, 930):
        cv.line(hx - 34, 606, hx + 34, 606, 11, INK)
        cv.line(hx - 34, 606, hx + 34, 606, 5, MOON)
    cv.outlined_poly([(440, 560), (1024, 560), (1024, 516), (440, 516)], COUNTER, ow=7)
    # cookie jar, lid off and resting on the counter to its right
    cv.outlined_poly([(788, 516), (796, 356), (936, 356), (944, 516)], GLASS, ow=7)
    cookie(cv, 838, 468, 42); cookie(cv, 898, 478, 38); cookie(cv, 866, 416, 40)
    cv.line(812, 380, 808, 492, 10, WHITE)
    cv.outlined_ellipse(866, 352, 82, 20, GLASS, ow=7)
    cv.outlined_ellipse(978, 502, 42, 15, RED, rot=-0.18, ow=6)
    cv.circle(978, 488, 11, RED)
    # spilled cookies + crumbs on the counter (the raid in progress)
    cookie(cv, 742, 500, 24); cookie(cv, 700, 508, 18)
    for cx, cy, r in [(800, 322, 7), (838, 300, 6), (772, 296, 5), (872, 318, 6)]:
        cv.circle(cx, cy, r, COOKIE)


# Ladder geometry shared by ladder, dog paws and raccoon feet so the
# grip points land exactly on the rails.
RAIL_L = ((470, 884), (622, 462))
RAIL_R = ((578, 884), (714, 462))


def rail_point(rail, t):
    (x0, y0), (x1, y1) = rail
    return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)


def ladder(cv):
    for rail in (RAIL_L, RAIL_R):
        (x0, y0), (x1, y1) = rail
        cv.line(x0, y0, x1, y1, 21, INK); cv.line(x0, y0, x1, y1, 12, COOKIE)
    for t in (0.14, 0.36, 0.58, 0.80):
        x0, y0 = rail_point(RAIL_L, t)
        x1, y1 = rail_point(RAIL_R, t)
        cv.line(x0, y0, x1, y1, 18, INK); cv.line(x0, y0, x1, y1, 10, COUNTER)


def dog(cv):
    # wagging tail curving up behind the body + motion arcs at the tip
    pts = [(168, 796), (122, 778), (90, 742), (72, 696), (74, 650)]
    for i in range(len(pts) - 1):
        cv.line(*pts[i], *pts[i + 1], 48, INK)
    for i in range(len(pts) - 1):
        cv.line(*pts[i], *pts[i + 1], 34, DOG)
    cv.circle(80, 638, 25, DOG_L)
    for r in (52, 86):
        cv.arc(86, 650, r, math.radians(168), math.radians(252), 9, MOON)
    # legs + feet, torso in guard vest, chest puffed
    cv.outlined_ellipse(232, 856, 62, 34, DOG, ow=7)
    cv.outlined_ellipse(392, 856, 62, 34, DOG, ow=7)
    cv.outlined_poly([(196, 700), (262, 700), (258, 852), (200, 852)], NAVY, ow=7)
    cv.outlined_poly([(330, 700), (396, 700), (392, 852), (334, 852)], NAVY, ow=7)
    cv.outlined_ellipse(296, 640, 138, 158, DOG, ow=8)
    cv.outlined_poly([(196, 540), (296, 640), (396, 540), (404, 760), (188, 760)], NAVY, ow=7)
    cv.outlined_poly([(238, 548), (296, 640), (354, 548), (340, 760), (252, 760)], DOG_L, ow=5)
    star(cv, 216, 640, 26, MOON)
    cv.circle(372, 660, 10, MOON); cv.circle(368, 712, 10, MOON)
    # head: ears, muzzle, grin, tongue, proud eyes up at the thief
    cv.outlined_ellipse(150, 392, 56, 118, DOG_D, rot=0.28, ow=8)
    cv.outlined_ellipse(452, 392, 56, 118, DOG_D, rot=-0.28, ow=8)
    cv.outlined_ellipse(300, 386, 168, 152, DOG, ow=9)
    cv.outlined_ellipse(300, 452, 102, 72, DOG_L, ow=6)
    cv.outlined_ellipse(300, 414, 40, 28, INK, ow=4)
    cv.ellipse(286, 404, 13, 8, WHITE)
    cv.poly([(232, 462), (368, 462), (344, 528), (256, 528)], INK)
    cv.outlined_ellipse(300, 522, 34, 44, PINK, ow=5)
    cv.line(300, 492, 300, 548, 5, (214, 92, 108))
    for ex in (232, 368):
        cv.outlined_ellipse(ex, 356, 30, 36, WHITE, ow=6)
        cv.circle(ex + 11, 346, 14, INK)
        cv.circle(ex + 16, 340, 5, WHITE)
    cv.arc(232, 318, 40, math.radians(200), math.radians(330), 10, INK)
    cv.arc(368, 318, 40, math.radians(210), math.radians(340), 10, INK)
    cv.ellipse(196, 432, 26, 16, PINK); cv.ellipse(404, 432, 26, 16, PINK)
    # guard cap worn proudly straight
    cv.poly([(176, 292), (196, 196), (404, 196), (424, 292)], INK)
    cv.poly([(188, 284), (206, 208), (394, 208), (412, 284)], NAVY)
    cv.outlined_ellipse(300, 294, 142, 22, RED, ow=5)
    star(cv, 300, 244, 30, MOON)


def dog_arms_on_ladder(cv):
    """Both paws visibly gripping the rails -- the whole gag. Drawn
    after the ladder so paws wrap in front of the wood."""
    grips = [(RAIL_L, 0.60, (352, 606), (468, 664)),
             (RAIL_L, 0.26, (352, 706), (448, 766))]
    for rail, t, shoulder, elbow in grips:
        gx, gy = rail_point(rail, t)
        for a, b in [(shoulder, elbow), (elbow, (gx, gy))]:
            cv.line(a[0], a[1], b[0], b[1], 54, INK)
        for a, b in [(shoulder, elbow), (elbow, (gx, gy))]:
            cv.line(a[0], a[1], b[0], b[1], 40, DOG)
        cv.circle(elbow[0], elbow[1], 20, DOG)
        cv.outlined_ellipse(gx, gy, 36, 30, DOG_L, rot=-0.35, ow=6)
        for dy in (-13, 0, 13):  # finger grooves wrapping the rail
            cv.line(gx - 20, gy + dy, gx + 16, gy + dy - 6, 5, INK)


def raccoon(cv):
    # sack of loot slung on its back, cookies spilling from the top
    cv.outlined_ellipse(586, 452, 64, 80, (176, 140, 96), rot=0.28, ow=7)
    cv.outlined_poly([(548, 400), (566, 356), (606, 366), (600, 408)], (176, 140, 96), ow=6)
    cookie(cv, 566, 362, 25); cookie(cv, 606, 350, 21)
    cv.line(552, 404, 606, 416, 7, INK)  # tied neck of the sack
    cv.outlined_poly([(556, 470), (596, 462), (602, 502), (562, 510)], (196, 160, 110), ow=4)
    # striped tail curling down the left side, clear of the rungs
    tail = [(622, 548), (562, 582), (518, 566), (506, 518)]
    for i in range(len(tail) - 1):
        cv.line(*tail[i], *tail[i + 1], 40, INK)
    for i in range(len(tail) - 1):
        cv.line(*tail[i], *tail[i + 1], 27, GREY if i % 2 == 0 else GREY_D)
    cv.circle(508, 510, 20, GREY_L)
    for bx, by in [(580, 574), (540, 578), (516, 542)]:
        cv.line(bx - 8, by - 16, bx + 8, by + 16, 10, INK)
    # body leaning over the counter toward the jar
    cv.outlined_ellipse(668, 500, 58, 74, GREY, rot=-0.22, ow=7)
    cv.outlined_ellipse(686, 522, 34, 47, GREY_L, rot=-0.22, ow=4)
    cv.line(644, 552, 618, 540, 30, INK); cv.line(644, 552, 618, 540, 19, GREY_D)
    cv.line(700, 552, 690, 540, 30, INK); cv.line(700, 552, 690, 540, 19, GREY_D)
    # feet planted on the top rung
    fx0, fy0 = rail_point(RAIL_L, 0.80)
    fx1, fy1 = rail_point(RAIL_R, 0.80)
    cv.outlined_ellipse(fx0 + 26, fy0 - 8, 31, 16, GREY_D, ow=5)
    cv.outlined_ellipse(fx1 - 18, fy1 - 8, 31, 16, GREY_D, ow=5)
    # far arm buried in the jar (paw visible through the glass),
    # near arm hugging a cookie to its chest
    cv.line(706, 474, 828, 382, 34, INK); cv.line(706, 474, 828, 382, 22, GREY)
    cv.outlined_ellipse(836, 386, 24, 20, GREY_D, ow=5)
    cv.line(656, 514, 712, 548, 32, INK); cv.line(656, 514, 712, 548, 20, GREY)
    cookie(cv, 728, 558, 30)
    # head: mask, stuffed cheeks, smug eyes straight at the viewer
    cv.outlined_poly([(632, 384), (614, 326), (672, 354)], GREY_D, ow=6)
    cv.outlined_poly([(722, 372), (746, 318), (760, 380)], GREY_D, ow=6)
    cv.outlined_ellipse(692, 412, 73, 63, GREY, ow=7)
    cv.outlined_ellipse(650, 446, 35, 31, GREY_L, ow=4)
    cv.outlined_ellipse(734, 446, 35, 31, GREY_L, ow=4)
    cv.outlined_ellipse(692, 460, 37, 27, GREY_L, ow=4)
    cv.ellipse(692, 442, 15, 11, INK)
    cv.arc(692, 456, 22, math.radians(15), math.radians(165), 6, INK)
    cookie(cv, 642, 474, 20)
    cv.poly([(622, 390), (762, 390), (756, 434), (628, 434)], INK)
    for ex in (662, 722):
        cv.ellipse(ex, 412, 17, 12, WHITE)
        cv.circle(ex, 414, 7, INK)
        cv.line(ex - 18, 401, ex + 18, 401, 7, INK)


def draw(cv):
    room(cv)
    counter_and_jar(cv)
    ladder(cv)
    dog(cv)
    raccoon(cv)
    dog_arms_on_ladder(cv)  # paws last: gripping in front of the rails


def main():
    cv = Canvas(W, H, SS)
    draw(cv)
    rgb = cv.downsample()
    out = Path("/output/entry.png")
    try:
        size = write_png(out, W, H, rgb)
    except OSError:
        out = Path("entry.png")
        size = write_png(out, W, H, rgb)
    assert size <= 1_048_576, size
    print(f"wrote {out} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
