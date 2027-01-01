/* em094_react.c: Qurupeco's reactions, deaths and his arrival (3U categories 10 0x69b844, 11 0x84d864, 12 0x69ef64).
 *
 * 3U's reaction player (0x8326e0) is GU's 0xa134c and runs the same tables; the numbers that ask for one are GU's own
 * (notes/actions.md, Reactions: both games choose by the same kinds). The tables below are 3U's with the units turned:
 * a wait is twice as long, a movement of type 2 {velocity, acceleration} becomes {v / 2 - a / 4, a / 4} (C: Capcom's
 * Great Jaggi in 4U and the 13 monsters 3U and GU share).
 * GU numbers 3U does not have (jumps, mounts) are those of GU's Yian Kut-Ku (0xd5263c, tables 0x17a2b30..), whose
 * motions of list 3 are the same animations as Qurupeco's list 1 (tools/mount_em094.py): 148 a fall after hits from
 * jumps, 155 (157 in the air) he falls as the hunter gets on, 187 lies there, 188 gets up, 161 gets up with the
 * hunter on his back (162 in the air), 171 / 173 he has thrown them off, 167 the long topple when they win. */
#include "game.h"
#include "em094.h"

#define hitSide   FN(uint32_t (*)(void *), 0x9e97c)    /* 1 = 3U's side 0, 2 = side 1 (GU's Barioth, C) */
#define reactPlay FN(void (*)(void *, const void *, uint32_t), 0xa134c)

typedef struct { uint32_t op; const void *arg; } rx_op;
typedef struct {
    uint16_t motion, pad;
    float blend, start;
    uint32_t flags;
    uint16_t kind;             /* over (0xa0d10): 1 at the motion's end, 2 on the ground, 4 after the wait, 8 at the
                                * frame of op 5, 0x100 after the ailment's time, 0x200 after the trap's or the flash's */
    uint8_t move, pad2;
    const float *data;
} rx_desc;
_Static_assert(sizeof(rx_op) == 8 && sizeof(rx_desc) == 24, "reaction tables");

#define MOTION(op, m, blend, start, kind, move, data) \
    { op, &(const rx_desc){ m, 0, blend, start, 0, kind, move, 0, data } }
#define PLAY(m, blend, kind) MOTION(0, MO(m), blend, 0.0f, kind, 0, 0)
#define VAL(op, v)  { op, (const void *)(v) }
#define WAIT(ticks) VAL(3, ticks)
#define HOLD        VAL(6, 0)
#define DEAD        VAL(7, 0)
#define END         { 0xff, 0 }
#define NEXT        { 0xfd, 0 }                         /* the number that follows this one (GU 0x9fe7c) */
#define LAST        { 0xfe, 0 }                         /* the same once the state is over (GU 0xa0070) */

static const float s_shot[] = { 0, 5.1f, 0, 0, -0.1f, 0 }, s_leap[] = { 0, 35.2f, 0, 0, -0.2f, 0 };
static const float s_drop[] = { -50, -10 }, s_glide[] = { -6, 20 }, s_twice = 2.0f;
static const float s_hang[6], s_sink[] = { -22.5f, -2.5f };
static const struct { float from, to; uint32_t angle; } s_turn = { 40.0f, 70.0f, 0x8000 };      /* by motion frame */

/* 0xc50.. / 0xc51..: he falls out of the air */
#define SHOT_DOWN(start, kind) \
    VAL(0xb, 0), VAL(5, 40), MOTION(0, MO(112), 2, start, kind, 2, s_shot), MOTION(1, 0, 0, 0, 2, 1, s_drop), VAL(4, 0)

