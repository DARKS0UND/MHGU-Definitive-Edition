/* em094_song.c: Qurupeco's songs and calls: whom he can call, what a song does and to whom, and the questions his AI
 * scripts ask about it (3U slots 52 0x69dc80 and 76 0x69d6c0; notes/actions.md Songs, notes/call.md). */
#include "game.h"
#include "util.h"
#include "port.h"            /* standin_swap */
#include "em094.h"
#include "frenzy.h"          /* HI_ENTRY */

#define EM_MGR     (*(uint8_t **)MAIN(0x1851fe0))
#define enemyAt    FN(uint8_t *(*)(void *, uint32_t), 0x5ceb4)               /* live monster i, 0..9 */
#define canReach   FN(int (*)(void *, uint32_t, uint32_t), 0xb3120)          /* [0x84dd38] */
#define callTo     FN(int (*)(void *, uint32_t, uint32_t), 0xbe5ec)          /* [0x82a5e8] the Seltas Queen's call */
typedef uint32_t (*em_spawn_t)(void *, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, void *, void *);
#define emSpawn    FN(em_spawn_t, 0x6a4d8)                                   /* [0x5bd0f0] */
#define addHp      FN(void (*)(void *, int32_t), 0x9a7b8)                    /* [0x8515a8] */
#define addRage    FN(void (*)(void *, int32_t), 0xbcc04)                    /* [0x8457ec] */
#define exhaustAdd FN(int32_t (*)(float, void *), 0xc995c)                   /* ticks of his exhaustion */
#define sleepOn    FN(void (*)(void *), 0xa28bc)                             /* [0x82ce50] */
#define reactTo    FN(void (*)(void *), 0x9a828)                             /* [0x84f2c0] by the kind in rec+0x3ae */
#define pantShown  FN(void (*)(void *), 0xc2660)      /* [0x84e1b4] the scripts ask no more for his first pant */
#define rand16     FN(uint32_t (*)(void), 0x496f0)
#define targetHunter FN(const uint8_t *(*)(void *, uint32_t, uint32_t), 0xc2eb4)   /* as `4b` kind 9 asks for it */
#define EN_STAY    0x7408     /* float [W+0x3ac] ticks he stays here at most, they run in a fight only (0xc8b9c) */
#define EN_CALM    0x740c     /* float [W+0x3b4] ticks he stays here outside a fight (0xb83ec) */
#define EN_OTHERS  0x7400     /* float ticks until another monster here may drive him off (0xb75f4) */
#define EN_STAYS   0x7624     /* his record of this map: +0x10 + 6 x area = u16 EN_CALM in seconds (0xc87a8) */
#define EN_FLOOR   0x1065                                                    /* u8 [W+0x142] id of the ground under him */
#define QUEST      (*(uint8_t **)MAIN(0x188ad90))
#define CLOCK      FIELD(int32_t, QUEST, 0x1c)                               /* ticks left */

/* The monsters he knows (3U 0xc50348): the number the scripts use, 3U's, the actions of its call, and GU's ID. 3U has
 * ten more, which GU lacks; a port of one adds its row: 4 Gigginox 41 67, 14 Great Baggi 59 85, 45 Great Wroggi 60 86,
 * 52 Baleful Gigginox 42 68, 53 Sand Barioth 44 70, 54 Jade Barroth 46 72, 55 Steel Uragaan 48 74, 56 Purple Ludroth
 * 49 75, 57 Glacial Agnaktor 51 77, 60 Green Nargacuga 55 81. */
static const struct call { uint8_t em3u, act, fast; uint16_t id; } s_large[] = {
    { 1, 13, 26, 0x1 },                       /* Rathian */
    { 2, 14, 27, 0x2 },                       /* Rathalos */
    { 5, 43, 69, 0x2a },                      /* Barioth */
    { 6, 17, 30, 0x7 },                       /* Diablos */
    { 7, 34, 36, 0x2b },                      /* Deviljho */
    { 8, 15, 28, 0x2c },                      /* Barroth */
    { 9, 47, 73, 0x2d },                      /* Uragaan */
    { 12, 8, 25, GREAT_JAGGI_EM_ID },
    { 16, 16, 29, 0x2f },                     /* Royal Ludroth */
    { 19, 50, 76, 0x31 },                     /* Agnaktor */
    { 41, 56, 82, 0x39 },                     /* Zinogre */
    { 42, 61, 87, 0x3c },                     /* Arzuros */
    { 43, 62, 88, 0x3d },                     /* Lagombi */
    { 44, 63, 89, 0x3e },                     /* Volvidon */
    { 46, 58, 84, 0x37 },                     /* Duramboros */
    { 47, 57, 83, 0x38 },                     /* Nibelsnarf */
    { 58, 45, 71, BLACK_DIABLOS_EM_ID },
    { 59, 54, 80, 0x25 },                     /* Nargacuga */
    { 62, 39, 65, PINK_RATHIAN_EM_ID },
    { 64, 40, 66, AZURE_RATHALOS_EM_ID },
    { 71, 104, 105, 0x52b },                  /* Savage Deviljho */
    { 72, 106, 107, STYGIAN_ZINOGRE_EM_ID },
};

