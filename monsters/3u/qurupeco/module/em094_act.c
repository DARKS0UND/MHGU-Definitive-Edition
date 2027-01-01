/* em094_act.c: Qurupeco's category 0 (3U 0x82a6b8): waits, and 1 (0x69aa58): stands, songs, calls, eating and sleep. */
#include "game.h"
#include "util.h"
#include "em094.h"

/* every monster's waits; a motion that runs already goes on (0x82a878). 3U does nothing for 5 and from 7 */
int qp_cat0(void *self, uint32_t num)
{
    static const uint8_t motion[7] = {1, 2, 17, 27, 1, 0, 27};
    if (num > 6 || num == 5) return 0;
    if (STEP(self) == 0) {
        qp_begin(self);
        if (num == 3) restApply(self, restValue(self));
        else setTargetMode(self, num == 6 ? 3 : 0);
        TIMER(self) = T30(150.0f);
        if (curMotion(self) != MO(motion[num])) setMotion(self, MO(motion[num]), num < 2 || num == 4 ? 10.0f : 6.0f, 0.0f);
    } else if (num == 0 || num == 4 ? qp_timer(self) : isMotionEnd(self)) {
        if (num == 3) qp_end_hover(self);
        else if (num == 6) qp_end_air(self);
        else qp_end(self);
    }
    return 1;
}

/* 0x69ec38: he sings long: a large monster's call runs, or one of the flint songs 1/9 19 20 38, and his AI asked for the
 * long one (his calls' scripts do once his beak is broken) */
int qp_sings_long(void *self)
{
    uint32_t n = NUM(self);
    if (!qp_large_call(self) && !(ACT(self) == 1 && (n == 9 || n == 19 || n == 20 || n == 38))) return 0;
    return PARAM(self) == 1;
}

/* at High Rank and above he sings at 1.2, whatever his own motion speed, and as much shorter */
static void sing_at_rank(void *self)
{
    if (questRank() <= 1) return;
    setMotionSpeed(self, 1.2f / motionSpeed(self));
    TIMER(self) *= 0.8333333f;
}

/* 0x6a18b8: the large monsters' song, then 1/21 */
static void qp_6a18b8(void *self)
{
    if (STEP(self) == 0) {
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(200), 4.0f, 0.0f);
        TIMER(self) = T30(qp_sings_long(self) ? 300.0f : 150.0f);
        sing_at_rank(self);
    } else if (STEP(self) == 1 && qp_timer(self)) {
        qp_chain(self, 1, 21);
    }
}

/* 0x6a19e4: the call of one monster, then 1/22; fast: at 1.5 */
static void qp_6a19e4(void *self, int fast)
{
    switch (STEP(self)) {
    case 0:
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(200), 4.0f, 0.0f);
        if (fast) setMotionSpeed(self, 1.5f / motionSpeed(self));
        TIMER(self) = T30(110.0f) * (qp_sings_long(self) ? 2.0f : 1.0f) / motionSpeed(self);
        return;
    case 1:
        if (!motionCheck(self, 1, 0, 68.0f, 0.0f)) return;
        STEP(self) = 2;
        setMotion(self, MO(202), 0.0f, 0.0f);
        if (fast) setMotionSpeed(self, 1.5f / motionSpeed(self));
        return;
    case 2:
        if (qp_timer(self)) qp_chain(self, 1, 22);
        return;
    }
}

/* 0x6a1bb8: a flint song, then 1/18, where it takes effect (em094_song.c) */
static void qp_6a1bb8(void *self, uint32_t song)
{
    if (STEP(self) == 0) {
        FIELD(uint8_t, self, QP_SONG) = (uint8_t)song;
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(203), 6.0f, 0.0f);
        TIMER(self) = T30(qp_sings_long(self) ? 315.0f : 210.0f);
        sing_at_rank(self);
    } else if (STEP(self) == 1 && qp_timer(self)) {
        qp_chain(self, 1, 18);
    }
}

