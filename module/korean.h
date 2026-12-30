/* korean.h: the mod's text under the Korean fan patch (korean.c) */
#pragma once
#include <stdint.h>

/* 1 = the game's English text is the patch's Korean, and the mod has its own (lang/ko.toml) */
int korean(void);
/* port.c pool(): once, before the first data file loads */
void korean_look(void);
/* items.c, for every text file the game loads: one of our quests' reads Korean */
void korean_quest(uint8_t *msg, const char *path);