/* the small ones (3U 0xc5038a); GU lacks 13 Baggi 92 and 48 Wroggi 96. Of the Jaggis only those the quest marks with a 1
 * wait for him, Great Jaggi's do not; 1/103, Rhenoplos' call that brings nobody, is started by no script */
static const struct { uint8_t em3u, act; uint16_t id; } s_small[] = {
    { 10, 7, 0x1022 }, { 11, 91, 0x1023 }, { 17, 31, 0x1027 }, { 21, 93, 0x1028 },     /* Jaggi Jaggia Ludroth Uroktor */
    { 22, 94, DELEX_EM_ID }, { 29, 32, 0x1019 }, { 31, 23, 0x1008 }, { 76, 95, 0x100d },   /* Rhenoplos Melynx Bullfango */
};

#define JAGGI    0x1022
#define COUNT(a) (sizeof(a) / sizeof((a)[0]))

static const struct call *call_of(uint32_t id)
{
    for (uint32_t i = 0; i < COUNT(s_large); i++) if (s_large[i].id == id) return &s_large[i];
    return 0;
}

/* large monster i of the quest when it is alive, as GU's own call 0xbe5ec asks */
static uint8_t *monster(uint32_t i)
{
    uint8_t *em = enemyAt(EM_MGR, i);
    uint32_t cat = em ? ACT(em) : 0;
    if (!em || em[0xb5f7] || cat == 11 || cat == 12 || cat == 14) return 0;
    return ((int (*)(void *))(*(uint32_t **)em)[34])(em) == 1 ? em : 0;
}

/* The monster the quest still holds back for him. GU's intruder: picked at the start (0x3ab588: Q+0x165d, boss slot - 2,
 * 0xff none), it comes at minute Q+0x165f, once fewer than two large monsters live (0x3a08e8). His quests set a minute
 * that never comes; release() makes it now. */
static uint32_t held_back(void)
{
    int32_t slot = FIELD(int8_t, QUEST, 0x165d);
    if (slot < 0 || FIELD(uint8_t, QUEST, 0x165e)) return 0;
    return standin_swap(FIELD(uint16_t, QUEST, 0x1324 + 0x24 * (slot + 2)));
}

static void release(void) { FIELD(uint8_t, QUEST, 0x165f) = 0; }

/* Online the call itself runs on every machine (GU sends each action to all, 0xcc154), and every machine loads the
 * monster by its own minute; the host spawns it once all have said they are ready (0x3a4428, message 0x61). One that
 * missed the call would keep it from everybody, and one that joined after it would never see it. So the machine that
 * controls him tells the others with each action whether it was let go: GU 171 / 172, his own bytes in that message,
 * after the base's two */
typedef void (*net_bytes_t)(void *, uint8_t *, uint32_t);
void qp_net_get(void *self, uint8_t *out, uint32_t size)
{
    FN(net_bytes_t, 0xb17d8)(self, out, size);
    out[2] = FIELD(uint8_t, QUEST, 0x165f) == 0;
}

void qp_net_set(void *self, uint8_t *in, uint32_t size)
{
    FN(net_bytes_t, 0xb17f4)(self, in, size);
    if (in[2] && call_of(held_back())) release();
}

/* 0x85541c: the monster his quest holds back comes only to the areas its own list of the map has. GU keeps that list in
 * the monster's files, which are not loaded before the call, so the quest's package brings it: section CA3U {u32 n, n x
 * {u32 quest, u16 areas of its three intruders, u16 0}} (tools/build_em094_quest.py) */
