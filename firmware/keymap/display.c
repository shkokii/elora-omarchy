// Copyright 2026
// SPDX-License-Identifier: GPL-2.0-or-later
//
// Omarchy stock-theme sync:
// host sends motif + palette over VIA HID. Both halves share the scene
// (so the display updates even when USB is in the encoder half) and the
// USB half tints RGB. Custom themes are ignored by the host.

#include QMK_KEYBOARD_H
#include "transactions.h"
#include "split_util.h"
#include "rgb_matrix.h"

#ifdef HLC_TFT_DISPLAY
#include "hlc_tft_display/hlc_tft_display.h"
#include "hlc_tft_display/graphics/fonts/Retron2000-27.qff.h"
#include "hlc_tft_display/graphics/fonts/Retron2000-underline-27.qff.h"
#include "qp_surface_internal.h"
#include "scene_player.h"
#endif

#define ELORA_MAGIC 0xE1

enum elora_motif {
    MOTIF_AURORA = 0,
    MOTIF_WAVES,
    MOTIF_MATRIX,
    MOTIF_HORIZON,
    MOTIF_FOREST,
    MOTIF_MOON,
    MOTIF_CITY,
    MOTIF_GRID,
    MOTIF_SUN,
    MOTIF_FOG,
    MOTIF_COFFEE,
    MOTIF_PANDA,
};

typedef struct {
    uint8_t motif;
    uint8_t h, s, v;          // accent
    uint8_t h2, s2, v2;       // secondary
    uint8_t hb, sb, vb;       // background
    uint8_t hr, sr, vr;       // warm / red
    uint8_t hy, sy, vy;       // yellow
    uint8_t hg, sg, vg;       // green
    uint8_t hm, sm, vm;       // magenta
    uint8_t seen;
} elora_scene_t;

static elora_scene_t scene = {
    .motif = MOTIF_SUN,
    .h = 18, .s = 200, .v = 220,
    .h2 = 120, .s2 = 140, .v2 = 200,
    .hb = 10, .sb = 80, .vb = 30,
    .hr = 0, .sr = 200, .vr = 220,
    .hy = 40, .sy = 200, .vy = 230,
    .hg = 80, .sg = 160, .vg = 180,
    .hm = 200, .sm = 140, .vm = 200,
    .seen = 0,
};

static void apply_rgb_from_scene(void) {
    if (!is_keyboard_master()) return;
    uint8_t val = scene.v;
    if (val < 120) val = 120;
    if (val > 220) val = 220;
    rgb_matrix_enable_noeeprom();
    rgb_matrix_mode_noeeprom(RGB_MATRIX_SOLID_COLOR);
    rgb_matrix_sethsv_noeeprom(scene.h, scene.s, val);
}

static void scene_slave_handler(uint8_t in_buflen, const void *in_data, uint8_t out_buflen, void *out_data) {
    (void)out_buflen;
    (void)out_data;
    if (in_buflen == sizeof(scene) && in_data) {
        memcpy(&scene, in_data, sizeof(scene));
    }
}

void raw_hid_receive_kb(uint8_t *data, uint8_t length) {
    if (length < 24) return;
    if (data[0] != id_set_keyboard_value || data[1] != ELORA_MAGIC) return;
    scene.motif = data[2];
    scene.h     = data[3];
    scene.s     = data[4];
    scene.v     = data[5];
    scene.h2    = data[6];
    scene.s2    = data[7];
    scene.v2    = data[8];
    scene.hb    = data[9];
    scene.sb    = data[10];
    scene.vb    = data[11];
    scene.hr    = data[12];
    scene.sr    = data[13];
    scene.vr    = data[14];
    scene.hy    = data[15];
    scene.sy    = data[16];
    scene.vy    = data[17];
    scene.hg    = data[18];
    scene.sg    = data[19];
    scene.vg    = data[20];
    scene.hm    = data[21];
    scene.sm    = data[22];
    scene.vm    = data[23];
    scene.seen  = 1;
    apply_rgb_from_scene();
}

void keyboard_post_init_user(void) {
    transaction_register_rpc(ELORA_SCENE_SYNC, scene_slave_handler);
}

static void sync_scene_if_master(void) {
    if (!is_keyboard_master()) return;
    static uint32_t last_sync = 0;
    if (timer_elapsed32(last_sync) > 250) {
        transaction_rpc_send(ELORA_SCENE_SYNC, sizeof(scene), &scene);
        last_sync = timer_read32();
    }
}

