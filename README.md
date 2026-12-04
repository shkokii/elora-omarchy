# Elora × Omarchy

**A tiny animated pixel-art display and theme-reactive RGB lighting for the splitkb Halcyon Elora rev2.** Twenty-four animated scenes adapt to Omarchy's stock palettes.

Artwork fills the portrait display. While Caps Lock is active, the scene dims
and a bold white **⇧** appears in the center.

## Showcase

[![Watch the Elora × Omarchy showcase](docs/caps-lock-showcase2.jpg)](https://github.com/shkokii/elora-omarchy/raw/refs/heads/main/docs/showcase.mp4)

[Watch the showcase video](https://github.com/shkokii/elora-omarchy/raw/refs/heads/main/docs/showcase.mp4)

<p align="center">
  <img src="build/pixel-candidate/previews/all-themes.gif" alt="Animated overview of Elora pixel scenes across Omarchy themes" width="900">
</p>

<p align="center"><em>Shared pixel scenes, recolored live from each stock theme.</em></p>

### Caps Lock

| Caps Lock on | Caps Lock off |
| --- | --- |
| <img src="docs/caps-lock-showcase1.jpg" width="300" alt="Caps Lock enabled: white arrow over the dimmed Catppuccin Latte animation"> | <img src="docs/caps-lock-showcase2.jpg" width="300" alt="Caps Lock disabled: Catppuccin Latte animation without the overlay"> |

## What it does

- Syncs the Elora display and RGB lighting when you switch a **stock** Omarchy theme.
- Leaves custom themes alone.
- Ships host hooks, previews, tests, and ready-to-flash UF2 candidates.

## AI-assisted installation

Paste a prompt into your coding agent. Never paste a GitHub token.

### 1. Install host theme sync

```text
Install https://github.com/shkokii/elora-omarchy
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
"$HOME/.local/share/elora-omarchy/.venv/bin/python" \
  "$HOME/.local/share/elora-omarchy/host/apply_theme.py"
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
