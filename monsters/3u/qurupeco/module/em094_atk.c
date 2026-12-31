/* em094_atk.c: Qurupeco's category 7 (3U 0x69b368): his attacks. */
#include "game.h"
#include "util.h"
#include "em094.h"

#define SLOT0_ACTIVE(self) FIELD(uint8_t, REC(self), 0x99d)     /* [3U W+0xb05] */
#define SLOT0_DIR(self)    FIELD(uint8_t, REC(self), 0x9d3)     /* [W+0xb4c] which way it throws, u16 angle >> 8 */

static void attack(void *self, uint32_t mode, uint32_t motion, float blend, uint32_t record)
{
    qp_begin(self);
    setTargetMode(self, mode);
    setMotion(self, motion, blend, 0.0f);
    if (record) attackEx(self, 0, record, 0);
}

static void tire(void *self) { staminaAdd(self, -12); }       /* 0x8345f8 */

static void g_rank_speed(void *self) { if (questRank() == 5) setMotionSpeed(self, 1.2f); }

/* 0x6a1e80, 7/1: spins twice with his tail. Crimson, while not exhausted, with the fan open */
static const float s_spin_speed[] = { 0, 1, 18, 0.9f, 70, 0.9f, 90, 1, -1, 1 };          /* 0xc50320 */
static const float s_spin_dir[] = { 0, 180, 46, 180, 68, 0, -1, 0 };                     /* 0xc4fbd8, degrees */

static void qp_6a1e80(void *self)
{
    int fan = CRIMSON(self) && !isExhausted(self);
    uint32_t motion = fan ? MO(238) : MO(50), record = fan ? 14 : 3;

    if (STEP(self) == 0) {
        attack(self, 0, motion, 4.0f, record);
    } else {
        setMotionSpeed(self, curveAt(motionFrame(self), s_spin_speed));
        spinWindow(self, 18.0f, 56.0f, -0x7333);
        if (SLOT0_ACTIVE(self))
            SLOT0_DIR(self) = (uint8_t)((uint32_t)(curveAt(motionFrame(self), s_spin_dir) * 65536.0f / 360.0f + 0.5f) >> 8);
        if (fan) {
            if (frameAt(self, 54.0f)) attackEx(self, 1, 0x11, 0);
            if (motionCheck(self, 3, 0, 40.0f, 70.0f)) shotsOff(self);
        }
        if (!isMotionEnd(self)) return;
        if (STEP(self) == 2) { qp_end(self); return; }
        STEP(self) = 2;
        setMotion(self, motion, 0.0f, 0.0f);
        attackEx(self, 0, record, 0);
    }
    if (fan) attackEx(self, 1, 15, 0);
}

/* 0x6a24c0: runs his target down */
enum { RUN_PAST, RUN_250, RUN_FALL, RUN_LEAP, RUN_PECK };

static void qp_6a24c0(void *self, uint32_t how)
{
    static const float s_dist[] = { 300, -250, -100, -1600, -500 }, s_least[] = { 20, 10, 0, 0, 10 };
    uint8_t *step2 = &FIELD(uint8_t, REC(self), REC_STEP1);

    switch (STEP(self)) {
    case 0:
        qp_begin(self);
        setTargetMode(self, 0);
        tire(self);
        setMotion(self, MO(8), 4.0f, 0.0f);
        attackEx(self, 0, 4, 3);
        setStopDist(self, how == RUN_FALL ? 0 : 0x10, 0, s_dist[how]);
        if (how == RUN_FALL && STOPDIST(self) > 800.0f) STOPDIST(self) = 800.0f;
        TIMER(self) = T30(s_least[how]);
        return;
    case 1:
        if (TIMER(self) > 0.0f) qp_timer(self);
        if (!inRange(self, 0, how == RUN_PAST ? W30(0x80) : W30(0x40)) || TIMER(self) > 0.0f) return;
        STEP(self) = 2;
        *step2 = 0;
        if (how == RUN_FALL) { setMotion(self, MO(64), 4.0f, 0.0f); return; }
        attackOff(self, 0);
        if (how == RUN_LEAP) qp_chain(self, 4, 7);
        else if (how == RUN_PECK) qp_chain(self, 7, 7);
        else setMotion(self, MO(9), 4.0f, 0.0f);
        return;
    case 2:
        if (how == RUN_FALL && *step2 == 0 && motionCheck(self, 1, 0, 120.0f, 0.0f)) {
            *step2 = 1;
            attackOff(self, 0);
        }
        if (isMotionEnd(self)) qp_end(self);
        return;
    }
}

