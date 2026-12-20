#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist -- make.fun entry, v2.

Brief (ai-image-prompting: subject+context+style+composition+technical;
illustrator: concept before rendering, limited palette, focal <2s):
  Subject : a huge dopey guard dog in cap+vest who has become the
            ladder himself -- a tiny masked raccoon stands on his cap,
            one paw buried in the cookie jar, tossing cookies down
            while the dog proudly holds a sack open to catch them.
  Context : warm cream kitchen at night, counter on the right with an
            oversized open cookie jar, moon window top-left.
  Style   : bold flat shapes, thick dark outlines, limited palette
            (cream wall, teal cabinet, golden dog, grey raccoon,
            navy uniform, red accent, cookie brown). Wordless.
  Frame   : one vertical stack reads top-to-bottom in a glance --
            raccoon in the jar -> cookies falling -> dog catching
            them in the sack, beaming up at his partner in crime.
  Tech    : 1024x1024 PNG, zero dependencies, supersampled x2.

v2 vs v1: the ladder gag was the field's cliche and the dark room
swallowed the characters. Here the dog IS the step-stool and the
catcher at once, faces are bigger, and the cream wall makes the
golden dog and grey raccoon pop at thumbnail size.
"""

import math
import struct
import zlib
from pathlib import Path

W = H = 1024
SS = 2

INK = (43, 32, 48)
WALL_T = (255, 240, 208)
WALL_B = (250, 216, 164)
FLOOR = (146, 96, 62)
FLOOR_D = (124, 78, 48)
CREAM = (255, 248, 230)
COUNTER = (238, 196, 140)
CABINET = (38, 116, 122)
CABINET_D = (28, 92, 98)
DOG = (242, 180, 92)
DOG_D = (205, 138, 62)
DOG_L = (255, 224, 170)
RED = (216, 64, 72)
NAVY = (36, 58, 110)
GREY = (152, 160, 174)
GREY_D = (96, 104, 122)
GREY_L = (230, 236, 244)
COOKIE = (198, 130, 64)
COOKIE_D = (120, 72, 36)
MOON = (255, 226, 140)
GLASS = (186, 226, 236)
PINK = (244, 130, 140)
WHITE = (255, 252, 244)
SACK = (178, 142, 96)
SACK_D = (146, 112, 70)
NIGHT = (30, 44, 80)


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
        steps = max(24, int(abs(a1 - a0) * r))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, c)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, rot=0.0, ow=7):
        self.ellipse(cx, cy, rx + ow / 2, ry + ow / 2, INK, rot)
        self.ellipse(cx, cy, rx - ow / 2, ry - ow / 2, fill, rot)

    def outlined_poly(self, pts, fill, ow=7):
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


def heart(cv, cx, cy, r, c):
    cv.circle(cx - r * 0.55, cy - r * 0.3, r * 0.62, c)
    cv.circle(cx + r * 0.55, cy - r * 0.3, r * 0.62, c)
    cv.poly([(cx - r * 1.12, cy - r * 0.05), (cx + r * 1.12, cy - r * 0.05),
             (cx, cy + r * 1.25)], c)


# ---- scene layers: room / counter+jar / dog / cap / raccoon / sack ----

def room(cv):
    cv.gradient(WALL_T, WALL_B, 0, 892)
    cv.rect(0, 892, W, H, FLOOR)
    for fx in range(80, W, 160):  # floor boards
        cv.line(fx, 892, fx - 40, H, 5, FLOOR_D)
    cv.line(0, 892, W, 892, 7, INK)
    cv.ellipse(380, 940, 360, 50, (196, 84, 84))   # rug under the dog
    cv.ellipse(380, 940, 288, 36, (216, 104, 100))
    # moon window, top-left, small so it never competes with the gag
    cv.outlined_poly([(52, 52), (226, 52), (226, 226), (52, 226)], NIGHT, ow=9)
    cv.line(139, 52, 139, 226, 7, INK)
    cv.line(52, 139, 226, 139, 7, INK)
    cv.circle(182, 98, 30, MOON)
    cv.circle(197, 88, 26, NIGHT)
    star(cv, 88, 88, 12, MOON); star(cv, 92, 184, 10, MOON)


def counter_and_jar(cv):
    # cabinet block on the right, counter slab on top at y=478
    cv.outlined_poly([(648, 892), (1024, 892), (1024, 514), (648, 514)], CABINET, ow=7)
    cv.line(836, 514, 836, 892, 6, CABINET_D)
    for hx in (742, 930):
        cv.line(hx - 36, 566, hx + 36, 566, 12, INK)
        cv.line(hx - 36, 566, hx + 36, 566, 5, MOON)
    cv.outlined_poly([(618, 514), (1024, 514), (1024, 478), (618, 478)], COUNTER, ow=7)
    # oversized cookie jar, lid off, cookies visible through the glass
    cv.outlined_poly([(776, 478), (786, 306), (946, 306), (956, 478)], GLASS, ow=8)
    cookie(cv, 836, 424, 44); cookie(cv, 902, 434, 40); cookie(cv, 868, 368, 42)
    cv.line(806, 336, 802, 452, 11, WHITE)
    cv.outlined_ellipse(866, 302, 88, 22, GLASS, ow=8)   # open mouth
    cv.outlined_ellipse(866, 302, 66, 14, (120, 170, 190), ow=4)
    # red lid tossed on the counter beside the jar
    cv.outlined_ellipse(694, 466, 44, 16, RED, rot=-0.14, ow=6)
    cv.circle(694, 450, 12, RED)
    cookie(cv, 986, 462, 22)  # one escapee on the counter


def dog(cv):
    # wagging tail sweeping up the left side + motion arcs
    pts = [(196, 830), (132, 812), (94, 762), (80, 700)]
    for i in range(len(pts) - 1):
        cv.line(*pts[i], *pts[i + 1], 52, INK)
    for i in range(len(pts) - 1):
        cv.line(*pts[i], *pts[i + 1], 37, DOG)
    cv.circle(82, 686, 27, DOG_L)
    for r in (56, 92):
        cv.arc(88, 700, r, math.radians(165), math.radians(255), 10, RED)
    # feet + trouser legs, big round torso in the guard vest
    cv.outlined_ellipse(262, 902, 68, 36, DOG, ow=7)
    cv.outlined_ellipse(486, 902, 68, 36, DOG, ow=7)
    cv.outlined_poly([(226, 756), (300, 756), (296, 896), (232, 896)], NAVY, ow=7)
    cv.outlined_poly([(448, 756), (522, 756), (516, 896), (452, 896)], NAVY, ow=7)
    cv.outlined_ellipse(374, 726, 158, 150, DOG, ow=8)
    cv.outlined_poly([(252, 620), (374, 726), (496, 620), (508, 828), (240, 828)], NAVY, ow=7)
    cv.outlined_poly([(306, 630), (374, 726), (442, 630), (428, 828), (320, 828)], DOG_L, ow=5)
    star(cv, 278, 716, 27, MOON)  # badge, no letters anywhere
    cv.circle(470, 736, 11, MOON); cv.circle(466, 788, 11, MOON)
    # head: floppy ears, huge muzzle, eyes rolled UP at the raccoon
    cv.outlined_ellipse(202, 500, 58, 124, DOG_D, rot=0.30, ow=8)
    cv.outlined_ellipse(552, 500, 58, 124, DOG_D, rot=-0.30, ow=8)
    cv.outlined_ellipse(377, 498, 178, 160, DOG, ow=9)
    cv.outlined_ellipse(377, 566, 108, 76, DOG_L, ow=6)
    cv.outlined_ellipse(377, 528, 42, 29, INK, ow=4)
    cv.ellipse(362, 518, 14, 8, WHITE)
    # wide open grin with tongue lolling out, pure dopey pride
    cv.poly([(300, 578), (454, 578), (428, 646), (326, 646)], INK)
    cv.outlined_ellipse(377, 640, 36, 46, PINK, ow=5)
    cv.line(377, 610, 377, 666, 5, (214, 92, 108))
    for ex in (300, 454):
        cv.outlined_ellipse(ex, 466, 33, 40, WHITE, ow=6)
        cv.circle(ex + 8, 446, 17, INK)      # pupils up at the thief
        cv.circle(ex + 14, 439, 6, WHITE)
    cv.arc(300, 424, 44, math.radians(195), math.radians(335), 11, INK)
    cv.arc(454, 424, 44, math.radians(205), math.radians(345), 11, INK)
    cv.ellipse(258, 544, 28, 17, PINK); cv.ellipse(496, 544, 28, 17, PINK)
    heart(cv, 196, 352, 20, PINK)   # he adores his partner in crime
    heart(cv, 150, 408, 13, PINK)


def dog_cap(cv):
    """Guard cap, squashed flat on top -- the raccoon stands on it.
    Drawn after the dog, before the raccoon's feet."""
    cv.poly([(252, 392), (272, 308), (482, 308), (502, 392)], INK)
    cv.poly([(264, 384), (282, 320), (472, 320), (490, 384)], NAVY)
    cv.outlined_ellipse(377, 394, 152, 24, RED, ow=5)
    star(cv, 298, 352, 24, MOON)


