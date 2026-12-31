/* itembox.c: the Item Box's slots 2300..4599 (notes/item-box.md "Built"). sItemBox grows in place (build.py
 * ITEM_BOX_WORDS: 4600 slots over GU's box and old sorted copy, GU's own formula doubled); GU's save keeps slots
 * 0..2299 and the mod's file (savefile.c, modsave.c's extension record) the rest. Here: the loader lays them back,
 * the load logs the box, and the TEST_BOX_FILL build fills it. */
#include "port.h"
#include "game.h"
#include "util.h"
#include "modsave.h"

enum { R0, R1, R2, R3, R4, R5, R12, LR };

#define BOX 0x1a                    /* sItemBox +0x1a: {u16 id, s16 count} per slot */
#define EXT (BOX + 4 * MS_EXT_N)    /* slot 2300: 2-byte aligned only */

typedef uint32_t (*box_slots_t)(void);                       /* 0x198f04: the character's slot count (doubled) */
typedef const uint8_t *(*item_record_t)(void *mgr, uint32_t id);   /* 0x194228: rItemData record, 0 past the table */

static uint8_t *box_global(void) { return *(uint8_t **)MAIN(0x1858438); }

const uint8_t *itembox_ext_live(void) { return box_global() + EXT; }

/* 0x19a4ec(box, stream) entry, inside a character's parse: GU's loader reads slots 0..2299 next and never touches
 * the rest, which still hold the last character's stacks: cleared, then the mod file's extension laid over */
int item_box_load_c(uint32_t *regs)
{
    uint8_t *x = (uint8_t *)regs[R0] + EXT;
    const uint8_t *m = save_parsed_ext();
    uint32_t n = 0, last = 0;
    for (uint32_t i = 0; i < 2 * MS_EXT_N; i++) {
        uint16_t v = m ? (uint16_t)(m[2 * i] | m[2 * i + 1] << 8) : 0;
        FIELD(uint16_t, x, 2 * i) = v;
        if (!(i & 1) && v) n++, last = MS_EXT_N + i / 2;
    }
    logf("mhgu-de: item box: slots %u..%u cleared, %u stack(s) laid from the mod's file%s (last slot %u)", MS_EXT_N,
         2 * MS_EXT_N - 1, n, m ? "" : " (none merged)", last);
    return 0;
}

/* 0x199048(box, id), the total count of id, replaced: GU's loop recomputes the slot count (a call of 0x525878) on every
 * slot. The Item Box's patched words put the method in MHGU Recomp's interpreter, where each of those calls crosses
 * back into native code: ~78000 instructions a call at 4600 slots, and the smithy asks it for every material it
 * shows (its frame drop, 2026-12-08). The same sum (s16 counts of the slots whose u16 ID equals r1) with the count
 * read once */
int item_box_total_c(uint32_t *regs)
{
    const uint8_t *s = (const uint8_t *)regs[R0] + BOX;
    uint32_t id = regs[R1], n = FN(box_slots_t, 0x198f04)();
    int32_t sum = 0;
#pragma clang loop vectorize(disable) interleave(disable)   /* no NEON widening adds: MHGU Recomp cannot run them */
    for (uint32_t k = 0; k < n; k++)
        if (FIELD(uint16_t, s, 4 * k) == id) sum += FIELD(int16_t, s, 4 * k + 2);
    regs[R0] = (uint32_t)sum;
    return 1;
}

/* 0x198da8(box, mode) entry, GU's new-character init (one caller, 0x5217d0): mode != 1 clears GU's 2300 slots, mode
 * 1 works on the box as it is (sells rarity 3+). Slots 2300.. still hold the last character's stacks: cleared, as
 * GU's box never had them, and the live box is the new character's (savefile.c) */
int item_box_new_c(uint32_t *regs)
{
    uint8_t *x = (uint8_t *)regs[R0] + EXT;
    for (uint32_t i = 0; i < 2 * MS_EXT_N; i++) FIELD(uint16_t, x, 2 * i) = 0;
    save_box_new();
    logf("mhgu-de: item box: new character (mode %u): slots %u..%u cleared", regs[R1], MS_EXT_N, 2 * MS_EXT_N - 1);
    return 0;
}