static int may_come(uint32_t slot, uint32_t area)
{
    int m = port_quest_owner(port_quest_id(), 0);
    const uint8_t *s = m < 0 ? 0 : port_section(m, "CA3U", 0, 0);
    for (uint32_t i = 0; s && i < PORT_U32(s, 0); i++)
        if (PORT_U32(s, 4 + 12 * i) == port_quest_id())
            return *(const uint16_t *)(s + 8 + 12 * i + 2 * slot) >> area & 1;
    return 0;
}

/* 0x69c7a0: whom he can call: one alive in another area that can come here, else the one held back */
static const struct call *to_call(void *self)
{
    const struct call *found = 0, *c;
    uint32_t n = 0;
    for (uint32_t i = 0; i < 10; i++) {
        uint8_t *em = monster(i);
        if (!em || AREA(em) == AREA(self) || !(c = call_of(FIELD(uint16_t, em, EN_ID)))) continue;
        if (canReach(em, AREA(self), 0) == 1 && rand16() % ++n == 0) found = c;
    }
    if (found || !held_back()) return found;
    return may_come(FIELD(uint8_t, QUEST, 0x165d), AREA(self)) ? call_of(held_back()) : 0;
}

/* query 1: a small one that waits in his area, in the manager's list of 64 (0x6a4d8 reads it so) */
static uint32_t small_to_call(void *self)
{
    uint32_t found = 0, n = 0;
    for (uint32_t k = 0; k < COUNT(s_small); k++)
        for (uint32_t i = 0; i < 64; i++) {
            const uint8_t *e = EM_MGR + 0x1210 + 0x4c * i;
            if (!e[8] || e[0xb] != 1 || e[0xd] != AREA(self) || *(const uint16_t *)(e + 4) != s_small[k].id) continue;
            if (s_small[k].id == JAGGI && e[0xa] != 1) continue;
            if (rand16() % ++n == 0) found = s_small[k].em3u;
            break;
        }
    return found;
}

/* 0x69e750 == 1 */
int qp_large_call(void *self)
{
    uint32_t n = NUM(self);
    return ACT(self) == 1 && (n == 8 || (n >= 13 && n <= 17) || (n >= 25 && n <= 30) || (n >= 33 && n <= 36) ||
                              (n >= 39 && n <= 90) || (n >= 104 && n <= 107));
}

/* ---- what a song does to a monster (0x846928) and to a hunter (0x893224) ---- */
enum { HEAL, RAGE, TOUGH, STAMINA, SLEEP, SLEEP_OTHERS };
enum { H_HEAL, H_ATTACK, H_DEFENCE, H_STAMINA, H_SLEEP };
static const uint8_t s_glow[] = { 0xb, 0xc, 0xd, 0xe };

/* 3U W+0xa30: tougher for 2700 ticks from the song on */
static struct { void *em; int32_t until; } s_tough[10];

int qp_tough(void *em)
{
    for (uint32_t i = 0; i < COUNT(s_tough); i++)
        if (s_tough[i].em == em) return CLOCK > s_tough[i].until && CLOCK - s_tough[i].until <= 5400;
    return 0;
}

void qp_tough_reset(void)
{
    for (uint32_t i = 0; i < COUNT(s_tough); i++) s_tough[i].em = 0;
}

static void make_tough(void *em)
{
    uint32_t k = 0;
    for (uint32_t i = 0; i < COUNT(s_tough); i++) {
        if (s_tough[i].em == em) { k = i; break; }
        if (!qp_tough(s_tough[i].em)) k = i;
    }
    s_tough[k].em = em;
    s_tough[k].until = CLOCK - 5400;
}

/* 0xbab74, GU's getter of a part's hitzone row (r0 the monster, r1 the part): on a tougher one a cut, a blow and a shot
 * do 15 less [3U 0x983c10, 0x983ecc]; elements stay. Its callers read the row and never keep it */
int quru_tough_row_c(uint32_t *regs)
{
    static uint8_t s_row[8][10];
    void *em = (void *)regs[0];
    uint32_t part = regs[1];
    if (!qp_tough(em)) return 0;
    const uint8_t *row = FIELD(const uint8_t *, REC(em), REC_PART_MEAT + 4 * part);
    for (uint32_t i = 0; i < 10; i++) s_row[part][i] = i > 2 ? row[i] : row[i] > 15 ? (uint8_t)(row[i] - 15) : 0;
    regs[0] = (uint32_t)s_row[part];
    return 1;
}

