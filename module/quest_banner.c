/* quest_banner.c: "Return in 58 s  L+R++  Skip" at the bottom left of the quest HUD, while the quest-end wait that
 * L + R + + ends (resultskip.c) counts down (the maintainer's choice, 2026-12-29, on a mockup).
 *
 * It is a second one of GU's item popups, cUIOPopIcon (DTI 0x189e698, hud3_popup.gui, the HUD's slot 9), with a GUI of
 * its own (creation flag 2, as melody_hud.c's list): the frame, its dark ground and a line of text are added to the
 * file's one animation as it loads, hidden, so GU's popup stays as it was; the banner shows them and hides GU's. Its
 * vtable is a copy whose slot 19 is the base class's empty update: GU's (0x60eba0) would follow the hunter.
 *
 * It takes the HUD's slot 0x16, empty until GU's "Quest Complete" stamp (cUIOQuestStamp): 0x667108 creates that one in
 * the wait's next step (0x6a1674), and 0x65ca84 deletes what the slot holds, so the banner goes with it. It is hidden
 * before that with the rest of the HUD (0x55e2bc -> 0x6667dc), and while GU hides the Hunter Arts and the item bar
 * (0x666128: its menus, whose help box takes the bottom left).
 *
 * At 16:10 with UIAnchor Edges MHGU Recomp (0.24.2) puts each group of UI draws at one edge, and starts a new group
 * 470 units from the last one (its ui_group_add): the banner, near the bottom, is never in the quest clock's. */
#include "game.h"
#include "util.h"
#include "wystone_ui.h"
#include "melody_hud.h"
#include "quest_banner.h"
#include "options.h"

#define UI_MGR      0x1899458u    /* GOT 0x1838bd8 */
#define MGR_HUD     2             /* its unit 2 (+0x150): the quest HUD */
#define SLOT        0x16
#define ARTS_SLOT   0x14          /* the Hunter Arts, cUIOCPanelArtL */
#define SHOWN       0x18          /* cUIObject: shown (event 3) or hidden (4) */
#define OWN_GUI     2             /* creation flag: the object's own cGUI (0x65c2e4) */
#define POP_DTI     0x189e698u
#define POP_VT      0x1774718u
#define POP_SLOTS   24
#define NO_UPDATE   0x56e4d8u     /* cUIObject's slot 19: bx lr */

/* hud3_popup.gui's animation 0 "popup_wind": a null root, seven sprites, the count's ground and its number; the
 * objects after them are the banner's */
#define POP_ANIM    0
#define E_SPRITE    1             /* Txt_icursor: Texture 1, HD_hud00 */
#define E_BUTTON    6             /* Txt_HD_button: Texture 5, HD_custom_pnl2 */
#define E_COUNT     8             /* Txt_count, the root's last child */
#define E_TEXT      9             /* Mes_count */
#define E_GROUND    10            /* ours: the ground, the frame's three pieces, the text */
#define E_LINE      14

/* the banner's centre and size: 720-high units, the Hunter Arts' line */
#define AT_X        186.0f
#define AT_Y        688.0f
#define TEXT_W      309.0f        /* between the frame's ends */

typedef void *(*ui_mgr_t)(void *mgr, uint32_t unit);
typedef void *(*ui_obj_t)(void *unit, uint32_t slot);
typedef void *(*obj_new_t)(void *unit, uint32_t slot, void *dti, void *param, uint32_t flags);
typedef void (*ui_event_t)(void *obj, uint32_t value);
typedef void (*elem_show_t)(void *obj, uint32_t inst, uint32_t elem, uint32_t on);
typedef void (*elem_text_t)(void *obj, uint32_t inst, uint32_t elem, const char *text);
typedef void (*gui_setf_t)(void *gui, uint32_t inst, float v);
#define ui_mgr      FN(ui_mgr_t, 0x55d2b4)
#define ui_obj      FN(ui_obj_t, 0x65cb3c)
#define slot_show   FN(ui_obj_t, 0x65cbe8)        /* both do nothing to an object already so */
#define slot_hide   FN(ui_obj_t, 0x65cc0c)
#define obj_new     FN(obj_new_t, 0x65ca84)
#define ui_event    FN(ui_event_t, 0x56e0f8)
#define elem_show   FN(elem_show_t, 0x56e530)
#define elem_text   FN(elem_text_t, 0x56e808)     /* copies the text (0x56fde0 passes one on its stack) */
#define set_x       FN(gui_setf_t, 0x545a40)
#define set_y       FN(gui_setf_t, 0x545ac0)

/* items.c LANGS order; # = the seconds. GU's tags show the buttons' icons (buttonName: 14 is PAD_START) */
#define KEYS "  <ICON PAD_L>+<ICON PAD_R>+<ICON PAD_START>  "
static const char *const s_text[7] = {
    "Return in # s" KEYS "Skip", "Retour : # s" KEYS "Passer", "Zurück in # s" KEYS "Weiter",
    "Ritorno tra # s" KEYS "Salta", "Regreso: # s" KEYS "Saltar", "# 秒後返回" KEYS "跳過", "# 秒后返回" KEYS "跳过",
};

static int s_gui_ok;                     /* hud3_popup.gui got the banner's objects */
static uint32_t s_vt[2 + POP_SLOTS];     /* offset-to-top, RTTI, the slots */
static uint32_t s_sec;                   /* the seconds on the banner */