/* after the character's parse (savefile.c save_parsed_c, sUserInfo loaded): what the playtest log needs */
void itembox_loaded(void)
{
    uint8_t *box = box_global();
    uint32_t slots = FN(box_slots_t, 0x198f04)(), held = 0, past = 0, beyond = 0;
#ifdef TEST_BOX_FILL
    /* test: every empty slot up to the slot count gets 99 of a vanilla item (IDs below the mod's range, with a
     * record, no +0x17 flag: GU's 999-total items), cycling through them */
    void *mgr = *(void **)MAIN(0x18583a8);
    uint32_t id = 0, filled = 0, filled_past = 0;
    for (uint32_t k = 0; k < slots && k < 2 * MS_EXT_N; k++) {
        if (FIELD(uint16_t, box, BOX + 4 * k)) continue;
        const uint8_t *rec = 0;
        for (uint32_t tries = 0; !rec && tries < 2888; tries++) {
            id = id % 2888 + 1;
            rec = FN(item_record_t, 0x194228)(mgr, id);
            if (rec && (rec[0x17] || id == 93)) rec = 0;
        }
        if (!rec) break;
        FIELD(uint16_t, box, BOX + 4 * k) = (uint16_t)id;
        FIELD(int16_t, box, BOX + 4 * k + 2) = 99;
        filled++;
        filled_past += k >= MS_EXT_N;
    }
    logf("mhgu-de: item box: TEST_BOX_FILL: %u empty slot(s) filled with 99 each, %u of them past slot %u", filled,
         filled_past, MS_EXT_N - 1);
#endif
    for (uint32_t k = 0; k < 2 * MS_EXT_N; k++) {
        if (!FIELD(uint16_t, box, BOX + 4 * k)) continue;
        held++;
        past += k >= MS_EXT_N;
        beyond += k >= slots;
    }
    logf("mhgu-de: item box: %u slots (%u pages), %u stack(s) held, %u past slot %u, %u past the slot count", slots,
         (slots + 99) / 100, held, past, MS_EXT_N - 1, beyond);
}

/* Gear in a lobby (#132, notes/item-box.md "Gear in a lobby"): the partners see what this player's own screen shows,
 * from the moment it shows it.
 *
 * Receiving. GU's handler for a member's player-data packet (0x202894, a Prowler's 0x2036d0; r1 = the packet, its
 * equipment at +8, r2 = the member) stores it in the member's slot (0x274400, a raw copy) and recomputes the stats, but
 * nothing tells the member's hunter its look changed. Before the handler runs:
 * - another look: GU's in-place rebuild 0x27697c re-creates the hunter from the packet (kill, store, 0x275a68, the old
 *   hunter's state copied), as GU does when its own hunter changes weapon type (0x2861f0 -> vt+0x160 = 0x27c718), the
 *   old one kept on screen until the new one shows (keep_old). Swapping only the changed pieces, as GU does for its own
 *   hunter (the change mask +0x2480 -> 0x2861f0 -> 0x2899fc), hides the whole hunter until they are loaded: the request
 *   clears its ready bit (0x289a9c), and a hunter that is not ready is not drawn (0x27c2a0, 0x27bdd8). Seen in game
 *   (2026-12-31) as a flash at each armor change;
 * - only other colours: 0x289ae0 puts them on the loaded parts, as GU's own colour screens do. */
#define PLAYERS      0x1885b58u   /* sPlayer (GOT 0x1838d80): +0x1c + 4 x member = its hunter */
#define PALICOES     0x1885468u   /* sOtomo (GOT 0x1838bbc): +0x1c its Palicoes, +0x15ac the members' slots */
#define NET          0x18843f0u   /* the net manager (GOT 0x1838d7c) */
#define SESSION      0x188ca48u   /* (GOT 0x1838bb4) 0x3f8398(it) = this player's member index */
#define VILLAGE      0x18979f0u   /* (GOT 0x1838fc0) +0x3d1: set in a lobby, where 0x274710 creates members */
#define VIL_STATE    0x1e0        /* the village's state (0x50adfc requests one) */
#define PL_MEMBER    0x1051       /* a hunter's member index */
#define PL_EQUIP     0x13c4       /* a hunter's equipment: for a member, its slot or 0 */
#define PL_KIND      0x13c8       /* 1 = a member's hunter (0x275a68) */
#define PL_PARTS     0x2384       /* its 9 part loaders (0 = none): state +0x1378, idle <= 1, model +0x1380 */
#define PL_CHANGED   0x2480       /* its change mask: bit k = worn entry k */
#define PL_SHOW      0x272d       /* 0 until its owner's answer (0x204130), then +0x272e = on screen (0x28cdcc) */
#define PL_ON_SCREEN 0x272e
#define PL_ASKED     0x272f       /* it asked its owner, once (0x28cd38; a Palico 0x265310) */
#define CAT_MEMBER   0x273c       /* a Palico's member index */
#define EQ_SIZE      0x560        /* the slot stride */
#define EQ_PALICO    0x300        /* bit 0: the member's Palico is out (0x26fe44) */
#define EQ_WEAPON    0x4d4        /* weapon type, 15 = Prowler */
#define EQ_GENDER    0x4d8
#define EQ_COLOURS   0x4e0        /* 9 RGBA words */
#define WORN(k)      (0x18 + 0x2c * (k))   /* worn entry k (0xe0d90 on the struct's +4); its bytes 4..0x27 travel */