static void song_on_monsters(void *self, uint32_t kind)
{
    for (uint32_t i = 0; i < 10; i++) {
        uint8_t *em = monster(i);
        if (!em || AREA(em) != AREA(self)) continue;
        switch (kind) {
        case HEAL: addHp(em, (int32_t)((float)FIELD(int32_t, REC(em), 0x374) * 0.03f)); break;
        case RAGE: if (em != self) addRage(em, 600); break;
        case TOUGH: make_tough(em); break;
        case STAMINA:
            if (isExhausted(em)) exhaustAdd(-1800.0f, em);
            else staminaAdd(em, 100);
            break;
        case SLEEP_OTHERS:
            if (FIELD(uint16_t, em, EN_ID) == FIELD(uint16_t, self, EN_ID)) break;
            /* fall through */
        case SLEEP:                              /* the time after the reaction: its start sets the status file's */
            if (FIELD(uint8_t, em, EN_CONTROLLED) != 1) break;
            sleepOn(em);
            FIELD(uint8_t, REC(em), 0x3ae) = 4;
            reactTo(em);
            FIELD(float, REC(em), 0x5e0c) = (float)(300 + 60 * (rand16() % 11));
            break;
        }
        qp_song_fx(self, em, kind);
    }
}

/* GU's own functions for each effect; asleep as a hit does it (0x2f3eac): Sleep immunity and the states that refuse it */
#define plSkill(pl, n)  FN(int (*)(void *, uint32_t), 0x2864c4)(pl, n)
static void hunter_sleeps(uint8_t *pl)
{
    uint32_t n = 240 + 30 * (rand16() % 11), num = FIELD(uint16_t, pl, 0x250a);
    float *t = &FIELD(float, pl, 0x28a8);
    void **vt = *(void ***)pl;
    if (plSkill(pl, 5) || plSkill(pl, 0x137) || FN(int (*)(void *, uint32_t), 0x2864e0)(pl, 0x20) ||
        FN(int (*)(void *, uint32_t), 0x2864d4)(pl, 0x37) || ((int (*)(void *, uint32_t))vt[130])(pl, 0x1000000) ||
        ((int (*)(void *, uint64_t))vt[108])(pl, 0x8000000000ull)) return;
    FIELD(int32_t, pl, 0x28a4) += (int32_t)n;
    *t += (float)(2 * n);
    if (FIELD(uint16_t, pl, 0x2506) == 0x40 && num >= 0x1b && num <= 0x1c) return;
    FIELD(int32_t, pl, 0x2898) = FIELD(int32_t, pl, 0x289c) = 0;
    FIELD(float, pl, 0x28a0) = 60.0f;
    FN(void (*)(void *, uint32_t, uint32_t, uint32_t), 0x2831e0)(pl, 0x40, *t >= 400.0f && pl[0x2505] != 2 ? 0x1b : 0x1c, 0);
}

/* the hunter this machine plays; GU sends each of these on to the others. The glow is a melody's own (hunter slot 368) */
static void song_on_hunters(void *self, uint32_t kind)
{
    for (uint32_t i = 0; i < 4; i++) {
        uint8_t *pl = qp_hunter(i);
        if (!pl || AREA(pl) != AREA(self) || !qp_is_hunter(pl) || FN(int (*)(void *), 0x27bcd0)(pl) != 1) continue;
        switch (kind) {
        case H_HEAL: FN(void (*)(void *, int32_t), 0x2a4804)(pl, 50); break;
        case H_ATTACK: FN(void (*)(float, void *, int32_t, uint32_t), 0x301e90)(10800.0f, pl, 10, 0); break;
        case H_DEFENCE: FN(void (*)(float, float, void *, uint32_t, uint32_t), 0x301f2c)(20.0f, 10800.0f, pl, 0, 0); break;
        case H_STAMINA: FN(void (*)(float, void *, uint32_t), 0x2a70d0)(10800.0f, pl, 1); break;
        case H_SLEEP: hunter_sleeps(pl); break;
        }
        if (kind != H_SLEEP) (*(void (***)(void *, uint32_t))pl)[368](pl, s_glow[kind]);
        logf("quru: song %u reaches hunter %u", kind, i);
    }
}

