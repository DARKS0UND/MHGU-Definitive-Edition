/* em094_move.c: Qurupeco's categories 2 (3U 0x6a4964, on the ground), 3 (0x69f47c, taking off and landing) and
 * 4 (0x69a364, in the air). */
#include "game.h"
#include "util.h"
#include "em094.h"

/* 3U 0xb0b268 and 0xb0b2a8: turns on the spot (frames he turns in, largest angle | straight angle << 16) */
static const seq_rec s_turn     = { 50.0f, 100.0f, 110.0f, 0x4000 | 0x0e39u << 16,
    { { MO(14), 4.0f, 0.0f, 0 }, { MO(10), 4.0f, 0.0f, 0 }, { MO(11), 4.0f, 0.0f, 0 } } };
static const seq_rec s_turnleap = { 0.0f, 0.0f, 0.0f, 0x4000 | 0x1555u << 16,
    { { MO(14), 2.0f, 0.0f, 0 }, { MO(12), 6.0f, 0.0f, 0 }, { MO(13), 6.0f, 0.0f, 0 } } };

static void turn(void *self, const seq_rec *rec, uint32_t mode, uint32_t flags)
{
    if (STEP(self) == 0) {
        qp_begin(self);
        setTargetMode(self, 0);
        seqStart1(self, rec, mode, flags, 0);
    } else if (STEP(self) == 1 && seqPoll1(self, rec)) {
        qp_end(self);
    }
}

/* 0x6a0858 (motion 6) and 0x6a0958 (motion 7): goes to its target; how: 0 stops 300 before it, 1 at it, 2 at it but
 * after 700 at most */
static void walk(void *self, uint32_t how, uint32_t motion, float blend)
{
    if (STEP(self) == 0) {
        qp_begin(self);
        setTargetMode(self, 0);
        setStopDist(self, 0, 0, how ? 0.0f : -300.0f);
        if (how == 2 && STOPDIST(self) > 700.0f) STOPDIST(self) = 700.0f;
        setMotion(self, motion, blend, 0.0f);
    } else if (STEP(self) == 1 && inRange(self, 0, W30(0x40))) {
        qp_end(self);
    }
}

/* 0x6a0a50, 2/6: runs to where he will sing, leaning into his turns: layer 1 plays 212 or 213, weighted by the lean */
static void qp_6a0a50(void *self)
{
    float dt = FIELD(float, self, EN_DT), lean;
    uint32_t yaw, side;

    switch (STEP(self)) {
    case 0:
        FIELD(uint8_t, self, QP_LEANMOT) = 0;
        qp_begin(self);
        setTargetMode(self, 0);
        setStopDist(self, 0, 0, 0.0f);
        setMotion(self, MO(208), 6.0f, 0.0f);
        /* fall through: 3U steers from the first tick on */
    case 1:
        yaw = YAW(self);
        if (inRange(self, 0, W30(0x100))) {
            STEP(self) = 2;
            setMotion(self, MO(218), 6.0f, 0.0f);
            return;
        }
        if (dt <= 0.0f) return;
        /* degrees turned in one of 3U's ticks */
        aimSmooth(self, (float)(int16_t)(YAW(self) - yaw) * (360.0f / 65536.0f) * (2.0f / dt), 0.02f * 0.5f);
        lean = FIELD(float, REC(self), REC_AIM_W);
        side = lean >= 0.0f ? 212 : 213;
        if (FIELD(uint8_t, self, QP_LEANMOT) == side) {
            layer1SetWeight(self, lean >= 0.0f ? lean : -lean);
        } else {
            FIELD(uint8_t, self, QP_LEANMOT) = (uint8_t)side;
            layer1Pair(self, MO(212), MO(213), (float)(int32_t)motionFrame(self), lean);
        }
        return;
    case 2:
        if (isMotionEnd(self)) qp_end(self);
        return;
    }
}