#ifndef GEAR_REFRESH_OFF
#define NET_ONLINE   0x63e        /* 0x227ba8 */
#define NET_MEMBER   0xa90        /* + 4 x member: 1 = in the hub, 2 = in their room, 3 / 4 = quest gate, 0 = none */
#define NET_RESEND   0x1625a      /* a screen changed the gear (0x22e474): the data goes out again */
#define TICKS_S      19200000u

typedef void (*rebuild_t)(void *players, void *hunter, const void *equip);
typedef int (*unit_test_t)(void *unit);
typedef void (*unit_fn_t)(void *unit);
typedef void (*palico_kill_t)(void *palicoes, int member);
typedef int (*own_member_t)(void *session);
typedef void *(*net_msg_t)(void *net, uint32_t id);
typedef void (*msg_send_t)(void *obj, uint32_t channel, const void *msg, uint32_t mode);

/* a unit made and not killed: GU's test before it uses one of these pointers (0x258b38) */
static int alive(const uint8_t *u) { return u && (FIELD(uint32_t, u, 0xc) & 7) - 1 < 2; }

static int unit_ready(uint8_t *u) { return (*(unit_test_t **)u)[0x88 / 4](u) == 1; }

static uint8_t *member_hunter(int m) { return FIELD(uint8_t *, *(uint8_t **)MAIN(PLAYERS), 0x1c + 4 * m); }

/* member m's Palico unit, 0 = none out */
static uint8_t *member_palico(int m)
{
    for (int i = 0; i < 4; i++) {
        uint8_t *cat = FIELD(uint8_t *, *(uint8_t **)MAIN(PALICOES), 0x1c + 4 * i);
        if (alive(cat) && cat[CAT_MEMBER] == m) return cat;
    }
    return 0;
}

/* what a worn entry's model is picked with: its type and ID (0x13f03c), the look ID (0xdb09c), an Insect Glaive's
 * kinsect (0x28752c). A jewel or an upgrade shows nothing */
static int piece_differs(const uint8_t *a, const uint8_t *b, int k)
{
    a += WORN(k);
    b += WORN(k);
    return ((a[4] ^ b[4]) & 31) || FIELD(uint32_t, a, 6) != FIELD(uint32_t, b, 6) ||
           ((a[4] & 31) == 20 && a[0x10] != b[0x10]);
}

/* the bytes the models are picked with besides the worn gear (0x276478, 0x276610, 0x289f5c): a Prowler's coat, the
 * innerwear, the gender, face, hair (a Prowler's 3rd part), a Prowler's 2nd part. +0x4d9 is the hunting style */
static int body_differs(const uint8_t *a, const uint8_t *b)
{
    static const uint16_t at[] = { 0x4d6, 0x4d7, EQ_GENDER, 0x4da, 0x4db, 0x4dc };
    for (uint32_t i = 0; i < sizeof(at) / sizeof(at[0]); i++)
        if (a[at[i]] != b[at[i]]) return 1;
    return 0;
}

static int colours_differ(const uint8_t *a, const uint8_t *b)
{
    for (int i = 0; i < 9; i++)
        if (FIELD(uint32_t, a, EQ_COLOURS + 4 * i) != FIELD(uint32_t, b, EQ_COLOURS + 4 * i)) return 1;
    return 0;
}

static int parts_idle(const uint8_t *h)
{
    for (int i = 0; i < 9; i++) {
        const uint8_t *loader = FIELD(const uint8_t *, h, PL_PARTS + 4 * i);
        if (loader && FIELD(uint32_t, loader, 0x1378) > 1) return 0;
    }
    return 1;
}

/* A member's hunter stays hidden until its owner answers it: once loaded it asks (message 0x18, its Palico its own),
 * and the owner sends where it stands and what it does (0x19), only once both asked if a Palico is out (0x28cc68). GU
 * asks once: a request or an answer that got lost, or a hunter re-created without its Palico (0x27697c), leaves it
 * hidden until a map change. Cleared, the flags make GU ask again; any owner answers, without the mod too. Showing it
 * without the answer leaves it in its bind pose: the answer starts its action (0x200a7c) */
static void ask_owner(int m)
{
    uint8_t *h = member_hunter(m), *cat = member_palico(m);
    if (alive(h)) h[PL_ASKED] = 0;
    if (cat) cat[PL_ASKED] = 0;
}

