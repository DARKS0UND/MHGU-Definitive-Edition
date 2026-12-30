/* options.h: our row in GU's Options > Game list (options.c) */
#pragma once
#include <stdint.h>

enum { QUEST_SKIP_ON, QUEST_SKIP_NO_BANNER, QUEST_SKIP_OFF };

/* the loaded character's choice: L + R + + after a quest (resultskip.c) and its banner (quest_banner.c) */
uint32_t quest_skip_option(void);
