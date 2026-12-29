/* key_badge.c: a badge on the quest boards' key and urgent quests, red until the quest is cleared, then grey.
 *
 * Which quests: GU's own quest list says it (quest_group in memory, quest.c): an entry's group byte +8 is 1..10 for the
 * village stars' key quests, 11..17 and 19..22 for the hub's, 25..33 and 35..46 for the village's and the hub's urgent
 * quests, 47..54 for the village star 3 requests that come in pairs, 0 or 127 and up for the others. The village and
 * hub Low / High groups match what the unlock scripts ask for (script\check_quest_unlocked and the NPCs' talk
 * records); the G-rank ones are taken as GU lists them. Those scripts also ask for the 12 requests of s_need before the
 * village's star 6, which the list leaves in group 0.
 *
 * Drawing: the boards' rows are the instances 0x10..0x17 of counter.gui, all playing its animation 5 "list_S". It gets
 * one more element as the file loads (key_gui), hidden there, a copy of the request bubble with the symbol of GU's own
 * "Quest Counter" title. 0x616ba0 draws every star board each frame through 0x616cb0; the hook after that call shows
 * the element on the rows that need it. The other lists on the same rows (Special Permits 0x618324, 0x618b58,
 * 0x618c54) give them other states (0x56e538), and a new state puts a row's elements back to the file's: the badge
 * hidden.
 *
 * The Forge plugin Key Quest Markers draws badges of its own on these rows, whose layout it checks: with its hook on
 * 0x616cb0 in place the file is left alone and there is no badge of ours. */
#include "game.h"
#include "util.h"
#include "frenzy.h"      /* HI_ENTRY */
#include "melody_hud.h"
#include "port.h"
#include "key_badge.h"

/* the badge's colours (R, G, B, alpha from the low byte): the art is white with a black shadow */
#define RED          0xff1020e0u
#define GREY         0xff9a9a9au

#define BOARD_DRAW   0x616cb0u
#define BOARD_WORD   0xe92d4ff0u     /* its first instruction, push {r4-r11, lr} */
#define A_ROW        5
#define E_BUBBLE     3               /* Tex_icon_hukidasi: 32 x 32 at 365, 2 */
#define E_TICKET     9               /* Null_ticket, the last child of the row's Null */
#define ROW0         0x10u           /* the rows' instances (GU's table 0x1635158) */
#define ROWS         8
static const uint32_t s_lobby00 = 22;     /* counter.gui's texture ID of HD_lobby00 */
/* the symbol of the "Quest Counter" title, 136..198 x 344..406 there (HD UI 2.4.5's too), and a texel around it */
static const float s_rect[4] = { 135.0f, 343.0f, 199.0f, 407.0f };
static const float s_size[4] = { 34.0f, 34.0f, 0.0f, 0.0f };
static const float s_y = 1.0f;            /* centred on the bubble */
/* the badge's x: left of the CLEAR stamp (from 408), or of the request bubble (from 365) on a row that shows it. The
 * widest of these quests' names ends at 356 and 319 there (GU's font, five languages) */
#define X_PLAIN      368.0f
#define X_BUBBLE     329.0f
#define BUBBLE_TYPES 0x11e0u         /* the record's +0xd types with a bubble, as 0x616cb0 tests them */

typedef void (*elem_show_t)(uint32_t ui, uint32_t inst, uint32_t elem, uint32_t on);
typedef void (*elem_colour_t)(uint32_t ui, uint32_t inst, uint32_t elem, uint32_t colour);
typedef void (*elem_x_t)(void *gui, uint32_t inst, uint32_t elem, float x);
#define elem_show    FN(elem_show_t, 0x56e530)
#define elem_colour  FN(elem_colour_t, 0x56e6fc)
#define elem_x       FN(elem_x_t, 0x545c78)      /* the sprite's +0x80 (0xa4ab2c) */

static const uint16_t s_need[] = { 219, 220, 224, 225, 229, 230, 318, 323, 328, 504, 508, 510 };
static uint32_t s_elem;              /* the badge's element number, 0 = counter.gui has none */

void key_gui(uint8_t *res)
{
    uint8_t *f = FIELD(uint8_t *, res, 0x64);
    if (!gui_elem_is(f, A_ROW, 0, "list_S")) return;        /* not counter.gui */
    s_elem = 0;
    if (*(const uint32_t *)MAIN(BOARD_DRAW) != BOARD_WORD) {
        logf("mhgu-de: key quest badges: another mod draws on the quest board, ours stay off");
        return;
    }
    const struct gui_val v[] = {
        { "mTextureRect", 4, s_rect }, { "Size", 4, s_size }, { "PosY", 2, &s_y },
        { "Texture", 7, &s_lobby00 }, { "Visible", 3, "" },
    };
    if (gui_elem_is(f, A_ROW, E_BUBBLE, "Tex_icon_hukidasi") && gui_elem_is(f, A_ROW, E_TICKET, "Null_ticket"))
        s_elem = gui_add_object(res, A_ROW, E_BUBBLE, E_TICKET, v, sizeof v / sizeof *v);
    if (!s_elem) logf("mhgu-de: key quest badges: counter.gui has another layout: no badges");
}

/* a row's quest: 1 = a key or urgent quest; pair = the other quest of its pair when either opens star 6 (319 / 320,
 * 324 / 325, 329 / 330 in groups 49..54; 308 and 309, groups 47 and 48, are both asked for) */
static struct { uint32_t id, pair; int key; } s_row[ROWS];

static void row_quest(uint32_t k, uint32_t id)
{
    uint32_t g = quest_group_of(id);
    s_row[k].id = id;
    s_row[k].key = g >= 1 && g <= 54;
    s_row[k].pair = g >= 49 && g <= 54 ? (g & 1 ? id + 1 : id - 1) : 0;
    for (uint32_t i = 0; i < sizeof s_need / sizeof *s_need; i++) s_row[k].key |= s_need[i] == id;
}

/* 0x616c00, after 0x616ba0's call: r8 the UI, r6 the rows' quest records (0 = no more rows), [sp, #0x30] the rows'
 * CLEAR flags */
HI_ENTRY(board_keys)
{
    const uint32_t *rec = (const uint32_t *)hi[0];
    const uint8_t *cleared = (const uint8_t *)regs[8 + 12];
    uint32_t ui = hi[2];
    for (uint32_t k = 0; s_elem && k < ROWS && rec[k]; k++) {
        uint32_t id = FIELD(uint32_t, rec[k], 8), type = FIELD(uint8_t, rec[k], 0xd);
        if (s_row[k].id != id) row_quest(k, id);     /* the list's walk only when the page changes */
        elem_show(ui, ROW0 + k, s_elem, (uint32_t)s_row[k].key);
        if (!s_row[k].key) continue;
        int done = cleared[k] || (s_row[k].pair && questCleared(*(uint8_t **)MAIN(0x1897f78u) + 0x42c, s_row[k].pair));
        elem_colour(ui, ROW0 + k, s_elem, done ? GREY : RED);
        elem_x(FIELD(void *, ui, 0x24), ROW0 + k, s_elem, type < 13 && BUBBLE_TYPES >> type & 1 ? X_BUBBLE : X_PLAIN);
    }
    return 0;
}
