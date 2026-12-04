#!/usr/bin/env python3
"""Generate compact shared pixel scenes, sizes, and theme-colored previews."""
import argparse
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from pixel_art import WIDTH, HEIGHT, FRAMES, FRAME_MS, render
from pixel_concepts import CONCEPTS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'host'))
from pixel_themes import SCENES, STATIC_SCENES, THEMES, theme_palette

DISPLAY_WIDTH, DISPLAY_HEIGHT = WIDTH * 2 - 1, HEIGHT * 2


def bake(name):
    rows, offsets, runs, frames = {}, [0], bytearray(), []
    for f in range(1 if name in STATIC_SCENES else FRAMES):
        image = render(name, f).tobytes()
        frame = []
        for y in range(HEIGHT):
            row = image[y * WIDTH:(y + 1) * WIDTH]
            assert max(row) < 16
            if row not in rows:
                rows[row] = len(rows)
                x = 0
                while x < WIDTH:
                    end = x + 1
                    while end < min(x + 16, WIDTH) and row[end] == row[x]:
                        end += 1
                    runs.append(((end - x - 1) << 4) | row[x])
                    x = end
                offsets.append(len(runs))
            frame.append(rows[row])
        frames.append(frame)
    assert len(rows) < 65535
    size = len(offsets) * 4 + len(runs) + len(frames) * HEIGHT * 2 + 20
    return offsets, runs, frames, size


def array(kind, name, values):
    return f'static const {kind} {name}[] = {{\n' + '\n'.join(
        '    ' + ', '.join(map(str, values[i:i + 20])) + ',' for i in range(0, len(values), 20)) + '\n};\n'


def preview_frames(draw_frame, palette, count, size):
    images = []
    for frame in range(count):
        im = draw_frame(frame).convert('P')
        im.putpalette(palette)
        im = im.convert('RGB').resize((WIDTH * 2, DISPLAY_HEIGHT), Image.Resampling.NEAREST)
        tile = im.crop((0, 0, DISPLAY_WIDTH, DISPLAY_HEIGHT))
        images.append(tile.resize(size, Image.Resampling.NEAREST))
    return images


def preview(directory):
    directory.mkdir(parents=True, exist_ok=True)
    columns = min(6, len(THEMES))
    rows = (len(THEMES) + columns - 1) // columns
    preview_size = (DISPLAY_WIDTH * 3, DISPLAY_HEIGHT * 3)
    sheet_cell = (preview_size[0], preview_size[1] + 24)
    overview_cell = (DISPLAY_WIDTH, DISPLAY_HEIGHT + 20)
    sheet = Image.new('RGB', (sheet_cell[0] * columns, sheet_cell[1] * rows), '#161616')
    pen = ImageDraw.Draw(sheet)
    overview = [Image.new('RGB', (overview_cell[0] * columns, overview_cell[1] * rows), '#161616')
                for _ in range(FRAMES)]
    for i, (theme, name) in enumerate(sorted(THEMES.items())):
        palette = bytes(c for color in theme_palette(theme) for c in color)
        images = preview_frames(lambda f: render(name, f), palette,
                                1 if name in STATIC_SCENES else FRAMES, preview_size)
        images[0].save(directory / f'{theme}.gif', save_all=True, append_images=images[1:], duration=FRAME_MS, loop=0)
        x, y = (i % columns) * sheet_cell[0], (i // columns) * sheet_cell[1]
        kind = 'STILL' if name in STATIC_SCENES else 'ANIMATED'
        label = theme
        if theme in CONCEPTS:
            name, draw_frame = CONCEPTS[theme]
            images = preview_frames(draw_frame, palette, FRAMES, preview_size)
            images[0].save(directory / f'{theme}-concept.gif', save_all=True, append_images=images[1:],
                           duration=FRAME_MS, loop=0)
            label = f'{theme} (concept)'
            kind = 'CONCEPT'
        pen.text((x + 5, y + 5), f'{theme} / {name} / {kind}', fill='white')
        sheet.paste(images[0], (x, y + 24))
        for frame in range(FRAMES):
            tile = images[0 if len(images) == 1 else frame].resize(
                (DISPLAY_WIDTH, DISPLAY_HEIGHT), Image.Resampling.NEAREST)
            ox, oy = (i % columns) * overview_cell[0], (i // columns) * overview_cell[1]
            overview[frame].paste(tile, (ox, oy + 20))
            ImageDraw.Draw(overview[frame]).text((ox + 2, oy + 4), label, fill='white')
        if theme in ('hackerman', 'everforest', 'last-horizon'):
            poses = Image.new('RGB', (sheet_cell[0] * 4, sheet_cell[1]), '#161616')
            for col, frame in enumerate((0, 10, 20, 25)):
                poses.paste(images[frame], (col * sheet_cell[0], 24))
                ImageDraw.Draw(poses).text((col * sheet_cell[0] + 5, 5), f'{theme} / frame {frame}', fill='white')
            poses.save(directory / f'{theme}-motion.png')
    sheet.save(directory / 'all-themes.png')
    overview[0].save(directory / 'all-themes.gif', save_all=True, append_images=overview[1:],
                     duration=FRAME_MS, loop=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    chunks = ['// Generated by tools/bake_pixels.py; do not edit.\n// SPDX-License-Identifier: GPL-2.0-or-later\n'
              '#include "pixel_assets.h"\n#ifdef HLC_TFT_DISPLAY\n']
    descriptors, sizes = [], {}
    for name in SCENES:
        offsets, runs, frames, size = bake(name)
        sizes[name] = size
        chunks.extend((array('uint32_t', name + '_offsets', offsets), array('uint8_t', name + '_runs', runs)))
        chunks.append(f'static const uint16_t {name}_frames[{len(frames)}][PIXEL_HEIGHT] = {{\n' + '\n'.join(
            '    {' + ', '.join(map(str, f)) + '},' for f in frames) + '\n};\n')
        descriptors.append(f'    {{{name}_offsets, {name}_runs, {name}_frames, sizeof({name}_runs), {len(offsets) - 1}, {len(frames)}}},')
        print(f'{name:10} {size:7,d} bytes; {len(offsets) - 1:4} unique rows')
    chunks.append('const pixel_asset_t pixel_assets[PIXEL_SCENE_COUNT] = {\n' + '\n'.join(descriptors) + '\n};\n#endif\n')
    output = '\n'.join(chunks)
    path = ROOT / 'firmware/pixel_keymap/pixel_assets.c'
    if args.check:
        if not path.is_file() or path.read_text() != output:
            raise SystemExit('Pixel assets are stale; run tools/bake_pixels.py')
    else:
        if not path.is_file() or path.read_text() != output:
            path.write_text(output)
        report = {'scene_bytes': sizes, 'total_asset_bytes': sum(sizes.values()),
                  'themes': THEMES, 'width': WIDTH, 'height': HEIGHT, 'frames': FRAMES, 'frame_ms': FRAME_MS,
                  'frame_counts': {name: 1 if name in STATIC_SCENES else FRAMES for name in SCENES}}
        target = ROOT / 'build/pixel-candidate'
        target.mkdir(parents=True, exist_ok=True)
        (target / 'asset-sizes.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(f'Total shared assets: {sum(sizes.values()):,} bytes for {len(THEMES)} themes')
    if args.preview:
        preview(args.preview)


if __name__ == '__main__':
    main()