/* 0x6a0c88, 2/7: hops back and turns half around, then lands hard */
static void qp_6a0c88(void *self)
{
    switch (STEP(self)) {
    case 0:
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(207), 0.0f, 0.0f);
        qp_stop(self);
        VEL(self)[2] = -15.5f * motionSpeed(self);     /* 3U 0x83c6cc is the speed x 2: V30 undone */
        qp_rot_y(VEL(self), YAW(self));
        return;
    case 1:
        spinWindow(self, 60.0f, 84.0f, 0x4000);
        spinWindow(self, 84.0f, 96.0f, 0x4000);
        if (!motionCheck(self, 1, 0, 78.0f, 0.0f)) posStep(self);
        if (!isMotionEnd(self)) return;
        STEP(self) = 2;
        setMotion(self, MO(219), 0.0f, 0.0f);
        return;
    case 2:
        if (frameAt(self, 32.0f)) itemDrop(self, POS(self), 100, 0);
        if (!isMotionEnd(self)) return;
        STEP(self) = 3;
        setMotion(self, MO(107), 4.0f, 0.0f);
        return;
    case 3:
        if (isMotionEnd(self)) qp_end(self);
        return;
    }
}

/* 0x69bbf4: leaps back into the air; 2/4 comes down again, 2/5 stays up. 1.2 times faster in G rank */
static void leap_motion(void *self, uint32_t motion, float blend)
{
    setMotion(self, motion, blend, 0.0f);
    if (questRank() == 5) setMotionSpeed(self, 1.2f);
}

/* 3U 0xc50178: frame, speed */
static const float s_leap_curve[] = { 0, -14, 14, -26, 24, -12, 42, -10, -1, -10 };

static void qp_69bbf4(void *self, int stay)
{
    uint8_t *step2 = &FIELD(uint8_t, REC(self), REC_STEP1);

    switch (STEP(self)) {
    case 0:
        qp_begin(self);
        setTargetMode(self, 0);
        leap_motion(self, MO(214), 4.0f);
        return;
    case 1:
        if (!isMotionEnd(self)) return;
        STEP(self) = 2;
        setTargetMode(self, 3);
        leap_motion(self, MO(215), 0.0f);
        qp_stop(self);
        VEL(self)[2] = curveSpeed(self, s_leap_curve);
        rotateVel(self, ANGLES(self), 0);
        return;
    case 2:
        if (!isMotionEnd(self)) {
            VEL(self)[2] = curveSpeed(self, s_leap_curve);
            rotateVel(self, ANGLES(self), 0);
            return;
        }
        STEP(self) = 3;
        *step2 = 0;
        ACC(self)[2] = A30(0.5f);
        accelVel(self, ANGLES(self), 0);
        leap_motion(self, MO(27), 6.0f);
        return;
    case 3:
        accelVel(self, ANGLES(self), 0);
        if (VEL(self)[2] > 0.0f) VEL(self)[2] = 0.0f;
        if (!isMotionEnd(self)) return;
        if (stay) { qp_end_air(self); return; }
        if (*step2 == 0) {
            *step2 = 1;
            leap_motion(self, MO(27), 0.0f);
        } else {
            STEP(self) = 4;
            leap_motion(self, MO(216), 6.0f);
        }
        return;
    case 4:
        if (!isMotionEnd(self)) return;
        STEP(self) = 5;
        setTargetMode(self, 0);
        leap_motion(self, MO(217), 0.0f);
        return;
    case 5:
        if (isMotionEnd(self)) qp_end(self);
        return;
    }
}

/* 2/16: walks right up to its target without the stop flag, then settles */
static void qp_walk_up(void *self)
{
    sleepFlagA(self);
    switch (STEP(self)) {
    case 0:
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(8), 4.0f, 0.0f);
        setStopDist(self, 0x10, 0, 0.0f);
        return;
    case 1:
        if (!inRange(self, 0, W30(0x40))) return;
        STEP(self) = 2;
        setMotion(self, MO(9), 4.0f, 0.0f);
        return;
    case 2:
        if (isMotionEnd(self)) qp_end(self);
        return;
    }
}

int qp_cat2(void *self, uint32_t num)
{
    switch (num) {
    case 0:  walk(self, 0, MO(6), 6.0f); return 1;
    case 1:  turn(self, &s_turn, 0, 0); return 1;
    case 2:  turn(self, &s_turnleap, 0, 1); return 1;
    case 3:  walk(self, 0, MO(7), 10.0f); return 1;
    case 4:  qp_69bbf4(self, 0); return 1;
    case 5:  qp_69bbf4(self, 1); return 1;
    case 6:  qp_6a0a50(self); return 1;
    case 7:  qp_6a0c88(self); return 1;
    case 8:  walk(self, 1, MO(6), 6.0f); return 1;
    case 9:  walk(self, 1, MO(7), 10.0f); return 1;
    case 10: walk(self, 2, MO(6), 6.0f); return 1;
    case 11: walk(self, 2, MO(7), 10.0f); return 1;
    case 12: turn(self, &s_turnleap, 1, 1); return 1;
    case 13: sleepFlagA(self); walk(self, 1, MO(6), 6.0f); return 1;
    case 14: sleepFlagA(self); turn(self, &s_turn, 0, 0); return 1;
    case 15: sleepFlagA(self); turn(self, &s_turnleap, 0, 1); return 1;
    case 16: qp_walk_up(self); return 1;
    }
    return 0;
}

