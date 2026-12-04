#!/usr/bin/env python3
"""Pixel candidate tests: actual C protocol/decoder/housekeeping, mocked QMK.

No USB access. Structural work bounds are tested, not hardware wall-clock time.
"""
import ctypes
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'host'))
sys.path.insert(0, str(ROOT / 'tools'))
import apply_pixel_theme as host
from pixel_art import render, FRAMES, FRAME_MS, WIDTH, HEIGHT
from pixel_themes import (SCENES, STATIC_SCENES, THEMES, STOCK_THEMES, ROLES, PROTOCOL_VERSION,
                          load_colors, theme_palette, led_color, scene_id, rgb, rgb565)


class Harness:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix='elora-pixels-')
        directory = Path(self.temp.name)
        for name in ('transactions.h', 'split_util.h', 'rgb_matrix.h', 'qp_surface_internal.h',
                     'hlc_tft_display/hlc_tft_display.h'):
            p = directory / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('')
        exports = r'''
void receive(uint8_t *data, uint8_t len) { raw_hid_receive_kb(data, len); }
void sync_receive(const uint8_t *data, uint8_t len) { scene_slave_handler(len, data, 0, NULL); }
void read_scene(uint8_t *out) { memcpy(out, &scene, sizeof(scene)); }
unsigned active_asset(void) { return scene.asset; }
unsigned animated(void) { return scene.animated; }
void caps(bool value) { test_caps = value; }
void master(bool value) { test_master = value; }
void fail_send(bool value) { test_fail = value; }
void brightness(uint8_t value) { test_brightness = value; }
void led(uint8_t first, uint8_t last) { rgb_matrix_indicators_advanced_user(first, last); }
void read_rgb(uint8_t *out) { memcpy(out, test_rgb, sizeof(test_rgb)); }
void tick(uint32_t now) {
    test_now = now;
    test_pixels = test_transfers = test_rects = test_bad = 0;
    display_module_housekeeping_task_user(false);
}
unsigned pixels(void) { return test_pixels; }
unsigned transfers(void) { return test_transfers; }
unsigned rects(void) { return test_rects; }
unsigned bad(void) { return test_bad; }
void panel(uint16_t *out) { memcpy(out, test_panel, sizeof(test_panel)); }
bool decode(uint8_t asset, uint8_t frame, uint8_t row, const uint16_t *pal, uint16_t *out) {
    const pixel_asset_t *a = &pixel_assets[asset];
    return pixel_decode_row(a, a->frames[frame % a->frame_count][row], pal, out);
}
bool malformed(void) {
    const uint32_t offsets[] = {0, 1};
    const uint8_t runs[] = {0xF0}; // 16 pixels, not the required 68
    pixel_asset_t a = {offsets, runs, NULL, 1, 1, 1};
    uint16_t pal[16] = {0}, out[PIXEL_OUTPUT_WIDTH];
    return pixel_decode_row(&a, 0, pal, out) || pixel_decode_row(&a, 1, pal, out);
}
'''
        p = directory / 'pixels.c'
        p.write_text('#define QMK_KEYBOARD_H "display_stub.h"\n' +
                     f'#include "{ROOT / "firmware/pixel_keymap/pixel_display.c"}"\n' + exports)
        subprocess.run(['cc', '-shared', '-fPIC', '-O2', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-fsanitize=undefined', '-fno-sanitize-recover=all', '-DHLC_TFT_DISPLAY=1',
                        '-I', str(directory), '-I', str(ROOT / 'tests'),
                        '-I', str(ROOT / 'firmware/pixel_keymap'), str(p),
                        str(ROOT / 'firmware/pixel_keymap/pixel_assets.c'), '-o', str(directory / 'pixels.so')], check=True)
        self.lib = ctypes.CDLL(str(directory / 'pixels.so'))
        self.lib.receive.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint8]
        self.lib.sync_receive.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint8]
        self.lib.tick.argtypes = [ctypes.c_uint32]
        for name in ('caps', 'master', 'fail_send'):
            getattr(self.lib, name).argtypes = [ctypes.c_bool]
        self.lib.decode.argtypes = [ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint8,
                                   ctypes.POINTER(ctypes.c_uint16), ctypes.POINTER(ctypes.c_uint16)]
        self.lib.decode.restype = self.lib.malformed.restype = ctypes.c_bool
        self.sequence = 0

    def receive(self, data, length=32):
        buf = (ctypes.c_uint8 * 32).from_buffer_copy(data.ljust(32, b'\0'))
        self.lib.receive(buf, length)
        return bytes(buf)

    def choose(self, theme, animated=True):
        self.sequence = (self.sequence + 1) & 255
        for data, ack in zip(host.packets(theme, animated, self.sequence), (0x81, 0x82)):
            response = self.receive(data)
            assert response[2] == ack

    def choose_scene(self, name, animated=True):
        theme = next((t for t, scene in THEMES.items() if scene == name), 'future-stock-theme')
        if theme == 'future-stock-theme':
            with patch.object(host, 'load_colors', return_value=load_colors('ethereal')):
                self.choose(theme, animated)
        else:
            self.choose(theme, animated)

    def image(self):
        out = (ctypes.c_uint16 * (135 * 240))()
        self.lib.panel(out)
        return bytes(out)


