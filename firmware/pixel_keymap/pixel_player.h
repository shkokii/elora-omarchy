// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdbool.h>
#include <string.h>
#include "pixel_assets.h"

typedef struct {
    const pixel_asset_t *asset;
    uint16_t displayed[PIXEL_OUTPUT_HEIGHT];
    uint16_t pixels[PIXEL_OUTPUT_WIDTH];
    uint16_t cached, row;
    uint8_t frame;
    uint32_t started;
} pixel_player_t;

static bool pixel_decode_row(const pixel_asset_t *asset, uint16_t id, const uint16_t *palette, uint16_t *out) {
    if (id >= asset->row_count) return false;
    uint32_t start = asset->offsets[id], end = asset->offsets[id + 1];
    if (start > end || end > asset->run_bytes || end - start > PIXEL_WIDTH) return false;
    uint16_t source_x = 0;
    for (uint32_t i = start; i < end; i++) {
        uint8_t token = asset->runs[i], count = (token >> 4) + 1;
        if (source_x + count > PIXEL_WIDTH) return false;
        uint16_t color = palette[token & 15];
        for (uint8_t n = 0; n < count; n++, source_x++) {
            uint16_t x = source_x * 2;
            if (x < PIXEL_OUTPUT_WIDTH) out[x] = color;
            if (x + 1 < PIXEL_OUTPUT_WIDTH) out[x + 1] = color;
        }
    }
    return source_x == PIXEL_WIDTH;
}

// Recompose the current frame at the new palette/overlay without restarting motion.
static void pixel_player_repaint(pixel_player_t *p) {
    memset(p->displayed, 0xFF, sizeof(p->displayed));
    p->cached = UINT16_MAX;
    p->row = 0;
}

// One candidate physical row, at most 68 RLE tokens and one 270-byte transfer.
// Never loop over unchanged rows or catch up overdue frames in one call.
static void pixel_player_step(pixel_player_t *p, const pixel_asset_t *asset, const uint16_t *palette,
                              uint32_t now, bool animated,
                              bool (*send)(uint16_t row, const uint16_t *pixels)) {
    if (p->asset != asset) {
        p->asset = asset;
        pixel_player_repaint(p);
        p->frame = 0;
        p->started = now;
    }
    if (p->row == PIXEL_OUTPUT_HEIGHT) {
        if (!animated || asset->frame_count <= 1 || (uint32_t)(now - p->started) < PIXEL_FRAME_MS) return;
        p->frame = (p->frame + 1) % asset->frame_count;
        p->row = 0;
        p->started = now;
    }
    uint16_t row = p->row, id = asset->frames[p->frame][row / 2];
    if (p->displayed[row] != id) {
        if (p->cached != id) {
            if (!pixel_decode_row(asset, id, palette, p->pixels)) return;
            p->cached = id;
        }
        if (!send(row, p->pixels)) return;
        p->displayed[row] = id;
    }
    p->row++;
}