def sack_and_paws(cv):
    """The dog holds a loot sack wide open at his belly, catching
    the cookies raining down from the jar."""
    cv.outlined_ellipse(377, 856, 122, 96, SACK, ow=8)
    cv.outlined_poly([(318, 892), (368, 884), (374, 934), (324, 942)], SACK_D, ow=4)
    cv.outlined_ellipse(377, 788, 104, 32, INK, ow=6)        # open mouth
    cv.outlined_ellipse(377, 788, 86, 22, (92, 64, 40), ow=3)
    cookie(cv, 330, 784, 27); cookie(cv, 420, 786, 24)        # already caught
    cookie(cv, 376, 770, 25)  # sack already overflowing
    # arms from the vest shoulders down to the sack rim, paws gripping
    for shoulder, elbow, grip in [((268, 672), (218, 742), (286, 792)),
                                  ((486, 672), (536, 742), (468, 792))]:
        for a, b in [(shoulder, elbow), (elbow, grip)]:
            cv.line(a[0], a[1], b[0], b[1], 56, INK)
        for a, b in [(shoulder, elbow), (elbow, grip)]:
            cv.line(a[0], a[1], b[0], b[1], 41, DOG)
        cv.circle(elbow[0], elbow[1], 21, DOG)
        cv.outlined_ellipse(grip[0], grip[1], 34, 28, DOG_L, ow=6)
        for dy in (-11, 1, 13):
            cv.line(grip[0] - 18, grip[1] + dy, grip[0] + 16, grip[1] + dy, 5, INK)


