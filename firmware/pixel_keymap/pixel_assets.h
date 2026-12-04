// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdint.h>

#define PIXEL_WIDTH 68
#define PIXEL_HEIGHT 120
#define PIXEL_OUTPUT_WIDTH 135
#define PIXEL_OUTPUT_HEIGHT 240
#define PIXEL_FRAMES 60
#define PIXEL_FRAME_MS 140
#define PIXEL_PALETTE_SIZE 16
#define PIXEL_SCENE_COUNT 24
#define PIXEL_PROTOCOL_VERSION 6

typedef struct {
    const uint32_t *offsets;
    const uint8_t *runs; // high nibble = run length minus one, low = palette role
    const uint16_t (*frames)[PIXEL_HEIGHT];
    uint32_t run_bytes;
    uint16_t row_count;
    uint8_t frame_count; // text-only scenes store one frame, not 60 copies
} pixel_asset_t;

extern const pixel_asset_t pixel_assets[PIXEL_SCENE_COUNT];
