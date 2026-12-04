# Shared pixel-scene candidate (PX12 version 5)

This is a separate shared-pixel keymap, not an update to the legacy E1 renderer.
The current candidate is **PX12 v5 with 22 scenes**; keep its two halves paired.
The host supports PX12 v1 through v5 while retaining a separate E1 fallback. The
player bounds drawing and transfer work to one physical row per QMK loop, but
native tests and a successful animation report do not constitute quantitative
input-latency certification on every board/setup.

## Artwork and storage

Twenty-two original 68×86, 16-role pixel illustrations are scaled 2× to the 135×172
playfield (the last source column is clipped by one physical pixel). Twenty have
60 frames at a target 140 ms interval, a nominal 8.4-second loop. The two
text-only scenes store **one frame each** and intentionally remain still. Pixel art is
drawn offline using Pillow, never calculated on the RP2040.

| Shared animation | Themes | Asset bytes |
| --- | --- | ---: |
| Aurora, stars, mountains | Ethereal, Rose Pine | 33,953 |
| Black Moon and orbital rings | Nord | 22,549 |
| Starbase liftoff | Starship | 44,034 |
| Totoro and soot sprites | Catppuccin | 34,372 |
| Totoro (light) | Catppuccin Latte | 32,012 |
| Summit climber | Solitude | 88,881 |
| Great Wave and Mt. Fuji | Kanagawa | 99,275 |
| Breathing/blinking panda, bamboo | Osaka Jade | 49,189 |
| Galloping horse | Jade Horse | 58,874 |
| Swaying trees and falling leaves | Everforest | 45,799 |
| Marsh lantern and mist | Miasma | 71,354 |
| Rainy neon street, passing car | Tokyo Night | 36,055 |
| Faster digital rain and changing glyphs | Hackerman | 34,763 |
| Spinning vinyl turntable | Retro-82 | 62,892 |
| Looking/blinking eye | Last Horizon | 24,301 |
| Moth and moon | Lupine | 19,617 |
| Amber ship at sea | Matte Black | 49,405 |
| Wildflower basket | Gruvbox | 30,217 |
| Steaming coffee mug, crema | Ristretto | 22,736 |
| Sun and drifting clouds | Flexoki Light, White | 19,264 |
| LUMON text only | Lumon | 343 |
| White BLACK text on pure black | Vantablack | 298 |
| **Total** | **24 supported names** | **880,183** |

The theme-specific preview artwork uses indexed frame strips in `tools/pixel_frames/`,
with one 68×86 frame after another in vertical order. Their pixel indices follow
the same live theme palette as the drawn scenes.

Flexoki Light and White share the cloud/sun artwork with their own theme
palettes. Ethereal and Rose Pine share aurora.

The installed stock collection changed during this work: it now has **23 valid
`colors.toml` palettes**, including Jade Horse and Starship. Osaka Jade's stock
directory contains only leftover backgrounds; its former stock palette is kept
in `host/legacy_themes/osaka-jade.toml` for the still-active legacy theme.
Counting directories alone overstates installed palettes. Unknown future stock
themes automatically share the aurora scene with their own palette, requiring
no flash just to acquire correct colors.

Each scene stores deduplicated logical scanlines. A byte holds both a 1–16 pixel
run length and a 0–15 palette role. The frame table references those rows; the
same geometry serves every theme in the group without duplicate RGB images.
The actual linked firmware footprint and flash reserve are recorded in
`build/pixel-candidate/build-info.json`. **UF2 file size is not flash usage**:
UF2 includes transport headers and is roughly twice its payload size.

## Color accuracy

`host/pixel_themes.py` reads stock TOML directly using `tomllib`. Named roles
background, foreground, accent, cyan, green, warm/orange, yellow and magenta use
the stock RGB tokens without hue remapping. Derived shadow/highlight roles mix
in linear light. The scene uses 16 live RGB565 palette entries, not a hardcoded
Ristretto/Osaka palette. RGB565 necessarily reduces screen channel precision.

