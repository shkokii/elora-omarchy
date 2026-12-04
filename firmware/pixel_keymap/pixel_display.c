// Copyright 2026
// SPDX-License-Identifier: GPL-2.0-or-later
#include QMK_KEYBOARD_H
#include "transactions.h"
#include "split_util.h"
#include "rgb_matrix.h"
#include "pixel_assets.h"

#ifdef HLC_TFT_DISPLAY
#include "hlc_tft_display/hlc_tft_display.h"
#include "qp_surface_internal.h"
#include "pixel_player.h"
#endif

// Deliberately incompatible with old E1 firmware: the host probes PX12 first.
#define PIXEL_MAGIC 0xE2
typedef struct {
    uint16_t palette[PIXEL_PALETTE_SIZE]; // native, wire-order RGB565
    uint8_t asset, sequence, animated, r, g, b, seen;
} pixel_scene_t;
_Static_assert(sizeof(pixel_scene_t) <= 48, "Split scene exceeds RPC buffer");
static pixel_scene_t scene, pending;
static bool pending_valid;
static uint32_t max_display_ms, max_loop_ms;

static void apply_pixel_rgb(void) {
    if (!scene.seen) return;
    rgb_matrix_enable_noeeprom();
    rgb_matrix_mode_noeeprom(RGB_MATRIX_SOLID_COLOR);
}

// Exact accent RGB, with only the user's uniform Vial brightness applied.
// No HSV round trip, CIE curve, forced minimum brightness or saturation change.
bool rgb_matrix_indicators_advanced_user(uint8_t first, uint8_t last) {
    if (!scene.seen) return true;
    uint16_t level = rgb_matrix_get_val();
    for (uint8_t i = first; i < last; i++) {
        rgb_matrix_set_color(i, scene.r * level / 255, scene.g * level / 255, scene.b * level / 255);
    }
    return false;
}

static void scene_slave_handler(uint8_t size, const void *data, uint8_t out_size, void *out) {
    (void)out_size; (void)out;
    if (size != sizeof(scene) || !data) return;
    // RPC is a byte buffer and need not be aligned for uint16_t palette data.
    pixel_scene_t incoming;
    memcpy(&incoming, data, sizeof(incoming));
    if (incoming.asset >= PIXEL_SCENE_COUNT || incoming.animated > 1 || incoming.seen > 1) return;
    if (memcmp(&scene, &incoming, sizeof(scene)) != 0) {
        scene = incoming;
        apply_pixel_rgb();
    }
}

static void put_u32(uint8_t *out, uint32_t n) {
    for (uint8_t i = 0; i < 4; i++) out[i] = n >> (i * 8);
}

void raw_hid_receive_kb(uint8_t *data, uint8_t length) {
    if (length < 24 || data[1] != PIXEL_MAGIC) return;
    if (data[0] == id_get_keyboard_value) {
        memcpy(&data[2], "PX12", 4);
        data[6] = PIXEL_PROTOCOL_VERSION;
#ifdef HLC_TFT_DISPLAY
        data[7] = 1;
#else
        data[7] = 0;
#endif
        data[8] = PIXEL_SCENE_COUNT;
        data[9] = scene.seen;
        data[10] = scene.asset;
        data[11] = scene.animated;
        data[12] = sizeof(scene);
        data[13] = PIXEL_OUTPUT_WIDTH;
        put_u32(&data[16], max_display_ms);
        put_u32(&data[20], max_loop_ms);
        return;
    }
    if (data[0] != id_set_keyboard_value || data[3] >= PIXEL_SCENE_COUNT) return;
    if (data[2] == 1 && length >= 25 && data[5] <= 1) {
        memset(&pending, 0, sizeof(pending));
        pending.asset = data[3]; pending.sequence = data[4]; pending.animated = data[5];
        pending.r = data[6]; pending.g = data[7]; pending.b = data[8];
        memcpy(&pending.palette[0], &data[9], 16);
        pending_valid = true;
        data[2] = 0x81;
    } else if (data[2] == 2 && pending_valid && pending.asset == data[3] && pending.sequence == data[4]) {
        memcpy(&pending.palette[8], &data[5], 16);
        pending.seen = 1;
        scene = pending;
        pending_valid = false;
        apply_pixel_rgb();
        data[2] = 0x82;
    }
}

void keyboard_post_init_user(void) {
    transaction_register_rpc(ELORA_SCENE_SYNC, scene_slave_handler);
}

static void sync_scene_if_master(void) {
    if (!is_keyboard_master()) return;
    static uint32_t last_sync;
    if (timer_elapsed32(last_sync) > 250) {
        transaction_rpc_send(ELORA_SCENE_SYNC, sizeof(scene), &scene);
        last_sync = timer_read32();
    }
}

bool module_post_init_user(void) { return true; }