/* Songs 5 and 6 put the hunters' companions to sleep too: Cha-Cha and Kayamba in 3U (0x65c668 kind 11), Palicoes in GU
 * (0x258ffc, there at all: 0x1122598), each where its hunter (work+0x6f0) is played. Any sleep in their work's gauge
 * does it, their next think lies down (0x112b610 action 0xdb); the two exceptions are those of a hit (0x115b2d8) */
static void palicoes_sleep(void *self)
{
    for (uint32_t i = 0; i < 4; i++) {
        uint8_t *ot = FN(uint8_t *(*)(void *, uint32_t), 0x258ffc)(*(void **)MAIN(0x1885468), i);
        if (!ot || AREA(ot) != AREA(self) || FN(int (*)(void *), 0x1122598)(ot) != 1) continue;
        uint8_t *work = FIELD(uint8_t *, ot, 0x3328);
        void *hunter = FIELD(void *, work, 0x6f0);
        if (hunter && FN(int (*)(void *), 0x27bcd0)(hunter) != 1) continue;
        if ((*(int (***)(void *, uint32_t))ot)[130](ot, 0x1000000) ||
            FN(int (*)(void *, uint32_t), 0x2864e0)(ot, 0x20)) continue;
        *(int16_t *)(work + 0x660) = 1;
        logf("quru: palico %u sleeps", i);
    }
}

/* ---- slot 51 (GU 127): nearly dead, or from High Rank on, he calls faster; nearly dead he limps ---- */
#define hpLow      FN(int (*)(void *), 0x817a4)                              /* [0x82c4c8] at the share he limps from */
void qp_action_remap(void *self, uint8_t *cat, uint8_t *num)
{
    int weak = hpLow(self);
    if (*cat == 1 && (weak || questRank() > 1)) {
        for (uint32_t i = 0; i < COUNT(s_large); i++) if (s_large[i].act == *num) { *num = s_large[i].fast; break; }
    } else if (*cat == 2 && weak) {
        if (*num == 0) *num = 3;
        else if (*num == 8 || *num == 10) *num += 1;
    }
    if (qp_large_call(self)) FIELD(float, self, QP_T_9C) = T30(900.0f);
}

/* ---- slot 52: what an action does when it starts ---- */
#define QP_SONGS 6
static const uint8_t s_song_act[QP_SONGS] = { 9, 19, 20, 38, 101, 102 };                 /* category 1 -> song 1..6 */
static const uint8_t s_done[QP_SONGS] = { HEAL, TOUGH, RAGE, STAMINA, SLEEP, SLEEP_OTHERS };
static const uint8_t s_broken[4] = { H_HEAL, H_DEFENCE, H_ATTACK, H_STAMINA };

static void stay_at_least(void *self, float ticks)
{
    if (FIELD(float, self, EN_STAY) < ticks) FIELD(float, self, EN_STAY) = ticks;
}

/* 1/22: the call is heard: a monster that lives comes, one held back is let go; it is told where to once it is there */
static void called(void *self)
{
    uint32_t id = FIELD(uint16_t, self, QP_CALL_EM);
    stay_at_least(self, T30(900.0f));
    FIELD(uint8_t, self, QP_CALLED) = 1;
    if (!id) return;
    if (held_back() == id) release();
    FIELD(uint8_t, self, QP_CALL_AREA) = (uint8_t)AREA(self);
    FIELD(uint16_t, self, QP_CALLING) = (uint16_t)id;
    logf("quru: %x calls %x to area %u (%s)", (uint32_t)self, id, AREA(self), held_back() == id ? "held back" : "alive");
}

/* the monster he called, once it is in his area; else 0 */
static uint8_t *called_one(void *self)
{
    if (!FIELD(uint8_t, self, QP_CALLED) || !FIELD(uint16_t, self, QP_CALL_EM)) return 0;
    for (uint32_t i = 0; i < 10; i++) {
        uint8_t *em = monster(i);
        if (em && AREA(em) == AREA(self) && FIELD(uint16_t, em, EN_ID) == FIELD(uint16_t, self, QP_CALL_EM)) return em;
    }
    return 0;
}

/* GU halves EN_CALM for everyone in a quest with more than one large monster (0xc8970, MH4U's 0x932f54 too), MH3U does
 * not (0x844904): whole again for him and the one he called, which left before it had seen a hunter */
