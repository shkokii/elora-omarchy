// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "../keymap/config.h"

#ifdef QUANTUM_PAINTER_ST7789_ENABLE
// Load the Halcyon defaults first so both TFT and backlight use the override.
#    include <splitkb/config.h>
#    undef HLC_BACKLIGHT_TIMEOUT
#    define HLC_BACKLIGHT_TIMEOUT (60UL * 60UL * 1000UL)
#endif

// Palette + exact LED accent + scene flags, committed atomically on both halves.
#define RPC_M2S_BUFFER_SIZE 48
