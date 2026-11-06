# Elora × Omarchy

**A tiny animated pixel-art display and theme-reactive RGB lighting for the splitkb Halcyon Elora rev2.** Fourteen shared scenes adapt to Omarchy's stock palettes: twelve animate, while Lumon and Vantablack are intentionally still.

<p align="center">
  <img src="build/pixel-candidate/previews/all-themes.gif" alt="Animated overview of Elora pixel scenes across Omarchy themes" width="900">
</p>

<p align="center"><em>Shared pixel scenes, recolored live from each stock theme. The showcase below uses animated previews only.</em></p>

## Scenes in motion

| Everforest · swaying forest | Tokyo Night · neon city | Ristretto · steaming coffee |
| --- | --- | --- |
| ![Everforest scene](build/pixel-candidate/previews/everforest.gif) | ![Tokyo Night scene](build/pixel-candidate/previews/tokyo-night.gif) | ![Ristretto scene](build/pixel-candidate/previews/ristretto.gif) |

### Theme lighting

LED targets are intentionally vivid and globally dimmed to 25% before being sent. Actual perception varies with LED hardware and room lighting.

| Theme | LED color sent | Animation |
| --- | --- | --- |
| Everforest | `#003f00` | Forest |
| Solitude | `#3f3f3f` | Aurora |
| Tokyo Night | `#3f1018` | City |
| Ristretto | `#3f1000` | Coffee |
| Catppuccin | `#00103f` | Aurora |
| Gruvbox | `#003f00` | Campfire |