static void whole_stay(void *em)
{
    const uint8_t *stays = FIELD(const uint8_t *, em, EN_STAYS);
    if (!stays) return;
    float half = 30.0f * *(const uint16_t *)(stays + 0x10 + 6 * AREA(em));
    if (FIELD(float, em, EN_CALM) == half) FIELD(float, em, EN_CALM) = 2.0f * half;
}

void qp_call_frame(void *self)
{
    uint32_t id = FIELD(uint16_t, self, QP_CALLING);
    uint8_t *one = called_one(self);
    whole_stay(self);
    if (id && callTo(self, id, FIELD(uint8_t, self, QP_CALL_AREA))) FIELD(uint16_t, self, QP_CALLING) = 0;

    /* 0x69ea2c: beside the monster he called he goes neither to eat (GU 0xb8034, once its timer this+0x73fc is out) nor
     * because of another monster (0xb75f4), unless a dung bomb drives him off (0xc09ec [0x82f7d4]) */
    if (!one) return;
    if (FIELD(float, self, 0x73fc) < 60.0f) FIELD(float, self, 0x73fc) = 60.0f;
    if (FIELD(float, self, EN_OTHERS) < 60.0f && !FN(int (*)(void *), 0xc09ec)(self))
        FIELD(float, self, EN_OTHERS) = 60.0f;
    whole_stay(one);
}

/* 1/21: up to two of the small ones that wait in his area (flag 8: only those with the given mark) */
static void small_call(void *self)
{
    uint32_t id = FIELD(uint16_t, self, QP_CALL_SM), jaggi = id == JAGGI;
    if (!id) return;
    if (FIELD(uint8_t, self, EN_CONTROLLED) == 1)
        emSpawn(EM_MGR, FIELD(uint16_t, REC(self), 0x1b6), id, jaggi, AREA(self), 255, 2, 255, jaggi ? 9 : 1, 255, 0, 0);
    if (jaggi) FIELD(uint8_t, self, QP_JAGGI) = 1;
}

/* 0x655d4, in GU's rule that a pack runs from a large monster in its area (0x65548; r6 = that monster, r10 = the pack's
 * kind, whose first byte is 9 when it has a leader): Jaggis he called stay with him [3U 0x5c13f8, 0x69d558] */
HI_ENTRY(quru_calm)
{
    (void)regs;
    return *(const uint8_t *)hi[4] == 9 && FIELD(uint16_t, hi[0], EN_ID) == EM094_ID && FIELD(uint8_t, hi[0], QP_JAGGI);
}

/* slot 138 [3U slot 59, 0x69cf88]: in another area he may call again */
void qp_area_change(void *self)
{
    FIELD(uint16_t, self, QP_CALL_EM) = 0;
    FIELD(uint8_t, self, QP_CALLED) = FIELD(uint8_t, self, QP_WALKED) = FIELD(uint8_t, self, QP_JAGGI) = 0;
    FIELD(float, self, QP_T_CALL) = T30(1350.0f);
}

void qp_action_start(void *self, uint32_t cat, uint32_t num)
{
    uint32_t song = FIELD(uint8_t, self, QP_SONGRUN);
    FIELD(uint8_t, self, QP_SONGRUN) = 0;

    if (cat == 10 && num == 20 && hitPart(self) == 5 && song) {    /* 3U 10/93: his throat */
        if (song <= COUNT(s_broken)) song_on_hunters(self, s_broken[song - 1]);
        else song_on_monsters(self, SLEEP_OTHERS);
    } else if (cat == 11) {
        if (call_of(held_back())) release();     /* whoever still waits for his call comes when he dies */
    } else if (cat == 2 && num == 6) {
        FIELD(uint8_t, self, QP_WALKED) = 1;
        stay_at_least(self, T30(2700.0f));
    }
    if (cat != 1) return;

    if (num == 18 && song) {
        song_on_monsters(self, s_done[song - 1]);
        if (song >= 5) {
            song_on_hunters(self, H_SLEEP);
            palicoes_sleep(self);
            FIELD(float, self, QP_T_A0) = T30(3600.0f);
        }
    } else if (num == 21) {
        small_call(self);
    } else if (num == 22) {
        called(self);
    } else if (num == 37) {
        pantShown(self);
    } else if (qp_large_call(self)) {
        FIELD(float, self, QP_T_CALL) = T30(1350.0f);
        for (uint32_t i = 0; i < COUNT(s_large); i++)
            if (s_large[i].act == num || s_large[i].fast == num) FIELD(uint16_t, self, QP_CALL_EM) = s_large[i].id;
    }
    for (uint32_t i = 0; i < QP_SONGS; i++) if (s_song_act[i] == num) FIELD(uint8_t, self, QP_SONGRUN) = (uint8_t)(i + 1);
    for (uint32_t i = 0; i < COUNT(s_small); i++) if (s_small[i].act == num) FIELD(uint16_t, self, QP_CALL_SM) = s_small[i].id;
}

