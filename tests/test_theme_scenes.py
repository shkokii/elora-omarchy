#!/usr/bin/env python3
"""Exercise the real C renderer without hardware; optionally export previews.

python3 tests/test_theme_scenes.py
python3 tests/test_theme_scenes.py --preview build/previews

Tests need Python and a C compiler. Preview export additionally needs Pillow.
No HID reports are sent. QMK's integer HSV conversion and RGB565 truncation are
mirrored here so previews reflect the TFT, not a separate artist's mock-up.
"""

import ctypes
import importlib.util
import re
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 135, 240
sys.path.insert(0, str(ROOT / 'host'))


def load_host():
    spec = importlib.util.spec_from_file_location("elora_apply_theme", ROOT / "host/apply_theme.py")
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"hid": types.ModuleType("hid")}):
        spec.loader.exec_module(module)
    return module


class Renderer:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix="elora-scenes-")
        directory = Path(self.temp.name)
        source = (ROOT / "firmware/keymap/display.c").read_text()
        scene = source[source.index("enum elora_motif"):source.index("static void apply_rgb_from_scene")]
        drawing = source[source.index("static int16_t isin"):source.index("static void draw_caps_label")]
        shim = r"""
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#define LCD_WIDTH 135
#define LCD_HEIGHT 240
#define ANIM_TOP 4
#define ANIM_BOTTOM 175
#define ELORA_SCENE_PREVIEW
static uint8_t pixels[LCD_WIDTH * LCD_HEIGHT * 3];
static int invalid_rects, calls;
static void *lcd_surface;
static void qp_rect(void *device, uint16_t l, uint16_t t, uint16_t r, uint16_t b,
                    uint8_t h, uint8_t s, uint8_t v, bool filled) {
    (void)device; (void)filled;
    calls++;
    if (l > r || t > b || r >= LCD_WIDTH || b >= LCD_HEIGHT) {
        invalid_rects++;
        return;
    }
    uint8_t region = h * 6 / 255;
    uint8_t remainder = (h * 2 - region * 85) * 3;
    uint8_t p = (v * (255 - s)) >> 8;
    uint8_t q = (v * (255 - ((s * remainder) >> 8))) >> 8;
    uint8_t z = (v * (255 - ((s * (255 - remainder)) >> 8))) >> 8;
    uint8_t rgb[3];
    if (!s) { rgb[0] = rgb[1] = rgb[2] = v; }
    else switch (region) {
        case 6: case 0: rgb[0] = v; rgb[1] = z; rgb[2] = p; break;
        case 1: rgb[0] = q; rgb[1] = v; rgb[2] = p; break;
        case 2: rgb[0] = p; rgb[1] = v; rgb[2] = z; break;
        case 3: rgb[0] = p; rgb[1] = q; rgb[2] = v; break;
        case 4: rgb[0] = z; rgb[1] = p; rgb[2] = v; break;
        default: rgb[0] = v; rgb[1] = p; rgb[2] = q; break;
    }
    // The actual panel uses RGB565. Expand the truncated channels for PNG/GIF.
    rgb[0] = (rgb[0] >> 3) * 255 / 31;
    rgb[1] = (rgb[1] >> 2) * 255 / 63;
    rgb[2] = (rgb[2] >> 3) * 255 / 31;
    for (uint16_t y = t; y <= b; y++)
        for (uint16_t x = l; x <= r; x++)
            memcpy(&pixels[(y * LCD_WIDTH + x) * 3], rgb, 3);
}
"""
        exports = r"""
void render(uint8_t motif, uint16_t frame, const uint8_t *palette, uint8_t *output) {
    scene.motif = motif;
    memcpy(&scene.h, palette, 21);
    memset(pixels, 17, sizeof(pixels));
    invalid_rects = calls = 0;
    draw_motif(frame);
    memcpy(output, pixels, sizeof(pixels));
}
int invalid(void) { return invalid_rects; }
int rect_calls(void) { return calls; }
int wave(uint16_t phase) { return art_wave(phase); }
"""
        c_path = directory / "renderer.c"
        c_path.write_text(shim + scene + drawing + exports)
        subprocess.run([
            "cc", "-shared", "-fPIC", "-O2", "-std=c11", "-Wall", "-Wextra", "-Werror",
            "-fsanitize=undefined", "-fno-sanitize-recover=all",
            "-I", str(ROOT / "firmware/keymap"), str(c_path), "-o", str(directory / "renderer.so"),
        ], check=True)
        self.lib = ctypes.CDLL(str(directory / "renderer.so"))
        self.lib.render.argtypes = [ctypes.c_uint8, ctypes.c_uint16,
                                   ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8)]
        self.host = load_host()

    def render(self, theme, frame):
        colors = self.host.load_colors(theme)
        keys = ("accent", "cyan", "background", "red", "yellow", "green", "magenta")
        palette = [channel for key in keys for channel in self.host.hex_to_hsv(colors[key])]
        output = (ctypes.c_uint8 * (WIDTH * HEIGHT * 3))()
        self.lib.render(self.host.MOTIF[theme], frame, (ctypes.c_uint8 * 21)(*palette), output)
        return bytes(output)


class SceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.renderer = Renderer()

    @classmethod
    def tearDownClass(cls):
        cls.renderer.temp.cleanup()

    def test_host_motif_ids_match_firmware(self):
        source = (ROOT / "firmware/keymap/display.c").read_text()
        enum = re.search(r"enum elora_motif \{(.*?)\};", source, re.S).group(1)
        names = re.findall(r"MOTIF_[A-Z]+", enum)
        self.assertEqual(names.index("MOTIF_COFFEE"), self.renderer.host.MOTIF["ristretto"])
        self.assertEqual(names.index("MOTIF_PANDA"), self.renderer.host.MOTIF["osaka-jade"])
        self.assertEqual(self.renderer.host.MOTIF["kanagawa"], 1)
        self.assertEqual(self.renderer.host.MOTIF["gruvbox"], 8)

    def test_entire_loops_stay_inside_playfield(self):
        for theme in ("ristretto", "osaka-jade"):
            for frame in range(240):
                image = self.renderer.render(theme, frame)
                self.assertEqual(self.renderer.lib.invalid(), 0, (theme, frame))
                self.assertEqual(image[:4 * WIDTH * 3], bytes([17]) * (4 * WIDTH * 3))
                self.assertEqual(image[176 * WIDTH * 3:], bytes([17]) * (64 * WIDTH * 3))

    def test_periodic_motion_and_distinct_poses(self):
        for theme in ("ristretto", "osaka-jade"):
            self.assertEqual(self.renderer.render(theme, 0), self.renderer.render(theme, 240))
            self.assertNotEqual(self.renderer.render(theme, 0), self.renderer.render(theme, 63))
        for phase in range(240):
            self.assertLessEqual(abs(self.renderer.lib.wave(phase + 1) - self.renderer.lib.wave(phase)), 2)

    def test_packets_and_custom_theme_guard_without_hardware(self):
        host = self.renderer.host
        for theme, motif in (("ristretto", 10), ("osaka-jade", 7), ("kanagawa", 1), ("gruvbox", 8)):
            with patch.object(host, "send") as send:
                self.assertEqual(host.apply(theme), 0)
                packet = send.call_args.args[0]
                self.assertEqual(len(packet), 24)
                self.assertEqual(packet[:3], bytes([0x03, 0xE1, motif]))
                from pixel_themes import LED_OVERRIDES
                colors = host.load_colors(theme)
                led = LED_OVERRIDES.get(theme, colors['accent'])
                self.assertEqual(packet[3:6], bytes(host.hex_to_hsv(led)))
                keys = ("accent", "cyan", "background", "red", "yellow", "green", "magenta")
                colors = host.load_colors(theme)
                palette = bytes(channel for key in keys
                                for channel in host.hex_to_hsv(led if key == 'accent' else colors[key]))
                self.assertEqual(packet[3:], palette)
        with patch.object(host, "send") as send:
            self.assertEqual(host.apply("elora-test-non-stock"), 0)
            send.assert_not_called()

    def test_current_theme_and_repeated_apply_keep_coffee_enabled_and_panda_guarded(self):
        host = self.renderer.host
        for theme, original_motif, expected in (("ristretto", 10, 10), ("osaka-jade", 11, 7)):
            with patch.object(host, "send") as send, patch.object(host, "current_theme_slug", return_value=theme):
                self.assertEqual(host.apply(""), 0)
                self.assertEqual(host.apply(theme), 0)
                self.assertEqual(send.call_count, 2)
                for call in send.call_args_list:
                    self.assertEqual(call.args[0][2], expected)
                self.assertEqual(host.MOTIF[theme], original_motif)


def preview(destination):
    from PIL import Image, ImageDraw

    destination.mkdir(parents=True, exist_ok=True)
    renderer = Renderer()
    try:
        for theme in ("ristretto", "osaka-jade"):
            frames = []
            for frame in range(240):
                image = Image.frombytes("RGB", (WIDTH, HEIGHT), renderer.render(theme, frame))
                image = image.crop((0, 4, WIDTH, 176)).resize((WIDTH * 3, 172 * 3), Image.Resampling.NEAREST)
                frames.append(image)
            frames[0].save(destination / f"{theme}.gif", save_all=True, append_images=frames[1:], duration=70, loop=0)
            sheet = Image.new("RGB", (WIDTH * 3 * 4, 172 * 3 + 24), "#181818")
            draw = ImageDraw.Draw(sheet)
            for column, frame in enumerate((0, 63, 120, 192)):
                sheet.paste(frames[frame], (column * WIDTH * 3, 24))
                draw.text((column * WIDTH * 3 + 8, 5), f"{theme} / frame {frame}", fill="white")
            sheet.save(destination / f"{theme}-poses.png")
            print(f"Exported {theme}: 240 frames, 70 ms, {destination}")
    finally:
        renderer.temp.cleanup()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]))
    else:
        unittest.main()
