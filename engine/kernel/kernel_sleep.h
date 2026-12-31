/* A guest thread's sleep that need not be slept: asked for each SleepThread of a positive time, on the thread that asks to sleep.
 * 1: it only yields. NULL: every sleep is slept. Set before a guest thread runs (EV_MODULES). */
#pragma once
#include "include/engine/recomp.h"

extern int (*kernel_sleep_skip)(u64 ns);
