# Elora × Omarchy

**A tiny animated pixel-art display and theme-reactive RGB lighting for the splitkb Halcyon Elora rev2.** Fourteen shared scenes adapt to Omarchy's stock palettes: twelve animate, while Lumon and Vantablack are intentionally still.

<p align="center">
  <img src="build/pixel-candidate/previews/all-themes.gif" alt="Animated overview of Elora pixel scenes across Omarchy themes" width="900">
</p>

<p align="center"><em>Shared pixel scenes, recolored live from each stock theme.</em></p>

## Scenes in motion

| Everforest · swaying forest | Tokyo Night · neon city | Ristretto · steaming coffee |
| --- | --- | --- |
| ![Everforest scene](build/pixel-candidate/previews/everforest.gif) | ![Tokyo Night scene](build/pixel-candidate/previews/tokyo-night.gif) | ![Ristretto scene](build/pixel-candidate/previews/ristretto.gif) |

| Theme | LED color | Animation |
| --- | --- | --- |
| Everforest | `#003f00` | Forest |
| Tokyo Night | `#3f1018` | City |
| Ristretto | `#3f1000` | Coffee |
| Catppuccin | `#00103f` | Aurora |
| Gruvbox | `#003f00` | Campfire |

Full theme → color → animation list: [docs/pixel-scenes.md](docs/pixel-scenes.md#theme-lighting).

## What it does

- Syncs the Elora display and RGB lighting when you switch a **stock** Omarchy theme.
- Leaves custom themes alone.
- Ships host hooks, previews, tests, and ready-to-flash UF2 candidates.

## AI-assisted installation

Paste one of these prompts into a local coding agent. The repository is private —
authenticate with `gh` on your machine if needed. **Never paste a GitHub token
into the agent.**

### Install host theme sync

```text
Install Elora × Omarchy from
https://github.com/AndrijaSkontra/elora-omarchy-customization on this Omarchy
Linux machine. Read the README and docs/installation.md, then follow the
manual host-sync setup. Do not flash firmware or change Vial settings unless
I ask. When finished, tell me what you installed and the command to apply the
current theme.
```

### Flash firmware

Each half of the keyboard has its own chip. **You** move the USB cable and
double-tap RESET; the agent waits for the bootloader drive and copies the UF2.

| Half | Module | File |
| --- | --- | --- |
| Left | Display | `build/pixel-candidate/elora_pixel_display.uf2` |
| Right | Encoder knob | `build/pixel-candidate/elora_pixel_encoder_rev2.uf2` |

Before you start: save your Vial layout. It usually does **not** survive a flash —
re-import it afterward. Flash both halves with matching firmware.

What you and the agent do together:

1. **Left (display)** — USB in the left half → **double-tap RESET** → wait for
   `RPI-RP2` → agent copies `elora_pixel_display.uf2`.
2. **Right (knob)** — **move USB** to the right half → **double-tap RESET** →
   wait for `RPI-RP2` → agent copies `elora_pixel_encoder_rev2.uf2`.
3. Reconnect normally → re-import Vial layout → optionally run
   `host/apply_theme.py`.

A long press is not enough; use two quick RESET presses. Software “reboot to
bootloader” often fails — prefer the physical double-tap. More detail:
[docs/installation.md](docs/installation.md#flashing-firmware).

```text
Flash the Elora × Omarchy pixel firmware. Read the README section
"AI-assisted installation → Flash firmware" and docs/installation.md, then
walk me through that process (I move USB / double-tap RESET; you wait for
RPI-RP2 and copy the UF2s). Remind me to re-import my Vial layout afterward.
```

## Manual installation

For requirements, hook setup, settings, firmware build, and tests, see
[docs/installation.md](docs/installation.md).

Quick apply after install:

```bash
"$HOME/.local/share/elora-omarchy-customization/.venv/bin/python" \
  "$HOME/.local/share/elora-omarchy-customization/host/apply_theme.py"
```

## More docs

- [Installation, flashing, and build](docs/installation.md)
- [Scene design, protocol, and theme lighting](docs/pixel-scenes.md)
- Previews: [`all-themes.gif`](build/pixel-candidate/previews/all-themes.gif)
