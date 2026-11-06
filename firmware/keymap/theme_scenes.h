// Copyright 2026
// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

// OFFLINE ARTWORK SOURCE ONLY. tools/bake_scenes.py renders these illustrations
// into flash assets. Never run this full-frame procedural renderer on the
// keyboard: its thousands of drawing calls caused severe input-latency issues.
typedef struct {
    uint8_t h, s, v;
} art_color_t;

static void art_rect(int16_t x, int16_t y, int16_t w, int16_t h, art_color_t c) {
    if (x < 0) { w += x; x = 0; }
    if (y < ANIM_TOP) { h -= ANIM_TOP - y; y = ANIM_TOP; }
    if (x + w > LCD_WIDTH) w = LCD_WIDTH - x;
    if (y + h > ANIM_BOTTOM + 1) h = ANIM_BOTTOM + 1 - y;
    if (w <= 0 || h <= 0) return;
    fill(x, y, w, h, c.h, c.s, c.v);
}

// True eased movement, rather than the triangular wave used by older motifs.
// One cycle is 240 frames, so the global animation wrap is seamless.
static int16_t art_wave(uint16_t phase) {
    static const uint8_t quarter[] = {0, 7, 13, 20, 26, 32, 38, 43, 48, 52, 55, 58, 61, 63, 64, 64};
    phase %= 240;
    uint8_t quadrant = phase / 60;
    uint8_t t = phase % 60;
    if (quadrant & 1) t = 60 - t;
    uint8_t i = t / 4;
    int16_t value = quarter[i];
    if (i < 15) value += (quarter[i + 1] - quarter[i]) * (t % 4) / 4;
    return quadrant < 2 ? value : -value;
}

static uint16_t art_sqrt(uint32_t n) {
    uint32_t bit = 1UL << 30, result = 0;
    while (bit > n) bit >>= 2;
    while (bit) {
        if (n >= result + bit) {
            n -= result + bit;
            result = (result >> 1) + bit;
        } else {
            result >>= 1;
        }
        bit >>= 2;
    }
    return result;
}

static void art_oval(int16_t cx, int16_t cy, int16_t rx, int16_t ry, art_color_t c) {
    for (int16_t y = -ry; y <= ry; y++) {
        int16_t half = art_sqrt((uint32_t)rx * rx * (ry * ry - y * y) / (ry * ry));
        art_rect(cx - half, cy + y, half * 2 + 1, 1, c);
    }
}

static void art_line(int16_t x0, int16_t y0, int16_t x1, int16_t y1, uint8_t width, art_color_t c) {
    int16_t dx = x1 > x0 ? x1 - x0 : x0 - x1;
    int16_t dy = y1 > y0 ? y0 - y1 : y1 - y0;
    int16_t sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    int16_t err = dx + dy;
    for (;;) {
        art_rect(x0 - width / 2, y0 - width / 2, width, width, c);
        if (x0 == x1 && y0 == y1) break;
        int16_t twice = err * 2;
        if (twice >= dy) { err += dy; x0 += sx; }
        if (twice <= dx) { err += dx; y0 += sy; }
    }
}

static void art_leaf(int16_t x, int16_t y, int16_t dx, int16_t dy, art_color_t c) {
    for (uint8_t i = 0; i < 12; i++) {
        int16_t width = 1 + art_wave(i * 10) / 20;
        art_rect(x + dx * i / 12 - width / 2, y + dy * i / 12 - width / 2, width, width, c);
    }
}

