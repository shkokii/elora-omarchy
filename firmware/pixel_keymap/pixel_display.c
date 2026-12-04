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
#define LED_RIPPLE_DURATION_MS 1500
#define LED_RIPPLE_CENTER_X 112
#define LED_RIPPLE_FIRST_KEY 11
#define LED_RIPPLE_FEATHER 24
typedef struct {
    uint16_t palette[PIXEL_PALETTE_SIZE]; // native, wire-order RGB565
    uint8_t asset, sequence, animated, r, g, b, seen;
} pixel_scene_t;
_Static_assert(sizeof(pixel_scene_t) <= 48, "Split scene exceeds RPC buffer");
static pixel_scene_t scene, pending;
static bool pending_valid, scene_sync_pending, led_rippling;
static uint32_t led_ripple_start;
static uint32_t max_display_ms, max_loop_ms;

static void apply_scene(const pixel_scene_t *incoming) {
    bool theme_changed = !scene.seen || scene.asset != incoming->asset ||
                         scene.r != incoming->r || scene.g != incoming->g || scene.b != incoming->b ||
                         memcmp(scene.palette, incoming->palette, sizeof(scene.palette)) != 0;
    scene = *incoming;
    if (!scene.seen) return;
    if (theme_changed) {
        led_ripple_start = timer_read32();
        led_rippling = true;
    }
    rgb_matrix_enable_noeeprom();
    rgb_matrix_mode_noeeprom(RGB_MATRIX_SOLID_COLOR);
}

// Reveal the new color from the split outward without exceeding steady brightness.
bool rgb_matrix_indicators_advanced_user(uint8_t first, uint8_t last) {
    if (!scene.seen) return true;
    uint16_t level = rgb_matrix_get_val();
    uint8_t front = LED_RIPPLE_CENTER_X + LED_RIPPLE_FEATHER;
    if (led_rippling) {
        uint32_t elapsed = timer_elapsed32(led_ripple_start);
        if (elapsed < LED_RIPPLE_DURATION_MS) {
            front = LED_RIPPLE_FIRST_KEY + elapsed * (front - LED_RIPPLE_FIRST_KEY) / LED_RIPPLE_DURATION_MS;
        } else {
            led_rippling = false;
        }
    }
    uint8_t r = scene.r * level / (4 * 255);
    uint8_t g = scene.g * level / (4 * 255);
    uint8_t b = scene.b * level / (4 * 255);
    for (uint8_t i = first; i < last; i++) {
        uint8_t lit = LED_RIPPLE_FEATHER;
        if (led_rippling) {
            int16_t offset = g_led_config.point[i].x - LED_RIPPLE_CENTER_X;
            int16_t reveal = front - (offset < 0 ? -offset : offset);
            if (reveal < LED_RIPPLE_FEATHER) lit = reveal > 0 ? reveal : 0;
        }
        rgb_matrix_set_color(i, r * lit / LED_RIPPLE_FEATHER,
                             g * lit / LED_RIPPLE_FEATHER, b * lit / LED_RIPPLE_FEATHER);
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
    if (memcmp(&scene, &incoming, sizeof(scene)) != 0) apply_scene(&incoming);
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
        apply_scene(&pending);
        pending_valid = false;
        scene_sync_pending = true;
        data[2] = 0x82;
    }
}

void keyboard_post_init_user(void) {
    transaction_register_rpc(ELORA_SCENE_SYNC, scene_slave_handler);
}

static void sync_scene_if_master(void) {
    if (!is_keyboard_master()) return;
    static uint32_t last_sync;
    if (scene_sync_pending || timer_elapsed32(last_sync) > 250) {
        transaction_rpc_send(ELORA_SCENE_SYNC, sizeof(scene), &scene);
        scene_sync_pending = false;
        last_sync = timer_read32();
    }
}

bool module_post_init_user(void) { return true; }

#ifdef HLC_TFT_DISPLAY
#define CAPS_HEAD_HEIGHT 24
#define CAPS_HEAD_HALF_WIDTH 34
#define CAPS_STEM_HEIGHT 24
#define CAPS_STEM_HALF_WIDTH 17
#define CAPS_HEIGHT (CAPS_HEAD_HEIGHT + CAPS_STEM_HEIGHT)
#define CAPS_TOP ((LCD_HEIGHT - CAPS_HEIGHT) / 2)
_Static_assert(LCD_WIDTH == PIXEL_OUTPUT_WIDTH && LCD_HEIGHT == PIXEL_OUTPUT_HEIGHT,
               "Pixel scene must fill the TFT");

static bool caps_overlay;

static bool send_scene_row(uint16_t row, const uint16_t *pixels) {
    if (caps_overlay && row >= CAPS_TOP && row < CAPS_TOP + CAPS_HEIGHT) {
        const uint16_t y = row - CAPS_TOP;
        const uint16_t half_width = y < CAPS_HEAD_HEIGHT
            ? y * CAPS_HEAD_HALF_WIDTH / (CAPS_HEAD_HEIGHT - 1) : CAPS_STEM_HALF_WIDTH;
        // Use the shared surface as scratch; leave the player's cached scene row intact.
        surface_painter_device_t *surface = (surface_painter_device_t *)lcd_surface;
        uint16_t *composite = &surface->u16buffer[row * LCD_WIDTH];
        memcpy(composite, pixels, LCD_WIDTH * sizeof(uint16_t));
        for (uint16_t x = LCD_WIDTH / 2 - half_width; x <= LCD_WIDTH / 2 + half_width; x++) {
            composite[x] = UINT16_MAX;
        }
        pixels = composite;
    }
    if (!qp_viewport(lcd, 0, row, LCD_WIDTH - 1, row)) return false;
    if (!qp_pixdata(lcd, pixels, LCD_WIDTH)) return false;
    return qp_flush(lcd);
}

static void pixel_display_step(void) {
    static pixel_player_t player;
    static pixel_scene_t rendered;
    static uint16_t dimmed_palette[PIXEL_PALETTE_SIZE];
    static bool valid;
    if (!valid || memcmp(&rendered, &scene, sizeof(scene)) != 0) {
        rendered = scene;
        valid = true;
        player.asset = NULL;
        for (uint8_t i = 0; i < PIXEL_PALETTE_SIZE; i++) {
            // Shift each RGB565 channel separately to one-quarter intensity.
            uint16_t rgb = __builtin_bswap16(rendered.palette[i]);
            dimmed_palette[i] = __builtin_bswap16((rgb & 0xE79C) >> 2);
        }
    }
    bool caps = host_keyboard_led_state().caps_lock;
    if (caps_overlay != caps) {
        caps_overlay = caps;
        pixel_player_repaint(&player);
    }
    const uint16_t *palette = caps_overlay ? dimmed_palette : rendered.palette;
    pixel_player_step(&player, &pixel_assets[rendered.asset], palette, timer_read32(),
                      rendered.animated, send_scene_row);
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