#ifdef HLC_TFT_DISPLAY

#define HSV_CAPS_LABEL_ON 170, 255, 255
#define HSV_CAPS_LABEL_OFF 17, 104, 77
#define ANIM_TOP 4
#define ANIM_BOTTOM 175
#define CAPS_Y (LCD_HEIGHT - 40)
#define FRAME_MS 70

_Static_assert(SCENE_WIDTH == LCD_WIDTH && SCENE_HEIGHT == ANIM_BOTTOM - ANIM_TOP + 1,
               "Baked artwork dimensions must match the TFT playfield");

static painter_font_handle_t retron27;
static painter_font_handle_t retron27_underline;
static const char           *caps_label = "Caps";
static bool                  fonts_loaded = false;

static int16_t isin(uint8_t t) {
    int16_t tri = (t < 128) ? t : (255 - t);
    return tri - 64;
}

static void fill(uint16_t x, uint16_t y, uint16_t w, uint16_t h, uint8_t hue, uint8_t sat, uint8_t val) {
    if (w == 0 || h == 0) return;
    if (x >= LCD_WIDTH || y >= ANIM_BOTTOM) return;
    uint16_t r = x + w - 1;
    uint16_t b = y + h - 1;
    if (r >= LCD_WIDTH) r = LCD_WIDTH - 1;
    if (b > ANIM_BOTTOM) b = ANIM_BOTTOM;
    qp_rect(lcd_surface, x, y, r, b, hue, sat, val, true);
}

static void clear_playfield(void) {
    uint8_t bgv = scene.vb > 36 ? 28 : scene.vb;
    qp_rect(lcd_surface, 0, ANIM_TOP, LCD_WIDTH - 1, ANIM_BOTTOM, scene.hb, scene.sb, bgv, true);
}

static void draw_aurora(uint16_t frame) {
    // Layered curtains in accent, magenta, cyan, and green
    const uint8_t hues[] = {scene.h, scene.hm, scene.h2, scene.hg, scene.hy};
    const uint8_t sats[] = {scene.s, scene.sm, scene.s2, scene.sg, scene.sy};
    for (uint8_t band = 0; band < 5; band++) {
        for (uint16_t x = 0; x < LCD_WIDTH; x += 3) {
            int16_t y = 28 + band * 24 + isin((uint8_t)(x + frame * 5 + band * 40)) / 2;
            int16_t h = 10 + (isin((uint8_t)(x * 2 + frame + band * 15)) / 8);
            if (y < ANIM_TOP) y = ANIM_TOP;
            if (h < 4) h = 4;
            fill(x, (uint16_t)y, 3, (uint16_t)h, hues[band], sats[band], (uint8_t)(150 + band * 18));
        }
    }
    for (uint8_t i = 0; i < 12; i++) {
        if (((frame / 2 + i * 9) % 16) > 6) {
            fill((uint16_t)((i * 11) % (LCD_WIDTH - 2)), (uint16_t)(8 + (i * 13) % 24), 2, 2, scene.hy, 30, 230);
        }
    }
}

static void draw_waves(uint16_t frame) {
    // Great-wave style: deep body, crest in accent, foam in yellow
    for (uint8_t row = 0; row < 6; row++) {
        uint8_t hue = (row < 3) ? scene.h : scene.h2;
        uint8_t sat = (row < 3) ? scene.s : scene.s2;
        for (uint16_t x = 0; x < LCD_WIDTH; x += 2) {
            int16_t crest = isin((uint8_t)(x * 3 + frame * 7 + row * 28)) / 2;
            int16_t y     = 36 + row * 20 + crest;
            fill(x, (uint16_t)y, 2, 8, hue, sat, (uint8_t)(120 + row * 20));
            if ((x + frame) % 14 < 3) {
                fill(x, (uint16_t)(y - 3), 2, 3, scene.hy, scene.sy, 240);
            }
        }
    }
}

