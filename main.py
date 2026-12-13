#!/usr/bin/env python3
"""One image: a blameless cat, a birthday cake with a cat-shaped tunnel.

Pure-stdlib flat illustration, rendered at 2x and box-downsampled to
1024x1024 so every edge is anti-aliased in the grader's bare Python.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
RW, RH = W * SS, H * SS
px = [bytearray(RW * 3) for _ in range(RH)]


def C(hexs):
    return bytes((int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16)))


CREAM = C("#fff1d4")
ARCH = C("#ffd9a8")
TEAL = C("#177e74")
TEAL_D = C("#0f5f58")
INK = C("#26232e")
INK_SOFT = C("#3a3648")
WHITE = C("#fffaf0")
PINK = C("#ff7fa5")
PINK_D = C("#ef5d8c")
PINK_L = C("#ffb3c8")
CHOC = C("#6b3a2a")
CHOC_D = C("#47251b")
GOLD = C("#f6b93b")
RED = C("#e63b4e")
MINT = C("#7fd1b9")
BLUE = C("#5aa9e6")
LILAC = C("#b79ced")


def span(y, x0, x1, col):
    if y < 0 or y >= RH:
        return
    x0 = max(0, int(round(x0 * SS)))
    x1 = min(RW - 1, int(round(x1 * SS)))
    if x1 < x0:
        return
    row = px[y]
    row[x0 * 3:(x1 + 1) * 3] = col * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        span(y, x0, x1, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        y = yy / SS
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, cx - dx, cx + dx, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def polygon(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, nodes[i], nodes[i + 1], col)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col)


def line(x0, y0, x1, y1, w, col):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col)


def polyline(pts, w, col):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], w, col)


def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, col)
        prev = p


def ring(cx, cy, rx, ry, w, col):
    arc(cx, cy, rx, ry, 0, 360, w, col)


# ---------------------------------------------------------------- scene
def background():
    rect(0, 0, W, H, CREAM)
    # big soft arch behind the cake
    ellipse(640, 470, 430, 470, ARCH)
    rect(210, 470, 1070, 800, ARCH)
    # bunting, kept quiet
    cols = [PINK, TEAL, GOLD, LILAC, BLUE]
    pts = []
    for i in range(41):
        x = -20 + i * 27
        y = 38 + 62 * math.sin(math.pi * i / 40)
        pts.append((x, y))
    polyline(pts, 5, INK_SOFT)
    for i in range(9):
        x = 55 + i * 115
        y = 38 + 62 * math.sin(math.pi * (x + 20) / 1080)
        polygon([(x - 34, y + 2), (x + 34, y + 2), (x, y + 74)], cols[i % 5])
    # table
    rect(0, 790, W, H, TEAL)
    rect(0, 790, W, 812, TEAL_D)
    ellipse(512, 866, 470, 40, TEAL_D)
    # quiet confetti on the tablecloth so the foreground is not dead
    for x, y, col in ((120, 946, GOLD), (300, 978, PINK_L), (560, 952, MINT),
                      (760, 982, GOLD), (920, 940, PINK_L), (660, 920, BLUE)):
        line(x - 14, y + 5, x + 14, y - 5, 8, col)


def pawprint(cx, cy, s, col, ang=0):
    ellipse(cx, cy, 17 * s, 13 * s, col)
    for dx, dy in ((-20, -13), (-7, -20), (7, -20), (20, -13)):
        ca, sa = math.cos(ang), math.sin(ang)
        circle(cx + (dx * ca - dy * sa) * s, cy + (dx * sa + dy * ca) * s,
               7.5 * s, col)


def cake():
    # stand + plate
    polygon([(600, 782), (880, 782), (830, 838), (650, 838)], BLUE)
    ellipse(740, 786, 285, 30, BLUE)
    ellipse(740, 778, 285, 28, C("#8fc7f2"))
    # body: chocolate layers with cream seams
    rrect(468, 452, 990, 778, 26, CHOC)
    rect(468, 566, 990, 592, CREAM)
    rect(468, 676, 990, 700, CREAM)
    # pink frosting cap with drips
    rrect(452, 392, 1006, 492, 34, PINK)
    drips = [(500, 66), (565, 42), (640, 78), (720, 46), (800, 70),
             (880, 44), (950, 64)]
    for x, d in drips:
        rrect(x - 24, 452, x + 24, 452 + d, 24, PINK)
    ellipse(729, 398, 277, 42, PINK_L)
    ellipse(729, 390, 240, 34, PINK)
    # cherries along the top
    for x in (545, 650, 755, 860, 945):
        line(x + 8, 356, x + 26, 322, 6, CHOC_D)
        circle(x, 368, 27, RED)
        circle(x - 9, 358, 8, C("#ffb3ab"))
    # sprinkles on the frosting, away from the tunnel mouth
    sprinkles = [(510, 430, GOLD), (585, 418, BLUE), (905, 424, MINT),
                 (960, 452, GOLD), (520, 640, PINK_L), (950, 640, PINK_L),
                 (545, 730, MINT), (930, 735, BLUE)]
    for x, y, col in sprinkles:
        line(x - 13, y + 6, x + 13, y - 6, 9, col)

    # THE clue: a cat-shaped tunnel bored clean through the cake.
    # Light comes through it: pink frosting rim, dark cut edge, then the
    # pale wall beyond -- so it reads as a hole, never as a second cat.
    def silhouette(scale, dy, col, dx=0):
        cx0, cy0 = 728, 612

        def T(x, y):
            return (cx0 + (x - cx0) * scale + dx,
                    cy0 + (y - cy0) * scale + dy)
        tx, ty = T(800, 655)
        arc(tx, ty, 62 * scale, 78 * scale, -70, 150, 34 * scale, col)
        bx, by = T(728, 668)
        ellipse(bx, by, 92 * scale, 96 * scale, col)      # body
        hx, hy = T(728, 548)
        circle(hx, hy, 72 * scale, col)                   # head
        polygon([T(672, 512), T(682, 448), T(716, 492)], col)   # ear L
        polygon([T(784, 512), T(774, 448), T(740, 492)], col)   # ear R
    silhouette(1.04, 9, PINK_L)
    silhouette(1.0, 0, CHOC_D)
    silhouette(0.90, 6, CHOC, dx=12)      # tunnel wall in shadow
    silhouette(0.90, 2, ARCH, dx=-6)      # daylight / wall beyond the cake
    # shadow under the tunnel roof + a crumb or two inside the light
    arc(722, 558, 52, 46, 200, 340, 13, C("#eebd85"))
    # hairline cracks radiating from the cut edge into the sponge
    for x0, y0, x1, y1 in ((648, 560, 606, 540), (812, 540, 850, 516),
                           (640, 700, 600, 716), (838, 700, 878, 690)):
        line(x0, y0, x1, y1, 6, CHOC_D)
    circle(700, 716, 8, CHOC)
    circle(752, 728, 6, CHOC)
    for x, y, r in ((636, 760, 10), (688, 776, 8), (782, 768, 11),
                    (828, 752, 8), (646, 596, 7), (816, 590, 7)):
        circle(x, y, r, CHOC)
        circle(x - 3, y - 3, r * 0.45, PINK_L)


def cat():
    cx = 268
    # tail curled primly around the front
    arc(cx + 96, 742, 150, 92, -30, 205, 46, INK)
    arc(cx + 96, 742, 150, 92, -32, -4, 46, PINK)     # frosting-dipped tip
    # body: a neat pear, sitting bolt upright
    ellipse(cx, 668, 148, 178, INK)
    polygon([(cx - 132, 742), (cx - 96, 512), (cx + 96, 512),
             (cx + 132, 742)], INK)
    ellipse(cx, 700, 82, 118, WHITE)                  # chest bib
    # haunches + front legs, paws together like a choirboy
    ellipse(cx - 118, 786, 74, 52, INK)
    ellipse(cx + 118, 786, 74, 52, INK)
    rrect(cx - 56, 648, cx - 10, 820, 22, INK)
    rrect(cx + 10, 648, cx + 56, 820, 22, INK)
    ellipse(cx - 33, 828, 44, 25, WHITE)               # white socks
    ellipse(cx + 33, 828, 44, 25, WHITE)
    # one front paw is still pink with frosting
    ellipse(cx + 44, 820, 30, 19, PINK)
    circle(cx + 22, 812, 11, PINK)
    for dx in (-44, -22, 22):
        line(cx + dx, 820, cx + dx, 840, 5, INK_SOFT)
    # head
    polygon([(cx - 128, 430), (cx - 108, 292), (cx - 28, 372)], INK)
    polygon([(cx + 128, 430), (cx + 108, 292), (cx + 28, 372)], INK)
    polygon([(cx - 104, 408), (cx - 94, 330), (cx - 48, 378)], PINK)
    polygon([(cx + 104, 408), (cx + 94, 330), (cx + 48, 378)], PINK)
    ellipse(cx, 452, 152, 128, INK)
    ellipse(cx, 512, 76, 56, WHITE)                   # muzzle patch
    # serenely closed eyes: two calm arcs, butter would not melt
    arc(cx - 62, 462, 34, 26, 195, 345, 12, WHITE)
    arc(cx + 62, 462, 34, 26, 195, 345, 12, WHITE)
    # pink nose + tiny satisfied mouth
    polygon([(cx - 15, 500), (cx + 15, 500), (cx, 520)], PINK_D)
    arc(cx - 17, 518, 17, 13, 0, 150, 6, INK)
    arc(cx + 17, 518, 17, 13, 30, 180, 6, INK)
    # whiskers; the left set carries frosting blobs
    for dy, tilt in ((-16, -14), (2, 0), (20, 14)):
        line(cx - 66, 502 + dy, cx - 196, 502 + dy + tilt, 6, WHITE)
        line(cx + 66, 502 + dy, cx + 196, 502 + dy + tilt, 6, WHITE)
    for x, y, r in ((cx - 138, 492, 11), (cx - 168, 506, 8),
                    (cx - 120, 518, 8)):
        circle(x, y, r, PINK)
    # frosting smear on the chin, just under the satisfied mouth
    ellipse(cx + 26, 546, 24, 12, PINK)
    circle(cx + 48, 538, 9, PINK)
    # a prim red bow tie: dressed for church, alibi and all
    polygon([(cx - 8, 584), (cx - 62, 560), (cx - 62, 608)], RED)
    polygon([(cx + 8, 584), (cx + 62, 560), (cx + 62, 608)], RED)
    circle(cx, 584, 15, C("#c2273a"))
    # halo, tilted just a fraction too innocently
    ring(cx + 6, 258, 92, 26, 15, GOLD)


def trail():
    # pink pawprints: cake -> table -> the blameless paws
    pawprint(612, 848, 1.05, PINK, 0.5)
    pawprint(516, 884, 1.0, PINK, 0.35)
    pawprint(428, 862, 0.95, PINK, 0.2)


def main():
    background()
    cake()
    trail()
    cat()
    # downsample 2x -> 1024 and encode PNG with stdlib only
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0, r1 = px[2 * y], px[2 * y + 1]
        for x in range(W):
            i = 6 * x
            raw += bytes(((r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4,
                          (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4,
                          (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        with open(out, "wb") as f:
            f.write(png)
    except OSError:
        os.makedirs("output", exist_ok=True)
        with open(os.path.join("output", "entry.png"), "wb") as f:
            f.write(png)


if __name__ == "__main__":
    main()
