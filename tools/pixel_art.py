"""Original 68x86 indexed pixel illustrations, rendered OFFLINE with Pillow.

Pixels are semantic palette indices, not fixed theme RGB values. All animation
is baked into flash; none of this geometry executes on the keyboard.
"""
import math
from PIL import Image, ImageDraw

WIDTH, HEIGHT, FRAMES, FRAME_MS = 68, 86, 60, 140
BG, INK, FAR, MID, FG, HI, SHADE, ACC, LIT, CYAN, GREEN, WARM, GOLD, PINK, IVORY, DEEP = range(16)


def wave(f, period=60, phase=0):
    return math.sin(2 * math.pi * f / period + phase)


def oval(d, box, color, outline=None):
    d.ellipse(tuple(round(x) for x in box), fill=color, outline=outline)


def leaf(d, x, y, dx, dy, color):
    d.polygon([(x, y), (x + dx // 2 - dy // 7, y + dy // 2 + dx // 7),
               (x + dx, y + dy), (x + dx // 2 + dy // 7, y + dy // 2 - dx // 7)], fill=color)


def bamboo(d, x, f, front=False):
    sway = round(wave(f, phase=x) * (2 if front else 1))
    c = GREEN if front else SHADE
    d.line([(x, 82), (x + sway, 6)], fill=c, width=3 if front else 2)
    d.line([(x - 1, 80), (x + sway - 1, 6)], fill=ACC if front else FAR)
    for y in (18, 35, 52, 69):
        bx = x + round(sway * (82 - y) / 76)
        d.line((bx - 1, y, bx + 2, y), fill=LIT if front else ACC)
        leaf(d, bx, y, 12, -8, c)
        leaf(d, bx, y + 2, -9, -6, c)
        leaf(d, bx, y, 5, -12, ACC if front else SHADE)


def coffee(d, f):
    oval(d, (9, 5, 61, 73), FAR)
    oval(d, (15, 13, 55, 65), MID)
    d.rectangle((3, 8, 13, 39), fill=INK)
    d.rectangle((5, 10, 11, 37), fill=SHADE)
    d.line((8, 10, 8, 37), fill=BG)
    d.line((5, 23, 11, 23), fill=BG)
    d.rectangle((0, 74, 67, 85), fill=SHADE)
    d.line((0, 74, 67, 74), fill=ACC)
    d.line((6, 75, 1, 85), fill=INK)
    d.line((54, 75, 61, 85), fill=INK)
    oval(d, (9, 71, 61, 82), INK)
    oval(d, (7, 68, 59, 78), GOLD)
    oval(d, (10, 68, 56, 75), IVORY)
    oval(d, (17, 69, 50, 74), WARM)
    oval(d, (42, 43, 61, 65), SHADE)
    oval(d, (43, 44, 59, 63), ACC)
    oval(d, (47, 47, 55, 60), MID)
    d.line((56, 47, 57, 53), fill=LIT, width=2)
    # Round-bottom silhouette, three ceramic lighting planes.
    d.rounded_rectangle((14, 44, 49, 71), radius=10, fill=SHADE)
    d.rounded_rectangle((14, 44, 44, 70), radius=9, fill=ACC)
    d.rounded_rectangle((15, 45, 35, 68), radius=8, fill=LIT)
    d.line((19, 51, 20, 62), fill=IVORY, width=2)
    oval(d, (13, 38, 50, 50), GOLD)
    oval(d, (14, 38, 49, 48), IVORY)
    oval(d, (17, 40, 46, 47), WARM)
    oval(d, (19, 41, 44, 46), DEEP)
    points = []
    for i in range(32):
        a = i * .43
        r = 1 + i * .25
        points.append((round(32 + math.cos(a) * r), round(43 + math.sin(a) * r * .25)))
    d.line(points, fill=GOLD)
    d.line((21 + round(wave(f) * 2), 41, 26 + round(wave(f) * 2), 41), fill=IVORY)
    for ribbon in range(3):
        points = [(round(24 + ribbon * 7 + wave(f, phase=y / 10 + ribbon) * (1 + (39 - y) / 11)), y)
                  for y in range(9, 39)]
        d.line(points, fill=MID, width=3)
        d.line(points[9:], fill=FG)


def panda(d, f):
    oval(d, (9, 3, 61, 83), FAR)
    for x in (3, 17, 48, 64):
        bamboo(d, x, f)
    oval(d, (3, 73, 66, 90), SHADE)
    oval(d, (13, 75, 55, 81), INK)
    breath = round(wave(f, 30))
    hy = 39 + breath
    oval(d, (18, 44, 50, 78), DEEP)
    oval(d, (23, 49 + breath, 45, 76), FG)
    oval(d, (23, 49 + breath, 41, 72), IVORY)
    for x in (21, 44):
        oval(d, (x - 8, 71, x + 8, 81), DEEP)
        oval(d, (x - 4, 74, x, 77), MID)
    for x in (22, 44):
        oval(d, (x - 6, hy - 18, x + 6, hy - 5), DEEP)
        oval(d, (x - 4, hy - 16, x + 3, hy - 7), MID)
    oval(d, (16, hy - 15, 50, hy + 14), FG)
    oval(d, (16, hy - 15, 47, hy + 11), IVORY)
    d.line((24, hy - 5, 27, hy), fill=DEEP, width=8)
    d.line((42, hy - 5, 39, hy), fill=DEEP, width=8)
    if f in (16, 17, 19, 49, 50):
        d.line((24, hy - 1, 28, hy), fill=IVORY)
        d.line((38, hy, 42, hy - 1), fill=IVORY)
    else:
        for x in (26, 40):
            oval(d, (x - 1, hy - 3, x + 1, hy + 1), MID)
            d.point((x - 1, hy - 3), fill=IVORY)
    oval(d, (30, hy + 3, 35, hy + 6), DEEP)
    chew = round(wave(f, 10))
    d.line((33, hy + 6, 33, hy + 9, 30, hy + 10 + chew), fill=INK)
    d.line((33, hy + 9, 36, hy + 10), fill=INK)
    paw = round(wave(f, 15))
    d.line((39, 70, 44 + paw, hy + 8), fill=GREEN, width=3)
    d.line((39, 70, 44 + paw, hy + 8), fill=CYAN)
    leaf(d, 42, 55, 12, -7, GREEN)
    leaf(d, 44, 52, -6, -9, GREEN)
    oval(d, (14, 51 + breath, 26, 68 + breath), DEEP)
    oval(d, (40 + paw, 52 + breath, 51 + paw, 66 + breath), DEEP)
    d.line((43 + paw, 55 + breath, 47 + paw, 54 + breath), fill=MID)
    for x in (7, 59):
        bamboo(d, x, f, True)
    for x in range(0, 68, 8):
        leaf(d, x, 85, -2, -7, GREEN)
        leaf(d, x, 85, 4, -5, ACC)


def aurora(d, f):
    for x, y in ((7, 9), (18, 18), (47, 8), (59, 24), (34, 12), (55, 39)):
        d.point((x, y), fill=FG if (f + x) % 20 < 14 else MID)
    for band, c in enumerate((SHADE, ACC, CYAN, PINK)):
        top = [(x, round(23 + band * 6 + wave(f, phase=x / 13 + band) * 7)) for x in range(68)]
        d.polygon(top + [(x, y + 4) for x, y in reversed(top)], fill=c)
    d.polygon([(0, 70), (17, 49), (35, 74), (50, 56), (67, 71), (67, 85), (0, 85)], fill=MID)
    d.polygon([(9, 60), (17, 49), (25, 60), (19, 57), (17, 59), (14, 56)], fill=FG)
    d.polygon([(0, 80), (20, 67), (37, 81), (58, 68), (67, 76), (67, 85), (0, 85)], fill=INK)
    for x in (5, 57, 63):
        d.polygon([(x, 69), (x - 4, 82), (x + 4, 82)], fill=DEEP)


def koi(d, f):
    for y in (13, 32, 53, 72):
        points = [(x, y + round(wave(f, phase=x / 8 + y) * 2)) for x in range(68)]
        d.line(points, fill=FAR)
    for x, y, r in ((12, 22, 8), (51, 59, 11)):
        oval(d, (x - r, y - r // 3, x + r, y + r // 3), None, SHADE)
    oval(d, (3, 3, 20, 12), GREEN)
    d.line((12, 7, 19, 2), fill=BG, width=2)
    oval(d, (48, 73, 67, 83), GREEN)
    for offset, body in ((0, IVORY), (math.pi, GOLD)):
        a = 2 * math.pi * f / 60 + offset
        x, y = 34 + math.cos(a) * 18, 43 + math.sin(a) * 23
        vx, vy = -math.sin(a), math.cos(a)
        def p(u, v):
            return (round(x + vx * u - vy * v), round(y + vy * u + vx * v))
        d.polygon([p(9, 0), p(3, -4), p(-6, -3), p(-9, 0), p(-6, 3), p(3, 4)], fill=body)
        d.polygon([p(-7, 0), p(-13, -5 + wave(f, 15) * 2), p(-11, 0), p(-13, 5 + wave(f, 15) * 2)], fill=WARM)
        d.polygon([p(3, -3), p(6, 0), p(1, 2), p(-1, -1)], fill=WARM)
        d.polygon([p(-2, -3), p(-4, -7), p(2, -3)], fill=CYAN)
        d.point(p(6, -1), fill=DEEP)


def forest(d, f):
    # Only trees and their falling leaves: broad, visibly swaying silhouettes.
    # Sparse background leaves the motion readable at the keyboard's size.
    for x, base, height, color, phase in ((3, 69, 39, FAR, 0), (24, 66, 48, FAR, 1),
                                          (47, 68, 43, FAR, 2), (65, 69, 51, FAR, 3),
                                          (12, 83, 66, SHADE, 0), (37, 84, 58, GREEN, 2),
                                          (61, 84, 71, SHADE, 4)):
        sway = wave(f, 30, phase) * (3 if base > 70 else 1)
        top = base - height
        tip = round(x + sway)
        d.line((x, base, tip, top + height // 3), fill=INK if base > 70 else FAR, width=2)
        for tier in range(3):
            y = top + tier * height // 6
            center = round(x + sway * (base - y) / height)
            half = 4 + tier * 3
            d.polygon([(center, y), (center - half, y + height // 3),
                       (center + half, y + height // 3)], fill=color)
            if base > 70:
                d.line((center, y + 2, center - half + 2, y + height // 3 - 1), fill=ACC)
    for i in range(6):
        age = (f + i * 10) % FRAMES
        x = round(8 + i * 10 + wave(f, 20, i) * 4)
        y = 8 + age * 72 // FRAMES
        d.line((x, y, x + 2, y + 1 + (i + f // 5) % 2), fill=LIT if i % 2 else GREEN)


def city(d, f):
    oval(d, (42, 5, 54, 17), PINK)
    for i, h in enumerate((35, 48, 28, 53, 39, 47)):
        x, y = i * 12 - 2, 69 - h
        d.rectangle((x, y, x + 10, 69), fill=FAR if i % 2 else MID)
        for wy in range(y + 4, 65, 6):
            for wx in (x + 2, x + 7):
                d.rectangle((wx, wy, wx + 1, wy + 2), fill=GOLD if (wx + wy + f // 10) % 7 else SHADE)
    d.rectangle((0, 69, 67, 85), fill=INK)
    d.rectangle((4, 35, 9, 57), fill=PINK)
    d.rectangle((5, 37, 7, 55), fill=BG)
    d.rectangle((54, 22, 62, 40), fill=CYAN)
    for y in (25, 30, 35):
        d.line((56, y, 60, y), fill=BG)
    x = int(f * 90 / 60) - 13
    d.rectangle((x, 71, x + 13, 76), fill=ACC)
    d.rectangle((x + 3, 68, x + 10, 72), fill=SHADE)
    d.line((x + 12, 74, x + 16, 74), fill=IVORY)
    for wx in (x + 3, x + 10):
        oval(d, (wx - 1, 75, wx + 2, 78), DEEP)
    for i in range(15):
        x, y = (i * 17 + 4) % 68, (i * 11 + f * 82 // 60) % 82
        d.line((x, y, x - 1, y + 3), fill=SHADE)
    for x, y, c in ((7, 79, PINK), (49, 82, CYAN), (28, 76, GOLD)):
        d.line((x - 4, y, x + 4 + round(wave(f, 20)), y), fill=c)


def matrix(d, f):
    for col in range(9):
        head = (f * 3 + col * 17) % 90
        for tail in range(9):
            y = head - tail * 8
            if not 0 <= y < 82:
                continue
            x = col * 8
            c = IVORY if tail == 0 else GREEN if tail < 4 else SHADE if tail < 7 else FAR
            code = (col * 7 + tail * 3 + f) % 5
            d.line((x + 1, y, x + 4, y), fill=c)
            d.line((x + 3, y, x + 3, y + 5), fill=c)
            if code & 1:
                d.line((x, y + 4, x + 5, y + 4), fill=c)
            if code & 2:
                d.line((x + 1, y + 1, x + 1, y + 5), fill=c)


def eye(d, f):
    closure = {23: .8, 24: .4, 25: .03, 26: .4, 27: .8,
               48: .7, 49: .3, 50: .03, 51: .4, 52: .8}.get(f, 1)
    iris_x = 34 + round(wave(f) * 8)
    iris_y = 43 + round(wave(f, 30) * 2)
    upper, lower = [], []
    for x in range(6, 63):
        half = round(16 * math.sin(math.pi * (x - 6) / 56) ** .8 * closure)
        upper.append((x, 43 - half))
        lower.append((x, 43 + half))
        d.line((x, 43 - half, x, 43 + half), fill=INK)
        for y in range(44 - half, 43 + half):
            radius = (x - iris_x) ** 2 + (y - iris_y) ** 2
            color = IVORY
            if radius <= 100:
                color = ACC
            if radius <= 64:
                color = CYAN if (x + y) % 3 == 0 else LIT
            if radius <= 20:
                color = DEEP
            if (x - iris_x + 3) ** 2 + (y - iris_y + 4) ** 2 <= 3 and radius <= 100:
                color = IVORY
            d.point((x, y), fill=color)
    d.line(upper, fill=INK, width=2)
    d.line(lower, fill=SHADE)
    d.line([(x, y - 5) for x, y in upper[5:-5]], fill=FAR)
    d.line((12, 21, 26, 17, 42, 18, 56, 24), fill=ACC, width=2)


def moth(d, f):
    oval(d, (15, 7, 53, 45), FAR)
    oval(d, (23, 12, 47, 36), IVORY)
    oval(d, (26, 16, 32, 22), FG)
    oval(d, (36, 25, 41, 30), FG)
    for x, y in ((7, 10), (58, 16), (10, 39), (56, 45), (48, 5)):
        d.point((x, y), fill=FG if (f + x) % 20 < 12 else MID)
    x, y = round(34 + wave(f) * 18), round(51 + wave(f, 30) * 6)
    flap = 3 + round((wave(f, 10) + 1) * 3)
    d.polygon([(x, y), (x - flap, y - 8), (x - flap - 3, y - 3), (x - 3, y + 7), (x, y + 3)], fill=PINK)
    d.polygon([(x, y), (x + flap, y - 8), (x + flap + 3, y - 3), (x + 3, y + 7), (x, y + 3)], fill=LIT)
    d.line((x, y - 3, x, y + 5), fill=INK, width=2)
    d.line((x, y - 3, x - 3, y - 6), fill=FG)
    d.line((x, y - 3, x + 3, y - 6), fill=FG)
    for bx in range(3, 68, 11):
        d.line((bx, 85, bx + 1, 73), fill=SHADE)
        leaf(d, bx, 82, 6, -4, GREEN)


def corridor(d, f):
    d.polygon([(0, 0), (21, 24), (21, 61), (0, 85)], fill=FAR)
    d.polygon([(67, 0), (47, 24), (47, 61), (67, 85)], fill=MID)
    d.rectangle((21, 24, 47, 61), fill=INK)
    d.polygon([(0, 85), (21, 61), (47, 61), (67, 85)], fill=SHADE)
    d.rectangle((24, 28, 44, 60), fill=ACC)
    gap = max(0, round(wave(f) * 6))
    d.rectangle((25 + gap, 29, 43 - gap, 59), fill=MID)
    d.line((34, 29, 34, 59), fill=INK)
    for y in (10, 19, 67, 77):
        d.line((0, y, 21, 30 if y < 25 else 61), fill=BG)
        d.line((67, y, 47, 30 if y < 25 else 61), fill=BG)
    d.rectangle((28, 20, 39, 22), fill=GOLD)
    for x in (8, 16, 52, 60):
        d.line((x, 7, x + (3 if x < 30 else -3), 9), fill=IVORY, width=2)
    d.line((34, 65, 34, 84), fill=ACC, width=2)


def campfire(d, f):
    for x, y in ((6, 9), (16, 21), (44, 8), (59, 26), (34, 17)):
        d.point((x, y), fill=GOLD if (f + x) % 20 < 15 else MID)
    d.polygon([(0, 60), (12, 46), (30, 61), (51, 43), (67, 57), (67, 85), (0, 85)], fill=FAR)
    d.polygon([(0, 72), (26, 61), (49, 69), (67, 63), (67, 85), (0, 85)], fill=SHADE)
    oval(d, (11, 61, 58, 85), MID)
    oval(d, (20, 69, 50, 79), INK)
    d.line((23, 71, 44, 77), fill=WARM, width=4)
    d.line((24, 77, 45, 70), fill=ACC, width=4)
    tip = round(wave(f, 15) * 3)
    d.polygon([(23, 70), (28, 56), (30, 62), (35 + tip, 43), (39, 59), (44, 54), (46, 70), (35, 74)], fill=WARM)
    d.polygon([(28, 70), (33, 56 + tip), (36, 62), (40, 56), (41, 70), (35, 73)], fill=GOLD)
    d.polygon([(32, 70), (35, 62), (38, 70)], fill=IVORY)
    for i in range(5):
        age = (f + i * 12) % 60
        d.point((round(33 + wave(age, phase=i) * 6), 64 - age // 2), fill=GOLD if age < 40 else SHADE)
    d.line((9, 78, 9, 63), fill=INK, width=3)
    d.line((9, 69, 5, 69, 5, 64), fill=INK, width=2)


def clouds(d, f):
    oval(d, (10, 12, 54, 56), FAR)
    oval(d, (18, 20, 46, 48), GOLD)
    oval(d, (21, 22, 43, 45), GOLD)
    oval(d, (24, 24, 31, 31), IVORY)
    for i in range(8):
        a = i * math.pi / 4
        d.line((round(32 + math.cos(a) * 18), round(34 + math.sin(a) * 18),
                round(32 + math.cos(a) * 21), round(34 + math.sin(a) * 21)), fill=ACC, width=2)
    for base, y in ((-9, 29), (35, 49), (5, 62)):
        x = base + round(wave(f, phase=y) * 9)
        oval(d, (x, y, x + 31, y + 9), MID)
        oval(d, (x + 6, y - 6, x + 19, y + 7), MID)
        oval(d, (x + 15, y - 3, x + 28, y + 7), MID)
        d.line((x + 5, y + 7, x + 26, y + 7), fill=FG)
    d.polygon([(0, 81), (22, 73), (47, 80), (67, 73), (67, 85), (0, 85)], fill=SHADE)


GLYPHS = {
    'L': ('10000', '10000', '10000', '10000', '10000', '10000', '11111'),
    'U': ('10001', '10001', '10001', '10001', '10001', '10001', '01110'),
    'M': ('10001', '11011', '10101', '10101', '10001', '10001', '10001'),
    'O': ('01110', '10001', '10001', '10001', '10001', '10001', '01110'),
    'N': ('10001', '11001', '11001', '10101', '10011', '10011', '10001'),
    'B': ('11110', '10001', '10001', '11110', '10001', '10001', '11110'),
    'A': ('01110', '10001', '10001', '11111', '10001', '10001', '10001'),
    'C': ('01111', '10000', '10000', '10000', '10000', '10000', '01111'),
    'K': ('10001', '10010', '10100', '11000', '10100', '10010', '10001'),
}


def pixel_text(d, text):
    scale = 2
    width = (len(text) * 6 - 1) * scale
    left, top = (WIDTH - width) // 2, (HEIGHT - 7 * scale) // 2
    for letter, char in enumerate(text):
        for y, row in enumerate(GLYPHS[char]):
            for x, bit in enumerate(row):
                if bit == '1':
                    px, py = left + (letter * 6 + x) * scale, top + y * scale
                    d.rectangle((px, py, px + scale - 1, py + scale - 1), fill=FG)


def lumon(d, f):
    pixel_text(d, 'LUMON')


def black(d, f):
    pixel_text(d, 'BLACK')


DRAW = {fn.__name__: fn for fn in (aurora, koi, panda, forest, city, matrix, eye, moth,
                                  corridor, campfire, coffee, clouds, lumon, black)}


def render(scene, frame):
    image = Image.new('L', (WIDTH, HEIGHT), BG)
    DRAW[scene](ImageDraw.Draw(image), frame % FRAMES)
    return image