static void draw_matrix(uint16_t frame) {
    for (uint8_t col = 0; col < 14; col++) {
        uint16_t x    = 2 + col * 9;
        uint8_t  head = (uint8_t)((frame * 6 + col * 19) % 160);
        for (uint8_t i = 0; i < 10; i++) {
            int16_t y = (int16_t)head - i * 10 + 6;
            if (y < ANIM_TOP || y > ANIM_BOTTOM - 6) continue;
            uint8_t glyph = (uint8_t)((col * 3 + i + frame) % 4);
            uint8_t hue   = (i == 0) ? scene.hy : scene.hg;
            uint8_t sat   = (i == 0) ? scene.sy : scene.sg;
            fill(x, (uint16_t)y, 5, glyph == 0 ? 3 : 7, hue, sat, (uint8_t)(240 - i * 20));
            if (glyph == 2) fill(x + 2, (uint16_t)y, 1, 6, scene.hb, scene.sb, 10);
        }
    }
}

static void draw_horizon(uint16_t frame) {
    // Sky bands from magenta through accent into secondary, then ground
    fill(0, 8, LCD_WIDTH, 40, scene.hm, scene.sm, 80);
    fill(0, 40, LCD_WIDTH, 36, scene.hr, scene.sr, 120);
    fill(0, 70, LCD_WIDTH, 30, scene.h, scene.s, 180);
    fill(0, 118, LCD_WIDTH, 56, scene.h2, scene.s2, 50);
    uint16_t sun_x = (uint16_t)(20 + (frame % 90));
    fill(sun_x, 78, 28, 28, scene.hy, scene.sy, 255);
    fill(sun_x + 4, 130, 20, 6, scene.hy, scene.sy / 2, 120);
    for (uint8_t i = 0; i < 8; i++) {
        fill((uint16_t)((i * 17 + frame * 2) % (LCD_WIDTH - 2)), (uint16_t)(14 + (i * 7) % 28), 2, 2, scene.hy, 20, 220);
    }
}

static void draw_forest(uint16_t frame) {
    (void)frame;
    fill(0, 8, LCD_WIDTH, 50, scene.h2, scene.s2, 70);
    fill(0, 150, LCD_WIDTH, 24, scene.hg, scene.sg, 60);
    for (uint8_t layer = 0; layer < 3; layer++) {
        uint8_t n = 4 + layer;
        for (uint8_t i = 0; i < n; i++) {
            uint16_t x  = (uint16_t)(i * (LCD_WIDTH / n) + layer * 6);
            uint16_t th = (uint16_t)(36 + layer * 10);
            uint16_t y  = (uint16_t)(150 - th - layer * 8);
            fill(x + 8, y + th - 16, 4, 16, scene.hr, 80, 70);
            fill(x, y + 16, 20, 10, scene.hg, scene.sg, (uint8_t)(120 + layer * 30));
            fill(x + 3, y + 8, 14, 10, scene.h, scene.s, (uint8_t)(150 + layer * 25));
            fill(x + 6, y, 8, 8, scene.hy, scene.sy, 160);
        }
    }
}

static void draw_moon(uint16_t frame) {
    fill(70, 28, 36, 36, scene.hy, 40, 240);
    fill(84, 22, 30, 30, scene.hb, scene.sb, 16);
    fill(0, 145, LCD_WIDTH, 30, scene.hg, scene.sg, 40);
    for (uint8_t i = 0; i < 6; i++) {
        uint16_t x = 6 + i * 22;
        fill(x + 8, 120, 3, 26, scene.hg, 60, 50);
        fill(x, 108, 18, 8, scene.hg, scene.sg, 90);
        fill(x + 3, 98, 12, 8, scene.h, scene.s, 110);
    }
    for (uint8_t i = 0; i < 14; i++) {
        if (((frame + i * 5) % 18) > 8) {
            fill((uint16_t)((i * 9) % (LCD_WIDTH - 2)), (uint16_t)(10 + (i * 11) % 70), 2, 2, scene.hy, 20, 230);
        }
    }
}

static void draw_city(uint16_t frame) {
    fill(0, 8, LCD_WIDTH, 40, scene.hm, scene.sm, 40);
    static const uint8_t heights[] = {64, 96, 48, 118, 78, 104, 58, 88};
    for (uint8_t i = 0; i < 8; i++) {
        uint16_t h = heights[i];
        uint16_t x = 2 + i * 16;
        uint16_t y = ANIM_BOTTOM - h;
        uint8_t  body = (i % 2) ? scene.h2 : scene.hb;
        fill(x, y, 14, h, body, (i % 2) ? scene.s2 : 40, (uint8_t)(50 + (i % 3) * 15));
        for (uint16_t wy = y + 6; wy < ANIM_BOTTOM - 10; wy += 9) {
            uint8_t on = ((frame + i * 3 + wy) % 6) > 2;
            uint8_t hue = ((i + wy) % 3 == 0) ? scene.hm : (((i + wy) % 3 == 1) ? scene.h2 : scene.hy);
            fill(x + 2, wy, 3, 4, hue, 200, on ? 240 : 30);
            fill(x + 8, wy, 3, 4, scene.h, scene.s, on ? 200 : 25);
        }
    }
    fill(0, ANIM_BOTTOM - 8, LCD_WIDTH, 8, scene.hr, 40, 30);
}

