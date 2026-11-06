# Installation, flashing, and firmware build

This document holds the technical install details. For a short overview and
copy-paste AI prompts, see the [README](../README.md).

## Guidance for AI assistants

- Prefer installing under `~/.local/share/elora-omarchy-customization`. If that
  directory already exists, inspect it and preserve user changes.
- The GitHub repo may be private. Use the machine's existing `gh`/Git
  credentials; never ask the user to paste a token.
- Inspect existing Omarchy hooks before installing. Do not replace a non-project
  hook without asking.
- Preserve an existing `host/pixel_settings.json`. For a new install, copy
  `host/pixel_settings.example.json` (animation starts disabled).
- Do not send theme updates, enable animation, compile/flash firmware, or change
  Vial settings unless the user explicitly asks.
- When flashing, follow the physical process below: the user moves USB and
  double-taps RESET; you wait for `RPI-RP2` and copy UF2s. Never assume a
  software bootloader jump worked.
- Do not change desktop themes, custom themes, or unrelated configuration.

## Manual host theme-sync install

### Requirements

- Omarchy Linux with stock themes under `/usr/share/omarchy/themes`
- Python 3.11+ and `python3-venv`
- USB access to the Halcyon Elora (`8d1d:a392`)
- `hidapi` (listed with Pillow in `requirements.txt`)

### Install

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

The hook resolves the project from its symlink target and uses the project
virtual environment when available. If an `elora-theme` hook already exists,
inspect or back it up before replacing it.

```bash
"$PROJECT/.venv/bin/python" "$PROJECT/host/apply_theme.py"
"$PROJECT/.venv/bin/python" "$PROJECT/host/apply_theme.py" everforest
"$PROJECT/.venv/bin/python" "$PROJECT/host/apply_pixel_theme.py" --status
```

Unknown/custom themes are not pushed. Animation approvals are version-scoped in
the untracked `host/pixel_settings.json`; the example starts with animation
disabled. After a controlled typing check, set `animations_enabled` to `true`
and add the tested protocol version to `approved_protocol_versions`. Use
`--still` for an immediate still-preview update.

## Flashing firmware

Each Elora half has its own RP2040. You must move the USB cable and double-tap
RESET; an assistant can wait for the bootloader drive and copy the UF2.

| Half | Module | UF2 (pixel candidate) |
| --- | --- | --- |
| Left | TFT display | `build/pixel-candidate/elora_pixel_display.uf2` |
| Right | Encoder knob (rev2) | `build/pixel-candidate/elora_pixel_encoder_rev2.uf2` |

Before flashing:

1. Export your Vial layout (File → Save current layout). Custom keymaps do not
   reliably survive a flash — re-import afterward.
2. Flash **both** halves with matching firmware. Do not mix versions across halves.

### Process

1. **Left half (display)**
   - Plug USB into the **left** half.
   - **Double-tap RESET** on the left controller (two quick presses; a long
     press is not enough).
   - Wait until a USB drive named **`RPI-RP2`** appears.
   - Copy `elora_pixel_display.uf2` onto that drive.
   - The drive disconnects when accepted; the half should return as
     `Halcyon Elora rev2`.

2. **Right half (encoder)**
   - **Move the USB cable** from the left half to the **right** half.
   - **Double-tap RESET** on the right controller.
   - When **`RPI-RP2`** appears, copy `elora_pixel_encoder_rev2.uf2`.
   - Wait for `Halcyon Elora rev2` again.

3. **After both halves**
   - Reconnect the keyboard the normal way.
   - Re-import your saved Vial layout.
   - Optionally apply the current Omarchy theme with `host/apply_theme.py`.

### Pitfalls

- Software bootloader jump (VIA/Vial) often does nothing until unlocked — prefer
  physical double-tap RESET.
- USB must be plugged into **the half being flashed**; the UF2 only lands on
  that half's `RPI-RP2`.
- Do not copy a UF2 until `/dev/disk/by-label/RPI-RP2` (or the mounted folder)
  exists.
- If a waiter times out, start a new wait after entering the bootloader again.

## Firmware build

Targets **splitkb Halcyon Elora rev2**. Requires a compatible QMK/Vial checkout
and QMK userspace.

1. Link both keymaps into your userspace:

   ```bash
   PROJECT_DIR="$(pwd)"
   QMK_USERSPACE="$HOME/path/to/qmk_userspace"
   KEYMAPS="$QMK_USERSPACE/keyboards/splitkb/halcyon/elora/keymaps"
   mkdir -p "$KEYMAPS"
   ln -sfn "$PROJECT_DIR/firmware/keymap" "$KEYMAPS/omarchy"
   ln -sfn "$PROJECT_DIR/firmware/pixel_keymap" "$KEYMAPS/omarchy_pixel"
   ```

   The pixel keymap reuses the Vial layout/config from the sibling keymap.

2. From the repository root:

   ```bash
   python3 tools/bake_pixels.py --check
   python3 -m unittest discover -s tests
   ```

3. Build both halves together from the QMK userspace root:

   ```bash
   cd "$QMK_USERSPACE"
   qmk compile -kb splitkb/halcyon/elora/rev2 -km omarchy_pixel \
     -e HLC_TFT_DISPLAY=1 -e TARGET=elora_pixel_display
   qmk compile -kb splitkb/halcyon/elora/rev2 -km omarchy_pixel \
     -e HLC_ENCODER_REV2=1 -e TARGET=elora_pixel_encoder_rev2
   ```

Resulting UF2s: `elora_pixel_display.uf2` and `elora_pixel_encoder_rev2.uf2`.
Candidate copies also live under `build/pixel-candidate/`. Do not mix firmware
versions across halves.

## Tests

```bash
python3 -m unittest discover -s tests
```

Tests exercise the production player and host packet path with native harnesses
and mocks. They verify artwork decoding, row-transfer bounds, animation
advancement, protocol compatibility, palette/LED packet values, and
still-preview behavior. They cannot replace testing on the actual keyboard.

For scene design and protocol details, see [pixel-scenes.md](pixel-scenes.md).