static void ask_for_hidden(const uint8_t *net)
{
    static uint32_t since[4];
    for (int m = 0; m < 4; m++) {
        uint8_t *h = member_hunter(m);
        if (!alive(h) || FIELD(uint32_t, h, PL_KIND) != 1 || FIELD(uint32_t, net, NET_MEMBER + 4 * m) != 1 ||
            h[PL_SHOW] || !h[PL_ASKED] || !unit_ready(h)) {
            since[m] = 0;
            continue;
        }
        uint32_t now = systick(0) | 1;
        if (!since[m]) since[m] = now;
        if (now - since[m] < 2 * TICKS_S) continue;
        since[m] = 0;
        ask_owner(m);
        logf("mhgu-de: net gear: member %d's hunter still hidden after 2 s: asked its owner again", m);
    }
}

/* The hunter 0x27697c replaces stays on screen until the new one is: that function finds the old one through its slot in
 * sPlayer, so with the slot emptied it makes the new one (hidden, as every member's) and kills nothing. The old one gets
 * its own copy of the equipment (its kill clears the wearer in it, 0x26fda4, and the slot is the new one's) and a copy
 * of its vtable whose update (slot 9) kills it: GU calls that only while the unit exists, so no pointer to it is kept.
 * GEAR_KEEP_OLD_OFF: the hunter vanishes until the new one is loaded. */
#ifndef GEAR_KEEP_OLD_OFF
#define PL_VT_SLOTS  257          /* the lobby hunter's 0x1748534 and Prowler's 0x1748974 alike */

static struct {
    uint32_t vt[2 + PL_VT_SLOTS];                 /* offset-to-top, RTTI, the slots */
    uint8_t eq[EQ_SIZE] __attribute__((aligned(8)));
    uint32_t gu_vt, since;                        /* since: its tick | 1, 0 = free */
} s_old[4];

static void old_update(void *unit)
{
    uint8_t *old = unit;
    int m = old[PL_MEMBER];
    const uint8_t *h = member_hunter(m);
    ((unit_fn_t)((const uint32_t *)(uintptr_t)s_old[m].gu_vt)[9])(old);
    if (alive(h) && !h[PL_ON_SCREEN] && (systick(0) | 1) - s_old[m].since < 5 * TICKS_S) return;
    FIELD(uint32_t, old, 0) = s_old[m].gu_vt;
    s_old[m].since = 0;
    (*(unit_fn_t **)old)[0x40 / 4](old);
}

static void keep_old(int m, uint8_t *h, const uint8_t *cur)
{
    uint32_t now = systick(0) | 1;
    if (!h[PL_ON_SCREEN]) {      /* changed again before it showed: the kept one stays for the next */
        if (s_old[m].since) s_old[m].since = now;
        return;
    }
    /* a kept one lives 5 s at most; one that went with its area never freed its place */
    if (s_old[m].since && now - s_old[m].since < 6 * TICKS_S) return;
    s_old[m].gu_vt = FIELD(uint32_t, h, 0);
    const uint32_t *vt = (const uint32_t *)(uintptr_t)s_old[m].gu_vt - 2;
    for (int k = 0; k < 2 + PL_VT_SLOTS; k++) s_old[m].vt[k] = vt[k];
    s_old[m].vt[2 + 9] = (uint32_t)(uintptr_t)old_update;
    for (int i = 0; i < EQ_SIZE; i++) s_old[m].eq[i] = cur[i];
    s_old[m].since = now;
    FIELD(uint32_t, h, 0) = (uint32_t)(uintptr_t)&s_old[m].vt[2];
    FIELD(uint8_t *, h, PL_EQUIP) = s_old[m].eq;
    FIELD(uint8_t *, *(uint8_t **)MAIN(PLAYERS), 0x1c + 4 * m) = 0;
}
#endif

static void gear_refresh(int m, const uint8_t *p, int prowler)
{
    uint8_t eq[EQ_SIZE];
    uint8_t *h = m >= 0 && m < 4 ? member_hunter(m) : 0;
    if (!alive(h) || FIELD(uint32_t, h, PL_KIND) != 1 || !FIELD(uint8_t, *(uint8_t **)MAIN(VILLAGE), 0x3d1)) return;
    for (int i = 0; i < EQ_SIZE; i++) eq[i] = p[8 + i];
    /* what the handler does to the packet before storing it: the two names' terminators, a Prowler's weapon type */
    eq[0x533] = eq[0x553] = 0;
    if (prowler) eq[EQ_WEAPON] = 15;
    uint8_t *cur = FIELD(uint8_t *, h, PL_EQUIP);   /* 0 when the slot held no valid data (0x26fddc) */
    if (!cur) return;
    uint32_t changed = 0;
    for (int k = 0; k < 6; k++)   /* entry 6, the talisman, has no model */
        if (piece_differs(eq, cur, k)) changed |= 1u << k;
    int colours = colours_differ(eq, cur);
    if (!changed && eq[EQ_WEAPON] == cur[EQ_WEAPON] && !body_differs(eq, cur) && (!colours || parts_idle(h))) {
        if (!colours) return;
        for (int i = 0; i < 9; i++)    /* the slot, which the handler fills with the same next */
            FIELD(uint32_t, cur, EQ_COLOURS + 4 * i) = FIELD(uint32_t, eq, EQ_COLOURS + 4 * i);
        FN(unit_fn_t, 0x289ae0)(h);
        logf("mhgu-de: net gear: member %d's colours change in place", m);
        return;
    }
#ifndef GEAR_KEEP_OLD_OFF
    keep_old(m, h, cur);
#endif
    FN(rebuild_t, 0x27697c)(*(void **)MAIN(PLAYERS), h, eq);
    ask_owner(m);
    logf("mhgu-de: net gear: member %d's hunter rebuilt with the gear just received (pieces %x)", m, changed);
}

