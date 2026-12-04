"""Shared pixel-scene IDs and semantic palettes. No hardware access."""
from pathlib import Path
import re
import tomllib

STOCK_THEMES = Path('/usr/share/omarchy/themes')
PROTOCOL_VERSION = 6
V2_SCENES = ('aurora', 'great_wave', 'panda', 'forest', 'city', 'matrix', 'eye', 'moth',
             'ship', 'campfire', 'coffee', 'clouds', 'lumon', 'black')
V3_SCENES = V2_SCENES + ('jade_horse', 'vinyl')
V4_SCENES = tuple('flower_basket' if name == 'campfire' else name for name in V3_SCENES) + (
    'mountaineer', 'totoro')
V5_SCENES = V4_SCENES + ('black_moon', 'liftoff', 'marsh_lantern', 'totoro_light')
SCENES = tuple('blossom_branch' if name == 'moth' else name for name in V5_SCENES) + (
    'botanical_dawn', 'nebula_rift')
STATIC_SCENES = frozenset({'lumon', 'black'})
LEGACY_SCENES = ('aurora', 'koi', 'panda', 'fox', 'city', 'matrix', 'sunset', 'moth',
                 'corridor', 'campfire', 'coffee', 'clouds')
SCENES_BY_VERSION = {1: LEGACY_SCENES, 2: V2_SCENES, 3: V3_SCENES, 4: V4_SCENES, 5: V5_SCENES,
                     PROTOCOL_VERSION: SCENES}
V5_FALLBACKS = {'blossom_branch': 'moth', 'botanical_dawn': 'aurora', 'nebula_rift': 'aurora'}
V4_FALLBACKS = {'black_moon': 'aurora', 'liftoff': 'aurora', 'marsh_lantern': 'forest',
                'totoro_light': 'clouds'}
V3_FALLBACKS = {'flower_basket': 'campfire', 'mountaineer': 'aurora', 'totoro': 'aurora'}
V2_FALLBACKS = {'jade_horse': 'panda', 'vinyl': 'matrix'}
LEGACY_ALIASES = {'forest': 'fox', 'eye': 'sunset', 'lumon': 'corridor', 'black': 'corridor',
                  'great_wave': 'koi', 'ship': 'corridor'}
# Deliberately bold LED targets, not screen-color matches. Pastel/teal accents
# washed out or appeared blue on this keyboard. Favor the theme's color family
# with no white component except Tokyo Night's requested warm pink blend;
# leave neutral themes and unknown stock themes' hue alone.
# These overrides never recolor the PX12 display palette.
LED_BRIGHTNESS_PERCENT = 25  # Global LED scale; preserve the configured Vial setting.
LED_OVERRIDES = {
    'nord': '#0080ff', 'catppuccin': '#0040ff', 'rose-pine': '#00ffff',
    'solitude': '#ffffff', 'kanagawa': '#ffff00', 'osaka-jade': '#00ff00',
    'everforest': '#00ff00', 'miasma': '#80ff00', 'tokyo-night': '#ff4060',
    'hackerman': '#00ff00', 'retro-82': '#ff7900', 'last-horizon': '#ff0040',
    'ethereal': '#6000ff', 'lupine': '#0000ff', 'lumon': '#00bfff',
    'matte-black': '#ff7900', 'gruvbox': '#00ff00', 'ristretto': '#ff4000',
    'catppuccin-latte': '#0040ff', 'flexoki-light': '#0040ff',
    'jade-horse': '#00ff00', 'starship': '#ff7900',
}
THEMES = {
    'nord': 'black_moon', 'catppuccin': 'totoro', 'rose-pine': 'botanical_dawn', 'solitude': 'mountaineer',
    'kanagawa': 'great_wave', 'osaka-jade': 'panda', 'everforest': 'forest', 'miasma': 'marsh_lantern',
    'tokyo-night': 'city', 'hackerman': 'matrix', 'retro-82': 'vinyl',
    'last-horizon': 'eye', 'ethereal': 'nebula_rift', 'lupine': 'blossom_branch',
    'lumon': 'lumon', 'matte-black': 'ship', 'vantablack': 'black',
    'gruvbox': 'flower_basket', 'ristretto': 'coffee', 'catppuccin-latte': 'totoro_light',
    'flexoki-light': 'clouds', 'white': 'clouds',
    'jade-horse': 'jade_horse', 'starship': 'liftoff',
}
ROLES = ('background', 'outline', 'far', 'surface', 'foreground', 'highlight',
         'accent_shadow', 'accent', 'accent_light', 'cyan', 'green', 'warm',
         'yellow', 'magenta', 'ivory', 'deep')


