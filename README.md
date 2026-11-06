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
Install the Elora × Omarchy theme-sync project from
https://github.com/AndrijaSkontra/elora-omarchy-customization on this Omarchy
Linux machine.

Requirements and safety:
- Work only in ~/.local/share/elora-omarchy-customization unless that directory
  already exists; inspect it and preserve any existing user changes.
- This repository is private. Use the machine's existing `gh`/Git credentials;
  if access is missing, stop and ask me to grant access or authenticate. Never
  ask me to paste a token or secret.
- Read the repository README and docs/installation.md; follow the manual
  host-sync setup there.
- Inspect existing Omarchy hooks before installing. Do not replace a non-project
  hook or delete/overwrite user files without asking first.
- Preserve an existing host/pixel_settings.json. For a new install, copy the
  example settings, which keep animation in safe still-preview mode by default.
- Run the documented tests and perform only read-only device/status checks.
- Do not send a theme update to the keyboard, enable animation, compile/flash
  firmware, or change Vial settings unless I explicitly ask.
- If I later ask you to flash firmware, follow the flashing process in this
  README: wait for me to move the USB cable and double-tap RESET on each half;
  never assume a software bootloader jump worked.
- Do not change desktop themes, custom themes, or unrelated configuration.

At the end, report what you installed, tests/status checks, any hooks you skipped,
and the exact command I can run to apply the current theme. Do not claim animation
or hardware latency was tested unless it actually was.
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
Flash the Elora × Omarchy pixel firmware from
~/dev/elora-omarchy-customization/build/pixel-candidate/
(or ~/.local/share/elora-omarchy-customization/build/pixel-candidate/).

Follow the README "AI-assisted installation" flashing process:
1. Remind me to plug USB into the LEFT half and double-tap RESET.
2. Wait for RPI-RP2, then copy elora_pixel_display.uf2 and wait for reboot.
3. Remind me to move USB to the RIGHT half and double-tap RESET.
4. Wait for RPI-RP2, then copy elora_pixel_encoder_rev2.uf2 and wait for reboot.
5. Remind me to re-import my Vial layout backup.
6. Only then run host/apply_theme.py if I want the current theme pushed.

Do not claim the software bootloader jump worked. Do not flash unless I ask.
Do not mix firmware versions across halves.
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
