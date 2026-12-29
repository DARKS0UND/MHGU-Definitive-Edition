/* melody_hud.h: melody_hud.c's step for wystone_ui.c's rGUI fixup wrapper, and its raw .gui helpers (key_badge.c) */
#pragma once
#include <stdint.h>

/* raw .gui of rGUI res, before GU's fixup: custom_panel.gui's melody row gets its strip */
void melody_gui(uint8_t *res);

/* 1 = element elem of the raw .gui f's animation anim is there and called name */
int gui_elem_is(uint8_t *f, uint32_t anim, uint32_t elem, const char *name);
/* a param's value: type 1 a u32, 2 a float, 3 a byte, 4 four floats, 7 a texture ID (u32) */
struct gui_val { const char *name; uint8_t type; const void *v; };
/* raw .gui of rGUI res, before GU's fixup: its animation anim gets one more element after its last, a copy of element
 * src with the n values v (type 4 first: the file's vectors are 16-aligned) and without src's per-sequence overrides,
 * linked after element link, the last of its siblings (the next animations' objects move up one). The file is copied
 * into a larger one from the resource's own allocator, as wystone_ui.c's gui_patch. Returns the element's number,
 * 0 = the file is as it was */
uint32_t gui_add_object(uint8_t *res, uint32_t anim, uint32_t src, uint32_t link, const struct gui_val *v, uint32_t n);