static void draw_office_grid(uint16_t frame) {
    // Severance-like floor: pale panels, one accent corridor
    uint8_t pulse = (uint8_t)(140 + (isin((uint8_t)(frame * 3)) + 64) / 3);
    for (uint8_t r = 0; r < 5; r++) {
        for (uint8_t c = 0; c < 4; c++) {
            uint8_t hue = (c == 1) ? scene.h : scene.h2;
            uint8_t sat = (c == 1) ? scene.s : 30;
            fill(6 + c * 32, 12 + r * 32, 28, 26, hue, sat, (uint8_t)(pulse - r * 8));
        }
    }
    fill(38, 12, 4, 150, scene.hy, scene.sy, 200);
}

static void draw_sun(uint16_t frame) {
    // Warm sky, dunes in red/yellow/accent, large sun
    fill(0, 8, LCD_WIDTH, 50, scene.hr, scene.sr, 90);
    fill(0, 50, LCD_WIDTH, 40, scene.h, scene.s, 140);
    fill(46, 48, 40, 40, scene.hy, scene.sy, 255);
    for (uint8_t i = 0; i < 8; i++) {
        int16_t dx = isin((uint8_t)(i * 32 + frame * 2)) / 2;
        int16_t dy = isin((uint8_t)(i * 32 + 64 + frame * 2)) / 2;
        fill((uint16_t)(62 + dx), (uint16_t)(62 + dy), 5, 5, scene.hy, 180, 230);
    }
    for (uint8_t dune = 0; dune < 4; dune++) {
        uint8_t hue = (dune % 2) ? scene.hr : scene.h;
        uint8_t sat = (dune % 2) ? scene.sr : scene.s;
        for (uint16_t x = 0; x < LCD_WIDTH; x += 3) {
            int16_t y = 110 + dune * 14 + isin((uint8_t)(x + dune * 20)) / 6;
            fill(x, (uint16_t)y, 3, 16, hue, sat, (uint8_t)(100 + dune * 25));
        }
    }
}

static void draw_fog(uint16_t frame) {
    fill(0, 130, LCD_WIDTH, 40, scene.hg, scene.sg, 40);
    for (uint8_t i = 0; i < 5; i++) {
        int16_t x = (int16_t)((frame + i * 28) % (LCD_WIDTH + 30)) - 15;
        if (x < 0) x = 0;
        uint8_t hue = (i % 2) ? scene.h : scene.hm;
        uint8_t sat = (i % 2) ? scene.s / 2 : scene.sm / 2;
        fill((uint16_t)x, (uint16_t)(24 + i * 22), 70, 18, hue, sat, (uint8_t)(70 + i * 18));
    }
    // distant trunks fading in
    for (uint8_t i = 0; i < 5; i++) {
        fill(10 + i * 26, 100, 4, 40, scene.hr, 40, 50);
    }
}

#ifdef ELORA_SCENE_PREVIEW
// Procedural artwork is an offline asset source, never drawn on the RP2040.
#include "theme_scenes.h"
#endif

static void draw_motif(uint16_t frame) {
    clear_playfield();
    switch (scene.motif) {
        case MOTIF_WAVES:   draw_waves(frame); break;
        case MOTIF_MATRIX:  draw_matrix(frame); break;
        case MOTIF_HORIZON: draw_horizon(frame); break;
        case MOTIF_FOREST:  draw_forest(frame); break;
        case MOTIF_MOON:    draw_moon(frame); break;
        case MOTIF_CITY:    draw_city(frame); break;
        case MOTIF_GRID:    draw_office_grid(frame); break;
        case MOTIF_SUN:     draw_sun(frame); break;
        case MOTIF_FOG:     draw_fog(frame); break;
#ifdef ELORA_SCENE_PREVIEW
        case MOTIF_COFFEE:  draw_coffee(frame); break;
        case MOTIF_PANDA:   draw_panda(frame); break;
#endif
        case MOTIF_AURORA:
        default:            draw_aurora(frame); break;
    }
}

