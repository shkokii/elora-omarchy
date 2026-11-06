// Copyright 2026
// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include <stdint.h>

#define SCENE_WIDTH 135
#define SCENE_HEIGHT 172
#define SCENE_FRAME_COUNT 120
#define SCENE_FRAME_MS 140

// Native byte-swapped RGB565 palette and deduplicated, RLE-encoded rows.
// Each run is (nonzero pixel count, palette index). All data stays in flash.
typedef struct {
    const uint16_t *palette;
    const uint32_t *offsets;
    const uint8_t *runs;
    const uint16_t (*frames)[SCENE_HEIGHT];
    uint32_t run_bytes;
    uint16_t row_count;
    uint16_t palette_count;
} scene_asset_t;

extern const scene_asset_t scene_coffee;
extern const scene_asset_t scene_panda;