static const rx_op t_beak[] = { PLAY(100, 2, 1), END };
static const rx_op t_body[] = { PLAY(101, 2, 1), END };
static const rx_op t_leg_r[] = { PLAY(102, 4, 1), WAIT(240), PLAY(104, 0, 4), PLAY(106, 4, 1), END };
static const rx_op t_leg_l[] = { PLAY(103, 4, 1), WAIT(240), PLAY(105, 0, 4), PLAY(107, 4, 1), END };
static const rx_op t_throat[] = { PLAY(102, 4, 1), WAIT(300), PLAY(104, 0, 4), PLAY(106, 4, 1), END };
static const rx_op t_song[] = { PLAY(205, 2, 1), { 0xfe, (const uint8_t[]){ 2, 7, 0xff, 0xff } } };
static const rx_op t_shot[] = { SHOT_DOWN(0, 8), PLAY(113, 0, 1), WAIT(240), PLAY(105, 8, 4), PLAY(107, 8, 1), END };
static const rx_op t_shot_ko[] = { SHOT_DOWN(0, 8), PLAY(113, 0, 1), PLAY(105, 8, 1), PLAY(107, 4, 1), END };
static const rx_op t_drowsy[] = { PLAY(116, 4, 1), NEXT };
static const rx_op t_sleep[] = { PLAY(24, 0, 0x100), LAST };
static const rx_op t_para[] = { PLAY(115, 4, 0x100), LAST };
static const rx_op t_ko_l[] = { PLAY(103, 4, 1), PLAY(105, 0, 0x100), PLAY(107, 4, 1), LAST };
static const rx_op t_ko_r[] = { PLAY(102, 4, 1), PLAY(104, 0, 0x100), PLAY(106, 4, 1), LAST };
static const rx_op t_para_end[] = { PLAY(131, 4, 1), MOTION(0, MO(124), 0, 22, 1, 0, 0), END };
static const rx_op t_threat[] = { PLAY(124, 2, 1), END };
static const rx_op t_wake[] = { PLAY(25, 4, 1), PLAY(124, 10, 1), END };
static const rx_op t_dizzy[] = { PLAY(108, 2, 1), END };
static const rx_op t_sound[] = { PLAY(117, 4, 1), { 0, &(const rx_desc){ MO(14), 0, 10, 0, 1, 1, 0, 0, 0 } }, END };
static const rx_op t_pit[] = { PLAY(127, 2, 1), LAST };
static const rx_op t_pit_in[] = { PLAY(128, 4, 0x200), LAST };
static const rx_op t_pit_out[] = {
    VAL(0xb, 0), MOTION(0, MO(68), 4, 4, 1, 2, s_leap), VAL(0xb, 320), MOTION(0, MO(27), 6, 0, 3, 4, s_glide), VAL(4, 3),
    PLAY(46, 6, 1), VAL(4, 0), PLAY(65, 0, 1), END };
static const rx_op t_held[] = { PLAY(130, 4, 1), NEXT };
static const rx_op t_held_on[] = { MOTION(1, 0, 0, 0, 0x100, 0, 0), LAST };
static const rx_op t_held_ill[] = { PLAY(130, 4, 0x100), LAST };
static const rx_op t_flash[] = { HOLD, VAL(5, 60), PLAY(108, 2, 8), HOLD, PLAY(115, 6, 0x200), LAST };
#define CAMERA(shot) { 0x2e, (const uint32_t[]){ shot, 0, 0x010101ff } }
static const rx_op t_mount[] = { VAL(0x24, 0), PLAY(329, 2, 1), VAL(0x25, 0), LAST };
static const rx_op t_mount_air[] = { SHOT_DOWN(28, 8), { 0xe, &s_twice }, PLAY(113, 0, 1), LAST };
static const rx_op t_mount_lies[] = { VAL(0x24, 0), WAIT(180), PLAY(105, 0, 4), VAL(0x25, 0), LAST };
static const rx_op t_mount_rise[] = { PLAY(107, 4, 1), END };
static const rx_op t_mount_up[] = { CAMERA(4), PLAY(325, 4, 1), END };
static const rx_op t_mount_up_air[] = {
    VAL(0xb, 300), VAL(5, 148), CAMERA(2), MOTION(0, MO(323), 8, 0, 8, 2, s_hang), MOTION(1, 0, 0, 0, 2, 1, s_sink),
    VAL(4, 0), CAMERA(3), PLAY(324, 0, 1), END };
static const rx_op t_mount_off[] = { { 0xa, &s_turn }, PLAY(328, 10, 1), END };
static const rx_op t_topple[] = { PLAY(102, 4, 1), WAIT(600), PLAY(104, 2, 4), PLAY(106, 4, 1), PLAY(124, 10, 1), END };
static const rx_op t_stands[] = { PLAY(124, 10, 1), END };
static const rx_op t_mount_ends[] = { WAIT(60), HOLD, PLAY(100, 0, 4), LAST };

static const rx_op t_dies[] = { PLAY(125, 4, 1), DEAD, END };
static const rx_op t_dies_air[] = {
    VAL(0xb, 0), MOTION(0, MO(112), 2, 0, 2, 1, s_drop), VAL(4, 0), PLAY(113, 0, 1), PLAY(114, 0, 1), DEAD, END };
static const rx_op t_dies_held[] = { PLAY(130, 4, 1), DEAD, END };
static const rx_op t_captured[] = { PLAY(116, 4, 1), PLAY(24, 0, 1), END };
static const rx_op t_captured_held[] = { PLAY(130, 4, 1), END };

