# Shared pixel-scene candidate (PX12 version 6)

This is a separate shared-pixel keymap, not an update to the legacy E1 renderer.
The current candidate is **PX12 v6 with 24 scenes**; keep its two halves paired.
The host supports PX12 v1 through v6 while retaining a separate E1 fallback. The
player bounds drawing and transfer work to one physical row per QMK loop, but
native tests and a successful animation report do not constitute quantitative
input-latency certification on every board/setup.

## Artwork and storage

Twenty-four 68×120, 16-role pixel illustrations are scaled 2× to fill the
135×240 TFT (the last source column is clipped by one physical pixel). Twenty-two have
60 frames at a target 140 ms interval, a nominal 8.4-second loop. The two
text-only scenes are centered on the full canvas and store **one frame each**.
Pixel art is drawn offline using Pillow.

| Shared animation | Themes | Asset bytes |
| --- | --- | ---: |
| Aurora, stars, mountains | Fallback for future stock themes | 38,221 |
| Botanical dawn | Rose Pine | 93,634 |
| Cosmic nebula rift | Ethereal | 140,578 |
| Black Moon and orbital rings | Nord | 26,923 |
| Starbase liftoff | Starship | 50,121 |
| Totoro and soot sprites | Catppuccin | 38,553 |
| Totoro (light) | Catppuccin Latte | 36,193 |
| Summit climber | Solitude | 93,566 |
| Great Wave and Mt. Fuji | Kanagawa | 106,374 |
| Breathing/blinking panda, bamboo | Osaka Jade | 53,628 |
| Galloping horse | Jade Horse | 63,142 |
| Swaying trees and falling leaves | Everforest | 50,282 |
| Marsh lantern and mist | Miasma | 75,678 |
| Rainy neon street, passing car | Tokyo Night | 40,286 |
| Faster digital rain and changing glyphs | Hackerman | 22,893 |
| Spinning vinyl turntable | Retro-82 | 67,094 |
| Looking/blinking eye | Last Horizon | 28,381 |
| Blossom branch | Lupine | 63,518 |
| Amber ship at sea | Matte Black | 55,193 |
| Wildflower basket | Gruvbox | 34,468 |
| Steaming coffee mug, crema | Ristretto | 27,015 |
| Sun and drifting clouds | Flexoki Light, White | 23,532 |
| LUMON text only | Lumon | 411 |
| White BLACK text on pure black | Vantablack | 366 |
| **Total** | **24 supported names** | **1,230,050** |

The indexed frame strips in `tools/pixel_frames/` store either the original
68×86 compositions or full-screen 68×120 artwork. The shorter scenes get
scene-specific background extensions at bake time from
`tools/pixel_frames/backdrops.py`, keeping their subjects at the original scale.
Digital rain and the text scenes are drawn directly on the full canvas. All
artwork uses the same live theme palette.

Flexoki Light and White share the cloud/sun artwork with their own theme
palettes.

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

The host sends theme LEDs at **25% of the base RGB target**. The PX12 firmware
uses a quarter of that output and applies the Vial brightness setting. On a theme
change, a 1.5-second ripple reveals the new color from the split toward the
outer edges, leaving each LED at its dimmed solid color. Resending the same
theme or changing display playback does not restart the effect. This applies
to the keyboard LEDs; the TFT palette and legacy E1 lighting are unaffected.

### Theme lighting

The table shows base LED targets before dimming. The README shows representative
steady values after theme dimming, before applying the Vial brightness setting.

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

PX12 artwork keeps the original theme palette, including Vantablack's pure
black/white display roles. The ripple scales each RGB channel
uniformly, preserving the selected color. The RGB setting is not written into
EEPROM. Screen/LED hardware spectra and calibration can still make identical
RGB values look different; the digital pipeline cannot guarantee a perceptual
match.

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
- Caps Lock off leaves the entire display to the artwork. Caps Lock on dims
  the scene to one-quarter intensity and draws a centered white **⇧**. The
  animation continues under the overlay. Toggling Caps Lock repaints the
  current frame row by row without restarting the animation.
- Millisecond-resolution maximum display-task duration and housekeeping-loop
  gaps are exposed by `--status` **when USB is on the display half**. The loop
  gap includes other QMK work; this is not an isolated matrix-scan benchmark.

## Protocol and compatibility

PX12 uses VIA value **0xE2**, separate from legacy **0xE1**. The host first sends
a read-only capability query, requiring `PX12` and a supported revision/count
pair (v1/12, v2/14, v3/16, v4/18, v5/22 or v6/24). Old E1 firmware is never sent pixel activation packets.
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
for Nord, Starship, Miasma and Catppuccin Latte. Version 6 replaces Lupine's
moth scene and adds botanical dawn and cosmic nebula. Older builds still map
Lupine to the moth and Rose Pine and Ethereal to aurora.

The palette is sent in two acknowledged reports with matching scene/sequence
IDs; only the second report commits the complete palette, dimmed LED target and
animation flag. The shared split scene is 40 bytes and the keymap sets
`RPC_M2S_BUFFER_SIZE=48`. Keep the PX12 revision matched across halves.
Palette changes are atomic at commit.

## Build, files and validation

The isolated userspace keymap `omarchy_pixel` links to `firmware/pixel_keymap/`.
Common Vial layout/config/LED wiring are reused; legacy keymap sources and UF2s
are retained. Flash the matched v6 set left first, then right. Connect USB to
the half being flashed and double-tap RESET.
Back up and re-import your Vial layout if flashing resets EEPROM.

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
is tested on the target keyboard. To enable PX12 v6 after testing, set
`animations_enabled` to `true` and include `6` in `approved_protocol_versions`.

```bash
python3 host/apply_theme.py
python3 host/apply_pixel_theme.py --test ethereal
python3 host/apply_pixel_theme.py --status
```

The test lasts 60 seconds and automatically restores a still preview. Use the
current theme slug, check rapid typing/releases/Caps and switch USB to exercise
both halves. Keep a still-preview recovery available:

```bash
python3 host/apply_pixel_theme.py --still
```

After explicit approval following v6 hardware validation, add `6` to
`approved_protocol_versions`, keep `animations_enabled: true`, and reapply the
current theme. To recover, set the flag to `false` or remove the affected version
from the approval list before reapplying, so hooks cannot reactivate motion.
`--still` is an immediate temporary recovery; normal hooks otherwise follow the
saved approvals. Do not silently approve a future revision merely to make it move.