**Bold lighting:** exact pastel accents looked washed out on the
keyboard, and Everforest's teal looked blue. `LED_OVERRIDES` in
`host/pixel_themes.py` now assigns bold targets to all 22 chromatic themes,
deliberately favoring their color family rather than screen matching. Tokyo
Night subsequently changed from blue to warm coral-pink `#ff4060`, interpreting
the requested pink/yellow blend as one warm pink LED color.
Everforest, Osaka Jade, Jade Horse, Hackerman and Gruvbox use pure green with no
blue component. Neutral themes retain their stock accents; unknown future stock
themes retain their accents until explicitly mapped. Ristretto uses redder orange
`#ff4000`: its earlier `#ff7900` still looked too yellow on the physical LEDs.
The legacy host also consumes these overrides for its primary accent.

**Global PX12 LED brightness is now 25%:** `LED_BRIGHTNESS_PERCENT = 25` scales
every channel once from its original target, including neutral and future stock
themes. This is additional to existing Vial brightness, which is not changed.
Repeated syncs do not keep halving the output. Values below are the **base
targets before dimming**; e.g. Ristretto sends `#3f1000`, Everforest `#003f00`,
Tokyo Night `#3f1018`, and Solitude `#3f3f3f`. This does not dim the TFT or change
animation approval. The prior 50% channel scale did not change QMK's Vial brightness
setting; this more substantial host-side scale is intended to make the reduction
obvious while preserving that setting.
The old E1 HSV path is unchanged by this PX12 brightness scale.

### Theme lighting

The table shows base LED targets before the current 25% PX12 host-side brightness
scale. The README highlights representative values after dimming.

| LED target | Themes |
| --- | --- |
| Green `#00ff00` | Everforest, Osaka Jade, Jade Horse, Hackerman, Gruvbox |
| Yellow-green `#80ff00` | Miasma |
| Blue `#0040ff` | Catppuccin, Catppuccin Latte, Flexoki Light |
| Warm coral-pink `#ff4060` | Tokyo Night |
| Blue `#0080ff` | Nord |
| White `#ffffff` | Solitude (appears gray at the global dim level) |
| Deep blue `#0000ff` | Lupine |
| Violet `#6000ff` | Ethereal |
| Cyan `#00ffff` | Rose Pine |
| Sky blue `#00bfff` | Lumon |
| Yellow `#ffff00` | Kanagawa |
| Orange `#ff7900` | Retro-82, Matte Black, Starship |
| Redder orange `#ff4000` | Ristretto |
| Hot pink `#ff0040` | Last Horizon |
| Neutral `#8d8d8d` / `#6e6e6e` | Vantablack / White |

This change is host-only: no UF2 rebuild or reflash. PX12 artwork keeps the
original theme palette, including Vantablack's pure black/white display roles.
Vial's uniform brightness is preserved; there is no PX12 HSV round-trip or CIE
brightness curve. Colors are applied on **both halves**, not
only the USB half. The RGB setting is not written into EEPROM. Screen/LED
hardware spectra and calibration can still make identical RGB values look
different; the digital pipeline cannot guarantee a perceptual match.

The old firmware's missing Osaka palette triggered silent fallback colors;
its fixed RGB565 artwork could not follow live palette changes, and RGB
brightness was forcibly clamped. Removing color syncing would save negligible
space. Sharing indexed geometry while transmitting a 32-byte palette is both
smaller and more accurate. The legacy host now also recognizes the former
Osaka palette instead of silently choosing defaults.

## Bounded input-first player

- One candidate **physical row per housekeeping call**, including Caps updates.
- At most 68 RLE tokens decoded and 135 RGB565 pixels/270 pixel-data bytes sent
  per call. SPI commands add a small amount of protocol overhead.
- Unchanged rows are skipped; the second physical copy can reuse decoded pixels.
- No full-frame flush, procedural artwork, second framebuffer or catch-up burst.
- Failed sends retry the same row; theme changes cancel stale work immediately.
- The centered up arrow below the artwork is outlined in white with Caps Lock
  off and solid white with Caps Lock on. It is repainted only on state/theme
  changes.
- Millisecond-resolution maximum display-task duration and housekeeping-loop
  gaps are exposed by `--status` **when USB is on the display half**. The loop
  gap includes other QMK work; this is not an isolated matrix-scan benchmark.

## Protocol and compatibility