/* a motion once, then the action ends */
static void stand(void *self, uint32_t motion, float blend)
{
    if (STEP(self) == 0) {
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, motion, blend, 0.0f);
    } else if (STEP(self) == 1 && isMotionEnd(self)) {
        qp_end(self);
    }
}

/* 1/5, 1/98: swallows; stamina + 400, or + 1000 when exhausted (0x8345f8) */
static void swallow(void *self)
{
    int done = STEP(self) == 1 && isMotionEnd(self);
    if (done) staminaAdd(self, isExhausted(self) ? 1000 : 400);
    stand(self, MO(20), 8.0f);
}

/* 0x6a14c0: eats; 1/24 without the bites */
static void qp_6a14c0(void *self, int quiet)
{
    if (quiet) sleepFlagA(self);
    if (STEP(self) == 0) {
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(19), 6.0f, 0.0f);
        TIMER(self) = T30(300.0f);
    } else if (STEP(self) == 1) {
        if (!quiet && frameAt(self, 96.0f)) qp_bite(self, 0x30);
        if (!quiet && frameAt(self, 264.0f)) qp_bite(self, 0x58);
        if (qp_timer(self)) qp_chain(self, 1, quiet ? 98 : 5);
    }
}

/* 0x6a1dac: motion 17 until its end, or for 20 ticks */
static void qp_6a1dac(void *self, int brief)
{
    if (brief) noticeNobody(self);
    if (STEP(self) == 0) {
        qp_begin(self);
        setTargetMode(self, 0);
        if (curMotion(self) != MO(17)) setMotion(self, MO(17), 6.0f, 0.0f);
        TIMER(self) = T30(brief ? 20.0f : 65535.0f);
    } else if (STEP(self) == 1 && (isMotionEnd(self) || qp_timer(self))) {
        qp_end(self);
    }
}

/* 0x6a162c: sleeps 1800 ticks and heals; on a ledge out of the hunters' reach (question 4) one within 3000 wakes him */
static void qp_6a162c(void *self)
{
    if (STEP(self) != 2) {
        sleepFlagB(self);
        sleepFlagA(self);
    }
    switch (STEP(self)) {
    case 0:
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(23), 6.0f, 0.0f);
        return;
    case 1:
        if (!isMotionEnd(self)) return;
        STEP(self) = 2;
        setMotion(self, MO(24), 0.0f, 0.0f);
        TIMER(self) = T30(1800.0f);
        sleepStart(self);
        return;
    case 2:
        sleepTick(self, 1, 30, 0.5f);
        if (FIELD(uint8_t, self, EN_CONTROLLED) == 1 && qp_cond(self, 4) && qp_hunter_near(self, 3000.0f))
            TIMER(self) = 0.0f;
        if (!qp_timer(self)) return;
        STEP(self) = 3;
        setMotion(self, MO(25), 4.0f, 0.0f);
        sleepEnd(self, 0, AREA(self));
        return;
    case 3:
        if (isMotionEnd(self)) qp_end(self);
        return;
    }
}

/* Not 3U's: what he does with a hunter on his back (tools/ai_em094.py, tools/mount_em094.py), as GU's Yian Kut-Ku. He
 * rampages to throw the hunter off (Kut-Ku's 1/7, 0xd4a7c4) .. */
static void rampage(void *self)
{
    if (STEP(self) == 0) {
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(326), 4.0f, 0.0f);
        camEvent(self, 5, 255, 0, 0.0f);
        attackEx(self, 0, QP_RAMPAGE, 0);
        return;
    }
    /* set by 20 of GU's monsters over the hard part of a buck, cleared every tick (0xa5374); its reader is not known */
    if (motionCheck(self, 3, 0, 160.0f, 260.0f)) FIELD(uint8_t, self, 0x7588) = 1;
    spinWindow(self, 192.0f, 234.0f, 0x71c7);
    spinWindow(self, 242.0f, 300.0f, -0x71c7);
    if (isMotionEnd(self)) qp_end(self);
}

/* .. and between two rampages he swipes his tail (1/8), once and faster than in a fight: the time for the hunter's
 * knife */
