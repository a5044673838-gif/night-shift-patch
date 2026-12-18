#!/usr/bin/env python3
"""Night Shift Operator - retro-futuristic mission patch.

Pure standard library. Deterministically renders a 1024x1024 PNG
to /output/entry.png. No network, no third-party packages.
"""
import math
import os
import struct
import zlib

W = H = 1024

# Palette: deep navy field, cream, signal orange, teal. High contrast
# so the emblem stays readable at sleeve-patch size.
NAVY = (10, 26, 54)
NAVY2 = (16, 42, 82)
CREAM = (245, 234, 205)
ORANGE = (238, 108, 42)
ORANGE_D = (196, 76, 28)
TEAL = (38, 176, 178)
TEAL_D = (22, 116, 128)
INK = (8, 18, 38)
GOLD = (242, 183, 64)

px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def fill_rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, x0), min(W - 1, x1)
    y0, y1 = max(0, y0), min(H - 1, y1)
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row


def fill_circle(cx, cy, r, c):
    r2 = r * r
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        dx = int(math.sqrt(max(0, r2 - dy * dy)))
        fill_rect(cx - dx, y, cx + dx, y, c)


def ring(cx, cy, r_out, r_in, c):
    for y in range(cy - r_out, cy + r_out + 1):
        dy = y - cy
        dxo = int(math.sqrt(max(0, r_out * r_out - dy * dy)))
        if abs(dy) < r_in:
            dxi = int(math.sqrt(max(0, r_in * r_in - dy * dy)))
            fill_rect(cx - dxo, y, cx - dxi, y, c)
            fill_rect(cx + dxi, y, cx + dxo, y, c)
        else:
            fill_rect(cx - dxo, y, cx + dxo, y, c)


def polygon(points, c):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            fill_rect(int(nodes[i]), y, int(nodes[i + 1]), y, c)


