/* The input delay of the game's own netcode: the setting, and the game's own choice (net.h; hle_online_delay.c puts it in the game). */
#include <stdio.h>
#include <stdlib.h>
#include "core/config_folder.h"
#include "core/host.h"
#include "core/saved.h"
#include "core/settings.h"
#include "net/net.h"

#define DELAY_MAX 25

static volatile LONG last_auto = -1;   /* the game's own choice at the last set-up, for the menu */

/* -1: auto (the game's), else 0..25 */
int online_delay_setting(void) {
    char line[32] = "";
    if (!saved_get(SAVED_online_delay, line, sizeof line) || !line[0]) return -1;
    if (line[0] < '0' || line[0] > '9') return -1;
    int v = atoi(line);
    return v < 0 ? -1 : v > DELAY_MAX ? DELAY_MAX : v;
}

int online_delay_last_auto(void) { return (int)last_auto; }
void online_delay_auto_note(int frames) { InterlockedExchange(&last_auto, frames); }