/* ---- slot 76 (GU 133): the scripts' `6f 00 q` ---- */
static float health(void *self) { return (float)FIELD(int32_t, REC(self), 0x370) / (float)FIELD(int32_t, REC(self), 0x374); }

/* 3U asks for floor 1 of the island's area 3 and the Misty Peaks' area 9: a ledge high in the cliff, 1559 to 1853 and
 * 1823 to 1975 up. In GU's collision the first is part of the ground floor (area 2 there), so by its height */
static int on_ledge(void *self)
{
    uint32_t stage = FIELD(uint8_t, self, EN_STAGE);
    return !STATE(self) && ((stage == 6 && AREA(self) == 2) || (stage == 4 && AREA(self) == 9)) &&
           GROUND(self) > 1500.0f;
}

/* GU slot 282 [3U slot 79, 0x69d43c]: the conditions of a motion's sounds. 53 and 54 are in 3U's shared part
 * (0x84d8e0), GU's (0xb1d1c) has neither. From 0x10000 up they are ours (build_em094_arc.py voice_calls): he cries with
 * the voice of the monster he calls, whose ID is the low half */
uint32_t qp_sound_cond(void *self, uint32_t var)
{
    uint32_t kind = var >> 16, id = var & 0xffff, small = 0;
    int large = qp_large_call(self);
    for (uint32_t i = 0; i < COUNT(s_small); i++) small |= ACT(self) == 1 && NUM(self) == s_small[i].act;
    switch (var) {
    case 6: return !large && !small;
    case 7: return large;
    case 8: return small;
    case 53: return !CRIMSON(self);
    case 54: return CRIMSON(self);
    }
    if (kind == 3) return small && FIELD(uint16_t, self, QP_CALL_SM) == id;
    if (kind && (!large || FIELD(uint16_t, self, QP_CALL_EM) != id)) return 0;
    if (kind) return kind == 4 || (kind == 1) == qp_sings_long(self);
    return FN(uint32_t (*)(void *, uint32_t), 0xb1d1c)(self, var);
}

int qp_cond(void *self, uint32_t id)
{
    float hp = health(self);
    int crimson = CRIMSON(self);
    const struct call *c;
    const uint8_t *pl;

    switch (id) {
    case 0:
        c = FIELD(uint8_t, self, QP_CALLED) ? 0 : to_call(self);
        return c ? c->em3u : 0;
    case 1: return (int)small_to_call(self);
    case 2: return called_one(self) != 0;
    case 3: return FIELD(uint8_t, self, QP_WALKED);
    case 4: return on_ledge(self);
    case 5:
        if (FIELD(float, self, QP_T_CALL) > 0.0f || !qp_cond(self, 0)) return 0;
        return crimson ? (hp > 0.5f && hp < 0.9f) || hp <= 0.4f : (hp > 0.4f && hp < 0.75f) || hp <= 0.3f;
    case 6:
        if (questRank() <= 1 && !crimson) return hp > 0.85f ? 1 : hp < 0.3f ? 2 : 0;
        return hp > 0.95f ? 1 : hp < 0.45f ? 2 : 0;
    case 7: return partBreaks(self, 6) >= 3;
    case 10: return FIELD(float, self, QP_T_9C) <= 0.0f;
    case 11: return FIELD(float, self, QP_T_A0) <= 0.0f;
    case 12:                                     /* for 3U's `4b` 0x0c: his spit works on the hunter he is after */
        if (REC(self)[REC_TGT_KIND] != 1) return 0;
        pl = targetHunter(self, REC(self)[REC_TGT_KIND + 2], REC(self)[REC_TGT_KIND + 4]);
        return pl && (FIELD(uint32_t, pl, 0x2850) & 0xc00) != 0;
    }
    return 0;
}