/* 0x6a2850, 7/7: pecks three times: records 6, 7 and 8, each when the one before is over */
static void qp_6a2850(void *self)
{
    uint8_t *step2 = &FIELD(uint8_t, REC(self), REC_STEP1);

    if (STEP(self) == 0) {
        *step2 = 0;
        attack(self, 0, MO(222), 4.0f, 6);
        return;
    }
    if (!motionCheck(self, 1, 0, 20.0f, 0.0f)) turnToTarget(self, W30(0x60), 0);
    if (*step2 < 2 && !SLOT0_ACTIVE(self)) attackEx(self, 0, 7 + (*step2)++, 0);
    if (isMotionEnd(self)) qp_end(self);
}

/* 0x6a29b4, 7/8: drops onto his target from the air */
static void qp_6a29b4(void *self)
{
    if (STEP(self) == 0) {
        float d;
        tire(self);
        attack(self, 3, MO(54), 2.0f, 5);
        resetVel(self);
        d = qp_dist_xz(POS(self), TARGET(self));
        VEL(self)[2] = V30(d < 300.0f ? 0.0f : d < 500.0f ? d * 12.0f * 0.005f : 12.0f);
        return;
    }
    if (!motionCheck(self, 1, 0, 60.0f, 0.0f)) {
        rotateVel(self, ANGLES(self), 0);
        turnToTarget(self, W30(0x40), 0);
    }
    if (isMotionEnd(self)) qp_end_air(self);
}

/* 0x6a2b14: strikes his flints together, then lunges 3, 2 or 1 times (kind 0, 1, 2) */
static void qp_6a2b14(void *self, uint32_t kind, uint32_t chain, int early)
{
    if (STEP(self) == 0) {
        attack(self, 0, kind == 0 ? MO(235) : kind == 1 ? MO(206) : MO(233), 4.0f, 0);
        if (NUM(self) == 9 || NUM(self) == 23 || NUM(self) == 24) g_rank_speed(self);
        return;
    }
    if (motionCheck(self, 3, 0, 76.0f, 104.0f)) turnToTarget(self, W30(0x600), 0);
    if (kind == 0 && frameAt(self, 24.0f)) qp_fx_at(self, 8, 0.0f, 320.0f, 200.0f);
    if (frameAt(self, 36.0f)) {
        if (kind == 0) qp_fx_at(self, 8, 0.0f, 320.0f, 200.0f);
        else if (kind == 1 || !early) qp_fx_at(self, 8, 20.0f, 130.0f, 160.0f);
    }
    if (frameAt(self, 88.0f)) {
        if (kind == 2 && early) qp_fx_at(self, 8, 0.0f, 400.0f, 180.0f);
        else qp_fx_at(self, 8, kind == 1 && early ? 25.0f : 0.0f, 320.0f, 200.0f);
    }
    if (!isMotionEnd(self)) return;
    FIELD(uint8_t, self, QP_LEFT) = (uint8_t)(3 - kind);
    qp_chain(self, 7, chain);
}

/* 0x6a2f38: leaps back with a gust of wind, then lands (7/10), stays up (7/11) or backs away further (7/16) */
static const float s_leap_back[] = { 0, -6, 14, -18, 24, -11, 42, -10, -1, -10 };        /* 0xc50150 */

static void qp_6a2f38(void *self, uint32_t then)
{
    int fast = then == 2;                        /* 1.2 in G rank for 7/16 only */

    switch (STEP(self)) {
    case 0:
        attack(self, 0, MO(209), 4.0f, 0);
        if (fast) g_rank_speed(self);
        return;
    case 1:
        if (!isMotionEnd(self)) return;
        STEP(self) = 2;
        setTargetMode(self, 3);
        setMotion(self, MO(211), 0.0f, 0.0f);
        if (fast) g_rank_speed(self);
        qp_stop(self);
        VEL(self)[2] = curveSpeed(self, s_leap_back);
        rotateVel(self, ANGLES(self), 0);
        return;
    case 2:
        if (frameAt(self, 16.0f)) qp_wind(self);
        if (!isMotionEnd(self)) {
            VEL(self)[2] = curveSpeed(self, s_leap_back);
            rotateVel(self, ANGLES(self), 0);
            return;
        }
        if (then == 1) { qp_end_air(self); return; }
        if (then == 2) { qp_chain(self, 4, 8); return; }
        STEP(self) = 3;
        setTargetMode(self, 0);
        setMotion(self, MO(210), 0.0f, 0.0f);
        return;
    case 3:
        if (isMotionEnd(self)) qp_end(self);
        return;
    }
}