def raccoon(cv):
    # striped tail curling out to the left, clear of the dog's face
    tail = [(424, 306), (336, 322), (288, 268), (302, 202)]
    for i in range(len(tail) - 1):
        cv.line(*tail[i], *tail[i + 1], 50, INK)
    for i in range(len(tail) - 1):
        cv.line(*tail[i], *tail[i + 1], 36, GREY if i % 2 == 0 else GREY_D)
    cv.circle(306, 192, 24, GREY_D)
    for bx, by in [(368, 318), (306, 288), (292, 238)]:
        cv.line(bx - 8, by - 18, bx + 8, by + 18, 12, INK)
    # body leaning right toward the jar, feet planted on the cap
    cv.outlined_ellipse(452, 272, 60, 72, GREY, rot=-0.28, ow=7)
    cv.outlined_ellipse(472, 294, 35, 48, GREY_L, rot=-0.28, ow=4)
    cv.line(436, 330, 404, 356, 32, INK); cv.line(436, 330, 404, 356, 20, GREY_D)
    cv.line(492, 324, 500, 354, 32, INK); cv.line(492, 324, 500, 354, 20, GREY_D)
    cv.outlined_ellipse(396, 364, 34, 17, GREY_D, ow=5)   # feet on the cap
    cv.outlined_ellipse(508, 362, 34, 17, GREY_D, ow=5)
    # far arm stretched all the way into the jar mouth, paw inside
    cv.line(502, 246, 700, 272, 36, INK); cv.line(502, 246, 700, 272, 23, GREY)
    cv.line(700, 272, 842, 300, 36, INK); cv.line(700, 272, 842, 300, 23, GREY)
    cv.outlined_ellipse(852, 306, 27, 22, GREY_D, ow=5)
    cookie(cv, 816, 330, 24)  # cookie clutched at the jar mouth
    # near arm mid-toss, flinging cookies down the dog's right side
    cv.line(478, 302, 548, 348, 34, INK); cv.line(478, 302, 548, 348, 21, GREY)
    cv.outlined_ellipse(562, 362, 23, 19, GREY_D, ow=5)
    cookie(cv, 592, 392, 27)  # next cookie, about to drop
    # head: bandit mask, stuffed cheeks, smug half-lidded eyes
    cv.outlined_poly([(452, 168), (430, 104), (496, 138)], GREY_D, ow=6)
    cv.outlined_poly([(548, 158), (578, 98), (592, 168)], GREY_D, ow=6)
    cv.outlined_ellipse(518, 192, 78, 66, GREY, ow=7)
    cv.outlined_ellipse(472, 228, 38, 33, GREY_L, ow=4)
    cv.outlined_ellipse(564, 228, 38, 33, GREY_L, ow=4)
    cv.outlined_ellipse(518, 242, 39, 28, GREY_L, ow=4)
    cv.ellipse(518, 224, 16, 11, INK)
    cv.arc(518, 238, 24, math.radians(15), math.radians(165), 6, INK)
    cookie(cv, 460, 256, 21)  # cookie poking from a stuffed cheek
    cv.poly([(444, 168), (592, 168), (586, 214), (450, 214)], INK)
    for ex in (486, 550):
        cv.ellipse(ex, 192, 18, 13, WHITE)
        cv.circle(ex + 4, 196, 7, INK)
        cv.line(ex - 19, 180, ex + 19, 180, 8, INK)  # smug lids



def draw(cv):
    room(cv)
    counter_and_jar(cv)
    dog(cv)
    dog_cap(cv)
    raccoon(cv)       # stands on the cap, paw in the jar
    sack_and_paws(cv) # paws last, gripping the sack rim in front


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