def native_palette(theme):
    wire = b''.join(struct.pack('>H', rgb565(c)) for c in theme_palette(theme))
    return (ctypes.c_uint16 * 16).from_buffer_copy(wire)


def expected_row(indices, pal):
    return b''.join(bytes(pal)[index * 2:index * 2 + 2] * 2 for index in indices)[:270]


def expected_frame(theme, frame, caps=False):
    indices = render(THEMES[theme], frame).tobytes()
    colors = [rgb565(color) for color in theme_palette(theme)]
    if caps:
        colors = [((c >> 13) << 11) | (((c >> 7) & 15) << 5) | ((c & 31) // 4) for c in colors]
    palette = struct.pack('>16H', *colors)
    rows = []
    for y in range(HEIGHT * 2):
        start = (y // 2) * WIDTH
        row = expected_row(indices[start:start + WIDTH], palette)
        if caps and 96 <= y < 144:
            dy = y - 96
            half_width = dy * 34 // 23 if dy < 24 else 17
            row = row[:(67 - half_width) * 2] + b'\xff\xff' * (2 * half_width + 1) + row[(68 + half_width) * 2:]
        rows.append(row)
    return b''.join(rows)


class PixelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = Harness()

    @classmethod
    def tearDownClass(cls):
        cls.h.temp.cleanup()

    def tick(self, now):
        self.h.lib.tick(now)
        self.assertEqual(self.h.lib.bad(), 0)
        self.assertLessEqual(self.h.lib.transfers(), 1)
        self.assertLessEqual(self.h.lib.pixels(), 135)

    def test_all_current_stock_themes_and_exact_color_tokens(self):
        installed = {p.parent.name for p in STOCK_THEMES.glob('*/colors.toml')}
        self.assertTrue(installed <= THEMES.keys(), installed - THEMES.keys())
        self.assertEqual(len(SCENES), 24)
        self.assertEqual(len(ROLES), 16)
        for theme in THEMES:
            colors = load_colors(theme)
            pal = theme_palette(theme, colors)
            for role, key in ((0, 'background'), (4, 'foreground'), (7, 'accent'),
                              (9, 'cyan'), (10, 'green'), (12, 'yellow'), (13, 'magenta')):
                expected = rgb(colors[key])
                if theme == 'vantablack' and role in (0, 4):
                    expected = (0, 0, 0) if role == 0 else (255, 255, 255)
                self.assertEqual(pal[role], expected, (theme, key))
            a, b = host.packets(theme, True, 99)
            self.assertEqual(a[6:9], bytes(led_color(theme, colors)))
            self.assertEqual(len(a), 25)
            self.assertEqual(len(b), 21)
            self.assertEqual(a[9:] + b[5:], bytes(native_palette(theme)))
        for bad in ('../ristretto', 'not-a-stock-theme', ''):
            with self.assertRaises(ValueError):
                load_colors(bad)

    def test_every_frame_row_matches_indexed_artwork(self):
        out = (ctypes.c_uint16 * 135)()
        for asset, name in enumerate(SCENES):
            theme = next((t for t, scene in THEMES.items() if scene == name), 'ethereal')
            pal = native_palette(theme)
            frames = set()
            for f in range(FRAMES):
                image = render(name, f)
                self.assertEqual(image.size, (68, 120), name)
                data = image.tobytes()
                frames.add(data)
                for y in range(HEIGHT):
                    self.assertTrue(self.h.lib.decode(asset, f, y, pal, out))
                    self.assertEqual(bytes(out), expected_row(data[y * WIDTH:(y + 1) * WIDTH], pal))
            if name in STATIC_SCENES:
                self.assertEqual(len(frames), 1, name)
            else:
                self.assertGreater(len(frames), 1, name)
            self.assertEqual(render(name, 0).tobytes(), render(name, FRAMES).tobytes())
        self.assertFalse(self.h.lib.malformed())

    def test_initial_frame_for_every_theme_and_static_preview(self):
        for theme in THEMES:
            self.h.choose(theme, animated=False)
            for _ in range(260):
                self.tick(1000)
            self.assertEqual(self.h.image(), expected_frame(theme, 0), theme)
            self.tick(100000)
            self.assertEqual(self.h.lib.transfers(), 0, 'paused preview advanced')

    def test_runtime_bounds_all_scenes_roles_caps_wrap_recovery_and_send_retry(self):
        for master in (False, True):
            self.h.lib.master(master)
            for name in SCENES:
                self.h.choose_scene(name)
                self.h.lib.fail_send(True)
                self.tick(500)
                self.h.lib.fail_send(False)
                for cycle in range(HEIGHT * 2 * 62):
                    if cycle in (500, 600):
                        self.h.lib.caps(cycle == 500)
                    self.tick(0xFFFFFF00 + cycle)
                    if cycle > 1000:
                        self.assertEqual(self.h.lib.rects(), 0, name)
                self.h.choose_scene(name, animated=False)
                for cycle in range(300):
                    self.tick(1000000 + cycle * 10000)

    def test_caps_overlay_dims_the_whole_frame_and_animation_continues(self):
        theme = 'ristretto'
        self.h.choose(theme, animated=True)
        self.h.lib.caps(False)
        for _ in range(260):
            self.tick(1000)
        for _ in range(260):
            self.tick(1000 + FRAME_MS)
        frame_one = expected_frame(theme, 1)
        self.assertEqual(self.h.image(), frame_one)

        self.h.lib.caps(True)
        self.h.lib.fail_send(True)
        self.tick(1000 + FRAME_MS)
        self.h.lib.fail_send(False)
        self.assertEqual(self.h.image(), frame_one)
        for caps, frame in ((True, 1), (True, 2), (False, 2)):
            self.h.lib.caps(caps)
            for _ in range(260):
                self.tick(1000 + frame * FRAME_MS)
            self.assertEqual(self.h.image(), expected_frame(theme, frame, caps=caps))

    def test_static_caps_overlay_restores_full_screen(self):
        for theme in ('lumon', 'vantablack'):
            self.h.choose(theme, animated=False)
            for caps in (False, True, False):
                self.h.lib.caps(caps)
                for _ in range(260):
                    self.tick(1000)
                self.assertEqual(self.h.image(), expected_frame(theme, 0, caps=caps))

    def test_protocol_atomic_commit_capabilities_and_invalid_packets(self):
        cap = self.h.receive(bytes([2, 0xE2]))
        self.assertEqual(cap[2:7], b'PX12' + bytes([PROTOCOL_VERSION]))
        self.assertEqual(cap[8], len(SCENES))
        self.assertLessEqual(cap[12], 48)
        self.h.choose('ristretto', False)
        previous = self.h.lib.active_asset()
        first, second = host.packets('tokyo-night', True, 77)
        self.h.receive(second)  # No matching stage A: do not activate.
        self.assertEqual(self.h.lib.active_asset(), previous)
        self.h.receive(first)
        self.assertEqual(self.h.lib.active_asset(), previous)
        wrong = bytearray(second)
        wrong[4] = 78
        self.h.receive(bytes(wrong))
        self.assertEqual(self.h.lib.active_asset(), previous)
        self.h.receive(second)
        self.assertEqual(self.h.lib.active_asset(), SCENES.index('city'))
        self.assertEqual(self.h.lib.animated(), 1)
        self.h.receive(bytes([3, 0xE1, 7]) + b'\xff' * 21)
        self.assertEqual(self.h.lib.active_asset(), SCENES.index('city'))
        invalid = bytearray(first)
        invalid[3] = 255
        self.h.receive(bytes(invalid))
        self.h.receive(first, length=5)
        self.assertEqual(self.h.lib.active_asset(), SCENES.index('city'))

    def led_output(self, now, level=255):
        self.tick(now)
        self.h.lib.brightness(level)
        self.h.lib.led(0, 37)
        self.h.lib.led(37, 74)
        output = (ctypes.c_uint8 * (74 * 3))()
        self.h.lib.read_rgb(output)
        return bytes(output)

    def test_rgb_quarters_the_led_target_and_respects_user_brightness(self):
        for i, theme in enumerate(THEMES):
            now = i * 6000
            self.tick(now)
            self.h.choose(theme, False)
            accent = led_color(theme)
            for level in (0, 64, 255):
                self.assertEqual(self.led_output(now + 1500, level),
                                 bytes(c * level // 1020 for c in accent) * 74)

    def test_led_ripple_reveals_both_halves_from_the_center_without_restarting(self):
        start = 0xFFFFFF00
        self.tick(start)
        self.h.choose('tokyo-night', False)
        solid = bytes.fromhex('0f0406')
        dark = bytes(3)

        def check_keys(elapsed, inner, middle, outer):
            output = self.led_output(start + elapsed)
            for index, expected in ((11, inner), (48, inner), (0, middle),
                                    (37, middle), (18, outer), (55, outer)):
                self.assertEqual(output[3 * index:3 * index + 3], expected)

        check_keys(0, dark, dark, dark)
        check_keys(300, solid, dark, dark)
        check_keys(750, solid, solid, dark)
        self.h.choose('tokyo-night', True)  # Only the sequence and playback flag changed.
        check_keys(750, solid, solid, dark)
        check_keys(1400, solid, solid, bytes.fromhex('090203'))
        self.assertEqual(self.led_output(start + 1500), solid * 74)
        self.assertEqual(self.led_output(start + 2000), solid * 74)

    def test_new_theme_received_over_split_starts_the_ripple(self):
        self.h.choose('ristretto', False)
        saved = (ctypes.c_uint8 * 40)()
        self.h.lib.read_scene(saved)
        self.h.choose('tokyo-night', False)
        self.h.lib.master(False)
        self.tick(1000)
        self.h.lib.sync_receive(saved, 40)
        self.assertEqual(self.led_output(1000), bytes(74 * 3))
        revealed = self.led_output(1300)
        self.assertEqual(revealed[48 * 3:49 * 3], bytes.fromhex('0f0400'))
        self.assertEqual(revealed[55 * 3:56 * 3], bytes(3))
        self.h.lib.sync_receive(saved, 40)
        self.assertEqual(self.led_output(1300), revealed)
        self.assertEqual(self.led_output(2500), bytes.fromhex('0f0400') * 74)

    def test_old_firmware_probe_never_sends_pixel_palette(self):
        class OldDevice:
            def __init__(self):
                self.writes = []
            def write(self, data):
                self.writes.append(data)
            def read(self, size, timeout):
                return self.writes[-1][1:]  # Legacy unhandled-value echo, not PX12.
            def close(self):
                pass
        old = OldDevice()
        with patch.object(host, 'open_device', return_value=old):
            self.assertIsNone(host.try_apply('ristretto'))
        self.assertEqual(len(old.writes), 1)
        self.assertEqual(old.writes[0][1:3], bytes([2, 0xE2]))

    def test_split_scene_accepts_unaligned_bytes_and_rejects_invalid_state(self):
        self.h.choose('ristretto', True)
        saved = (ctypes.c_uint8 * 40)()
        self.h.lib.read_scene(saved)
        self.h.choose('tokyo-night', False)
        unaligned = (ctypes.c_uint8 * 41)()
        unaligned[1:] = saved[:]
        pointer = ctypes.cast(ctypes.addressof(unaligned) + 1, ctypes.POINTER(ctypes.c_uint8))
        self.h.lib.sync_receive(pointer, 40)
        self.assertEqual(self.h.lib.active_asset(), SCENES.index('coffee'))
        self.assertEqual(self.h.lib.animated(), 1)
        unaligned[33] = 255  # asset byte at offset 32 of the unaligned scene
        self.h.lib.sync_receive(pointer, 40)
        self.h.lib.sync_receive(pointer, 39)
        self.assertEqual(self.h.lib.active_asset(), SCENES.index('coffee'))

    def test_native_firmware_round_trip_with_real_host_code(self):
        harness = self.h
        class Device:
            def write(self, data):
                self.reply = harness.receive(data[1:])
            def read(self, size, timeout):
                return self.reply
            def close(self):
                pass
        device = Device()
        self.assertIsNotNone(host.probe(device))
        for theme in THEMES:
            host.apply_on(device, theme, False)
            status = host.probe(device)
            self.assertEqual(status['asset'], SCENES.index(THEMES[theme]))
            self.assertFalse(status['animated'])
        with patch.object(host, 'open_device', return_value=device):
            host.apply_on(device, 'ristretto', True)
            host.restore_preview('ristretto')
            self.assertFalse(host.probe(device)['animated'])

    def test_activation_is_explicit_and_firmware_version_scoped(self):
        import json
        with tempfile.TemporaryDirectory(prefix='elora-approval-') as directory:
            settings = Path(directory) / 'settings.json'
            for config, approved in (
                ({'animations_enabled': False, 'approved_protocol_versions': [1, 2, 3]}, ()),
                ({'animations_enabled': True, 'approved_protocol_versions': [1]}, (1,)),
                ({'animations_enabled': True, 'approved_protocol_versions': [2]}, (2,)),
                ({'animations_enabled': True, 'approved_protocol_versions': [1, 2, 3, 4]}, (1, 2, 3, 4)),
                ({'animations_enabled': True, 'approved_protocol_versions': [3]}, (3,)),
                ({'animations_enabled': True, 'approved_protocol_versions': [4]}, (4,)),
                ({'animations_enabled': True, 'approved_protocol_versions': [5]}, (5,)),
                ({'animations_enabled': True, 'approved_protocol_versions': [6]}, (6,)),
                ({'animations_enabled': True}, ()),
                ({'animations_enabled': 'true', 'approved_protocol_versions': [1]}, ()),
                ({'animations_enabled': True, 'approved_protocol_versions': [True, '2', '3']}, ()),
            ):
                settings.write_text(json.dumps(config))
                with patch.object(host, 'SETTINGS', settings):
                    for version in range(1, PROTOCOL_VERSION + 1):
                        self.assertEqual(host.enabled(version), version in approved)

    def test_requested_grouping_text_and_led_override(self):
        self.assertEqual(THEMES['ethereal'], 'nebula_rift')
        self.assertEqual(THEMES['rose-pine'], 'botanical_dawn')
        self.assertEqual(THEMES['lupine'], 'blossom_branch')
        self.assertEqual(SCENES[scene_id('future-stock-theme')], 'aurora')
        self.assertEqual(THEMES['catppuccin'], 'totoro')
        self.assertEqual(THEMES['gruvbox'], 'flower_basket')
        self.assertEqual(THEMES['solitude'], 'mountaineer')
        self.assertEqual(THEMES['catppuccin-latte'], 'totoro_light')
        self.assertEqual(THEMES['flexoki-light'], 'clouds')
        self.assertEqual(THEMES['nord'], 'black_moon')
        self.assertEqual(THEMES['starship'], 'liftoff')
        self.assertEqual(THEMES['miasma'], 'marsh_lantern')
        self.assertEqual(THEMES['everforest'], 'forest')
        self.assertEqual(THEMES['last-horizon'], 'eye')
        self.assertEqual(THEMES['lumon'], 'lumon')
        self.assertEqual(THEMES['vantablack'], 'black')
        self.assertEqual(THEMES['jade-horse'], 'jade_horse')
        self.assertEqual(THEMES['retro-82'], 'vinyl')
        self.assertEqual(set(render('black', 0).tobytes()), {0, 4})
        self.assertEqual(set(render('black', 32).tobytes()), {0})
        self.assertEqual(theme_palette('vantablack')[0], (0, 0, 0))
        self.assertEqual(theme_palette('vantablack')[4], (255, 255, 255))
        first, _ = host.packets('ristretto', False, 1)
        self.assertEqual(first[6:9], bytes.fromhex('3f1000'))
        self.assertEqual(theme_palette('ristretto')[7], rgb(load_colors('ristretto')['accent']))

    def test_bold_led_colors_keep_artwork_and_neutrals_unchanged(self):
        expected = {
            'nord': '#0080ff', 'catppuccin': '#0040ff', 'rose-pine': '#00ffff',
            'solitude': '#ffffff', 'kanagawa': '#ffff00', 'osaka-jade': '#00ff00',
            'everforest': '#00ff00', 'miasma': '#80ff00', 'tokyo-night': '#ff4060',
            'hackerman': '#00ff00', 'retro-82': '#ff7900', 'last-horizon': '#ff0040',
            'ethereal': '#6000ff', 'lupine': '#0000ff', 'lumon': '#00bfff',
            'matte-black': '#ff7900', 'gruvbox': '#00ff00', 'ristretto': '#ff4000',
            'catppuccin-latte': '#0040ff', 'flexoki-light': '#0040ff',
            'jade-horse': '#00ff00', 'starship': '#ff7900',
        }
        self.assertEqual(set(expected) | {'white', 'vantablack'}, set(THEMES))
        for theme, target in expected.items():
            with self.subTest(theme=theme):
                color = led_color(theme)
                self.assertEqual(color, tuple(c // 4 for c in rgb(target)))
                if theme not in ('tokyo-night', 'solitude'):
                    self.assertEqual(min(color), 0, 'No white component in colored LEDs')
                self.assertLessEqual(max(color), 63)
                for version in range(1, PROTOCOL_VERSION + 1):
                    a, b = host.packets(theme, True, 99, version=version)
                    self.assertEqual(a[6:9], bytes(color))
                    self.assertEqual(a[5], 1, 'Lighting must not disable motion')
                    self.assertEqual(a[9:] + b[5:], bytes(native_palette(theme)))
                self.assertEqual(theme_palette(theme)[7], rgb(load_colors(theme)['accent']))
        for theme in ('white', 'vantablack'):
            self.assertEqual(led_color(theme), tuple(c // 4 for c in rgb(load_colors(theme)['accent'])))
        self.assertEqual(led_color('future-stock-theme', {'accent': '#123456'}), (4, 13, 21))

    def test_global_led_dimming_does_not_compound_or_change_display(self):
        for theme in THEMES:
            for version in range(1, PROTOCOL_VERSION + 1):
                first, second = host.packets(theme, True, 99, version=version)
                for _ in range(3):
                    self.assertEqual(host.packets(theme, True, 99, version=version), (first, second))
                self.assertLessEqual(max(first[6:9]), 63)
                self.assertEqual(first[9:] + second[5:], bytes(native_palette(theme)))
        self.assertEqual(led_color('tokyo-night'), (63, 16, 24))
        self.assertEqual(led_color('ristretto'), (63, 16, 0))
        self.assertEqual(led_color('solitude'), (63, 63, 63))

    def test_hackerman_runtime_actually_advances_pixels(self):
        self.h.choose('hackerman', animated=True)
        for _ in range(260):
            self.tick(1000)
        before = self.h.image()
        for _ in range(260):
            self.tick(1000 + FRAME_MS)
        after = self.h.image()
        self.assertNotEqual(before, after)
        self.assertEqual(after, expected_frame('hackerman', 1))

    def test_earlier_pixel_firmware_keeps_working_without_legacy_fallback(self):
        class EarlierDevice:
            def __init__(self, version, count):
                self.version = version
                self.count = count
                self.writes = []
            def write(self, data):
                self.writes.append(data)
                payload = bytearray(data[1:])
                if payload[:2] == bytes([2, 0xE2]):
                    payload[2:6] = b'PX12'
                    payload[6], payload[8] = self.version, self.count
                elif payload[0] == 3:
                    payload[2] |= 0x80
                self.reply = bytes(payload)
            def read(self, size, timeout):
                return self.reply
            def close(self):
                pass
        for version, count in ((1, 12), (2, 14), (3, 16), (4, 18), (5, 22)):
            device = EarlierDevice(version, count)
            with patch.object(host, 'open_device', return_value=device):
                self.assertEqual(host.try_apply('ristretto'), 0)
            writes = [data[1:] for data in device.writes if data[1] == 3]
            self.assertEqual(len(writes), 2)
            self.assertEqual(writes[0][1], 0xE2)
            self.assertEqual(writes[0][6:9], bytes.fromhex('3f1000'))
            for theme in THEMES:
                a, _ = host.packets(theme, False, 4, version=version)
                self.assertLess(a[3], count)
                self.assertEqual(a[3], scene_id(theme, version))
            self.assertEqual(host.packets('jade-horse', False, 4, version=version)[0][3], 14 if version >= 3 else 2)
            self.assertEqual(host.packets('retro-82', False, 4, version=version)[0][3], 15 if version >= 3 else 5)
            expected_slots = {'gruvbox': 9, 'solitude': 16 if version >= 4 else 0,
                              'catppuccin': 17 if version >= 4 else 0, 'nord': 18 if version >= 5 else 0,
                              'starship': 19 if version >= 5 else 0, 'miasma': 20 if version >= 5 else 3,
                              'catppuccin-latte': 21 if version >= 5 else 11,
                              'rose-pine': 0, 'ethereal': 0, 'lupine': 7}
            for theme, slot in expected_slots.items():
                self.assertEqual(host.packets(theme, False, 4, version=version)[0][3], slot)
        device.reply = bytes([2, 0xE2]) + b'PX12' + bytes([99, 0, 14]) + bytes(23)
        with patch.object(host, 'request', return_value=device.reply):
            with self.assertRaises(RuntimeError):
                host.probe(device)

    def test_exported_gifs_include_the_title_animations(self):
        from PIL import Image, ImageSequence
        import bake_pixels
        with tempfile.TemporaryDirectory(prefix='elora-gifs-') as directory:
            with patch.object(bake_pixels, 'THEMES', {'hackerman': 'matrix', 'lumon': 'lumon', 'vantablack': 'black'}):
                bake_pixels.preview(Path(directory))
            with Image.open(Path(directory) / 'hackerman.gif') as gif:
                self.assertEqual(gif.size, (405, 720))
                self.assertEqual(gif.n_frames, FRAMES)
                first = gif.convert('RGB').tobytes()
                gif.seek(1)
                self.assertNotEqual(first, gif.convert('RGB').tobytes())
                self.assertEqual(gif.info['duration'], FRAME_MS)
            with Image.open(Path(directory) / 'all-themes.gif') as gif:
                self.assertEqual(gif.n_frames, FRAMES)
            for theme in ('lumon', 'vantablack'):
                with Image.open(Path(directory) / f'{theme}.gif') as gif:
                    self.assertGreater(gif.n_frames, 1)
                    self.assertEqual(sum(f.info['duration'] for f in ImageSequence.Iterator(gif)), FRAMES * FRAME_MS)
                    if theme == 'vantablack':
                        for frame in ImageSequence.Iterator(gif):
                            colors = frame.convert('RGB').getcolors(maxcolors=2)
                            self.assertIsNotNone(colors)
                            self.assertLessEqual({color for _, color in colors}, {(0, 0, 0), (255, 255, 255)})


if __name__ == '__main__':
    unittest.main()
