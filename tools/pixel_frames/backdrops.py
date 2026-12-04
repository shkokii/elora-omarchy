"""Indexed background extensions for the portrait scenes."""
from functools import cache
from PIL import Image, ImageDraw

BG, INK, FAR, MID, FG, HI, SHADE, ACC, LIT, CYAN, GREEN, WARM, GOLD, PINK, IVORY, DEEP = range(16)

# Each entry describes the sky/wall above and the foreground below the original
# composition. The original sprites and scenery keep their size and movement.
MARGINS = {
    'aurora': ((BG, 'stars', MID, SHADE), (INK, 'ridges', DEEP, MID)),
    'great_wave': ((GOLD, 'streaks', FG, IVORY), (INK, 'water', DEEP, CYAN)),
    'panda': ((BG, 'canopy', FAR, SHADE), (SHADE, 'leaves', GREEN, ACC)),
    'forest': ((BG, 'ridges', FAR, INK), (BG, 'leaves', INK, FAR)),
    'city': ((BG, 'stars', FAR, SHADE), (INK, 'streaks', SHADE, PINK)),
    'eye': ((BG, 'plain'), (BG, 'plain')),
    'moth': ((BG, 'stars', FAR, MID), (BG, 'leaves', SHADE, LIT)),
    'coffee': ((BG, 'streaks', FAR, SHADE), (SHADE, 'streaks', INK, ACC)),
    'clouds': ((BG, 'stars', FAR, MID), (SHADE, 'ridges', MID, FAR)),
    'ship': ((BG, 'stars', FAR, SHADE), (DEEP, 'water', INK, SHADE)),
    'flower_basket': ((BG, 'stars', FAR, MID), (FAR, 'streaks', INK, MID)),
    'mountaineer': ((BG, 'stars', FAR, MID), (INK, 'ridges', MID, FG)),
    'totoro': ((BG, 'stars', FAR, LIT), (BG, 'stars', FAR, LIT)),
    'totoro_light': ((BG, 'stars', FAR, LIT), (BG, 'stars', FAR, LIT)),
    'black_moon': ((BG, 'stars', FAR, IVORY), (DEEP, 'ridges', SHADE, MID)),
    'liftoff': ((BG, 'streaks', FAR, WARM), (FAR, 'ridges', INK, SHADE)),
    'marsh_lantern': ((INK, 'canopy', DEEP, FAR), (INK, 'water', DEEP, SHADE)),
    'jade_horse': ((INK, 'stars', FAR, CYAN), (INK, 'ridges', DEEP, SHADE)),
    'vinyl': ((BG, 'streaks', INK, FAR), (BG, 'streaks', INK, FAR)),
}


@cache
def margin(width, height, base, motif, shadow=BG, detail=BG):
    image = Image.new('L', (width, height), base)
    draw = ImageDraw.Draw(image)
    if motif == 'stars':
        for i in range(10):
            x, y = (i * 19 + 5) % width, (i * 7 + 4) % height
            draw.point((x, y), fill=detail if i % 4 == 0 else shadow)
    elif motif == 'streaks':
        for i in range(9):
            x, y = (i * 17 + 3) % width, (i * 7 + 3) % height
            draw.line((x, y, x + 3 + i % 6, y), fill=detail if i % 4 == 0 else shadow)
    elif motif == 'ridges':
        draw.polygon([(0, height), (0, 9), (15, 5), (37, 13), (55, 7),
                      (width - 1, 10), (width - 1, height)], fill=shadow)
        draw.line((3, 13, 17, 10, 30, 13), fill=detail)
    elif motif == 'water':
        for i in range(3):
            y = 4 + i * 5
            draw.line((0, y, 18, y + 2, 34, y - 1, 50, y + 1, width - 1, y - 1), fill=shadow)
            for x in (4 + i * 7, 42 - i * 4):
                draw.line((x, y + 1, x + 5, y + 1), fill=detail)
    elif motif == 'leaves':
        for i in range(12):
            x, y = (i * 17 + 2) % width, (i * 5 + 2) % height
            draw.line((x, y, x + 3, y - 2), fill=detail if i % 3 == 0 else shadow)
    elif motif == 'canopy':
        for x in range(-5, width, 16):
            draw.polygon([(x, 0), (x + 20, 0), (x + 8, 8), (x + 3, 5)], fill=shadow)
            draw.line((x + 2, 1, x + 10, 4), fill=detail)
    return image


def portrait_frame(scene, source, height):
    width, source_height = source.size
    padding = (height - source_height) // 2
    top, bottom = MARGINS[scene]
    image = Image.new('L', (width, height))
    image.paste(margin(width, padding, *top), (0, 0))
    image.paste(margin(width, padding, *bottom), (0, padding + source_height))
    image.paste(source, (0, padding))
    # Ease the last few pixels of any clipped scenery into the new backdrop.
    # Only the added rows are touched; there is no scaling or mirroring of subjects.
    for boundary, direction in ((padding, -1), (padding + source_height - 1, 1)):
        edge = image.crop((0, boundary, width, boundary + 1)).tobytes()
        for distance in range(1, 5):
            y = boundary + direction * distance
            for x, role in enumerate(edge):
                if (x + 2 * distance + x // 3) % 5 < 5 - distance:
                    image.putpixel((x, y), role)
    return image
