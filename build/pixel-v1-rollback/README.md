# Earlier PX12 version 1 rollback artifacts

These are preserved 12-scene PX12 v1 UF2s, retained before the candidate folder
was updated to v2. Do not confuse them with the older E1 row-player firmware.

The current host supports both PX12 versions. New scene requests map to old
slots on v1 until v2 is flashed (forest -> fox, eye -> sunset, text -> corridor).
Pixel animation approval is version-scoped in the local, untracked
`host/pixel_settings.json`; see the root README before enabling it.

Only flash a rollback on explicit request, and flash both halves consistently.
`SHA256SUMS` and `build-info.json` describe these preserved files.
