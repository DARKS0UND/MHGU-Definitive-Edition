/* key_badge.h: key_badge.c's step for wystone_ui.c's rGUI fixup wrapper */
#pragma once
#include <stdint.h>

/* raw .gui of rGUI res, before GU's fixup: counter.gui's quest rows get their badge */
void key_gui(uint8_t *res);