static void ridden_swipe(void *self)
{
    if (STEP(self) == 0) {
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(50), 6.0f, 0.0f);
        attackEx(self, 0, 3, 0);
        camEvent(self, 0, 255, 0, 0.0f);
        setMotionSpeed(self, 1.3f);
        return;
    }
    spinWindow(self, 18.0f, 56.0f, -0x7333);        /* his own turn (7/1) */
    if (isMotionEnd(self)) qp_end(self);
}

int qp_cat1(void *self, uint32_t num)
{
    switch (num) {
    case 0:
        if (STEP(self) == 1 && CRIMSON(self) && frameAt(self, 184.0f)) attackEx(self, 0, 0x10, 0);
        stand(self, MO(5), 10.0f);
        return 1;
    case 1: stand(self, MO(18), 10.0f); return 1;
    case 2: stand(self, MO(124), 2.0f); return 1;
    case 3:
        if (STEP(self) == 0 && curMotion(self) == MO(221)) { qp_begin(self); setTargetMode(self, 0); }
        else stand(self, MO(221), 4.0f);
        return 1;
    case 4: qp_6a14c0(self, 0); return 1;
    case 5: swallow(self); return 1;
    case 6: qp_6a162c(self); return 1;
    case 7: case 23: case 31: case 32: case 91: case 92: case 93: case 94: case 95: case 96:
        qp_6a18b8(self);
        return 1;
    case 9: qp_6a1bb8(self, 0); return 1;
    case 19: qp_6a1bb8(self, 1); return 1;
    case 20: qp_6a1bb8(self, 2); return 1;
    case 38: qp_6a1bb8(self, 3); return 1;
    case 101: qp_6a1bb8(self, 4); return 1;
    case 102: qp_6a1bb8(self, 5); return 1;
    case 10: stand(self, MO(230), 4.0f); return 1;
    case 11: stand(self, MO(231), 6.0f); return 1;
    case 12: stand(self, MO(232), 6.0f); return 1;
    case 18:                                  /* the flint song takes effect: he turns once around */
        sleepFlagA(self);
        if (STEP(self) == 1) {
            spinWindow(self, 4.0f, 38.0f, -0x4000);
            spinWindow(self, 48.0f, 74.0f, -0x4000);
            spinWindow(self, 84.0f, 112.0f, -0x4000);
            spinWindow(self, 112.0f, 130.0f, -0x4000);
        }
        stand(self, MO(204), 0.0f);
        return 1;
    case 21: stand(self, MO(201), 4.0f); return 1;
    case 22: stand(self, MO(220), 6.0f); return 1;
    case 24: qp_6a14c0(self, 1); return 1;
    case 37: qp_6a1dac(self, 0); return 1;
    case 97: sleepFlagA(self); stand(self, MO(18), 10.0f); return 1;
    case 98: sleepFlagA(self); swallow(self); return 1;
    case 99:
        noticeNobody(self);
        if (STEP(self) == 0) {
            qp_begin(self);
            setTargetMode(self, 0);
            if (curMotion(self) != MO(1)) setMotion(self, MO(1), 10.0f, 0.0f);
            TIMER(self) = T30(20.0f);
        } else if (STEP(self) == 1 && qp_timer(self)) {
            qp_end(self);
        }
        return 1;
    case 100: qp_6a1dac(self, 1); return 1;
    case 110: rampage(self); return 1;
    case 111: ridden_swipe(self); return 1;
    case 8: case 13: case 14: case 15: case 16: case 17: case 33: case 34: case 104: case 106:
        qp_6a19e4(self, 0);
        return 1;
    case 25: case 26: case 27: case 28: case 29: case 30: case 35: case 36: case 105: case 107:
        qp_6a19e4(self, 1);
        return 1;
    }
    if (num >= 39 && num <= 64) { qp_6a19e4(self, 0); return 1; }
    if (num >= 65 && num <= 90) { qp_6a19e4(self, 1); return 1; }
    return 0;
}