static void draw_caps_label(bool force) {
    led_t led_state = host_keyboard_led_state();
    static bool last_caps = false;
    if (!force && last_caps == led_state.caps_lock && fonts_loaded) return;
    qp_rect(lcd_surface, 0, CAPS_Y - 4, LCD_WIDTH - 1, LCD_HEIGHT - 1, HSV_BLACK, true);
    if (led_state.caps_lock) {
        qp_drawtext_recolor(lcd_surface, 5, CAPS_Y, retron27_underline, caps_label, HSV_CAPS_LABEL_ON, HSV_BLACK);
    } else {
        qp_drawtext_recolor(lcd_surface, 5, CAPS_Y, retron27, caps_label, HSV_CAPS_LABEL_OFF, HSV_BLACK);
    }
    last_caps = led_state.caps_lock;
}

// Use QMK's existing RGB565 surface buffer; do not allocate a second framebuffer.
// Its native pixels are already in the panel's wire byte order. This is the one
// QMK-internal dependency, kept here rather than modifying the shared driver.
static surface_painter_device_t *display_surface(void) {
    return (surface_painter_device_t *)lcd_surface;
}

static bool display_send_row(uint16_t x, uint16_t y, const uint16_t *pixels, uint16_t count) {
    if (!qp_viewport(lcd, x, y, x + count - 1, y)) return false;
    if (!qp_pixdata(lcd, pixels, count)) return false;
    return qp_flush(lcd);
}

// Drain even a full-screen dirty rectangle one scanline per housekeeping call.
// Never call qp_surface_draw() here: it sends the whole dirty region at once.
static bool display_flush_pending_row(void) {
    surface_painter_device_t *surface = display_surface();
    if (!surface->dirty.is_dirty) return false;
    uint16_t y = surface->dirty.t, x = surface->dirty.l;
    if (display_send_row(x, y, &surface->u16buffer[y * LCD_WIDTH + x], surface->dirty.r - x + 1)) {
        if (y == surface->dirty.b) {
            qp_flush(lcd_surface);
        } else {
            surface->dirty.t++;
        }
    }
    return true;
}

static bool display_send_scene_row(uint16_t row, const uint16_t *pixels) {
    uint16_t y = ANIM_TOP + row;
    uint16_t *target = &display_surface()->u16buffer[y * LCD_WIDTH];
    memcpy(target, pixels, SCENE_WIDTH * sizeof(uint16_t));
    return display_send_row(0, y, target, SCENE_WIDTH);
}

bool module_post_init_user(void) {
    return true;
}

bool display_module_housekeeping_task_user(bool second_display) {
    (void)second_display;
    sync_scene_if_master();

    if (!fonts_loaded) {
        retron27           = qp_load_font_mem(font_Retron2000_27);
        retron27_underline = qp_load_font_mem(font_Retron2000_underline_27);
        fonts_loaded       = true;
    }

    static scene_player_t player;
    static elora_scene_t rendered_scene;
    static bool scene_valid = false;
    static uint32_t last_frame_ms = 0;
    static uint16_t frame         = 0;
    bool changed = !scene_valid || memcmp(&rendered_scene, &scene, sizeof(scene)) != 0;
    if (changed) {
        rendered_scene = scene;
        scene_valid = true;
        player.asset = NULL;
        // Cancel stale work immediately, especially when recovering over HID.
        qp_flush(lcd_surface);
    }
    draw_caps_label(changed);

    // At most ONE 270-byte pixel transfer per keyboard-loop iteration,
    // including Caps/theme transitions. QMK can scan keys between every row.
    if (display_flush_pending_row()) return false;
    if (scene.motif == MOTIF_COFFEE || scene.motif == MOTIF_PANDA) {
        const scene_asset_t *asset = scene.motif == MOTIF_COFFEE ? &scene_coffee : &scene_panda;
        scene_player_step(&player, asset, timer_read32(), display_send_scene_row);
    } else if (changed || timer_elapsed32(last_frame_ms) >= FRAME_MS) {
        draw_motif(frame);
        frame = (frame + 1) % 240;
        last_frame_ms = timer_read32();
    }
    return false;
}

#else

bool module_post_init_user(void) {
    return true;
}

bool display_module_housekeeping_task_user(bool second_display) {
    (void)second_display;
    sync_scene_if_master();
    return true;
}

#endif
