/* options.c: "Quest End Skip", a row of GU's Options > Game list: On, No Banner (L + R + + still ends the wait after a
 * quest, quest_banner.c shows nothing) or Off (GU's own quest end; resultskip.c quest_wait_c reads it).
 *
 * The list is cUIOOptionWindowForGame (vtable 0x1772c88, 41 slots; C): slot 24 gives the number of rows, 27, shown 8 a
 * page, so the last page has 3: L Stick Controls and the two resets. Ours goes above the resets (the maintainer,
 * 2026-12-30), which GU still sees at their own rows; no .gui changes. Slot 26 fills a row's record, 27 reads its
 * value, 29 writes it at each left / right (B writes the old one back), 30 sets GU's defaults (both resets), 36 draws
 * the page and its help text. A row of kind 8 shows its record's own choice texts. Its newInstance 0x5e6efc, the one
 * place that sets this vtable, gets a copy at its vptr store 0x5e6f3c (r1 = GU's vptr).
 *
 * The value is a byte of the character (sUserInfo's reserved block, notes/save-store.md), saved with it: 0 = On, so a
 * save from before the row, or a new character, has the skip. */
#include "game.h"
#include "util.h"
#include "wystone_ui.h"
#include "options.h"

enum { R0, R1, R2, R3, R4, R5, R12, LR };

#define USERINFO     0x1897f78u   /* sUserInfo: the loaded character (save.c, items.c) */
#define QUEST_SKIP   0x369au      /* after wystone_ui.c's pairs */

#define GAME_VT      0x1772c88u
#define GAME_SLOTS   41
#define GU_ROWS      27
#define OUR_PAGE     3            /* 0-based, 8 rows a page */
#define OUR_ROW      1
#define KIND_TEXTS   8
#define CUR_ROW      0x59         /* u8 */
#define CUR_PAGE     0x5c         /* u16 */

#define MSG_MGR      0x1899220u   /* the message getters' object (GOT 0x1838bd4) */
#define MSG_OPTIONS  9            /* StartMenuMsg */
#define MSG_ON       525          /* not 140 / 141: "show" / "don't show" in Traditional Chinese */
#define MSG_OFF      526

struct opt_row {
    const char *name;
    uint32_t kind;
    uint8_t wrap;                 /* left of the first choice = the last */
    uint16_t min, max;
    uint8_t n;
    const char *choice[16];
};
_Static_assert(offsetof(struct opt_row, max) == 0xc && offsetof(struct opt_row, choice) == 0x10, "GU's row record");

typedef const char *(*msg_t)(void *mgr, uint32_t table, uint32_t id);
typedef void (*row_fill_t)(void *ui, struct opt_row *out, uint32_t page, uint32_t row);
typedef uint32_t (*row_get_t)(void *ui, uint32_t page, uint32_t row);
typedef void (*row_set_t)(void *ui, uint32_t page, uint32_t row, struct opt_row *r, uint32_t value);
typedef void (*ui_t)(void *ui);
#define gu_msg       FN(msg_t, 0x55bc4c)
#define gu_fill      FN(row_fill_t, 0x5e7558)
#define gu_get       FN(row_get_t, 0x5e7d34)
#define gu_set       FN(row_set_t, 0x5e8130)
#define gu_defaults  FN(ui_t, 0x5e8550)
#define gu_draw      FN(ui_t, 0x5e87d0)       /* the page (0x5e635c), then the cursor row's help text */
#define gu_draw_page FN(ui_t, 0x5e635c)

/* items.c LANGS order; On and Off are GU's texts, the help's "Off" too. GU's help texts have up to 3 lines of 57 */
static const struct { const char *name, *no_banner, *help; } s_text[7] = {
    { "Quest End Skip", "No Banner",
      "Press L, R and + after a quest to skip the wait.\r\n"
      "No Banner: the countdown is hidden, the skip still works.\r\n"
      "Off: no countdown and no skip." },
    { "Passer fin de quête", "Sans bandeau",
      "L, R et + après une quête : passer l'attente.\r\n"
      "Sans bandeau : compte à rebours masqué, raccourci actif.\r\n"
      "Non : ni compte à rebours, ni raccourci." },
    { "Questende kürzen", "Ohne Banner",
      "L, R und + nach einer Quest: Wartezeit überspringen.\r\n"
      "Ohne Banner: kein Countdown, Überspringen bleibt aktiv.\r\n"
      "Aus: kein Countdown und kein Überspringen." },
    { "Salta fine missione", "Senza avviso",
      "L, R e + dopo una missione: salta l'attesa.\r\n"
      "Senza avviso: niente conto alla rovescia, salto attivo.\r\n"
      "No: niente conto alla rovescia e niente salto." },
    { "Saltar fin de misión", "Sin aviso",
      "L, R y + tras una misión: salta la espera.\r\n"
      "Sin aviso: se oculta la cuenta atrás, el salto funciona.\r\n"
      "No: sin cuenta atrás y sin salto." },
    { "跳過任務結束等待", "不顯示提示",
      "任務結束後同時按 L、R 和 + 可跳過等待時間。\r\n"
      "不顯示提示：隱藏倒數，仍可跳過。\r\n"
      "OFF：不顯示倒數，也不能跳過。" },
    { "跳过任务结束等待", "不显示提示",
      "任务结束后同时按 L、R 和 + 可跳过等待时间。\r\n"
      "不显示提示：隐藏倒数，仍可跳过。\r\n"
      "OFF：不显示倒数，也不能跳过。" },
};