PX12 uses VIA value **0xE2**, separate from legacy **0xE1**. The host first sends
a read-only capability query, requiring `PX12` and a supported revision/count
pair (v1/12, v2/14, v3/16, v4/18 or v5/22). Old E1 firmware is never sent pixel activation packets.
Unknown pixel revisions are rejected explicitly, never silently sent E1 updates.
`host/apply_theme.py` dispatches to PX12 only after this probe; otherwise its
legacy behavior/guard is preserved. The v1 adapter retains valid old scene IDs:
forest uses the old fox slot, eye the old sunset slot, and LUMON/BLACK the old
corridor until version 2 is flashed. The Great Wave and ship replace the koi and
corridor artwork at the same scene IDs in the later v2 build. Version 3 appends
two slots for Jade Horse and Retro-82; v1 and v2 still use their original panda
and digital-rain slots. Version 4 replaces the campfire with the flower basket
and adds mountaineer and Totoro slots. Earlier builds keep the campfire for
Gruvbox and aurora for Solitude and Catppuccin. Version 5 appends four slots
for Nord, Starship, Miasma and Catppuccin Latte; older builds retain the aurora,
forest and cloud scenes for these themes. Use the updated host with v5.

The palette is sent in two acknowledged reports with matching scene/sequence
IDs; only the second report commits the complete palette, dimmed LED target and
animation flag. The shared split scene is 40 bytes and the new keymap sets
`RPC_M2S_BUFFER_SIZE=48`. **Both halves must use this new build together.**
Do not mix PX12 and legacy halves. Palette changes are atomic at commit, rather
than displaying half an old and half a new palette.

## Build, files and validation

The isolated userspace keymap `omarchy_pixel` links to `firmware/pixel_keymap/`.
Common Vial layout/config/LED wiring are reused; legacy keymap sources and UF2s
are retained. Flash both halves as a matched set; do not mix protocols. Left first,
then right, with USB connected to the half being flashed and double-tap RESET per
the keyboard's bootloader documentation. Back up and re-import your Vial layout
afterward if the firmware update resets EEPROM.

```bash
PROJECT_DIR="$(pwd)"
python3 tools/bake_pixels.py --preview build/pixel-candidate/previews
python3 tools/bake_pixels.py --check
python3 -m unittest discover -s tests

cd "$QMK_USERSPACE"
qmk compile -kb splitkb/halcyon/elora/rev2 -km omarchy_pixel -e HLC_TFT_DISPLAY=1 -e TARGET=elora_pixel_display
qmk compile -kb splitkb/halcyon/elora/rev2 -km omarchy_pixel -e HLC_ENCODER_REV2=1 -e TARGET=elora_pixel_encoder_rev2
cp -v elora_pixel_display.uf2 elora_pixel_encoder_rev2.uf2 "$PROJECT_DIR/build/pixel-candidate/"
```

Previews: **`build/pixel-candidate/previews/all-themes.gif` is animated**;
`all-themes.png` is a static first-frame contact sheet. Per-theme GIFs are also
animated except the two requested text scenes. `hackerman-motion.png`,
`everforest-motion.png` and `last-horizon-motion.png` show distinct frame poses.
Native tests exercise every decoded artwork row, every theme palette, both
mocked master roles, all-scene playback bounds, static preview, Caps/recovery,
failed sends, time wrap, malformed packets, atomic palette commit, exact LED
values/brightness, v1 compatibility, real frame-to-frame player advancement and
saved GIF motion. They **cannot** establish actual
RP2040 input latency or physical color appearance.

## Safe activation

Version 1 artifacts are preserved separately in `build/pixel-v1-rollback/`.
Flash both halves with the same revision.

New installs should copy `host/pixel_settings.example.json` to
`host/pixel_settings.json`; the example starts in static-preview mode. Animation
approval is version-scoped and should be enabled only after each firmware version
is tested on the target keyboard. To enable PX12 v5 after testing, set
`animations_enabled` to `true` and include `5` in `approved_protocol_versions`.

```bash
python3 host/apply_theme.py
python3 host/apply_pixel_theme.py --test starship
python3 host/apply_pixel_theme.py --status
```

The test lasts 60 seconds and automatically restores a still preview. Use the
current theme slug, check rapid typing/releases/Caps and switch USB to exercise
both halves. Keep a still-preview recovery available:

```bash
python3 host/apply_pixel_theme.py --still
```

After explicit approval following v5 hardware validation, add `5` to
`approved_protocol_versions`, keep `animations_enabled: true`, and reapply the
current theme. To recover, set the flag to `false` or remove the affected version
from the approval list before reapplying, so hooks cannot reactivate motion.
`--still` is an immediate temporary recovery; normal hooks otherwise follow the
saved approvals. Do not silently approve a future revision merely to make it move.
