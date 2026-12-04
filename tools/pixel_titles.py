"""Full-screen Lumon and Vantablack title sequences."""
from PIL import Image, ImageDraw

from pixel_frames.backdrops import BG, INK, FAR, MID, FG, HI, SHADE, ACC, LIT, DEEP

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

FLOORS = {
    '4': ('101', '101', '111', '001', '001'),
    '3': ('111', '001', '111', '001', '111'),
    '2': ('111', '001', '111', '100', '111'),
    'S': ('111', '100', '111', '001', '111'),
}


def lettering(draw, text, y, scale, color, center, glyphs=GLYPHS):
    glyph_width = len(glyphs[text[0]][0])
    width = ((glyph_width + 1) * len(text) - 1) * scale
    start = center - width // 2
    for i, char in enumerate(text):
        for dy, row in enumerate(glyphs[char]):
            for dx, bit in enumerate(row):
                if bit == '1':
                    x = start + (i * (glyph_width + 1) + dx) * scale
                    top = y + dy * scale
                    draw.rectangle((x, top, x + scale - 1, top + scale - 1), fill=color)


def opening(frame, travel):
    if 15 <= frame < 27:
        progress = (27 - frame) / 12
    elif 27 <= frame < 38:
        return 0
    elif 38 <= frame < 51:
        progress = (frame - 38) / 13
    else:
        return travel
    return round(travel * progress * progress * (3 - 2 * progress))


def lumon(frame, width, height):
    image = Image.new('L', (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((4, 25, 63, 104), fill=DEEP)
    draw.rectangle((6, 27, 61, 102), fill=SHADE)
    draw.rectangle((8, 29, 59, 100), fill=FAR)

    # Corridor, from the threshold to the fluorescent back wall.
    draw.polygon(((8, 29), (59, 29), (51, 51), (16, 51)), fill=INK)
    draw.polygon(((8, 29), (16, 51), (16, 75), (8, 100)), fill=MID)
    draw.polygon(((59, 29), (51, 51), (51, 75), (59, 100)), fill=MID)
    draw.rectangle((16, 51, 51, 75), fill=FG)
    draw.polygon(((8, 100), (16, 75), (51, 75), (59, 100)), fill=SHADE)
    for x, end in ((11, 18), (56, 49)):
        draw.line((x, 95, end, 76), fill=ACC)
        draw.line((x, 35, end, 53), fill=FAR)
    for y, half_width in ((33, 17), (41, 12), (47, 7)):
        draw.rectangle((34 - half_width, y, 33 + half_width, y + 1), fill=LIT)
    for y, half_width in ((80, 19), (86, 21), (94, 24)):
        draw.line((34 - half_width, y, 33 + half_width, y), fill=MID)
    lettering(draw, 'LUMON', 59, 1, INK, width // 2)

    # Slide the two steel panels outward, clipping them to the door frame.
    doors = Image.new('L', (52, 72), FAR)
    panel = ImageDraw.Draw(doors)
    for x in (0, 27):
        panel.rectangle((x + 2, 1, x + 22, 70), fill=MID)
        panel.line((x + 3, 5, x + 3, 67), fill=SHADE)
        panel.line((x + 20, 7, x + 20, 65), fill=FAR)
    panel.line((25, 0, 25, 71), fill=DEEP)
    travel = opening(frame, 26)
    if travel < 26:
        image.paste(doors.crop((travel, 0, 26, 72)), (8, 29))
        image.paste(doors.crop((26, 0, 52 - travel, 72)), (34 + travel, 29))

    draw.rectangle((23, 10, 44, 21), fill=DEEP, outline=SHADE)
    floor = '4' if 16 <= frame < 23 else '3' if 23 <= frame < 28 else '2' if 28 <= frame < 34 else 'S'
    lettering(draw, floor, 13, 1, HI, 35, FLOORS)
    if floor != 'S':
        draw.polygon(((26, 14), (30, 14), (28, 17)), fill=ACC)
    draw.line((8, 101, 59, 101), fill=FG)
    draw.line((6, 105, 61, 105), fill=INK)
    return image


def black(frame, width, height):
    image = Image.new('L', (width, height), BG)
    word = Image.new('L', image.size, BG)
    lettering(ImageDraw.Draw(word), 'BLACK', 53, 2, FG, width // 2)
    half_width = opening(frame, 31)
    left, right = width // 2 - half_width, width // 2 + half_width
    if half_width:
        cutout = (left + 1, 50, right, 70)
        image.paste(word.crop(cutout), cutout[:2])
    if half_width or frame < 30 or frame >= 36:
        draw = ImageDraw.Draw(image)
        for x in {left, right}:
            draw.line((x, 49, x, 70), fill=FG)
    return image


TITLE_SCENES = {'lumon': lumon, 'black': black}
