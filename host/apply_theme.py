#!/usr/bin/env python3
"""Push a stock Omarchy theme to the Elora (animation + RGB).

Custom themes (not shipped in /usr/share/omarchy/themes) are ignored.
"""

from __future__ import annotations

import colorsys
import subprocess
import sys
import time
from pathlib import Path

try:
    import hid
except ImportError:
    print("python hid module missing", file=sys.stderr)
    sys.exit(1)

STOCK_THEMES = Path("/usr/share/omarchy/themes")
SPLITKB_VID = 0x8D1D
ELORA_MAGIC = 0xE1
VIA_SET_KEYBOARD_VALUE = 0x03

# Motif ids must match firmware/keymap/display.c
MOTIF = {
    "nord": 0,
    "catppuccin": 0,
    "rose-pine": 0,
    "solitude": 0,
    "kanagawa": 1,
    "osaka-jade": 11,
    "hackerman": 2,
    "retro-82": 2,
    "last-horizon": 3,
    "ethereal": 3,
    "everforest": 4,
    "lupine": 5,
    "tokyo-night": 6,
    "lumon": 7,
    "matte-black": 7,
    "vantablack": 7,
    "gruvbox": 8,
    "flexoki-light": 8,
    "ristretto": 10,
    "catppuccin-latte": 8,
    "white": 8,
    "miasma": 9,
}

# The E1 row-player reduced coffee/panda drawing to bounded row updates. Keep
# panda guarded pending a target-board typing test; never use the original heavy
# procedural firmware.
UNSAFE_MOTIFS = {11}
SAFE_MOTIF = 7


def hex_to_hsv(value: str) -> tuple[int, int, int]:
    value = value.strip().lstrip("#")
    r = int(value[0:2], 16) / 255
    g = int(value[2:4], 16) / 255
    b = int(value[4:6], 16) / 255
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return int(h * 255) & 0xFF, int(s * 255) & 0xFF, max(20, int(v * 255)) & 0xFF


def load_colors(theme: str) -> dict[str, str]:
    try:
        theme_dir = subprocess.check_output(["omarchy-theme-dir", theme], text=True).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        theme_dir = str(STOCK_THEMES / theme)
    path = Path(theme_dir) / "colors.toml"
    if not path.is_file() and theme == "osaka-jade":
        path = Path(__file__).parent / "legacy_themes/osaka-jade.toml"
    colors: dict[str, str] = {}
    if not path.is_file():
        return colors
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        val = val.strip().strip('"').strip("'")
        if " #" in val:
            val = val.split(" #", 1)[0].strip()
        colors[key.strip()] = val
    return colors


def current_theme_slug() -> str:
    path = Path.home() / ".local/state/omarchy/current/theme.name"
    if path.is_file():
        return path.read_text().strip()
    return ""


def find_device():
    candidates = [
        d for d in hid.enumerate()
        if d.get("vendor_id") == SPLITKB_VID and d.get("usage_page") == 0xFF60
    ]
    if not candidates:
        return None
    return candidates[0]


def send(payload: bytes) -> None:
    info = find_device()
    if not info:
        print("Elora not found (is it plugged in?)")
        return
    dev = hid.Device(path=info["path"])
    try:
        buf = payload.ljust(32, b"\x00")[:32]
        dev.write(b"\x00" + buf)
        time.sleep(0.05)
        try:
            dev.read(32, timeout=200)
        except Exception:
            pass
    finally:
        dev.close()


def apply(theme: str) -> int:
    if not theme:
        theme = current_theme_slug()
    if not theme:
        print("no theme name")
        return 1
    if not (STOCK_THEMES / theme).is_dir():
        print(f"custom theme '{theme}' — leaving keyboard unchanged")
        return 0
    motif = MOTIF.get(theme, 0)
    if motif in UNSAFE_MOTIFS:
        print(
            f"{theme}: animation disabled for typing safety; using lightweight grid",
            file=sys.stderr,
        )
        motif = SAFE_MOTIF
    colors = load_colors(theme)

    def pick(*keys: str, fallback: str) -> tuple[int, int, int]:
        for key in keys:
            if colors.get(key, "").startswith("#") and len(colors[key]) >= 7:
                return hex_to_hsv(colors[key])
        return hex_to_hsv(fallback)

    from pixel_themes import LED_OVERRIDES
    primary = (hex_to_hsv(LED_OVERRIDES[theme]) if theme in LED_OVERRIDES
               else pick("accent", "blue", "magenta", fallback="#f38d70"))
    secondary = pick("cyan", "green", "yellow", fallback="#85dacc")
    background = pick("background", "dark_background", fallback="#2c2525")
    warm = pick("red", "orange", "accent", fallback="#fd6883")
    yellow = pick("yellow", "orange", "accent", fallback="#f9cc6c")
    green = pick("green", "cyan", "accent", fallback="#adda78")
    magenta = pick("magenta", "accent", "blue", fallback="#a8a9eb")
    packet = bytes([
        VIA_SET_KEYBOARD_VALUE,
        ELORA_MAGIC,
        motif,
        *primary,
        *secondary,
        *background,
        *warm,
        *yellow,
        *green,
        *magenta,
    ])
    send(packet)
    print(
        f"applied stock theme {theme} motif={motif} "
        f"accent={colors.get('accent', '?')} hsv={primary}"
    )
    return 0


def main() -> int:
    theme = sys.argv[1] if len(sys.argv) > 1 else current_theme_slug()
    from apply_pixel_theme import try_apply
    result = try_apply(theme)
    if result is not None:
        return result
    return apply(theme)


if __name__ == "__main__":
    raise SystemExit(main())
