# Bounded row-player firmware candidate

- `elora_omarchy_display.uf2`: LEFT TFT half.
- `elora_omarchy_encoder_rev2.uf2`: RIGHT encoder rev2 half.
- `SHA256SUMS`: checksums of these candidate files.

This candidate replaces the heavy coffee/panda runtime drawing with compressed,
pre-rendered RGB565 frames stored in flash. Display housekeeping decodes/sends
at most one 135-pixel/270-byte row per call; Caps/legacy surface transfers are
also split into rows. No full-frame/catch-up bursts. Target animation cadence
is 140 ms (about 7 fps); slow keyboard loops slow playback instead.

Both halves must be built and flashed together. Native tests verify exact baked
artwork and per-call transfer bounds; they do not prove hardware latency. Test
typing and split operation on the target board before relying on these animations.

Ristretto and Osaka Jade are scenes in this historical E1 keymap. For the newer
PX12 shared-pixel implementation, use `build/pixel-candidate/`. Keep a safe-grid
recovery available when testing any animation build. Back up and re-import your
Vial layout after flashing if EEPROM is reset.

Do not confuse this directory with the older affected UF2s directly in `build/`.