/* 0x1f787c(_, packet, member) entry, a member's Palico data: GU stores it in the member's slot and keeps the Palico it
 * made. One that looks different, or that stayed home, goes as when its hunter leaves the hub (0x25a01c); sOtomo's
 * update (0x258ac8) makes the new one from the slot, and the hunter asks with it: its owner answers both or neither */
int net_gear_recv_cat_c(uint32_t *regs)
{
    int m = (int)regs[R2];
    if (m < 0 || m > 3 || !FIELD(uint8_t, *(uint8_t **)MAIN(VILLAGE), 0x3d1)) return 0;
    uint8_t *palicoes = *(uint8_t **)MAIN(PALICOES);
    const uint8_t *eq = (const uint8_t *)regs[R1] + 8, *cur = palicoes + 0x15ac + EQ_SIZE * m;
    int differs = (FIELD(uint32_t, eq, EQ_PALICO) ^ FIELD(uint32_t, cur, EQ_PALICO)) & 1;
    for (int k = 0; k < 3; k++) differs |= piece_differs(eq, cur, k);
    if (!differs && !body_differs(eq, cur) && !colours_differ(eq, cur)) return 0;
    FN(palico_kill_t, 0x25a01c)(palicoes, m);
    ask_owner(m);
    logf("mhgu-de: net gear: member %d's Palico changes: made again from the data just received", m);
    return 0;
}

/* Sending. GU's network update (0x225fa0, the net manager's vtable slot 7) sends the player data a gear change asked for
 * (NET_RESEND, set by the equipment screens) only in village states 1, 7 and 8 (0x227434, mask 0x182), so after the
 * menu, and a partner without the mod stores it without showing it. Here the change goes out once this player's hunter
 * and Palico have loaded it, whatever the menu, between the two messages of a trip to one's room (member state 2, then
 * 1; 0xfc1c sends them): on them GU itself removes the member's hunter and Palico (0x22d8f4) and makes them again from
 * the data. Several changes while the models load are sent as one.
 * - A change that shows nothing (a jewel, a skill, a style) is sent as GU does, the data alone.
 * - So is any with a piece, look or jewel GU does not know: a partner without the mod can crash on it once its hunter is
 *   made (#42), and has to keep the old one. Partners with the mod need the data only.
 * - The two messages carry a flag GU never reads (it tests bit 1 of the word, 0x2013c4): partners with the mod
 *   leave them out (net_state_recv_c), and change the hunter as above.
 * A word patch in GU's update would keep it, ~7 KB run every frame, in MHGU Recomp's interpreter; the net manager gets a
 * copy of its vtable instead (as items.c's rGUIMessage) whose slot 7 runs GU's update between ours. Mid hook at the
 * constructor 0x2259ac's vptr store 0x2259c4 (r0 = GU's vptr); the destructor 0x225e58 stores GU's again. */
#define NET_VT       0x1745274u
#define NET_VT_SLOTS 24
#define NET_UPDATE   0x225fa0u
#define STATE_MSG    14           /* netPlMemberState: {vptr, 0, state, flags} (0x2012d4) */
#define STATE_MSG_VT 0x1743290u
#define STATE_DE     0x44450000u
#define LOOK_N       19

typedef void (*net_update_t)(void *net, uint32_t a1, uint32_t a2, uint32_t a3);
typedef void (*net_send_t)(void *net, uint32_t reply, int member);

static void state_send(uint8_t *obj, uint32_t state)
{
    uint32_t msg[4] = { MAIN(STATE_MSG_VT), 0, state, STATE_DE };
    FN(msg_send_t, 0x9fc394)(obj, FIELD(uint32_t, obj, 0x24), msg, 16);
}

