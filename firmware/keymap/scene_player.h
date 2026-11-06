// Copyright 2026
// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include <stdbool.h>
#include <string.h>
#include "scene_assets.h"

typedef struct {
    const scene_asset_t *asset;
    uint16_t displayed[SCENE_HEIGHT];
    uint16_t pixels[SCENE_WIDTH];
    uint16_t row;
    uint8_t frame;
    uint32_t started;
} scene_player_t;

static bool scene_decode_row(const scene_asset_t *asset, uint16_t id, uint16_t *pixels) {
    if (id >= asset->row_count) return false;
    uint32_t offset = asset->offsets[id], end = asset->offsets[id + 1];
    if (offset > end || end > asset->run_bytes || (end - offset) % 2) return false;
    uint16_t x = 0;
    while (offset < end) {
        uint8_t count = asset->runs[offset++], color = asset->runs[offset++];
        if (!count || color >= asset->palette_count || x + count > SCENE_WIDTH) return false;
        uint16_t native = asset->palette[color];
        for (uint8_t i = 0; i < count; i++) pixels[x++] = native;
    }
    return x == SCENE_WIDTH;
}

// Exactly one candidate row per call: no unbounded "skip unchanged" loop and
// no catch-up frame burst. Slow scans slow the animation, never the keyboard.
// The send callback must send at most this single 270-byte row synchronously.
static void scene_player_step(scene_player_t *player, const scene_asset_t *asset, uint32_t now,
                              bool (*send)(uint16_t row, const uint16_t *pixels)) {
    if (player->asset != asset) {
        player->asset = asset;
        memset(player->displayed, 0xFF, sizeof(player->displayed));
        player->row = player->frame = 0;
        player->started = now;
    }
    if (player->row == SCENE_HEIGHT) {
        if ((uint32_t)(now - player->started) < SCENE_FRAME_MS) return;
        player->frame = (player->frame + 1) % SCENE_FRAME_COUNT;
        player->row = 0;
        player->started = now;
    }
    uint16_t row = player->row;
    uint16_t id = asset->frames[player->frame][row];
    if (player->displayed[row] != id) {
        if (!scene_decode_row(asset, id, player->pixels) || !send(row, player->pixels)) return;
        player->displayed[row] = id;
    }
    player->row++;
}