static const rx_op *const s_part[8] = {                /* 3U 10/23..30 */
    t_body, t_body, t_body, t_leg_r, t_leg_l, t_throat, t_beak, t_body };
static const struct { uint8_t num, flag; const rx_op *t; } s_cat10[] = {
    { 8, 1, t_shot }, { 27, 0, t_body }, { 29, 0, t_drowsy }, { 30, 0, t_sleep }, { 31, 0, t_para }, { 37, 1, t_shot_ko },
    { 42, 0, t_para_end }, { 43, 0, t_threat }, { 68, 0, t_wake }, { 69, 0, t_wake }, { 82, 0, t_dizzy },
    { 83, 1, t_shot }, { 89, 0, t_sound }, { 96, 0, t_pit }, { 97, 0, t_pit_in }, { 98, 1, t_pit_out }, { 99, 0, t_held },
    { 100, 0, t_held_on }, { 101, 0, t_held_ill }, { 102, 0, t_held_ill }, { 110, 0, t_flash }, { 112, 0, t_threat },
    { 148, 0, t_leg_r }, { 150, 1, t_shot }, { 155, 0, t_mount }, { 157, 1, t_mount_air }, { 161, 0, t_mount_up },
    { 162, 1, t_mount_up_air }, { 167, 0, t_topple }, { 169, 0, t_stands }, { 171, 0, t_mount_off },
    { 173, 0, t_mount_off }, { 187, 0, t_mount_lies }, { 188, 0, t_mount_rise }, { 189, 0, t_mount_ends },
    { 190, 0, t_mount_ends }, { 197, 0, t_stands } };

/* 0x8509a0: he starts to come down as fast as he can still brake from, 1000 above the ground */
static void drop_start(void *self)
{
    float h = POS(self)[1] - (GROUND(self) + 1000.0f);
    qp_stop(self);
    VEL(self)[1] = V30(-10.0f);
    while (h > 0.0f && VEL(self)[1] > V30(-200.0f)) {
        VEL(self)[1] -= A30(0.85f);
        h += VEL(self)[1];
    }
}

/* 0x850a50 */
static void drop(void *self)
{
    rotateVel(self, ANGLES(self), 0);
    if (VEL(self)[1] >= V30(-10.0f)) return;
    VEL(self)[1] += FIELD(float, self, 0x1c) * A30(0.85f);
    if (VEL(self)[1] > V30(-10.0f)) VEL(self)[1] = V30(-10.0f);
}

/* 12/0, coming down from the sky into a quest that runs; 1 and 2 also keep him asleep */
static void arrive(void *self, uint32_t num)
{
    if (num == 2) sleepFlagB(self);
    if (num) sleepFlagA(self);

    switch (STEP(self)) {
    case 0:
        qp_begin(self);
        restApply(self, restValue(self));
        setMotion(self, MO(27), 6.0f, 0.0f);
        drop_start(self);
        return;
    case 1:
        drop(self);
        if (!landed(self, restValue(self))) return;
        STEP(self) = 2;
        setTargetMode(self, 3);
        setMotion(self, MO(27), 6.0f, 0.0f);
        return;
    case 2:
        if (!isMotionEnd(self)) return;
        STEP(self) = 3;
        setMotion(self, MO(46), 6.0f, 0.0f);
        return;
    case 3:
        if (!isMotionEnd(self)) return;
        STEP(self) = 4;
        setTargetMode(self, 0);
        setMotion(self, MO(65), 0.0f, 0.0f);
        return;
    case 4:
        if (isMotionEnd(self)) qp_end(self);
        return;
    }
}

int qp_react(void *self, uint32_t cat, uint32_t num)
{
    if (cat == 12) {
        if (num > 2) return 0;
        arrive(self, num);
        return 1;
    }
    if (cat == 11) {
        reactPlay(self, num == 1 ? t_dies_air : num == 7 ? t_dies_held : num == 16 ? t_captured : num == 18 ? t_captured_held :
                  t_dies, num == 1);
        return 1;
    }
    if (num == 7 || (num == 20 && hitPart(self) == 5)) {
        reactPlay(self, num == 7 ? s_part[hitPart(self)] : t_song, 0);
        return 1;
    }
    if (num == 32) {
        reactPlay(self, hitSide(self) == 2 ? t_ko_r : t_ko_l, 0);
        return 1;
    }
    for (uint32_t i = 0; i < sizeof s_cat10 / sizeof s_cat10[0]; i++)
        if (s_cat10[i].num == num) { reactPlay(self, s_cat10[i].t, s_cat10[i].flag); return 1; }
    return 0;
}
