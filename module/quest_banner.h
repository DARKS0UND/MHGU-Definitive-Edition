/* quest_banner.h: the quest-end wait's banner (quest_banner.c) */
#pragma once
#include <stdint.h>

/* raw .gui of rGUI res, before GU's fixup (wystone_ui.c gui_fixup): hud3_popup.gui gets the banner's objects */
void banner_gui(uint8_t *res);
/* each frame of the wait (resultskip.c quest_wait), left frames to go: the banner is up, unless the player turned it
 * off (options.c) */
void quest_banner(int32_t left);
/* the HUD hud is being hidden slot by slot (melody_hud.c hud_hide): the banner too */
void quest_banner_hide(void *hud);