/* 0x201390(_, message, member) entry: 1 = handled. A member who was not in the hub yet is let in by GU */
int net_state_recv_c(uint32_t *regs)
{
    int m = (int)regs[R2];
    int ours = m >= 0 && m < 4 && FIELD(uint32_t, regs[R1], 0xc) == STATE_DE &&
               FIELD(uint32_t, *(uint8_t **)MAIN(NET), NET_MEMBER + 4 * m) == 1;
#ifdef NET_GEAR_LOG
    logf("mhgu-de: net gear: state %u from member %d, flags %x%s", FIELD(uint32_t, regs[R1], 8), m,
         FIELD(uint32_t, regs[R1], 0xc), ours ? ": left out" : "");
#endif
    return ours;
}

/* every part loaded, no change waiting: the screen shows what it wears */
static int settled(uint8_t *u) { return unit_ready(u) && !FIELD(uint32_t, u, PL_CHANGED) && parts_idle(u); }

/* the models its part loaders hold (+0x137c is only the one asked for, -1 once loaded: 0x289844), its colours, its
 * weapon type and gender (each has its own model files); u 0 = no Palico out */
static void look_of(const uint8_t *u, uint32_t *out)
{
    const uint8_t *eq = u ? FIELD(const uint8_t *, u, PL_EQUIP) : 0;
    for (int i = 0; i < 9; i++) {
        const uint8_t *loader = u ? FIELD(const uint8_t *, u, PL_PARTS + 4 * i) : 0;
        out[i] = loader ? FIELD(uint32_t, loader, 0x1380) : 0;
        out[9 + i] = eq ? FIELD(uint32_t, eq, EQ_COLOURS + 4 * i) : 0;
    }
    out[18] = eq ? eq[EQ_WEAPON] | (uint32_t)eq[EQ_GENDER] << 8 : 0;
}

static int wears_added(const uint8_t *u)
{
    for (int k = 0; k < 7; k++)
        if (ms_entry_added(FIELD(const uint8_t *, u, PL_EQUIP) + WORN(k) + 4)) return 1;
    return 0;
}

/* own: this player's member index, -1 outside the hub, where GU's own sending is enough: it sends everything to
 * everyone on the way back in */
static void gear_send(uint8_t *net, int own, int asked)
{
    static uint32_t s_sent[2 * LOOK_N];
    static uint8_t s_waiting, s_known;
    uint32_t look[2 * LOOK_N];
    if (own < 0) {
        if (s_waiting) FIELD(uint8_t, net, NET_RESEND) = 1;
        s_waiting = s_known = 0;
        return;
    }
    s_waiting |= asked;
    if (s_known && !s_waiting) return;
    uint8_t *h = member_hunter(own), *cat = member_palico(own);
    uint8_t *obj = FN(net_msg_t, 0x227b3c)(net, STATE_MSG);      /* 0 while the session cannot send */
    if (!obj || !alive(h) || !settled(h) || (cat && !settled(cat))) return;
    look_of(h, look);
    look_of(cat, look + LOOK_N);
    int show = !s_known;
    for (int i = 0; i < 2 * LOOK_N; i++) {
        show |= look[i] != s_sent[i];
        s_sent[i] = look[i];
    }
    s_known = 1;
    if (!s_waiting) return;
    s_waiting = 0;
    int added = wears_added(h) || (cat && wears_added(cat));
    if (show && !added) state_send(obj, 2);
    FN(net_send_t, 0x227d68)(net, 0, -1);
    if (show && !added) state_send(obj, 1);
    logf("mhgu-de: net gear: own gear sent (%s)", !show ? "same look" : added ? "added gear: data only" : "new look");
}

static void net_update(void *net, uint32_t a1, uint32_t a2, uint32_t a3)
{
    int own = -1, asked = 0;
    if (FIELD(uint8_t, net, NET_ONLINE) && FIELD(uint8_t, *(uint8_t **)MAIN(VILLAGE), 0x3d1)) {
        own = FN(own_member_t, 0x3f8398)(*(void **)MAIN(SESSION));
        if (own < 0 || own > 3 || FIELD(uint32_t, net, NET_MEMBER + 4 * own) != 1) own = -1;
    }
    if (own >= 0) {      /* taken before GU's update sends it */
        asked = FIELD(uint8_t, net, NET_RESEND);
        FIELD(uint8_t, net, NET_RESEND) = 0;
    }
    FN(net_update_t, NET_UPDATE)(net, a1, a2, a3);
    gear_send(net, own, asked);
    if (own >= 0) ask_for_hidden(net);
}

static uint32_t s_net_vt[2 + NET_VT_SLOTS];   /* offset-to-top, RTTI, the slots */
static int s_net_vt_ok;

int net_new_c(uint32_t *regs)
{
    if (s_net_vt_ok && regs[R0] == MAIN(NET_VT)) regs[R0] = (uint32_t)(uintptr_t)&s_net_vt[2];
    return 0;
}
#endif