/* 0x6a330c, 7/12: swoops back and strikes with his legs, up to 100 lower than he flies */
static const float s_swoop_y[] = { 60, -19.5f, 90, 6.5f, 100, 6.5f, 144, 0, -1, 0 };     /* 0xc500c8 */
static const float s_swoop_z[] = { 0, 0, 30, -12, 54, 0, 60, 14, 70, 30, 90, 18, 100, 6, 144, 0, -1, 0 }; /* 0xc500f0 */

static void qp_6a330c(void *self)
{
    if (STEP(self) == 0) {
        tire(self);
        attack(self, 3, MO(56), 6.0f, 2);
        qp_stop(self);
        vertSet(self, 0.0f);
        return;
    }
    if (!motionCheck(self, 1, 0, 50.0f, 0.0f)) turnToTarget(self, W30(0x100), 0);
    vertAccel(self, curveSpeed(self, s_swoop_y));
    HEIGHT(self) = HEIGHT(self) > 0.0f ? 0.0f : HEIGHT(self) < -100.0f ? -100.0f : HEIGHT(self);
    VEL(self)[2] = curveSpeed(self, s_swoop_z);
    rotateVel(self, ANGLES(self), 0);
    if (isMotionEnd(self)) qp_end_air(self);
}

/* 0x6a38dc: strikes his flints where he stands; early: attack record 11 and no blast (7/31, 7/33) */
static void qp_6a38dc(void *self, int early, int turns)
{
    if (STEP(self) == 0) {
        attack(self, 0, MO(227), 4.0f, early ? 11 : 0);
        return;
    }
    if (turns && motionCheck(self, 2, 0, 30.0f, 0.0f)) turnToTarget(self, W30(0x300), 0);
    if (!early && frameAt(self, 46.0f)) qp_blast(self, 25.0f, 120.0f, 175.0f);
    if (isMotionEnd(self)) qp_end(self);
}

/* 0x6a228c and 0x6a3a64: spits three times, each with its own pitch and yaw */
struct spit { float at[3]; uint16_t pitch[3], yaw[3]; };

static const struct spit
    s_spit_air   = { { 126, 130, 134 }, { 0x271c, 0x271c, 0x238e }, { 0xe38f, 0xf1c8, 0 } },   /* 7/2 */
    s_spit_air2  = { { 126, 130, 134 }, { 0x11c7, 0x0e39, 0x0c17 }, { 0xe38f, 0xf1c8, 0 } },   /* 7/17 */
    s_spit       = { { 100, 108, 118 }, { 0x271c, 0x271c, 0x238e }, { 0xe38f, 0xf1c8, 0 } },   /* 7/20 */
    s_spit2      = { { 100, 108, 118 }, { 0x11c7, 0x0e39, 0x0c17 }, { 0xe38f, 0xf1c8, 0 } },   /* 7/21 */
    s_spit_low   = { { 100, 108, 118 }, { 0xfc73, 0xf8e5, 0xf556 }, { 0xe38f, 0xf1c8, 0 } };   /* 7/34 */

static void spits(void *self, const struct spit *s, uint32_t mode, uint32_t motion, uint32_t kind)
{
    if (STEP(self) == 0) {
        tire(self);
        attack(self, mode, motion, 6.0f, 0);
        FIELD(uint16_t, self, QP_HITSER) = qp_hit_serial();
        g_rank_speed(self);
        return;
    }
    for (uint32_t i = 0; i < 3; i++)
        if (frameAt(self, s->at[i])) qp_spit(self, kind, s->pitch[i], s->yaw[i]);
    if (!isMotionEnd(self)) return;
    if (mode) qp_end_air(self);
    else qp_end(self);
}

/* 0x6a3484: a flint lunge. turn: turns to his target first (the second lunge on); leap: the series ends with a leap
 * into the air (2/4); early: attack record 12 in place of the blast. 3U 0xc501a0 */
static const float s_lunge[] = { 0, 0, 1, 18, 8, 9, 18, 7, 32, 2, 40, 0, -1, 0 };