static uint32_t s_vt[2 + GAME_SLOTS];     /* offset-to-top, RTTI, the slots */
static int s_vt_ok;

static uint8_t *value(void) { return *(uint8_t **)MAIN(USERINFO) + QUEST_SKIP; }
static int ours(uint32_t page, uint32_t row) { return page == OUR_PAGE && row == OUR_ROW; }
static uint32_t gu_row(uint32_t page, uint32_t row) { return page == OUR_PAGE && row > OUR_ROW ? row - 1 : row; }

uint32_t quest_skip_option(void) { return *value(); }

static uint32_t rows(void *ui)
{
    (void)ui;
    return GU_ROWS + 1;
}

static void row_fill(void *ui, struct opt_row *out, uint32_t page, uint32_t row)
{
    if (!ours(page, row)) {
        gu_fill(ui, out, page, gu_row(page, row));
        return;
    }
    void *msg = *(void **)MAIN(MSG_MGR);
    out->name = s_text[wui_lang()].name;
    out->kind = KIND_TEXTS;
    out->wrap = 1;
    out->min = QUEST_SKIP_ON;
    out->max = QUEST_SKIP_OFF;
    out->n = 3;
    out->choice[QUEST_SKIP_ON] = gu_msg(msg, MSG_OPTIONS, MSG_ON);
    out->choice[QUEST_SKIP_NO_BANNER] = s_text[wui_lang()].no_banner;
    out->choice[QUEST_SKIP_OFF] = gu_msg(msg, MSG_OPTIONS, MSG_OFF);
}

static uint32_t row_get(void *ui, uint32_t page, uint32_t row)
{
    return ours(page, row) ? *value() : gu_get(ui, page, gu_row(page, row));
}

static void row_set(void *ui, uint32_t page, uint32_t row, struct opt_row *r, uint32_t v)
{
    if (!ours(page, row)) {
        gu_set(ui, page, gu_row(page, row), r, v);
        return;
    }
    *value() = (uint8_t)v;
    logf("mhgu-de: options: quest end skip = %u", v);
}

static void defaults(void *ui)
{
    gu_defaults(ui);
    *value() = QUEST_SKIP_ON;
}

static void draw(void *ui)
{
    uint32_t page = FIELD(uint16_t, ui, CUR_PAGE), row = FIELD(uint8_t, ui, CUR_ROW);
    if (ours(page, row)) {
        gu_draw_page(ui);
        wui_help(s_text[wui_lang()].help);
        return;
    }
    FIELD(uint8_t, ui, CUR_ROW) = (uint8_t)gu_row(page, row);     /* a reset's own help text */
    gu_draw(ui);
    if (gu_row(page, row) == row) return;
    FIELD(uint8_t, ui, CUR_ROW) = (uint8_t)row;                   /* the page again, its cursor on the row */
    gu_draw_page(ui);
}

/* newInstance's vptr store */
int options_new_c(uint32_t *regs)
{
    if (s_vt_ok && regs[R1] == MAIN(GAME_VT)) regs[R1] = (uint32_t)(uintptr_t)&s_vt[2];
    return 0;
}

/* module_init, before any menu */
void options_init(void)
{
    const uint32_t *gu = (const uint32_t *)MAIN(GAME_VT - 8);
    for (int k = 0; k < 2 + GAME_SLOTS; k++) s_vt[k] = gu[k];
    s_vt_ok = s_vt[2 + 26] == MAIN(0x5e7558);
    s_vt[2 + 24] = (uint32_t)(uintptr_t)rows;
    s_vt[2 + 26] = (uint32_t)(uintptr_t)row_fill;
    s_vt[2 + 27] = (uint32_t)(uintptr_t)row_get;
    s_vt[2 + 29] = (uint32_t)(uintptr_t)row_set;
    s_vt[2 + 30] = (uint32_t)(uintptr_t)defaults;
    s_vt[2 + 36] = (uint32_t)(uintptr_t)draw;
    logf("mhgu-de: options vtable copy at %x: %s", (uint32_t)(uintptr_t)&s_vt[2],
         s_vt_ok ? "ok" : "NOT used (GU's slot 26 is not its row fill: no Quest End Skip row)");
}
