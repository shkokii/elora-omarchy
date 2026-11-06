#!/usr/bin/env python3
"""PX12 theme sync. Refuses old firmware; --test runs a timed animation trial.

Normal hooks animate only explicitly approved firmware versions. Other versions
show a still preview. Does not change the desktop theme.
"""
import argparse
import json
import signal
import struct
import time
from pathlib import Path

from pixel_themes import (STOCK_THEMES, SCENES, LEGACY_SCENES, THEMES, PROTOCOL_VERSION,
                          load_colors, theme_palette, led_color, scene_id, rgb565)

MAGIC = 0xE2
SETTINGS = Path(__file__).with_name('pixel_settings.json')


def current_theme():
    return (Path.home() / '.local/state/omarchy/current/theme.name').read_text().strip()


def request(device, payload, expected):
    device.write(b'\0' + payload.ljust(32, b'\0'))
    for _ in range(4):
        reply = bytes(device.read(32, timeout=250))
        if reply.startswith(expected):
            return reply
        if not reply:
            break
    return None


def probe(device):
    reply = request(device, bytes([2, MAGIC]), bytes([2, MAGIC]) + b'PX12')
    if reply is None or len(reply) < 24:
        return None
    supported = {1: len(LEGACY_SCENES), PROTOCOL_VERSION: len(SCENES)}
    if supported.get(reply[6]) != reply[8]:
        raise RuntimeError('Unsupported pixel firmware revision; refusing legacy fallback or scene update')
    return {'version': reply[6], 'scene_count': reply[8],
            'display_half': bool(reply[7]), 'seen': bool(reply[9]), 'asset': reply[10],
            'animated': bool(reply[11]), 'scene_bytes': reply[12],
            'max_display_ms': int.from_bytes(reply[16:20], 'little'),
            'max_loop_gap_ms': int.from_bytes(reply[20:24], 'little')}


def open_device():
    import hid
    info = next((d for d in hid.enumerate() if d.get('vendor_id') == 0x8D1D
                 and d.get('product_id') == 0xA392 and d.get('usage_page') == 0xFF60), None)
    return hid.Device(path=info['path']) if info else None


def packets(theme, animated, sequence, version=PROTOCOL_VERSION):
    colors = load_colors(theme)
    pal = theme_palette(theme, colors)
    asset = scene_id(theme, version)
    accent = led_color(theme, colors)
    native = b''.join(struct.pack('>H', rgb565(c)) for c in pal)
    first = bytes([3, MAGIC, 1, asset, sequence, int(animated), *accent]) + native[:16]
    second = bytes([3, MAGIC, 2, asset, sequence]) + native[16:]
    return first, second


def apply_on(device, theme, animated, status=None):
    status = probe(device) if status is None else status
    if status is None:
        raise RuntimeError('PX12 firmware not detected; no update sent')
    sequence = time.time_ns() & 255
    first, second = packets(theme, animated, sequence, status['version'])
    for payload, ack in ((first, 0x81), (second, 0x82)):
        if request(device, payload, bytes([3, MAGIC, ack, payload[3], sequence])) is None:
            raise RuntimeError('Pixel palette transaction was not acknowledged; no activation assumed')
    names = LEGACY_SCENES if status['version'] == 1 else SCENES
    print(f'PX12 v{status["version"]} {theme}: {names[first[3]]}, '
          f'{"animated" if animated else "static preview"}, LED=#{bytes(led_color(theme)).hex()}')


def enabled(version):
    settings = json.loads(SETTINGS.read_text())
    approved = settings.get('approved_protocol_versions', [])
    return (settings.get('animations_enabled') is True and isinstance(approved, list)
            and any(type(item) is int and item == version for item in approved))


def restore_preview(theme):
    # Reopen after a trial in case USB was moved to the other half.
    device = open_device()
    if device is None:
        raise RuntimeError('Elora disconnected; reapply a still preview after reconnecting')
    try:
        if probe(device) is None:
            raise RuntimeError('PX12 not detected during recovery; no update sent')
        apply_on(device, theme, False)
    finally:
        device.close()


def try_apply(theme):
    """CLI dispatcher: None means use the legacy host, not new pixel packets."""
    if not theme or (not (STOCK_THEMES / theme / 'colors.toml').is_file() and theme != 'osaka-jade'):
        return None
    device = open_device()
    if device is None:
        return None
    try:
        status = probe(device)
        if status is None:
            return None
        apply_on(device, theme, enabled(status['version']), status)
        return 0
    finally:
        device.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('theme', nargs='?', default='')
    parser.add_argument('--test', action='store_true')
    parser.add_argument('--seconds', type=int, default=60)
    parser.add_argument('--status', action='store_true')
    parser.add_argument('--still', action='store_true', help='Force a still preview for immediate recovery')
    args = parser.parse_args()
    theme = args.theme or current_theme()
    if not 1 <= args.seconds <= 300:
        parser.error('--seconds must be between 1 and 300')
    # Validate stock palette before touching HID. Custom themes are never sent.
    load_colors(theme)
    device = open_device()
    if device is None:
        raise SystemExit('Elora not detected')
    try:
        status = probe(device)
        if status is None:
            raise SystemExit('PX12 firmware not detected; no scene/color update sent')
        if args.status:
            print(json.dumps(status, indent=2))
            return
        if not args.test:
            apply_on(device, theme, False if args.still else enabled(status['version']), status)
            return
        def stop(signum, frame):
            raise SystemExit(f'Test interrupted by signal {signum}')
        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        try:
            apply_on(device, theme, True)
            print(f'PIXEL TEST ACTIVE: {args.seconds} seconds', flush=True)
            time.sleep(args.seconds)
        finally:
            try:
                restore = current_theme()
                load_colors(restore)
            except (ValueError, FileNotFoundError):
                restore = theme
            # Always return to a still preview, even if normal activation is on.
            restore_preview(restore)
            print('Pixel test finished; static scene restored', flush=True)
    finally:
        device.close()


if __name__ == '__main__':
    main()