#ifdef HLC_TFT_DISPLAY
#define ANIM_TOP 4
// A widened version of the straight-sided shift glyph (⇧).
#define CAPS_HEAD_HEIGHT 19
#define CAPS_HEAD_HALF_WIDTH 27
#define CAPS_STEM_HEIGHT 19
#define CAPS_STEM_HALF_WIDTH 14
#define CAPS_OUTLINE_WIDTH 4
// The diagonal edges need a larger horizontal inset to match the stem's stroke.
#define CAPS_HEAD_INSET 7
#define CAPS_HEIGHT (CAPS_HEAD_HEIGHT + CAPS_STEM_HEIGHT)
#define CAPS_TOP ((ANIM_TOP + PIXEL_OUTPUT_HEIGHT + LCD_HEIGHT - CAPS_HEIGHT) / 2)
_Static_assert(LCD_WIDTH == PIXEL_OUTPUT_WIDTH, "Pixel scene width must match TFT");

static surface_painter_device_t *surface(void) {
    return (surface_painter_device_t *)lcd_surface;
}

static bool send_row(uint16_t x, uint16_t y, const uint16_t *pixels, uint16_t count) {
    if (!qp_viewport(lcd, x, y, x + count - 1, y)) return false;
    if (!qp_pixdata(lcd, pixels, count)) return false;
    return qp_flush(lcd);
}

static bool flush_pending_row(void) {
    surface_painter_device_t *s = surface();
    if (!s->dirty.is_dirty) return false;
    uint16_t y = s->dirty.t, x = s->dirty.l;
    if (send_row(x, y, &s->u16buffer[y * LCD_WIDTH + x], s->dirty.r - x + 1)) {
        if (y == s->dirty.b) qp_flush(lcd_surface);
        else s->dirty.t++;
    }
    return true;
}

static bool send_scene_row(uint16_t row, const uint16_t *pixels) {
    uint16_t y = ANIM_TOP + row;
    uint16_t *target = &surface()->u16buffer[y * LCD_WIDTH];
    memcpy(target, pixels, PIXEL_OUTPUT_WIDTH * sizeof(uint16_t));
    return send_row(0, y, target, PIXEL_OUTPUT_WIDTH);
}

static void draw_caps(bool force) {
    static bool previous;
    bool on = host_keyboard_led_state().caps_lock;
    if (!force && previous == on) return;

    const uint16_t center = LCD_WIDTH / 2;
    const uint16_t stem_top = CAPS_TOP + CAPS_HEAD_HEIGHT;
    const uint16_t bottom = CAPS_TOP + CAPS_HEIGHT - 1;
    for (uint16_t row = 0; row < CAPS_HEAD_HEIGHT; row++) {
        const uint16_t y = CAPS_TOP + row;
        const uint16_t half_width = row * CAPS_HEAD_HALF_WIDTH / (CAPS_HEAD_HEIGHT - 1);
        qp_rect(lcd_surface, center - half_width, y, center + half_width, y, 0, 0, 255, true);
        if (!on && row < CAPS_HEAD_HEIGHT - CAPS_OUTLINE_WIDTH && half_width >= CAPS_HEAD_INSET) {
            const uint16_t interior = half_width - CAPS_HEAD_INSET;
            qp_rect(lcd_surface, center - interior, y, center + interior, y, HSV_BLACK, true);
        }
    }
    qp_rect(lcd_surface, center - CAPS_STEM_HALF_WIDTH, stem_top,
            center + CAPS_STEM_HALF_WIDTH, bottom, 0, 0, 255, true);
    if (!on) {
        // Continue the hollow stem through the bottom of the head.
        const uint16_t interior = CAPS_STEM_HALF_WIDTH - CAPS_OUTLINE_WIDTH;
        qp_rect(lcd_surface, center - interior, stem_top - CAPS_OUTLINE_WIDTH,
                center + interior, bottom - CAPS_OUTLINE_WIDTH, HSV_BLACK, true);
    }
    previous = on;
}

static void pixel_display_step(void) {
    static pixel_player_t player;
    static pixel_scene_t rendered;
    static bool valid;
    bool changed = !valid || memcmp(&rendered, &scene, sizeof(scene)) != 0;
    if (changed) {
        rendered = scene;
        valid = true;
        player.asset = NULL;
        qp_flush(lcd_surface); // abandon stale work, including on recovery
    }
    draw_caps(changed);
    if (flush_pending_row() || !scene.seen) return;
    pixel_player_step(&player, &pixel_assets[scene.asset], scene.palette, timer_read32(),
                      scene.animated, send_scene_row);
}

bool display_module_housekeeping_task_user(bool second_display) {
    (void)second_display;
    static uint32_t last_loop;
    static bool clock_started;
    uint32_t now = timer_read32();
    if (clock_started && now - last_loop > max_loop_ms) max_loop_ms = now - last_loop;
    clock_started = true;
    last_loop = now;
    sync_scene_if_master();
    uint32_t start = timer_read32();
    pixel_display_step();
    uint32_t elapsed = timer_elapsed32(start);
    if (elapsed > max_display_ms) max_display_ms = elapsed;
    return false;
}
#else
bool display_module_housekeeping_task_user(bool second_display) {
    (void)second_display;
    sync_scene_if_master();
    return true;
}
#endif