static void qp_6a3484(void *self, int turn, int leap, int early)
{
    uint8_t *step2 = &FIELD(uint8_t, REC(self), REC_STEP1), *left = &FIELD(uint8_t, self, QP_LEFT);
    float k;

    if (STEP(self) == 0) {
        *step2 = 0;
        attack(self, 0, turn ? MO(226) : MO(224), 2.0f, early && !turn ? 12 : 0);
        if (turn && !early) qp_last_blast(self);
        resetVel(self);
        k = qp_dist(POS(self), TARGET(self)) / 300.0f;
        FIELD(float, self, QP_SPEEDK) = k > 4.0f ? 4.0f : k < 0.8f ? 0.8f : k;
        if (!early) g_rank_speed(self);
        return;
    }
    if (turn && *step2 == 0) {
        if (motionCheck(self, 3, 0, 0.0f, 20.0f)) turnToTarget(self, W30(0x800), 0);
        if (!isMotionEnd(self)) return;
        *step2 = 1;
        setMotion(self, MO(224), 2.0f, 0.0f);
        if (early) attackEx(self, 0, 12, 0);
        else g_rank_speed(self);
        return;
    }
    VEL(self)[2] = curveSpeed(self, s_lunge) * FIELD(float, self, QP_SPEEDK);
    rotateVel(self, ANGLES(self), 0);
    if (!early && frameAt(self, 24.0f)) qp_blast(self, 0.0f, 80.0f, 230.0f);
    if (leap && *left == 1 && frameAt(self, 30.0f)) qp_last_blast(self);
    if (!motionCheck(self, 1, 0, 32.0f, 0.0f)) return;
    STEP(self) = 2;
    if (--*left) qp_chain(self, 7, leap ? 26 : early ? 30 : 14);
    else if (leap) qp_chain(self, 2, 4);
    else qp_chain(self, 7, early ? 38 : 15);
}

/* 0x6a3d30, 7/35: Crimson strikes his flints for a flash that blinds; twice when both his wings are broken */
static void qp_6a3d30(void *self)
{
    uint8_t *strikes = &FIELD(uint8_t, self, QP_STRIKES);

    switch (STEP(self)) {
    case 0:
        attack(self, 0, MO(234), 6.0f, 0);
        *strikes = 0;
        return;
    case 1:
        if (!isMotionEnd(self)) return;
        if (*strikes == 0 && partBreaks(self, 1) && partBreaks(self, 2)) {
            *strikes = 1;
            setMotion(self, MO(234), 0.0f, 0.0f);
            return;
        }
        STEP(self) = 2;
        setMotion(self, MO(236), 6.0f, 0.0f);
        return;
    case 2:
        if (frameAt(self, 38.0f)) qp_flash_light(self, 0.0f, 290.0f, 210.0f);
        if (frameAt(self, 54.0f)) qp_flash(self, 0.0f, 290.0f, 210.0f, 2000.0f);
        if (frameAt(self, 95.0f)) attackEx(self, 0, 13, 0);
        if (isMotionEnd(self)) qp_end(self);
        return;
    }
}

/* where his target is now (target slot 0: kind, sub and parameter bytes from rec+0x230) */
static void refresh_target(void *self)
{
    uint8_t *t = REC(self) + 0x230;
    tgtUpdate(self, 0, TARGET(self), t, t + 2, t + 4, t + 6, (float *)(t + 8), (uint16_t *)(t + 16));
}

/* 0x6a4058: climbs 300 higher (7/36 from the ground, 7/37 from the air), flies to 600 from his target, spits three
 * times and stays for three wing beats */
