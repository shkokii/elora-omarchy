# PX12 v5 candidate artifacts

- `elora_pixel_display.uf2` — left half with TFT
- `elora_pixel_encoder_rev2.uf2` — right half with rev2 encoder

These are matching PX12 v5 builds with 22 scenes (20 animated and two static
text scenes), including Black Moon, liftoff, marsh lantern and light Totoro. Flash both
halves as a pair. `SHA256SUMS` verifies the UF2 copies and `build-info.json`
records linked flash usage. UF2 transport size is not flash usage.

Flash both halves for the dimmer LEDs and center-out ripple, even
if both already report PX12 v5. If that lighting update is already installed,
only the left half needs flashing for full-screen artwork and the Caps Lock overlay.

`previews/all-themes.gif` is animated; `all-themes.png` is a still contact sheet.
The host's animation approval is local and is intentionally not included in Git.
Start with `host/pixel_settings.example.json`, test typing on the target board,
and explicitly approve the protocol version before enabling persistent playback.
Quantitative RP2040 matrix-scan latency has not been certified by native tests.

See the repository README for setup, build, and hardware precautions.