def thick_line(x1, y1, x2, y2, w, c):
    steps = max(abs(x2 - x1), abs(y2 - y1), 1)
    r = w // 2
    for s in range(steps + 1):
        x = x1 + (x2 - x1) * s // steps
        y = y1 + (y2 - y1) * s // steps
        fill_circle(x, y, r, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_circle(cx, cy, r, c)


# 5x7 bitmap font, hand-drawn for this patch. '#' = ink.
FONT = {
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    'D': ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    'J': ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'X': ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '0': [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"],
    '2': [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    '3': ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    '4': ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    '5': ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    '6': [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    '7': ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    '9': [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ' ': ["....."] * 7,
    '-': [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    '*': ["..#..", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "..#.."],
}


def draw_arc_text(s, cx, cy, radius, scale, c, top=True):
    """Letters along a circular arc, mission-patch style.

    Top arc: letter tops point outward. Bottom arc: letter tops point
    toward the centre so the word reads left-to-right along the rim.
    Cells are drawn slightly oversized so strokes read bold at patch size.
    """
    step = (5 * scale + scale + 5) / radius  # radians per character
    half = scale * 0.62
    for i, ch in enumerate(s):
        if ch == ' ':
            continue
        offset = (i - (len(s) - 1) / 2) * step
        if top:
            theta = -math.pi / 2 + offset
            rvec = (math.cos(theta), math.sin(theta))
            tang = (-math.sin(theta), math.cos(theta))
            down = (-rvec[0], -rvec[1])
        else:
            theta = math.pi / 2 - offset
            rvec = (math.cos(theta), math.sin(theta))
            tang = (math.sin(theta), -math.cos(theta))
            down = rvec
        bx = cx + radius * rvec[0]
        by = cy + radius * rvec[1]
        for gy, row in enumerate(FONT[ch]):
            for gx, cell in enumerate(row):
                if cell != '#':
                    continue
                u = (gx - 2) * scale
                v = (gy - 3) * scale
                mx = bx + u * tang[0] + v * down[0]
                my = by + u * tang[1] + v * down[1]
                corners = []
                for du, dv in ((-half, -half), (half, -half),
                               (half, half), (-half, half)):
                    corners.append((int(mx + du * tang[0] + dv * down[0]),
                                    int(my + du * tang[1] + dv * down[1])))
                polygon(corners, c)


def star(cx, cy, r, c):
    polygon([(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
             (cx + r // 4, cy + r // 4), (cx, cy + r),
             (cx - r // 4, cy + r // 4), (cx - r, cy),
             (cx - r // 4, cy - r // 4)], c)


def draw():
    fill_rect(0, 0, W - 1, H - 1, NAVY)

    cx = cy = 512
    # Patch body: cream rim, orange band, navy field.
    fill_circle(cx, cy, 486, CREAM)
    fill_circle(cx, cy, 462, ORANGE)
    fill_circle(cx, cy, 428, NAVY2)
    ring(cx, cy, 428, 418, CREAM)

    # Stars in the field (fixed positions, deterministic).
    stars = [(215, 455, 14), (285, 350, 10), (805, 520, 14),
             (170, 590, 11), (845, 640, 10), (255, 665, 9), (775, 690, 10)]
    for sx, sy, sr in stars:
        star(sx, sy, sr, CREAM)
    fill_circle(240, 545, 5, GOLD)
    fill_circle(820, 455, 5, TEAL)

    # Crescent moon, right of the head, clear of the lettering arc.
    fill_circle(768, 392, 50, GOLD)
    fill_circle(792, 376, 43, NAVY2)

    # Orbit ellipse sweeping behind the operator.
    for deg in range(0, 360):
        a = math.radians(deg)
        ex = int(cx + 330 * math.cos(a))
        ey = int(520 + 128 * math.sin(a) - 60 * math.cos(a))
        if ey > 400:
            fill_circle(ex, ey, 7, ORANGE)

    # ---- Operator: big silhouette ----
    # Antenna with signal ball (sits in the gap of the top arc).
    thick_line(512, 262, 512, 190, 14, CREAM)
    fill_circle(512, 174, 26, ORANGE)
    fill_circle(512, 174, 26 - 9, GOLD)

    # Ear discs.
    fill_circle(352, 382, 44, ORANGE)
    fill_circle(672, 382, 44, ORANGE)
    fill_circle(352, 382, 20, NAVY)
    fill_circle(672, 382, 20, NAVY)

    # Head dome.
    rounded_rect(362, 254, 662, 502, 90, CREAM)
    # Visor.
    rounded_rect(402, 330, 622, 448, 52, INK)
    # Eyes: calm, awake.
    fill_circle(468, 386, 24, TEAL)
    fill_circle(556, 386, 24, TEAL)
    fill_circle(468, 386, 10, CREAM)
    fill_circle(556, 386, 10, CREAM)
    # Mouth grille.
    for i in range(4):
        fill_rect(478 + i * 20, 462, 488 + i * 20, 484, NAVY)

    # Neck and torso.
    fill_rect(472, 502, 552, 540, ORANGE_D)
    polygon([(392, 540), (632, 540), (682, 722), (342, 722)], TEAL_D)
    polygon([(392, 540), (632, 540), (648, 622), (376, 622)], TEAL)
    # Chest emblem: small crescent in a ring.
    ring(512, 602, 46, 36, CREAM)
    fill_circle(512, 602, 26, GOLD)
    fill_circle(524, 594, 22, TEAL)
    # Chest buttons.
    fill_circle(438, 678, 13, ORANGE)
    fill_circle(512, 688, 13, CREAM)
    fill_circle(586, 678, 13, GOLD)

    # Arms reaching to the console.
    thick_line(392, 582, 320, 704, 52, TEAL_D)
    thick_line(632, 582, 704, 704, 52, TEAL_D)
    fill_circle(320, 710, 32, CREAM)
    fill_circle(704, 710, 32, CREAM)

    # Console desk, kept clear of the bottom lettering arc.
    polygon([(272, 722), (752, 722), (792, 812), (232, 812)], INK)
    polygon([(272, 722), (752, 722), (768, 760), (256, 760)], NAVY)
    # Console screen with a rising trace.
    rounded_rect(432, 740, 592, 800, 10, TEAL_D)
    pts = [(448, 786), (482, 768), (508, 778), (540, 754), (576, 762)]
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 7, GOLD)
    # Console keys.
    for i, c in enumerate([ORANGE, GOLD, TEAL, CREAM]):
        fill_circle(292 + i * 40, 774, 13, c)
    for i, c in enumerate([TEAL, CREAM, ORANGE, GOLD]):
        fill_circle(612 + i * 40, 774, 13, c)

    # ---- Lettering: arched along the rim, patch style ----
    draw_arc_text("NIGHT SHIFT", cx, cy, 362, 9, CREAM, top=True)
    draw_arc_text("OPERATOR", cx, cy, 378, 9, GOLD, top=False)
    # Small rivets flanking the bottom word.
    fill_circle(196, 742, 10, ORANGE)
    fill_circle(828, 742, 10, ORANGE)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(px[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png")
    print("wrote /output/entry.png %dx%d %d bytes" % (W, H, size))


if __name__ == "__main__":
    main()
