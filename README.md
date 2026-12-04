# Elora × Omarchy

**A tiny animated pixel-art display and theme-reactive RGB lighting for the splitkb Halcyon Elora rev2.** Twenty-four animated scenes adapt to Omarchy's stock palettes.

Artwork fills the portrait display. While Caps Lock is active, the scene dims
and a bold white **⇧** appears in the center.

<p align="center">
  <img src="build/pixel-candidate/previews/all-themes.gif" alt="Animated overview of Elora pixel scenes across Omarchy themes" width="900">
</p>

<p align="center"><em>Shared pixel scenes, recolored live from each stock theme.</em></p>

## Scenes in motion

| Everforest · swaying forest | Tokyo Night · neon city | Ristretto · steaming coffee |
| --- | --- | --- |
| ![Everforest scene](build/pixel-candidate/previews/everforest.gif) | ![Tokyo Night scene](build/pixel-candidate/previews/tokyo-night.gif) | ![Ristretto scene](build/pixel-candidate/previews/ristretto.gif) |

### Theme-specific animations

| Matte Black · amber ship at dark sea | Kanagawa · Great Wave & Mt. Fuji | Jade Horse · galloping jade horse | Retro-82 · spinning vinyl |
| --- | --- | --- | --- |
| ![Matte Black ship animation](build/pixel-candidate/previews/matte-black.gif) | ![Kanagawa Great Wave animation](build/pixel-candidate/previews/kanagawa.gif) | ![Jade Horse gallop animation](build/pixel-candidate/previews/jade-horse.gif) | ![Retro-82 vinyl animation](build/pixel-candidate/previews/retro-82.gif) |

| Gruvbox · wildflower basket | Solitude · summit climber | Catppuccin · Totoro & soot sprites | Catppuccin Latte · Totoro (light) |
| --- | --- | --- | --- |
| ![Gruvbox flower basket animation](build/pixel-candidate/previews/gruvbox.gif) | ![Solitude mountaineer animation](build/pixel-candidate/previews/solitude.gif) | ![Catppuccin Totoro animation](build/pixel-candidate/previews/catppuccin.gif) | ![Catppuccin Latte Totoro animation](build/pixel-candidate/previews/catppuccin-latte.gif) |

| Nord · Black Moon & orbital rings | Starship · Starbase liftoff | Miasma · marsh lantern & mist |
| --- | --- | --- |
| ![Nord Black Moon animation](build/pixel-candidate/previews/nord.gif) | ![Starship liftoff animation](build/pixel-candidate/previews/starship.gif) | ![Miasma marsh lantern animation](build/pixel-candidate/previews/miasma.gif) |

| Rose Pine · botanical dawn | Ethereal · cosmic nebula rift | Lupine · blossom branch |
| --- | --- | --- |
| ![Rose Pine botanical dawn animation](build/pixel-candidate/previews/rose-pine.gif) | ![Ethereal cosmic nebula animation](build/pixel-candidate/previews/ethereal.gif) | ![Lupine blossom branch animation](build/pixel-candidate/previews/lupine.gif) |

| Theme | LED color | Animation |
| --- | --- | --- |
| Everforest | `#000f00` | Forest |
| Tokyo Night | `#0f0406` | City |
| Ristretto | `#0f0400` | Coffee |
| Catppuccin | `#00040f` | Totoro |
| Catppuccin Latte | `#00040f` | Totoro (light) |
| Gruvbox | `#000f00` | Flower basket |
| Solitude | `#0f0f0f` | Mountaineer |
| Nord | `#00080f` | Black Moon |
| Starship | `#0f0700` | Starship liftoff |
| Miasma | `#080f00` | Marsh lantern |
| Rose Pine | `#000f0f` | Botanical dawn |
| Ethereal | `#06000f` | Cosmic nebula |
| Lupine | `#00000f` | Blossom branch |
| Matte Black | `#0f0700` | Ship at sea |
| Kanagawa | `#0f0f00` | Great Wave |
| Jade Horse | `#000f00` | Jade horse |
| Retro-82 | `#0f0700` | Vinyl turntable |

Full theme → color → animation list: [docs/pixel-scenes.md](docs/pixel-scenes.md#theme-lighting).

### Lumon and Vantablack

| Theme | Concept |
| --- | --- |
| Lumon | **The Severed Floor.** A tiny floor indicator ticks downward. Elevator doors slide open onto a long, empty corridor with the `LUMON` wordmark at its vanishing point. Hold on the corridor, then close the doors to loop. |
| Vantablack | **Light slit.** A thin white slit opens in the center of a pure black screen, revealing `BLACK` one slice at a time. Hold the word in the dark, then let the slit close back to black. |

| Lumon · The Severed Floor | Vantablack · Light Slit |
| --- | --- |
| <img src="build/pixel-candidate/previews/lumon.gif" width="180" alt="Lumon elevator doors open onto a corridor"> | <img src="build/pixel-candidate/previews/vantablack.gif" width="180" alt="A white slit opens to reveal BLACK against pure black"> |

## What it does

- Syncs the Elora display and RGB lighting when you switch a **stock** Omarchy theme.
- Leaves custom themes alone.
- Ships host hooks, previews, tests, and ready-to-flash UF2 candidates.

## AI-assisted installation

Paste a prompt into your coding agent. Repo may be private — use `gh` locally.
Never paste a GitHub token.

### 1. Install host theme sync

```text
Install https://github.com/AndrijaSkontra/elora-omarchy-customization
Read README + docs/installation.md and follow host-sync setup.
Do not flash or change Vial unless I ask.
```

### 2. Flash firmware

| Half | File |
| --- | --- |
| Left (display) | `build/pixel-candidate/elora_pixel_display.uf2` |
| Right (knob) | `build/pixel-candidate/elora_pixel_encoder_rev2.uf2` |

1. Save Vial layout.
2. USB → **left** → double-tap RESET → wait for `RPI-RP2` → copy left UF2.
3. USB → **right** → double-tap RESET → wait for `RPI-RP2` → copy right UF2.
4. Reconnect → re-import Vial layout → optional `host/apply_theme.py`.

You do USB + RESET. Agent waits for `RPI-RP2` and copies. Details: [docs/installation.md](docs/installation.md#flashing-firmware).

```text
Flash Elora pixel firmware per README AI-assisted installation step 2.
I move USB / double-tap RESET; you wait for RPI-RP2 and copy UF2s.
Remind me to re-import Vial layout after.
```

## Manual installation

For requirements, hook setup, settings, firmware build, and tests, see
[docs/installation.md](docs/installation.md).

Quick apply after install:

```bash
"$HOME/.local/share/elora-omarchy-customization/.venv/bin/python" \
  "$HOME/.local/share/elora-omarchy-customization/host/apply_theme.py"
```

## Licenses

Pixel artwork (`tools/pixel_frames/*.png` and the preview images under
`build/pixel-candidate/previews/` and `build/previews/`) is
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
Firmware files that already say GPL-2.0-or-later stay under that license.
See [LICENSE](LICENSE).

## More docs

- [Installation, flashing, and build](docs/installation.md)
- [Scene design, protocol, and theme lighting](docs/pixel-scenes.md)
- Previews: [`all-themes.gif`](build/pixel-candidate/previews/all-themes.gif)