/* module_init, before the net manager exists (0x3d8f84, game start) */
void itembox_init(void)
{
#ifndef GEAR_REFRESH_OFF
    const uint32_t *gu = (const uint32_t *)MAIN(NET_VT - 8);
    for (int k = 0; k < 2 + NET_VT_SLOTS; k++) s_net_vt[k] = gu[k];
    s_net_vt_ok = s_net_vt[2 + 7] == MAIN(NET_UPDATE);
    s_net_vt[2 + 7] = (uint32_t)(uintptr_t)net_update;
    logf("mhgu-de: net manager vtable copy at %x: %s", (uint32_t)(uintptr_t)&s_net_vt[2],
         s_net_vt_ok ? "ok" : "NOT used (GU's slot 7 is not its update: gear sent when the menu closes)");
#endif
}

static int gear_received(uint32_t *regs, int prowler)
{
    int m = (int)regs[R2];
    const uint8_t *p = (const uint8_t *)regs[R1];
#ifdef NET_GEAR_LOG
    logf("mhgu-de: net gear: %s data from member %d received (weapon type %u)", prowler ? "Prowler" : "hunter", m,
         prowler ? 15 : p[8 + EQ_WEAPON]);
#endif
#ifndef GEAR_REFRESH_OFF
    gear_refresh(m, p, prowler);
#endif
    (void)m, (void)p, (void)prowler;
    return 0;
}

int net_gear_recv_c(uint32_t *regs) { return gear_received(regs, 0); }
int net_gear_recv_ot_c(uint32_t *regs) { return gear_received(regs, 1); }

#ifdef NET_GEAR_LOG
/* the send: r1 = 1 asks the partner for theirs back, r2 = the member, -1 all (0x227d68) */
int net_gear_send_c(uint32_t *regs)
{
    logf("mhgu-de: net gear: player data sent (reply asked %u, to member %d, village state %u)", regs[R1],
         (int)regs[R2], FIELD(uint32_t, *(uint8_t **)MAIN(VILLAGE), VIL_STATE));
    return 0;
}
#endif

/* The Palico Board from an Item Box point (#91): A (the bottom button) opens it where B opens the box, in the villages
 * and the Gathering Hub, and the top-left prompt gets a second row for it.
 * - The prompt: uUILobbyHud_vt9 0x737120 draws its rows through 0x73768c, only with hud+0x44 bit 0x1000 (0x737704),
 *   the facility's with bit 0x100 and the near point (0x510584: village+0x2c0's record, +0x10 its type). Types 8 and
 *   15 (the box points) take its default case: row 0, button 1, LobbyMsg table[type] = 24 "Item Box". GU's own
 *   two-row prompt (0x737f4c: rows 0 and 1, buttons 1 and 3) moves Target (message 44, button 10, drawn when
 *   0x51030c >= 2) from row 1 to row 4; the second row here does the same, with button 2 (the bottom one: GU's
 *   "Cancel" at the bench) and message 32 "Palico Board", already in every language. Mid hook after 0x73768c
 *   (0x73723c, r4 = the HUD).
 * - The press: the village's input mapper 0x28d1f0 sets the player's action bit 2 for A (pad 0x80), which nothing
 *   reads in the walk states but their roll (0x291ae8, 0x295dd8). The interact dispatcher 0x28dc90 runs before them
 *   each frame (0x28d84c); its entry hook takes the press first, under GU's own conditions for B (village state 1 or
 *   7, the three UI tests), clears the bit and does what GU's Palico Board point does (0x29835c..0x298390). A works
 *   only while the row shows.
 * - The Palico: closing the board after a change makes it again (0x74684c) and 0x75d8a8 puts it on the map's Palico
 *   spots (rAreaConnect types 20 and 21), which only the houses and town 5 have. By the other Item Boxes it stayed
 *   where it was made, out of its player's sight. The entry hook there first calls what GU calls on arrival in a map
 *   (0x102ec): 0x25a0f4 puts the player's own Palicoes beside their hunter; GU's spots, if any, come after.
 * CHEST_BOARD_OFF turns all three off. */
#ifndef CHEST_BOARD_OFF
#define UI           0x1899458u   /* (GOT 0x1838bd8) +0x16c: the open Palico Board */
#define PT_TYPE      0x10         /* a point record's facility type: 8, 15 = an Item Box */
#define PT_KIND      0x11         /* its action kind in 0x297f24: 3, 4 = the box */
#define HUD_FLAGS    0x44         /* 0x737290's: 0x1000 rows drawn, 0x100 a near point */
#define ACT_A        2            /* the player's action bit for A */