static void draw_coffee(uint16_t frame) {
    const art_color_t wall = {scene.hb, scene.sb, 29};
    const art_color_t shadow = {scene.hb, scene.sb, 12};
    const art_color_t wood = {scene.hy, 133, 65};
    const art_color_t cream = {scene.hy, 49, 245};
    const art_color_t rim_shadow = {scene.hy, 113, 159};
    const art_color_t espresso = {scene.hy, 180, 39};
    const art_color_t crema = {scene.hy, 157, 186};
    const art_color_t ceramic_dark = {scene.h, 155, 111};
    const art_color_t ceramic_mid = {scene.h, 129, 191};

    art_rect(0, ANIM_TOP, LCD_WIDTH, ANIM_BOTTOM - ANIM_TOP + 1, wall);
    // Soft lamplight on the wall, with a distant window in cooler shadow.
    for (int16_t r = 54; r >= 18; r -= 6) {
        art_color_t glow = {scene.hy, 80, (uint8_t)(32 + (54 - r) / 2)};
        art_oval(66, 69, r, r + 8, glow);
    }
    art_rect(5, 17, 23, 66, shadow);
    art_rect(8, 20, 17, 59, (art_color_t){scene.h2, 65, 45});
    art_rect(16, 20, 2, 59, wall);
    art_rect(8, 47, 17, 2, wall);
    art_rect(0, 147, LCD_WIDTH, 29, wood);
    art_rect(0, 147, LCD_WIDTH, 2, (art_color_t){scene.hy, 112, 93});
    art_line(12, 150, 3, 175, 1, (art_color_t){scene.hy, 142, 48});
    art_line(108, 150, 124, 175, 1, (art_color_t){scene.hy, 142, 48});
    art_oval(71, 151, 52, 10, shadow);
    art_oval(66, 145, 51, 10, rim_shadow);
    art_oval(65, 142, 51, 10, cream);
    art_oval(65, 142, 39, 6, (art_color_t){scene.hy, 88, 206});
    art_oval(65, 141, 31, 4, rim_shadow);

    // Handle behind the body: nested ellipses give it a rounded bevel.
    art_oval(99, 110, 19, 23, ceramic_dark);
    art_oval(98, 108, 18, 22, ceramic_mid);
    art_oval(99, 109, 11, 15, wall);
    art_oval(100, 110, 8, 12, shadow);
    art_line(111, 99, 112, 108, 2, (art_color_t){scene.h, 79, 229});

    // Tapered ceramic shell, with a broad left light and a narrow dark side.
    for (int16_t y = 91; y <= 142; y++) {
        int16_t inset = (y - 91) * (y - 91) / 470;
        int16_t left = 28 + inset, right = 98 - inset;
        if (y > 130) {
            int16_t half = art_sqrt(1024UL * (144 - (y - 130) * (y - 130)) / 144);
            left = 63 - half;
            right = 63 + half;
        }
        for (int16_t x = left; x <= right; x += 2) {
            int16_t light = 154 + art_wave(30 + (x - left) * 140 / (right - left + 1)) * 75 / 64;
            if (y > 126) light -= (y - 126);
            art_rect(x, y, x + 1 <= right ? 2 : 1, 1, (art_color_t){scene.h, 104, (uint8_t)light});
        }
    }
    art_line(38, 106, 40, 124, 3, (art_color_t){scene.h, 53, 238});
    art_line(43, 108, 44, 118, 1, (art_color_t){scene.hy, 40, 241});
    art_oval(63, 92, 36, 12, rim_shadow);
    art_oval(62, 89, 36, 12, cream);
    art_oval(62, 89, 31, 9, crema);
    art_oval(62, 89, 27, 7, espresso);
    // Crema spirals and a moving reflection live on the horizontal surface.
    for (uint8_t i = 0; i < 52; i++) {
        int16_t radius = 3 + i / 3;
        int16_t x = 62 + art_wave(i * 8) * radius / 64;
        int16_t y = 89 + art_wave(i * 8 + 60) * radius / 190;
        art_rect(x, y, 2, 1, crema);
    }
    int16_t ripple = art_wave(frame * 2) / 24;
    art_line(43 + ripple, 85, 52 + ripple, 84, 1, cream);
    art_rect(78 - ripple, 91, 5, 1, rim_shadow);

    // Three independently travelling steam ribbons. Each packet grows wider,
    // curls, and fades out before recycling; no hard reset at the top.
    for (uint8_t ribbon = 0; ribbon < 3; ribbon++) {
        for (uint8_t j = 0; j < 80; j++) {
            uint16_t age = (frame * 2 + ribbon * 80 + j * 3) % 240;
            int16_t y = 79 - age * 67 / 240;
            int16_t sway = art_wave(age + frame + ribbon * 40) * (4 + age / 24) / 64;
            int16_t x = 47 + ribbon * 15 + sway;
            uint8_t fade = age < 32 ? age * 4 : (240 - age) / 2;
            art_color_t vapour = {scene.hy, 23, (uint8_t)(42 + fade)};
            art_rect(x - 1, y, 3 + age / 90, 3, (art_color_t){scene.hy, 44, (uint8_t)(39 + fade / 2)});
            art_rect(x, y, 1 + age / 110, 2, vapour);
        }
    }
}