def rgb(value):
    if not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
        raise ValueError(f'Expected #RRGGBB, got {value!r}')
    return tuple(bytes.fromhex(value[1:]))


def mix(a, b, amount):
    # Linear-light mixing, used only for derived shading roles. The named theme
    # tokens themselves remain exact; no hue remapping or minimum brightness.
    def linear(c):
        c /= 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    def encode(c):
        return round(255 * (12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055))
    return tuple(encode(linear(x) * (1 - amount) + linear(y) * amount) for x, y in zip(a, b))


def load_colors(theme, root=STOCK_THEMES):
    # Deliberately read stock files directly, never a user override directory.
    path = root / theme / 'colors.toml'
    if Path(theme).name != theme:
        raise ValueError(f'Not an installed stock theme: {theme!r}')
    if not path.is_file() and theme == 'osaka-jade' and root == STOCK_THEMES:
        path = Path(__file__).parent / 'legacy_themes/osaka-jade.toml'
    if not path.is_file():
        raise ValueError(f'Not an installed stock theme: {theme!r}')
    with path.open('rb') as stream:
        return tomllib.load(stream)


def palette(colors):
    def pick(*names, fallback):
        return rgb(next((colors[n] for n in names if n in colors), fallback))
    bg = pick('background', fallback='#171717')
    fg = pick('foreground', fallback='#eeeeee')
    accent = pick('accent', 'blue', fallback='#888888')
    ink = fg if colors.get('mode') == 'light' else mix(bg, (0, 0, 0), .65)
    return [bg, ink, mix(bg, fg, .06), mix(bg, fg, .18), fg,
            mix(fg, (255, 255, 255), .35), mix(bg, accent, .38), accent,
            mix(accent, fg, .35), pick('cyan', 'accent', fallback='#888888'),
            pick('green', 'accent', fallback='#888888'),
            pick('orange', 'red', 'accent', fallback='#888888'),
            pick('yellow', 'accent', fallback='#888888'),
            pick('magenta', 'accent', fallback='#888888'),
            mix(fg, (255, 255, 255), .72), mix(bg, (0, 0, 0), .85)]


def rgb565(color):
    r, g, b = color
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def theme_palette(theme, colors=None):
    pal = palette(load_colors(theme) if colors is None else colors)
    if theme == 'vantablack':
        # Explicit user request: pure white BLACK text on a pure black screen.
        # This changes only display roles; LED accent remains the stock token.
        pal[0], pal[4] = (0, 0, 0), (255, 255, 255)
    return pal


def led_color(theme, colors=None):
    colors = load_colors(theme) if colors is None else colors
    target = rgb(LED_OVERRIDES.get(theme, colors['accent']))
    # Scale the original target once on each sync, never the last sent color.
    # Uniform channel scaling keeps the chosen hue (apart from 8-bit rounding).
    return tuple(channel * LED_BRIGHTNESS_PERCENT // 100 for channel in target)


def scene_id(theme, version=PROTOCOL_VERSION):
    scenes = SCENES_BY_VERSION.get(version)
    if scenes is None:
        raise ValueError(f'Unsupported pixel protocol version: {version}')
    name = THEMES.get(theme, 'aurora')
    if version <= 5:
        name = V5_FALLBACKS.get(name, name)
    if version <= 4:
        name = V4_FALLBACKS.get(name, name)
    if version <= 3:
        name = V3_FALLBACKS.get(name, name)
    if version <= 2:
        name = V2_FALLBACKS.get(name, name)
    if version == 1:
        name = LEGACY_ALIASES.get(name, name)
    return scenes.index(name)