typedef uint8_t *(*point_t)(void *village);
typedef int (*ui_test_t)(void *obj);
typedef int (*act_test_t)(void *pl, uint32_t n);
typedef void (*act_clear_t)(void *pl, uint32_t n);
typedef void (*pl_action_t)(void *pl, uint32_t kind, uint32_t id, uint32_t a3);
typedef void (*board_open_t)(void *ui, uint32_t a1, uint32_t a2, uint32_t a3);
typedef uint32_t (*targets_t)(void *village);
typedef void (*hud_row_t)(uint32_t row, uint32_t button, uint32_t a2, uint32_t a3, uint32_t msg);
typedef void *(*layout_t)(void *ui, uint32_t k);
typedef uint8_t *(*own_hunter_t)(void *players);
typedef void (*cats_place_t)(void *palicoes, const void *pos, uint32_t angle, uint32_t area);

static int s_board_row;      /* the row showed in the HUD's last update */
static int s_board_box;      /* a board was opened from an Item Box: its close places the Palicoes */
static int s_board_watch;    /* frames since a board was opened here, until its layouts are logged */

static uint8_t *village(void) { return *(uint8_t **)MAIN(VILLAGE); }

static const uint8_t *box_point(void)
{
    const uint8_t *p = FN(point_t, 0x510584)(village());
    return p && (p[PT_TYPE] == 8 || p[PT_TYPE] == 15) && (p[PT_KIND] == 3 || p[PT_KIND] == 4) ? p : 0;
}

/* test log: whether the board's 25 GUI layouts (0x7456ec, each null-checked) load where it was opened, the Gathering
 * Hub above all */
static void board_watch(void)
{
    uint8_t *b = s_board_watch ? FIELD(uint8_t *, *(uint8_t **)MAIN(UI), 0x16c) : 0;
    if (!b || !FIELD(void *, b, 0x34) || ++s_board_watch < 30) return;
    uint32_t n = 0;
    for (uint32_t k = 0; k < 25; k++) n += FN(layout_t, 0x65cb3c)(b, k) != 0;
    logf("mhgu-de: chest board: %u of the board's 25 layouts loaded", n);
    s_board_watch = 0;
}

int chest_board_row_c(uint32_t *regs)
{
    const uint8_t *hud = (const uint8_t *)regs[R4];
    board_watch();
    s_board_row = (FIELD(uint32_t, hud, HUD_FLAGS) & 0x1100) == 0x1100 && box_point();
    if (!s_board_row) return 0;
    FN(hud_row_t, 0x738da8)(1, 2, 1, 2, 32);
    if (FN(targets_t, 0x51030c)(village()) >= 2) FN(hud_row_t, 0x738da8)(4, 10, 1, 2, 44);
    return 0;
}

int chest_board_press_c(uint32_t *regs)
{
    uint8_t *pl = (uint8_t *)regs[R0], *v = village();
    void *ui = *(void **)MAIN(UI);
    uint32_t st = FIELD(uint32_t, v, VIL_STATE);
    board_watch();
    if (!s_board_row || (st != 1 && st != 7) || !FN(act_test_t, 0x285e2c)(pl, ACT_A)) return 0;
    if (FN(ui_test_t, 0x55efe8)(ui) || FN(ui_test_t, 0x5584a0)(*(void **)MAIN(0x18991a0)) ||
        FN(ui_test_t, 0x1a7f0)(*(void **)MAIN(0x184d750)) || !box_point())
        return 0;
    FN(act_clear_t, 0x285e08)(pl, ACT_A);
    FIELD(uint32_t, pl, 0x14a0) = FIELD(uint32_t, pl, 0xfec);
    FN(pl_action_t, 0x2831e0)(pl, 2, 0x3ef, 0);
    FN(board_open_t, 0x55ea1c)(ui, 0, 0, 0);
    s_board_box = s_board_watch = 1;
    logf("mhgu-de: chest board: opened from an Item Box (village state %u, %s, board %s)", st,
         FIELD(uint8_t, v, 0x3d1) ? "lobby" : "no lobby", FIELD(void *, ui, 0x16c) ? "made" : "REFUSED");
    return 1;
}

int chest_board_place_c(uint32_t *regs)
{
    (void)regs;
    uint8_t *h = s_board_box ? FN(own_hunter_t, 0x276278)(*(void **)MAIN(PLAYERS)) : 0;
    s_board_box = 0;
    if (!h) return 0;
    FN(cats_place_t, 0x25a0f4)(*(void **)MAIN(PALICOES), h + 0x40, FIELD(uint32_t, h, 0xfec), h[0x1054]);
    logf("mhgu-de: chest board: Palicoes put beside their hunter (area %u)", h[0x1054]);
    return 0;
}
#endif
