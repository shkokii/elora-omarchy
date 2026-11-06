#!/usr/bin/env python3
"""Test the production housekeeping/player with a mocked QMK/panel boundary.

Verifies work/transfer bounds, not actual RP2040 wall-clock latency.
"""
import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_theme_scenes import Renderer, ROOT, WIDTH, HEIGHT


class DisplayHarness:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix="elora-player-")
        directory = Path(self.temp.name)
        for name in ("transactions.h", "split_util.h", "rgb_matrix.h", "qp_surface_internal.h",
                     "hlc_tft_display/hlc_tft_display.h",
                     "hlc_tft_display/graphics/fonts/Retron2000-27.qff.h",
                     "hlc_tft_display/graphics/fonts/Retron2000-underline-27.qff.h"):
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("")
        exports = r"""
void choose(uint8_t motif) { scene.motif = motif; scene.seen++; }
void caps(bool value) { test_caps = value; }
void master(bool value) { test_master = value; }
void fail_send(bool value) { test_fail = value; }
void tick(uint32_t now) {
    test_now = now;
    test_pixels = test_transfers = test_rects = test_bad = 0;
    display_module_housekeeping_task_user(false);
}
unsigned pixels(void) { return test_pixels; }
unsigned transfers(void) { return test_transfers; }
unsigned rects(void) { return test_rects; }
unsigned bad(void) { return test_bad; }
void panel(uint16_t *output) { memcpy(output, test_panel, sizeof(test_panel)); }
bool decode(uint8_t motif, uint16_t frame, uint16_t row, uint16_t *output) {
    const scene_asset_t *a = motif == MOTIF_COFFEE ? &scene_coffee : &scene_panda;
    return scene_decode_row(a, a->frames[frame][row], output);
}
// An invalid row is rejected, rather than reading outside its flash data.
bool invalid_row(void) {
    uint16_t output[SCENE_WIDTH];
    return scene_decode_row(&scene_coffee, scene_coffee.row_count, output);
}
"""
        source = directory / "display_test.c"
        source.write_text('#define QMK_KEYBOARD_H "display_stub.h"\n'
                          f'#include "{ROOT / "firmware/keymap/display.c"}"\n' + exports)
        subprocess.run([
            "cc", "-shared", "-fPIC", "-O2", "-std=c11", "-Wall", "-Wextra", "-Werror",
            "-fsanitize=undefined", "-fno-sanitize-recover=all", "-DHLC_TFT_DISPLAY=1",
            "-I", str(directory), "-I", str(ROOT / "tests"), "-I", str(ROOT / "firmware/keymap"),
            str(source), str(ROOT / "firmware/keymap/scene_assets.c"), "-o", str(directory / "display.so"),
        ], check=True)
        self.lib = ctypes.CDLL(str(directory / "display.so"))
        self.lib.tick.argtypes = [ctypes.c_uint32]
        self.lib.choose.argtypes = [ctypes.c_uint8]
        self.lib.caps.argtypes = self.lib.master.argtypes = self.lib.fail_send.argtypes = [ctypes.c_bool]
        self.lib.panel.argtypes = [ctypes.POINTER(ctypes.c_uint16)]
        self.lib.decode.argtypes = [ctypes.c_uint8, ctypes.c_uint16, ctypes.c_uint16,
                                   ctypes.POINTER(ctypes.c_uint16)]
        self.lib.decode.restype = self.lib.invalid_row.restype = ctypes.c_bool

    def image(self):
        output = (ctypes.c_uint16 * (WIDTH * HEIGHT))()
        self.lib.panel(output)
        return bytes(output)


def native_bytes(rgb):
    result = bytearray()
    for r, g, b in zip(rgb[::3], rgb[1::3], rgb[2::3]):
        color = (round(r * 31 / 255) << 11) | (round(g * 63 / 255) << 5) | round(b * 31 / 255)
        result.extend((color >> 8, color & 255))
    return bytes(result)


class DisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = DisplayHarness()
        cls.renderer = Renderer()

    @classmethod
    def tearDownClass(cls):
        cls.h.temp.cleanup()
        cls.renderer.temp.cleanup()

    def tick(self, now):
        self.h.lib.tick(now)
        self.assertEqual(self.h.lib.bad(), 0)
        self.assertLessEqual(self.h.lib.transfers(), 1)
        self.assertLessEqual(self.h.lib.pixels(), WIDTH)

    def test_all_baked_rows_exactly_match_original_art(self):
        output = (ctypes.c_uint16 * WIDTH)()
        for theme, motif in (("ristretto", 10), ("osaka-jade", 11)):
            for frame in range(120):
                image = self.renderer.render(theme, frame * 2)
                for row in range(172):
                    self.assertTrue(self.h.lib.decode(motif, frame, row, output))
                    start = (row + 4) * WIDTH * 3
                    self.assertEqual(bytes(output), native_bytes(image[start:start + WIDTH * 3]))
        self.assertFalse(self.h.lib.invalid_row())

    def test_full_playback_caps_changes_and_recovery_have_bounded_transfers(self):
        for master in (False, True):
            self.h.lib.master(master)
            for motif in (10, 11):
                self.h.lib.choose(motif)
                for cycle in range(172 * 122):
                    if cycle == 1000:
                        self.h.lib.caps(True)
                    if cycle == 1100:
                        self.h.lib.caps(False)
                    self.tick(cycle + 100000 * motif)
                    if cycle > 1200:
                        self.assertEqual(self.h.lib.rects(), 0, "procedural artwork ran on runtime path")
                # Switching to the safe scene must abandon old animation work.
                self.h.lib.choose(7)
                for cycle in range(400):
                    self.tick(3000000 + cycle)

    def test_initial_frame_matches_and_failed_transfer_retries(self):
        for theme, motif in (("ristretto", 10), ("osaka-jade", 11)):
            self.h.lib.choose(motif)
            # Hold time still: finish frame 0 but never advance to frame 1.
            self.h.lib.fail_send(True)
            for _ in range(4):
                self.tick(12345)
            self.h.lib.fail_send(False)
            for _ in range(500):
                self.tick(12345)
            panel = self.h.image()[4 * WIDTH * 2:176 * WIDTH * 2]
            expected = self.renderer.render(theme, 0)[4 * WIDTH * 3:176 * WIDTH * 3]
            self.assertEqual(panel, native_bytes(expected))
            self.tick(12345)
            self.assertEqual(self.h.lib.transfers(), 0)

    def test_long_stall_and_timer_wrap_do_not_cause_catchup_bursts(self):
        self.h.lib.choose(10)
        for cycle in range(1000):
            self.tick(0xFFFFFF00 + cycle)
        for cycle in range(1000):
            self.tick(0x12345678 + cycle * 10000)


if __name__ == "__main__":
    unittest.main()