/* ---- category 3 ---- */

/* he hovers at his rest height (0x844124(0x852324)) and plays a motion */
static void hover(void *self, uint32_t motion, float blend)
{
    qp_begin(self);
    restApply(self, restValue(self));
    setMotion(self, motion, blend, 0.0f);
}

static void think_hover(void *self)              /* 0x84dc84(3, 11): glides on while he thinks */
{
    restApply(self, restValue(self));
    setAction(self, 3, 11, 2, 0);
    thinkRequest(self, 0);
}

static int fly_ahead(void *self, float top)      /* 0x839ea0; 1 when he is down at his rest height */
{
    int low = accelVelFloor(self, ANGLES(self), 0, restValue(self));
    if (VEL(self)[2] > V30(top)) VEL(self)[2] = V30(top);
    return low;
}

/* 0x69ecd4 (3/0) and 0x69ee3c (3/1, 3/20): takes off; 3/0 then turns to his target and lands again. 3U 0xc4fba0 */
static const float s_rise[] = { 0, 45, 8, 40, 16, 17, 24, -4, 32, -10, 48, -9.5f, -1, 0 };

static void take_off(void *self, int land)
{
    switch (STEP(self)) {
    case 0:
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(42), 6.0f, 0.0f);
        return;
    case 1:
        if (!isMotionEnd(self)) return;
        STEP(self) = 2;
        restApply(self, restValue(self));
        setMotion(self, MO(68), 0.0f, 0.0f);
        resetVel(self);
        return;
    case 2:
        VEL(self)[1] = curveSpeed(self, s_rise);
        rotateVelFloor(self, ANGLES(self), 0, restValue(self));
        if (!isMotionEnd(self)) return;
        if (!land) { qp_end_hover(self); return; }
        STEP(self) = 3;
        setMotion(self, MO(27), 6.0f, 0.0f);
        return;
    case 3:
        turnToTarget(self, W30(0x100), 0);
        if (isMotionEnd(self)) qp_chain(self, 3, 2);
        return;
    }
}

/* 0x8509a0: the falling speed from which he brakes to 10 just as he reaches 1000 above the ground, 200 at most */
static void sink_start(void *self)
{
    float v = -10.0f, left = POS(self)[1] - (GROUND(self) + 1000.0f);
    while (left > 0.0f && v >= -200.0f) { v -= 0.85f; left += v; }
    qp_stop(self);
    VEL(self)[1] = V30(v);
}

/* comes down to his rest height above the ground (0x850a50), then flaps once (steps 0 and 1 of 3/2 and 4/3) */
static void sink(void *self)
{
    if (STEP(self) == 0) {
        hover(self, MO(27), 6.0f);
        sink_start(self);
        return;
    }
    rotateVel(self, ANGLES(self), 0);
    if (VEL(self)[1] < V30(-10.0f)) {
        VEL(self)[1] += A30(0.85f) * FIELD(float, self, EN_DT);
        if (VEL(self)[1] > V30(-10.0f)) VEL(self)[1] = V30(-10.0f);
    }
    if (!landed(self, restValue(self))) return;
    STEP(self) = 2;
    setTargetMode(self, 3);
    setMotion(self, MO(27), 6.0f, 0.0f);
}