See [all theme → color → animation mappings](docs/pixel-scenes.md#theme-lighting) for the full list.

<!-- Add a real keyboard theme-change video here when one is available. -->

## What it does

- Maps 24 stock Omarchy theme names to fourteen compact, reusable pixel-art scenes.
- Sends each theme's live 16-role display palette and a bold LED color over HID; no theme-specific full-color animation files are needed.
- Keeps display work bounded to one physical row per QMK housekeeping call, prioritizing keyboard input over animation catch-up.
- Supports the current PX12 v2 protocol and the earlier v1 scene IDs. Both halves must run a matching PX12 firmware build.
- Includes a legacy E1 host path for older firmware; the PX12-specific LED brightness setting does not alter that legacy path.

The repository contains the pixel-art sources, generated firmware assets, host sync scripts, Omarchy hook, tests, previews, and candidate UF2s. See [scene design, protocol, validation, and build details](docs/pixel-scenes.md).

## Installation

### Manual installation: host theme sync

#### Requirements

- Omarchy Linux with stock themes installed under `/usr/share/omarchy/themes`.
- Python 3.11+ and `python3-venv`.
- USB access to the Halcyon Elora (`8d1d:a392`).
- `hidapi` Python package/system library; listed with Pillow in `requirements.txt`.

#### Install

```bash
PROJECT="$HOME/.local/share/elora-omarchy-customization"
git clone https://github.com/AndrijaSkontra/elora-omarchy-customization.git "$PROJECT"
cd "$PROJECT"

python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# Start in safe preview mode; opt into motion only after testing on your keyboard.
cp -n host/pixel_settings.example.json host/pixel_settings.json

mkdir -p "$HOME/.config/omarchy/hooks/theme-set.d" \
         "$HOME/.config/omarchy/hooks/post-boot.d"
ln -sfn "$PROJECT/hooks/elora-theme" "$HOME/.config/omarchy/hooks/theme-set.d/elora-theme"
ln -sfn "$PROJECT/hooks/elora-theme" "$HOME/.config/omarchy/hooks/post-boot.d/elora-theme"
```

The hook resolves the project from its symlink target and uses the project virtual environment when available. If an `elora-theme` hook already exists, inspect or back it up before replacing it.

Apply the current theme or specify a stock theme manually:

```bash
"$PROJECT/.venv/bin/python" "$PROJECT/host/apply_theme.py"
"$PROJECT/.venv/bin/python" "$PROJECT/host/apply_theme.py" everforest
"$PROJECT/.venv/bin/python" "$PROJECT/host/apply_pixel_theme.py" --status
```

Unknown/custom themes are not pushed. Animation approvals are version-scoped in the untracked `host/pixel_settings.json`; the example starts with animation disabled. After a controlled typing check, set `animations_enabled` to `true` and add the tested protocol version to `approved_protocol_versions`. Use `--still` for an immediate still-preview update.

### AI-assisted installation

If you use a local coding agent, paste this prompt into it. The repository is
private, so first ensure your GitHub account has access; authenticate with `gh`
on your own machine if needed. **Never paste a GitHub token into the agent.**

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
- Read the repository README and follow its manual host-sync setup.
- Inspect existing Omarchy hooks before installing. Do not replace a non-project
  hook or delete/overwrite user files without asking first.
- Preserve an existing host/pixel_settings.json. For a new install, copy the
  example settings, which keep animation in safe still-preview mode by default.
- Run the documented tests and perform only read-only device/status checks.
- Do not send a theme update to the keyboard, enable animation, compile/flash
  firmware, or change Vial settings unless I explicitly ask.
- Do not change desktop themes, custom themes, or unrelated configuration.

At the end, report what you installed, tests/status checks, any hooks you skipped,
and the exact command I can run to apply the current theme. Do not claim animation
or hardware latency was tested unless it actually was.
```

### Firmware build

The firmware targets **splitkb Halcyon Elora rev2** and requires a compatible QMK/Vial checkout and QMK userspace.

1. Set `QMK_USERSPACE` to your QMK userspace directory and link both keymaps:

   ```bash
   PROJECT_DIR="$(pwd)"
   QMK_USERSPACE="$HOME/path/to/qmk_userspace"
   KEYMAPS="$QMK_USERSPACE/keyboards/splitkb/halcyon/elora/keymaps"
   mkdir -p "$KEYMAPS"
   ln -sfn "$PROJECT_DIR/firmware/keymap" "$KEYMAPS/omarchy"
   ln -sfn "$PROJECT_DIR/firmware/pixel_keymap" "$KEYMAPS/omarchy_pixel"
   ```

   The pixel keymap reuses the Vial layout/config from the sibling keymap.
2. Regenerate baked artwork and run tests from the repository root:

   ```bash
   python3 tools/bake_pixels.py --check
   python3 -m unittest discover -s tests
   ```

3. Build both halves together from the QMK userspace root:

   ```bash
   cd "$QMK_USERSPACE"
   qmk compile -kb splitkb/halcyon/elora/rev2 -km omarchy_pixel -e HLC_TFT_DISPLAY=1 -e TARGET=elora_pixel_display
   qmk compile -kb splitkb/halcyon/elora/rev2 -km omarchy_pixel -e HLC_ENCODER_REV2=1 -e TARGET=elora_pixel_encoder_rev2
   ```

The resulting UF2s are `elora_pixel_display.uf2` and `elora_pixel_encoder_rev2.uf2`. **Do not mix firmware versions across halves.** Flashing is a separate, user-authorized hardware operation; back up the Vial layout first and follow the board's bootloader instructions. The animation tests do not constitute a quantitative RP2040 input-latency certification.

## Previews and tests

- Animated overview: [`all-themes.gif`](build/pixel-candidate/previews/all-themes.gif)
- Selected animated previews: [Everforest](build/pixel-candidate/previews/everforest.gif), [Tokyo Night](build/pixel-candidate/previews/tokyo-night.gif), [Ristretto](build/pixel-candidate/previews/ristretto.gif)
- Validation: `python3 -m unittest discover -s tests`

Tests exercise the production player and host packet path with native harnesses and mocks. They verify artwork decoding, row-transfer bounds, animation advancement, protocol compatibility, palette/LED packet values, and still-preview behavior. They cannot replace testing on the actual keyboard.