static void draw_bamboo(int16_t x, uint16_t frame, uint8_t depth) {
    int16_t sway = art_wave(frame + x * 3) / (depth ? 24 : 40);
    art_color_t dark = {scene.hg, 164, depth ? 64 : 31};
    art_color_t light = {scene.h, 115, depth ? 127 : 52};
    for (int16_t y = 12; y < 162; y++) {
        int16_t bend = sway * (162 - y) / 150;
        art_rect(x + bend, y, depth ? 5 : 3, 1, dark);
        art_rect(x + bend + 1, y, 1, 1, light);
    }
    for (uint8_t node = 0; node < 4; node++) {
        int16_t y = 30 + node * 33;
        int16_t bx = x + sway * (162 - y) / 150;
        art_rect(bx - 1, y, depth ? 7 : 5, 2, light);
        art_leaf(bx + 2, y, 16 + depth * 4, -12, light);
        art_leaf(bx, y + 4, -14 - depth * 4, -9, dark);
        art_leaf(bx + 2, y, 10, -19, dark);
    }
}

static void draw_panda(uint16_t frame) {
    const art_color_t ink = {scene.hb, 68, 20};
    const art_color_t fur_dark = {scene.h, 45, 43};
    const art_color_t fur_mid = {scene.h, 36, 67};
    const art_color_t ivory = {scene.hg, 20, 235};
    const art_color_t fur_shade = {scene.h, 32, 157};
    const art_color_t fur_light = {scene.hg, 12, 252};
    const art_color_t jade = {scene.hg, 145, 161};
    int16_t breath = art_wave(frame * 2) / 42;
    int16_t nod = art_wave(frame) / 40;
    int16_t chew = art_wave(frame * 12) > 12 ? 1 : 0;
    int16_t head_y = 79 + breath + nod;

    // Atmospheric perspective: dim distant grove, pool of light, sharp stalks.
    for (int16_t y = ANIM_TOP; y <= ANIM_BOTTOM; y += 4) {
        art_rect(0, y, LCD_WIDTH, 4, (art_color_t){scene.hb, scene.sb, (uint8_t)(17 + y / 16)});
    }
    art_oval(70, 74, 45, 61, (art_color_t){scene.h, 118, 36});
    art_oval(72, 65, 32, 45, (art_color_t){scene.h, 109, 41});
    draw_bamboo(6, frame, 0);
    draw_bamboo(35, frame + 40, 0);
    draw_bamboo(99, frame + 80, 0);
    draw_bamboo(124, frame, 0);
    art_oval(65, 163, 64, 17, (art_color_t){scene.hg, 146, 45});
    art_oval(65, 158, 43, 8, ink);

    // Round body, shoulder band, belly light and soft seated feet.
    art_oval(65, 123, 30, 34, ink);
    art_oval(64, 121, 28, 32, fur_dark);
    art_oval(64, 128 + breath, 22, 25, fur_shade);
    art_oval(61, 125 + breath, 19, 23, ivory);
    art_oval(58, 120 + breath, 13, 16, fur_light);
    art_oval(43, 149, 16, 11, ink);
    art_oval(42, 147, 14, 9, fur_dark);
    art_oval(86, 149, 16, 11, ink);
    art_oval(85, 147, 14, 9, fur_dark);
    art_oval(38, 147, 5, 4, fur_mid);
    art_oval(88, 147, 5, 4, fur_mid);

    // Ears sit behind the head. A tiny asymmetrical twitch adds personality.
    int16_t twitch = frame >= 162 && frame < 180 ? art_wave((frame - 162) * 12) / 26 : 0;
    art_oval(43, head_y - 23, 12, 13, ink);
    art_oval(87, head_y - 23 + twitch, 12, 13, ink);
    art_oval(42, head_y - 24, 8, 9, fur_mid);
    art_oval(86, head_y - 24 + twitch, 8, 9, fur_mid);
    art_oval(65, head_y, 33, 29, fur_shade);
    art_oval(63, head_y - 2, 31, 27, ivory);
    art_oval(59, head_y - 6, 24, 21, fur_light);
    // Eye patches are built on diagonals rather than square sprite blocks.
    art_line(47, head_y - 6, 52, head_y + 3, 13, ink);
    art_oval(47, head_y - 6, 7, 7, ink);
    art_oval(52, head_y + 3, 7, 7, ink);
    art_line(79, head_y - 6, 74, head_y + 3, 13, ink);
    art_oval(79, head_y - 6, 7, 7, ink);
    art_oval(74, head_y + 3, 7, 7, ink);
    bool blink = (frame >= 62 && frame < 66) || (frame >= 70 && frame < 73) || (frame >= 192 && frame < 197);
    if (blink) {
        art_line(47, head_y - 1, 53, head_y, 1, ivory);
        art_line(74, head_y, 80, head_y - 1, 1, ivory);
    } else {
        art_oval(51, head_y - 1, 3, 4, fur_shade);
        art_oval(76, head_y - 1, 3, 4, fur_shade);
        art_oval(52, head_y, 2, 3, ink);
        art_oval(77, head_y, 2, 3, ink);
        art_rect(50, head_y - 3, 2, 2, fur_light);
        art_rect(75, head_y - 3, 2, 2, fur_light);
    }
    art_oval(63, head_y + 12, 14, 9, ivory);
    art_oval(63, head_y + 8, 5, 3, ink);
    art_rect(61, head_y + 6, 3, 1, fur_mid);
    art_line(63, head_y + 10, 63, head_y + 15, 1, ink);
    art_line(63, head_y + 15, 59, head_y + 16 + chew, 1, ink);
    art_line(63, head_y + 15, 68, head_y + 15 + chew, 1, ink);

    // Bamboo snack crosses in front of the belly and behind the gripping paw.
    int16_t paw = art_wave(frame * 4) / 38;
    art_line(75, 142, 88 + paw, head_y + 14 + chew, 4, jade);
    art_line(74, 141, 87 + paw, head_y + 13 + chew, 1, (art_color_t){scene.h2, 100, 212});
    art_leaf(83, 118, 21, -12 + paw, jade);
    art_leaf(84, 111, -10, -15, jade);
    art_leaf(87, 105, 16, -9, (art_color_t){scene.hg, 115, 193});
    art_oval(39, 117 + breath, 11, 17, fur_dark);
    art_oval(89 + paw, 119 + breath, 11, 14, ink);
    art_oval(87 + paw, 116 + breath, 9, 11, fur_dark);
    art_line(83 + paw, 110 + breath, 88 + paw, 109 + breath, 1, fur_mid);
    art_line(84 + paw, 114 + breath, 89 + paw, 113 + breath, 1, fur_mid);

    draw_bamboo(13, frame, 1);
    draw_bamboo(116, frame + 40, 1);
    // Foreground grass and slow fireflies reinforce the depth planes.
    for (uint8_t i = 0; i < 9; i++) {
        int16_t x = 5 + i * 16;
        art_leaf(x, 173, -5, -12 - i % 3 * 3, jade);
        art_leaf(x, 173, 7, -9, (art_color_t){scene.h, 150, 95});
    }
    for (uint8_t i = 0; i < 5; i++) {
        int16_t x = 9 + i * 28 + art_wave(frame + i * 48) / 18;
        int16_t y = 22 + i % 3 * 41 + art_wave(frame * 2 + i * 48) / 12;
        uint8_t light = 80 + (art_wave(frame * 2 + i * 48) + 64);
        art_rect(x - 1, y - 1, 3, 3, (art_color_t){scene.hg, 100, (uint8_t)(light / 3)});
        art_rect(x, y, 1, 1, (art_color_t){scene.hg, 40, light});
    }
}