static void qp_6a4058(void *self, int airborne)
{
    static const struct spit s = { { 126, 130, 134 }, { 0x3555, 0x31c7, 0x2fa5 }, { 0xe38f, 0xf1c8, 0 } };
    uint8_t *beats = &FIELD(uint8_t, self, QP_STRIKES);

    if (STEP(self) >= 4 && STEP(self) <= 6) vertSet(self, 300.0f);
    switch (STEP(self)) {
    case 0:
        if (!airborne) { attack(self, 0, MO(42), 6.0f, 0); return; }
        attack(self, 3, MO(27), 0.0f, 0);
        STEP(self) = 3;
        return;
    case 1:
        if (!isMotionEnd(self)) return;
        STEP(self) = 2;
        setTargetMode(self, 3);
        setMotion(self, MO(68), 0.0f, 0.0f);
        return;
    case 2:
        if (!isMotionEnd(self)) return;
        STEP(self) = 3;
        setMotion(self, MO(27), 6.0f, 0.0f);
        return;
    case 3:
        if (HEIGHT(self) <= 300.0f) {
            vertAccel(self, V30(HEIGHT(self) < 250.0f ? 8.0f : 4.0f));
            return;
        }
        vertSet(self, 300.0f);
        refresh_target(self);
        STEP(self) = 4;
        return;
    case 4:
        if (!turnToTarget(self, W30(0x300), 0)) return;
        STEP(self) = 5;
        setStopDist(self, 0, 0, -600.0f);
        qp_stop(self);
        VEL(self)[2] = V30(40.0f);
        ACC(self)[2] = A30(1.0f);
        return;
    case 5:
        if (inRange(self, 0, W30(0x80))) {
            STEP(self) = 6;
            tire(self);
            setMotion(self, MO(223), 6.0f, 0.0f);
            FIELD(uint16_t, self, QP_HITSER) = qp_hit_serial();
            return;
        }
        accelVel(self, ANGLES(self), 0);
        if (VEL(self)[2] > V30(70.0f)) VEL(self)[2] = V30(70.0f);
        return;
    case 6:
        for (uint32_t i = 0; i < 3; i++)
            if (frameAt(self, s.at[i])) qp_spit(self, 7, s.pitch[i], s.yaw[i]);
        if (!isMotionEnd(self)) return;
        STEP(self) = 7;
        *beats = 0;
        setMotion(self, MO(27), 6.0f, 0.0f);
        return;
    case 7:
        if (frameAt(self, 52.0f) && ++*beats == 3) qp_end_air(self);
        return;
    }
}

/* 7/15 and 7/38: the end of the lunges */
static void lunge_end(void *self, int blast)
{
    if (STEP(self) == 0) {
        attack(self, 0, MO(225), 2.0f, 0);
        if (blast) { qp_last_blast(self); g_rank_speed(self); }
    } else if (isMotionEnd(self)) {
        qp_end(self);
    }
}

int qp_cat7(void *self, uint32_t num)
{
    switch (num) {
    case 0:
        if (STEP(self) == 0) attack(self, 0, MO(47), 4.0f, 1);
        else if (isMotionEnd(self)) qp_end(self);
        return 1;
    case 1:  qp_6a1e80(self); return 1;
    case 2:  spits(self, &s_spit_air, 3, MO(223), 7); return 1;
    case 17: spits(self, &s_spit_air2, 3, MO(223), 7); return 1;
    case 20: spits(self, &s_spit, 0, MO(228), 7); return 1;
    case 21: spits(self, &s_spit2, 0, MO(228), 7); return 1;
    case 34: spits(self, &s_spit_low, 0, MO(237), 0x23); return 1;
    case 3: case 22: qp_6a24c0(self, RUN_PAST); return 1;
    case 4:  qp_6a24c0(self, RUN_250); return 1;
    case 5:  qp_6a24c0(self, RUN_FALL); return 1;
    case 6:  qp_6a24c0(self, RUN_LEAP); return 1;
    case 18: qp_6a24c0(self, RUN_PECK); return 1;
    case 7:  qp_6a2850(self); return 1;
    case 8:  qp_6a29b4(self); return 1;
    case 9:  qp_6a2b14(self, 0, 13, 0); return 1;
    case 23: qp_6a2b14(self, 1, 13, 0); return 1;
    case 24: qp_6a2b14(self, 1, 25, 0); return 1;
    case 27: qp_6a2b14(self, 1, 29, 1); return 1;
    case 28: qp_6a2b14(self, 2, 29, 1); return 1;
    case 10: qp_6a2f38(self, 0); return 1;
    case 11: qp_6a2f38(self, 1); return 1;
    case 16: qp_6a2f38(self, 2); return 1;
    case 12: qp_6a330c(self); return 1;
    case 13: qp_6a3484(self, 0, 0, 0); return 1;
    case 14: qp_6a3484(self, 1, 0, 0); return 1;
    case 25: qp_6a3484(self, 0, 1, 0); return 1;
    case 26: qp_6a3484(self, 1, 1, 0); return 1;
    case 29: qp_6a3484(self, 0, 0, 1); return 1;
    case 30: qp_6a3484(self, 1, 0, 1); return 1;
    case 15: lunge_end(self, 1); return 1;
    case 38: lunge_end(self, 0); return 1;
    case 19: qp_6a38dc(self, 0, 0); return 1;
    case 31: qp_6a38dc(self, 1, 0); return 1;
    case 32: qp_6a38dc(self, 0, 1); return 1;
    case 33: qp_6a38dc(self, 1, 1); return 1;
    case 35: qp_6a3d30(self); return 1;
    case 36: qp_6a4058(self, 0); return 1;
    case 37: qp_6a4058(self, 1); return 1;
    }
    return 0;
}