/* a sprite of the popup's animation after its object link: rect of the source's texture, size, x of its centre */
static uint32_t sprite(uint8_t *res, uint32_t src, uint32_t link, const float *rect, const float *size, float x,
                       const float *color, uint32_t prio)
{
    static const float y = 0.0f;
    const struct gui_val v[] = {
        { "mTextureRect", 4, rect }, { "Size", 4, size }, { "VertexColor", 4, color },
        { "PosX", 2, &x }, { "PosY", 2, &y }, { "Priority", 1, &prio }, { "Visible", 3, "" },
    };
    return gui_add_object(res, POP_ANIM, src, link, v, sizeof v / sizeof *v);
}

void banner_gui(uint8_t *res)
{
    /* HD_custom_pnl2's dark bar, inside its jagged ends (black at 80 %, here 58 %) */
    static const float ground[4] = { 300.0f, 56.0f, 340.0f, 64.0f }, ground_size[4] = { TEXT_W, 26.0f };
    static const float ground_color[4] = { 255.0f, 255.0f, 255.0f, 186.0f };
    /* HD_hud00's yellow frame, the bowgun ammo list's cursor (hud2_bullet.gui Txt_cursor): its ends as they are, the
     * middle stretched */
    static const float left[4] = { 2.0f, 472.0f, 148.0f, 510.0f }, right[4] = { 148.0f, 472.0f, 294.0f, 510.0f };
    static const float mid[4] = { 143.0f, 472.0f, 153.0f, 510.0f };
    static const float end_size[4] = { 146.0f, 38.0f }, mid_size[4] = { 57.0f, 38.0f };
    static const float frame_color[4] = { 250.0f, 240.0f, 215.0f, 255.0f };
    static const float text_size[4] = { TEXT_W, 38.0f }, text_color[4] = { 248.0f, 238.0f, 213.0f, 255.0f };
    const struct gui_val text[] = { { "Size", 4, text_size }, { "Color", 4, text_color }, { "Visible", 3, "" } };
    uint8_t *f = FIELD(uint8_t *, res, 0x64);
    if (!gui_elem_is(f, POP_ANIM, 0, "popup_wind")) return;      /* not hud3_popup.gui */
    s_gui_ok = gui_elem_is(f, POP_ANIM, E_SPRITE, "Txt_icursor") &&
               gui_elem_is(f, POP_ANIM, E_BUTTON, "Txt_HD_button") &&
               gui_elem_is(f, POP_ANIM, E_COUNT, "Txt_count") && gui_elem_is(f, POP_ANIM, E_TEXT, "Mes_count") &&
               sprite(res, E_BUTTON, E_COUNT, ground, ground_size, 0.0f, ground_color, 0) == E_GROUND &&
               sprite(res, E_SPRITE, E_GROUND, left, end_size, -101.5f, frame_color, 4) == E_GROUND + 1 &&
               sprite(res, E_SPRITE, E_GROUND + 1, mid, mid_size, 0.0f, frame_color, 4) == E_GROUND + 2 &&
               sprite(res, E_SPRITE, E_GROUND + 2, right, end_size, 101.5f, frame_color, 4) == E_GROUND + 3 &&
               gui_add_object(res, POP_ANIM, E_TEXT, E_GROUND + 3, text, sizeof text / sizeof *text) == E_LINE;
    if (!s_gui_ok) logf("mhgu-de: quest banner: hud3_popup.gui has another layout: no banner");
}

static uint8_t *banner_new(void *hud)
{
    uint8_t *o = obj_new(hud, SLOT, (void *)MAIN(POP_DTI), 0, OWN_GUI);
    if (!o) return 0;
    const uint32_t *gu = (const uint32_t *)MAIN(POP_VT - 8);
    for (uint32_t k = 0; k < 2 + POP_SLOTS; k++) s_vt[k] = gu[k];
    s_vt[2 + 19] = MAIN(NO_UPDATE);
    FIELD(uint32_t, o, 0) = (uint32_t)(uintptr_t)&s_vt[2];
    ui_event(o, 1);                      /* as uUIHud_vt18 for each of its objects */
    ui_event(o, 2);
    set_x(FIELD(void *, o, 0x24), 0, AT_X);
    set_y(FIELD(void *, o, 0x24), 0, AT_Y);
    for (uint32_t k = E_SPRITE; k <= E_LINE; k++) elem_show(o, 0, k, k >= E_GROUND);
    s_sec = 0;
    logf("mhgu-de: quest banner: shown");
    return o;
}

void quest_banner(int32_t left)
{
    void *hud = ui_mgr(*(void **)MAIN(UI_MGR), MGR_HUD);
    if (!hud || !s_gui_ok) return;
    uint8_t *o = ui_obj(hud, SLOT);
    uint32_t sec = ((uint32_t)left + 59) / 60;
    int on = quest_skip_option() == QUEST_SKIP_ON;     /* may change in the wait: the Start menu opens in it */
    if (!o && on) o = banner_new(hud);
    if (!o) return;
    if (on && ((uint8_t *)ui_obj(hud, ARTS_SLOT))[SHOWN]) slot_show(hud, SLOT);
    else slot_hide(hud, SLOT);
    if (sec == s_sec) return;
    s_sec = sec;
    char buf[128], *p = buf;
    for (const char *t = s_text[wui_lang()]; *t; t++) {
        if (*t != '#') {
            *p++ = *t;
            continue;
        }
        if (sec >= 10) *p++ = (char)('0' + sec / 10 % 10);
        *p++ = (char)('0' + sec % 10);
    }
    *p = 0;
    elem_text(o, 0, E_LINE, buf);
}

void quest_banner_hide(void *hud)
{
    const uint32_t *o = ui_obj(hud, SLOT);
    if (o && *o == (uint32_t)(uintptr_t)&s_vt[2]) slot_hide(hud, SLOT);     /* else GU's stamp */
}
