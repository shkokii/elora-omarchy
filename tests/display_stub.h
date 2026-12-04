// Native-test stand-ins for the QMK boundary, not a timing simulation.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#define LCD_WIDTH 135
#define LCD_HEIGHT 240
#define HSV_BLACK 0, 0, 0
#define RGB_MATRIX_SOLID_COLOR 1
#define ELORA_SCENE_SYNC 1
#define id_set_keyboard_value 3
#define id_get_keyboard_value 2
typedef void *painter_device_t;
typedef void *painter_font_handle_t;
typedef struct { bool caps_lock; } led_t;
typedef struct {
    bool is_dirty;
    uint16_t l, t, r, b;
} test_dirty_t;
typedef struct {
    uint16_t *u16buffer;
    test_dirty_t dirty;
} surface_painter_device_t;

static uint16_t test_fb[LCD_WIDTH * LCD_HEIGHT], test_panel[LCD_WIDTH * LCD_HEIGHT];
static surface_painter_device_t test_surface = {.u16buffer = test_fb};
static int test_panel_tag;
static painter_device_t lcd_surface = &test_surface, lcd = &test_panel_tag;
static uint32_t test_now;
static bool test_caps, test_master, test_fail;
static unsigned test_pixels, test_transfers, test_rects, test_bad;
static uint8_t test_brightness = 255, test_rgb[74][3];
static const struct {
    struct { uint8_t x; } point[74];
} g_led_config = {.point = {[0] = {75}, [11] = {101}, [18] = {0},
                             [37] = {149}, [48] = {123}, [55] = {224}}};
static uint16_t test_l, test_t, test_r, test_b;
static const uint8_t font_Retron2000_27[1] = {0}, font_Retron2000_underline_27[1] = {0};

static inline uint32_t timer_read32(void) { return test_now; }
static inline uint32_t timer_elapsed32(uint32_t then) { return test_now - then; }
static inline bool is_keyboard_master(void) { return test_master; }
static inline led_t host_keyboard_led_state(void) { return (led_t){test_caps}; }
static inline void rgb_matrix_enable_noeeprom(void) {}
static inline void rgb_matrix_mode_noeeprom(uint8_t x) { (void)x; }
static inline void rgb_matrix_sethsv_noeeprom(uint8_t h, uint8_t s, uint8_t v) { (void)h; (void)s; (void)v; }
static inline uint8_t rgb_matrix_get_val(void) { return test_brightness; }
static inline void rgb_matrix_set_color(int i, uint8_t r, uint8_t g, uint8_t b) {
    if (i < 0 || i >= 74) { test_bad++; return; }
    test_rgb[i][0] = r; test_rgb[i][1] = g; test_rgb[i][2] = b;
}
static inline void transaction_register_rpc(uint8_t id, void (*fn)(uint8_t, const void *, uint8_t, void *)) { (void)id; (void)fn; }
static inline void transaction_rpc_send(uint8_t id, uint8_t len, const void *data) { (void)id; (void)len; (void)data; }
static inline painter_font_handle_t qp_load_font_mem(const void *data) { return (void *)data; }

static uint16_t test_native_color(uint8_t h, uint8_t s, uint8_t v) {
    uint8_t region = h * 6 / 255, remainder = (h * 2 - region * 85) * 3;
    uint8_t p = (v * (255 - s)) >> 8;
    uint8_t q = (v * (255 - ((s * remainder) >> 8))) >> 8;
    uint8_t z = (v * (255 - ((s * (255 - remainder)) >> 8))) >> 8;
    uint8_t r, g, b;
    if (!s) { r = g = b = v; }
    else switch (region) {
        case 6: case 0: r = v; g = z; b = p; break;
        case 1: r = q; g = v; b = p; break;
        case 2: r = p; g = v; b = z; break;
        case 3: r = p; g = q; b = v; break;
        case 4: r = z; g = p; b = v; break;
        default: r = v; g = p; b = q; break;
    }
    uint16_t c = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3);
    return (c >> 8) | (c << 8);
}

static bool qp_rect(painter_device_t device, uint16_t l, uint16_t t, uint16_t r, uint16_t b,
                    uint8_t h, uint8_t s, uint8_t v, bool filled) {
    (void)filled;
    test_rects++;
    if (device != lcd_surface || l > r || t > b || r >= LCD_WIDTH || b >= LCD_HEIGHT) {
        test_bad++;
        return false;
    }
    uint16_t color = test_native_color(h, s, v);
    for (uint16_t y = t; y <= b; y++) {
        for (uint16_t x = l; x <= r; x++) {
            if (test_fb[y * LCD_WIDTH + x] == color) continue;
            test_fb[y * LCD_WIDTH + x] = color;
            test_dirty_t *d = &test_surface.dirty;
            if (!d->is_dirty) { *d = (test_dirty_t){true, x, y, x, y}; }
            if (x < d->l) d->l = x;
            if (x > d->r) d->r = x;
            if (y < d->t) d->t = y;
            if (y > d->b) d->b = y;
        }
    }
    return true;
}

static inline bool qp_drawtext_recolor(painter_device_t device, uint16_t x, uint16_t y,
                                       painter_font_handle_t font, const char *text,
                                       uint8_t h, uint8_t s, uint8_t v, uint8_t hb, uint8_t sb, uint8_t vb) {
    (void)font; (void)text; (void)hb; (void)sb; (void)vb;
    return qp_rect(device, x, y, x + 24, y + 20, h, s, v, true);
}

static bool qp_flush(painter_device_t device) {
    if (device == lcd_surface) test_surface.dirty = (test_dirty_t){false, UINT16_MAX, UINT16_MAX, 0, 0};
    return true;
}

static bool qp_viewport(painter_device_t device, uint16_t l, uint16_t t, uint16_t r, uint16_t b) {
    if (device != lcd || l > r || t > b || r >= LCD_WIDTH || b >= LCD_HEIGHT) {
        test_bad++;
        return false;
    }
    test_l = l; test_t = t; test_r = r; test_b = b;
    return true;
}

static bool qp_pixdata(painter_device_t device, const void *pixels, uint32_t count) {
    test_transfers++;
    test_pixels += count;
    if (device != lcd || test_t != test_b || count != test_r - test_l + 1U) {
        test_bad++;
        return false;
    }
    if (test_fail) return false;
    memcpy(&test_panel[test_t * LCD_WIDTH + test_l], pixels, count * sizeof(uint16_t));
    return true;
}