/* 0x69ef64: comes down and lands (3/2, 3/15, 3/16) */
static void qp_69ef64(void *self)
{
    switch (STEP(self)) {
    case 0: case 1:
        sink(self);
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

/* 0x69f118: flies up to its target, never faster than 60 (3/3, 3/18) */
static void qp_69f118(void *self)
{
    if (STEP(self) == 0) {
        hover(self, MO(27), 6.0f);
        setStopDist(self, 0, 0, 0.0f);
        qp_stop(self);
        VEL(self)[2] = V30(30.0f);
        ACC(self)[2] = A30(0.5f);
    } else if (STEP(self) == 1) {
        if (inRange(self, 0, W30(0x80))) { qp_end_hover(self); return; }
        accelVel(self, ANGLES(self), 0);
        if (VEL(self)[2] > V30(60.0f)) VEL(self)[2] = V30(60.0f);
    }
}

/* 3U 0xb0b328: glides on 31, beats his wings on 32 to gain speed */
static const fly_rec s_fly = { { MO(31), 4.0f, 0.0f, 0 }, { MO(32), 10.0f, 0.0f, 1 }, MO(32), MO(32),
                               V30(120.0f), V30(30.0f) };

/* GU's flight step gains speed and leans twice as fast as 3U's 0x847134 from the same table (0.4 against 0.2 a tick,
 * 0.05 against 0.025): half of each change is 3U's */
int qp_fly(void *self, uint32_t flags, const fly_rec *rec)
{
    float *lean = &FIELD(float, REC(self), REC_AIM_W), v = VEL(self)[2], l = *lean;
    int past = flyStep(self, flags, rec);
    VEL(self)[2] = v + (VEL(self)[2] - v) * 0.5f;
    if (*lean != 0.0f) *lean = l + (*lean - l) * 0.5f;
    return past;
}

/* 0x69f22c: flies to the point its script chose (3/5), or out of the area (3/9), hop by hop */
static void qp_69f22c(void *self, int leave)
{
    uint8_t *step2 = &FIELD(uint8_t, REC(self), REC_STEP1), *step3 = &FIELD(uint8_t, REC(self), REC_STEP2);

    sleepFlagA(self);
    if (!leave) FIELD(uint8_t, REC(self), REC_NO_CEIL) = 1;
    if (STEP(self) == 0) {
        qp_begin(self);
        *step2 = *step3 = 0;
        flyStart(self, &s_fly);
        setStopDist(self, 0x19, 0, 0.0f);
    } else if (STEP(self) == 1) {
        if (leave && *step2 == 0 && !FIELD(uint8_t, self, EN_LEAVING)) {
            *step2 = 1;
            *step3 = FIELD(uint8_t, REC(self), REC_ALERT) == 1 && qp_hunter_near(self, 1e6f);
        } else if (leave && *step3 && FIELD(uint8_t, self, EN_CONTROLLED) == 1 &&
                   qp_dist_xz(POS(self), TARGET(self)) < 4000.0f) {
            qp_chain(self, 3, 8);                /* a hunter saw him: he speeds up for the last stretch */
            FN(void (*)(void *, uint32_t, uint32_t), 0x82d8c)(self, 0, 0);  /* [0x84c1ac] his script starts over */
            return;
        }
        if (inRange(self, 0, 0)) {
            if (!leave) think_hover(self);
            else qp_chain(self, 3, qp_leaves(self) ? 9 : 10);
            return;
        }
        qp_fly(self, leave ? 0 : 1, &s_fly);
    }
    rotateVelFloor(self, ANGLES(self), 0, restValue(self));
}

/* 0x69f8a8: climbs, to 1000 under the area's ceiling (3/6) or 1600 above its target (3/13, 3/21). 3U 0xc50078 */
static const float s_climb[] = { 0, 14, 10, 21.6f, 20, 18, 30, 1.2f, 50, -1.2f, 70, 6.6f, 90, 9, 100, -1.2f,
                                 120, 1.2f, -1, 9.6f };

static void qp_69f8a8(void *self, int to_target)
{
    uint8_t *step2 = &FIELD(uint8_t, REC(self), REC_STEP1), *step3 = &FIELD(uint8_t, REC(self), REC_STEP2);
    float top;

    if (STEP(self) == 0) {
        *step2 = *step3 = 0;
        hover(self, MO(27), 6.0f);
        resetVel(self);
        return;
    }
    if (*step2 == 0) {
        VEL(self)[1] = curveSpeed(self, s_climb);
        posStep(self);
        if (!isMotionEnd(self) || ++*step3 < 2) return;
        *step2 = 1;
        qp_stop(self);
        VEL(self)[1] = V30(20.0f);               /* 0x84d790 */
        return;
    }
    rotateVel(self, ANGLES(self), 0);            /* 0x84d7e4 */
    if (POS(self)[1] > GROUND(self) + 500.0f && VEL(self)[1] < V30(100.0f))
        VEL(self)[1] += A30(0.85f) * FIELD(float, self, EN_DT);
    top = to_target ? TARGET(self)[1] + 1600.0f : areaCeiling(AREA(self)) - 1000.0f;
    if (!to_target && top - GROUND(self) < 2000.0f) top = GROUND(self) + 2000.0f;
    if (top <= POS(self)[1]) qp_end_hover(self);
}

/* 0x69fa60, 3/8: he speeds up on his way out: aims at a point 500 above his target, shoots there and brakes */
static void qp_69fa60(void *self)
{
    uint8_t *step2 = &FIELD(uint8_t, REC(self), REC_STEP1);
    int low = 0;

    sleepFlagA(self);
    switch (STEP(self)) {
    case 0:
        hover(self, MO(45), 6.0f);
        return;
    case 1:
        if (!isMotionEnd(self)) return;
        STEP(self) = 2;
        *step2 = 0;
        setMotion(self, MO(61), 6.0f, 0.0f);
        TARGET(self)[1] += 500.0f * sizeFactor(self);
        return;
    case 2:
        PITCHES(self) = 1;
        if (*step2 == 0) {
            turnToTarget3(self, W30(0x100), W30(0x100));
            if (!motionCheck(self, 1, 0, 30.0f, 0.0f)) return;
            *step2 = 1;
            qp_stop(self);
            VEL(self)[2] = V30(5.0f);
            ACC(self)[2] = A30(3.0f);
            setStopDist(self, 0x10, 0, -200.0f);
            return;
        }
        fly_ahead(self, 70.0f);
        inRange(self, 0, W30(0x80));
        if (isMotionEnd(self)) STEP(self) = 3;
        return;
    case 3:
        PITCHES(self) = 1;
        if (inRange(self, 0, W30(0x80))) {
            STEP(self) = 4;
            *step2 = 0;
            setMotion(self, MO(45), 6.0f, 0.0f);
            VEL(self)[1] = V30(-10.0f);
            ACC(self)[2] = A30(-3.2f);
        }
        fly_ahead(self, 70.0f);
        return;
    case 4:
        low = fly_ahead(self, 70.0f);
        if (*step2 == 0 && motionCheck(self, 1, 0, 30.0f, 0.0f)) {
            *step2 = 1;
            ACC(self)[2] = A30(-6.8f);
        }
        if (*step2 && VEL(self)[2] < 0.0f) VEL(self)[2] = 0.0f;
        if (!isMotionEnd(self)) return;
        if (low) {
            STEP(self) = 5;
            setTargetMode(self, 3);
            setMotion(self, MO(27), 6.0f, 0.0f);
        } else if (FIELD(uint8_t, self, EN_CONTROLLED) == 1) {
            qp_end_hover(self);
        }
        return;
    case 5:
        if (isMotionEnd(self)) qp_end_air(self);
        return;
    }
}

/* 0x69feac: darts ahead and glides on (3/12, 3/19) */
static void qp_69feac(void *self)
{
    uint8_t *step2 = &FIELD(uint8_t, REC(self), REC_STEP1);

    sleepFlagA(self);
    if (STEP(self) == 0) {
        *step2 = 0;
        hover(self, MO(61), 6.0f);
        return;
    }
    if (*step2 == 0) {
        if (!motionCheck(self, 1, 0, 70.0f, 0.0f)) return;
        *step2 = 1;
        qp_stop(self);
        VEL(self)[2] = V30(5.0f);
        ACC(self)[2] = A30(3.0f);
        return;
    }
    fly_ahead(self, 90.0f);
    if (isMotionEnd(self)) think_hover(self);
}

/* 0x6a0038, 3/14: goes to his target's height, at most 60 a tick, within 100 ticks */
static void qp_6a0038(void *self)
{
    float d, most = 30.0f * FIELD(float, self, EN_DT);

    if (STEP(self) == 0) {
        hover(self, MO(27), 6.0f);
        TIMER(self) = T30(100.0f);
        return;
    }
    d = (TARGET(self)[1] - POS(self)[1]) * 0.776f;   /* 0.95 of the way in one of 3U's ticks */
    POS(self)[1] += d > most ? most : d < -most ? -most : d;
    d = TARGET(self)[1] - POS(self)[1];
    if (qp_timer(self) || (d < 50.0f && d > -50.0f)) qp_end_hover(self);
}

int qp_cat3(void *self, uint32_t num)
{
    if (num >= 16 && num <= 21) { sleepFlagB(self); sleepFlagA(self); }

    switch (num) {
    case 0:  take_off(self, 1); return 1;
    case 1: case 20: take_off(self, 0); return 1;
    case 15: sleepFlagA(self); /* fall through */
    case 2: case 16: qp_69ef64(self); return 1;
    case 3: case 18: qp_69f118(self); return 1;
    case 5:  qp_69f22c(self, 0); return 1;
    case 9:  qp_69f22c(self, 1); return 1;
    case 6:  qp_69f8a8(self, 0); return 1;
    case 13: case 21: qp_69f8a8(self, 1); return 1;
    case 7: case 17:
        if (STEP(self) == 0) hover(self, MO(27), 6.0f);
        else if (turnToTarget(self, W30(0x200), 0)) qp_end_hover(self);
        return 1;
    case 8:  qp_69fa60(self); return 1;
    case 10:
        sleepFlagA(self);
        if (STEP(self) == 0) hover(self, MO(45), 6.0f);
        else if (isMotionEnd(self)) qp_end_hover(self);
        return 1;
    case 11:
        if (STEP(self) == 0) {
            qp_begin(self);
            restApply(self, restValue(self));
            if (curMotion(self) != MO(31)) setMotion(self, MO(31), 4.0f, 0.0f);
            TIMER(self) = T30(60.0f);
        } else if (qp_timer(self)) {
            think_hover(self);
        }
        return 1;
    case 12: case 19: qp_69feac(self); return 1;
    case 14: qp_6a0038(self); return 1;
    }
    return 0;
}

/* ---- category 4: all of it a little above the ground (state 3) ---- */

static void air(void *self, uint32_t motion, float blend)
{
    qp_begin(self);
    setTargetMode(self, 3);
    setMotion(self, motion, blend, 0.0f);
}

/* 0x6a0f8c: rises to his flying height (4/2, 4/15) */
static void qp_6a0f8c(void *self)
{
    float s = motionSpeed(self);

    switch (STEP(self)) {
    case 0:
        air(self, MO(27), 6.0f);
        return;
    case 1:
        if (!motionCheck(self, 1, 0, 30.0f, 0.0f)) return;
        STEP(self) = 2;
        restApply(self, restValue(self));
        qp_stop(self);
        VEL(self)[1] = 5.0f * s;                 /* x 2 in 3U, 0x83c6cc: V30 undone */
        ACC(self)[1] = A30(-0.2f * 2.0f) * s;
        return;
    case 2:
        posStep(self);
        if (motionCheck(self, 1, 0, 76.0f, 0.0f)) VEL(self)[1] += ACC(self)[1] * FIELD(float, self, EN_DT);
        if (isMotionEnd(self)) qp_end_hover(self);
        return;
    }
}

/* 0x6a10e8: flies at his target and stops short of it (4/5: 200, 4/12: 500) */
static void qp_6a10e8(void *self, float before)
{
    if (STEP(self) == 0) {
        air(self, MO(27), 6.0f);
        setStopDist(self, 0, 0, -before);
        qp_stop(self);
        VEL(self)[2] = V30(40.0f);
        ACC(self)[2] = A30(1.0f);
        return;
    }
    if (inRange(self, 0, W30(0x80))) { qp_end_air(self); return; }
    accelVel(self, ANGLES(self), 0);
    if (VEL(self)[2] > V30(70.0f)) VEL(self)[2] = V30(70.0f);
}

/* 0x6a120c, 4/7: hops up and back. 3U 0xc50138 */
static const float s_hop[] = { 0, 5, 42, 0, -1, 0 };

static void qp_6a120c(void *self)
{
    switch (STEP(self)) {
    case 0:
        qp_begin(self);
        setTargetMode(self, 0);
        setMotion(self, MO(33), 4.0f, 0.0f);
        resetVel(self);
        return;
    case 1:
        if (!isMotionEnd(self)) return;
        STEP(self) = 2;
        setTargetMode(self, 3);
        setMotion(self, MO(66), 0.0f, 0.0f);
        /* fall through */
    case 2:
        VEL(self)[2] = curveSpeed(self, s_hop);
        rotateVel(self, ANGLES(self), 0);
        if (STEP(self) == 2 && isMotionEnd(self)) qp_end_air(self);
        return;
    }
}

/* 0x6a1348: backs away in the air (4/8, 4/9, 4/11), then lands (4/8, 4/11) */
static void qp_6a1348(void *self, float speed, float brake, float ticks, int land)
{
    if (STEP(self) == 0) {
        air(self, MO(27), 6.0f);
        qp_stop(self);
        VEL(self)[2] = V30(speed);
        ACC(self)[2] = A30(brake);
        TIMER(self) = T30(ticks);
        return;
    }
    accelVel(self, ANGLES(self), 0);
    if (VEL(self)[2] > 0.0f) VEL(self)[2] = 0.0f;
    if (!qp_timer(self)) return;
    if (land) qp_chain(self, 4, 1);
    else qp_end_air(self);
}

/* 3U 0xb0b2e8: turns in the air; 0xb0b354: flies on */
static const seq_rec s_airturn = { 0.0f, 60.0f, 0.0f, 0x4000 | 0x0e39u << 16,
    { { MO(27), 6.0f, 0.0f, 0 }, { MO(37), 6.0f, 0.0f, 0 }, { MO(38), 6.0f, 0.0f, 0 } } };
static const fly_rec s_airfly = { { MO(31), 6.0f, 0.0f, 0 }, { MO(27), 6.0f, 0.0f, 0 }, MO(32), MO(32),
                                  V30(100.0f), V30(50.0f) };

int qp_cat4(void *self, uint32_t num)
{
    uint8_t step = STEP(self);

    switch (num) {
    case 0:                                      /* takes off */
        if (step == 0) {
            qp_begin(self);
            setTargetMode(self, 0);
            setMotion(self, MO(42), 6.0f, 0.0f);
        } else if (isMotionEnd(self)) {
            if (step == 2) { qp_end_air(self); return 1; }
            STEP(self) = 2;
            setTargetMode(self, 3);
            setMotion(self, MO(68), 0.0f, 0.0f);
        }
        return 1;
    case 14: sleepFlagA(self); /* fall through */
    case 1:                                      /* 0x6a0ec0: lands */
        if (step == 0) {
            air(self, MO(46), 6.0f);
        } else if (isMotionEnd(self)) {
            if (step == 2) { qp_end(self); return 1; }
            STEP(self) = 2;
            setTargetMode(self, 0);
            setMotion(self, MO(65), 0.0f, 0.0f);
        }
        return 1;
    case 15: sleepFlagB(self); /* fall through */
    case 2:  qp_6a0f8c(self); return 1;
    case 3:                                      /* comes down to this height */
        if (step < 2) { sink(self); return 1; }
        if (isMotionEnd(self)) qp_end_air(self);
        return 1;
    case 4:
        if (step == 0) {
            qp_begin(self);
            setTargetMode(self, 3);
            seqStart1(self, &s_airturn, 0, 0, 0);
        } else if (seqPoll1(self, &s_airturn)) {
            qp_end_air(self);
        }
        return 1;
    case 5:  qp_6a10e8(self, 200.0f); return 1;
    case 12: qp_6a10e8(self, 500.0f); return 1;
    case 6:
        if (step == 0) {
            qp_begin(self);
            setTargetMode(self, 3);
            flyStart(self, &s_airfly);
            setStopDist(self, 9, 0, 0.0f);
        } else if (inRange(self, 0, 0)) {
            qp_end_air(self);
        } else {
            qp_fly(self, 0, &s_airfly);
            rotateVelFloor(self, ANGLES(self), 0, restValue(self));
        }
        return 1;
    case 7:  qp_6a120c(self); return 1;
    case 8:  qp_6a1348(self, -20.0f, 0.3f, 22.0f, 1); return 1;
    case 9:  qp_6a1348(self, -22.0f, 0.15f, 30.0f, 0); return 1;
    case 11: qp_6a1348(self, -22.0f, 0.15f, 30.0f, 1); return 1;
    case 10:
        if (step == 0) { air(self, MO(43), 6.0f); return 1; }
        if (CRIMSON(self) && frameAt(self, 90.0f)) attackEx(self, 0, 0x10, 0);
        if (frameAt(self, 246.0f)) qp_end_air(self);
        return 1;
    case 13:
        if (step == 0) { air(self, MO(28), 4.0f); return 1; }
        if (CRIMSON(self) && frameAt(self, 80.0f)) attackEx(self, 0, 0x10, 0);
        if (isMotionEnd(self)) qp_end_air(self);
        return 1;
    }
    return 0;
}
