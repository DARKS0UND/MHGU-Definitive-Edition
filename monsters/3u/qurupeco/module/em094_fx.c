/* em094_fx.c: what runs once per tick beside Qurupeco's actions, and the effects they post: his colours, broken parts,
 * the effects 3U's class places instead of the sequence file, the wind and the shakes of his landings, his flash.
 * 3U slots 49 (0x69c064), 39 (0x69ccd8), 53 (0x69cfd8), 55 (0x69d584) and 38 (0x69c410). The effects of his motions
 * are in his PSL files, his roar (GU's blur) and his breath when enraged (GU's engine posts it, 0xa4274) in his PEL. */
#include "game.h"
#include "util.h"
#include "shell.h"
#include "efx.h"
#include "em094.h"

#define EM_MGR        (*(void **)MAIN(0x1851fe0))
#define matOfType     FN(void *(*)(void *, uint32_t, uint32_t *), 0x72cc4)            /* first material of a type */
#define flashAdd      FN(void (*)(float, void *, const float *, uint32_t, int32_t), 0x5bb88)   /* [0x5c8c5c] */
#define EN_JOINT_CB   0xb740                                   /* what its joints call: vtable, .., +0x60 the monster */
#define jointCall     FN(void (*)(void *, void *), 0x94d770)   /* a joint, its callback (GU 0xa7ff8) */
#define camShakeJoint FN(void (*)(void *, int32_t, uint32_t, uint32_t), 0xc24d8)      /* [0x82cd88] same kinds (S) */

void qp_fx_at(void *self, uint32_t file, float x, float y, float z)
{
    float at[3], rot[3] = { 0.0f, (float)(YAW(self) & 0xffff) * (6.28318531f / 65536.0f), 0.0f };
    qp_ahead(self, x, y, z, at);
    efx_world(self, QP_EFX(file), at, rot);
}

void qp_last_blast(void *self)
{
    float at[3];
    qp_fx_at(self, 7, 0.0f, 80.0f, 230.0f);
    qp_ahead(self, 0.0f, 80.0f, 230.0f, at);
    shell_snd_pos(self, 0x1c, at, AREA(self));
}

void qp_flash_light(void *self, float x, float y, float z)
{
    float at[3];
    qp_ahead(self, x, y, z, at);
    efx_world(self, QP_LIGHT, at, 0);
}

/* the flash that blinds: an entry of the enemy manager's table, as a flash bomb's (GU 0x47d434: 2000, 54 ticks) */
void qp_flash(void *self, float x, float y, float z, float radius)
{
    float at[3];
    qp_ahead(self, x, y, z, at);
    flashAdd(radius, EM_MGR, at, AREA(self), 0x36);
    shell_snd_pos(self, 0x2f, at, AREA(self));
}

void qp_bite(void *self, uint32_t ticks)
{
    efx_kill(FIELD(void *, self, QP_FISHFX));
    FIELD(void *, self, QP_FISHFX) = efx_self(self, QP_FISH);
    FIELD(float, self, QP_T_FISH) = T30((float)ticks);
}

/* he holds the fish for its time and only while he eats (0x1db8e0 case 6) */
static void fish(void *self)
{
    void *e = FIELD(void *, self, QP_FISHFX);
    if (!e || (FIELD(float, self, QP_T_FISH) > 0.0f && ACT(self) == 1 && (NUM(self) == 4 || NUM(self) == 5))) return;
    efx_kill(e);
    FIELD(void *, self, QP_FISHFX) = 0;
}

/* 0x15fc08: three parts of one effect, each in its colour; the defence song's (kind 2) is one part */
void qp_song_fx(void *self, void *em, uint32_t kind)
{
    for (uint32_t i = 0; i < (kind == 2 ? 1u : 3u); i++) efx_on(self, QP_MARK + 4 * kind + i, em);
}

/* the effects whose file or start his class chooses */
static void own_effects(void *self)
{
    uint32_t num = NUM(self), floor = FLOOR(self);

    switch (curMotion(self)) {
    case MO(203):
        if (frameAt(self, 238.0f)) efx_self(self, QP_NOTES + FIELD(uint8_t, self, QP_SONG));
        return;
    case MO(211):
        if (!frameAt(self, 18.0f)) return;
        if (floor & FLOOR_WATER) efx_self(self, QP_SEQ(0x12));
        else if (!(floor & FLOOR_LAVA)) efx_self(self, QP_SEQ(0x11));
        else if (CRIMSON(self)) efx_self(self, QP_SEQ(0x27));
        return;
    case MO(227):
        if (!frameAt(self, 48.0f) || (CRIMSON(self) ? num != 0x13 && num != 0x20 : isExhausted(self))) return;
        efx_self(self, QP_SEQ(7));
        shell_snd_pos(self, 0x1c, POS(self), AREA(self));
        return;
    case MO(238):
        if (!CRIMSON(self) || !frameAt(self, 54.0f)) return;
        if (isExhausted(self)) floor = 0;
        efx_self(self, floor & FLOOR_WATER ? QP_SEQ(0x22) : floor & FLOOR_LAVA ? QP_SEQ(0x26) : QP_SEQ(0x21));
        return;
    }
}

/* what a frame of a motion does to the ground: a shake, the wind of a landing */
static const struct { uint16_t motion; uint8_t shake, wind; float frame, z; } s_ground[] = {
    { MO(42),  0, 1,  52.0f, 100.0f }, { MO(64),  7, 0,  76.0f, 0.0f }, { MO(65),  7, 1,   2.0f, 0.0f },
    { MO(68),  0, 1,   2.0f, 0.0f },   { MO(102), 7, 0,  36.0f, 0.0f }, { MO(103), 7, 0,  36.0f, 0.0f },
    { MO(113), 1, 0,   2.0f, 0.0f },   { MO(125), 7, 0, 278.0f, 0.0f }, { MO(127), 7, 0,  16.0f, 0.0f },
    { MO(210), 7, 0,  34.0f, 0.0f },   { MO(215), 0, 1,   2.0f, 0.0f }, { MO(217), 0, 1,   2.0f, 0.0f },
    { MO(217), 7, 0,   8.0f, 0.0f },   { MO(224), 7, 0,  30.0f, 0.0f },
};

static void ground_effects(void *self)
{
    uint32_t motion = curMotion(self);
    for (uint32_t i = 0; i < sizeof s_ground / sizeof s_ground[0]; i++) {
        if (s_ground[i].motion != motion || !frameAt(self, s_ground[i].frame)) continue;
        if (s_ground[i].shake) camShakeJoint(self, -1, s_ground[i].shake, 0);
        if (s_ground[i].wind) qp_landing(self, s_ground[i].z);
    }
}

/* his throat by the motion's frame: {frame, 0..255} pairs, then {-1, value outside them} (0xc501d8..) */
static const float s_throat5[]   = { 154, 0, 166, 255, 214, 255, 246, 0, -1, 0 };
static const float s_throat200[] = { 0, 0, 10, 255, 180, 255, -1, 255 };
static const float s_throat201[] = { 0, 255, 42, 0, -1, 0 };
static const float s_throat202[] = { 0, 255, 218, 255, -1, 0 };
static const float s_throat203[] = { 0, 0, 18, 255, 254, 255, -1, 255 };
static const float s_throat204[] = { 0, 255, 148, 255, 186, 0, -1, 0 };
static const float s_throat205[] = { 0, 255, 72, 255, -1, 255 };
static const float s_throat218[] = { 0, 0, 56, 0, 64, 255, 184, 255, 198, 0, -1, 0 };
static const float s_throat220[] = { 0, 255, 46, 0, -1, 0 };
static const float s_throat225[] = { 0, 0, 24, 0, 58, 255, 112, 255, 150, 0, -1, 0 };

static uint32_t throat(void *self)
{
    const float *curve;
    switch (curMotion(self)) {
    case MO(5):   curve = s_throat5; break;
    case MO(200): curve = s_throat200; break;
    case MO(201): curve = s_throat201; break;
    case MO(202): curve = s_throat202; break;
    case MO(203): curve = s_throat203; break;
    case MO(204): curve = s_throat204; break;
    case MO(205): curve = s_throat205; break;
    case MO(218): curve = s_throat218; break;
    case MO(220): curve = s_throat220; break;
    case MO(225): curve = s_throat225; break;
    default: return 0;
    }
    return (uint32_t)curveAt(motionFrame(self), curve) & 0xff;
}

static uint8_t towards(uint32_t v, uint32_t goal, uint32_t step)
{
    if (v < goal) return (uint8_t)(v + step < goal ? v + step : goal);
    return (uint8_t)(goal + step < v ? v - step : goal);
}

static void tint(void *self, uint32_t type, float r, float g, float b, float a)
{
    float rgba[4] = { r, g, b, a };
    void *m = matOfType(self, type, 0);
    if (m) (*(void (***)(void *, const float *))m)[0x2c / 4](m, rgba);
}

static void shows(void *self, uint32_t group, int on)
{
    uint32_t *vis = &FIELD(uint32_t, self, EN_GROUP_VIS);
    *vis = on ? *vis | 1u << group : *vis & ~(1u << group);
}

/* 0x6a4598: fan, pattern on it and throat */
static void colours(void *self)
{
    static const uint8_t fan[3][3] = { { 255, 255, 255 }, { 255, 89, 89 }, { 102, 127, 255 } };
    uint8_t *c = &FIELD(uint8_t, self, QP_COLOURS);
    const uint8_t *goal = fan[isEnraged(self) ? 1 : isExhausted(self) ? 2 : 0];

    for (uint32_t i = 0; i < 3; i++) c[i] = towards(c[i], goal[i], 0x10);
    c[6] = towards(c[6], qp_tough(self) ? 255 : 0, 0x20);
    c[7] = towards(c[7], throat(self), 0x40);
}

/* Mesh groups 1 / 2 beak, 5 red throat, 6 / 7 and 8 / 9 the flints of his wings, whole and broken (3U's species row
 * +0x90) */
static void looks(void *self)
{
    uint8_t *c = &FIELD(uint8_t, self, QP_COLOURS);
    uint16_t *off = &FIELD(uint16_t, REC(self), REC_OFF);
    int beak = partBreaks(self, 6) >= 3, left = partBreaks(self, 1) >= 1, right = partBreaks(self, 2) >= 1;

    *off = c[7] < 128 ? *off | 0x8000 : *off & 0x7fff;       /* 0x69d584: the sphere of his swollen throat */
    tint(self, 3, (float)c[0] / 255.0f, (float)c[1] / 255.0f, (float)c[2] / 255.0f, 1.0f);
    tint(self, 4, 1.0f, 1.0f, 1.0f, (float)c[6] / 255.0f);
    tint(self, 2, 1.0f, 1.0f, 1.0f, (float)c[7] / 255.0f);
    shows(self, 5, c[7] != 0);
    shows(self, 1, !beak);
    shows(self, 2, beak);
    shows(self, 6, !left);
    shows(self, 7, left);
    shows(self, 8, !right);
    shows(self, 9, right);
}

/* ---- his crest (joint 130, on the chest) and the tip of his beak (137, on the head) sway: 3U 0x5a24d8, type 1 ----
 * A point 30 over the joint runs after the place 30 (times his size) over it, by the axes of the joint that carries it,
 * and the joint leans to the point about its own x axis (tables 0xc43b72, 0xc43cfc; rest direction 0xa52a44). GU has
 * nothing like it: Great Maccao's crest is a chain file. */
struct sway { float tip[3], vel[3]; int16_t was, is; };
static const struct { uint8_t joint, base; float pull, keep; } s_sway[2] = {
    { 130, 2, 0.25f, 0.2f }, { 137, 3, 0.3f, 0.5f },
};

static float dot(const float *a, const float *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

static void sway_step(void *self, uint32_t k)
{
    static const float zero[3];
    struct sway *s = &FIELD(struct sway, self, QP_SWAY) + k;
    float m[16], at[4], goal[3], d[3], size = sizeFactor(self), up, far, len;

    jointMtx(self, s_sway[k].base, m);
    jointPos(self, s_sway[k].joint, at);
    up = 30.0f * size / qp_dist(zero, m + 4);
    for (uint32_t i = 0; i < 3; i++) {
        s->tip[i] += s->vel[i];
        goal[i] = at[i] + m[4 + i] * up;
    }
    far = qp_dist(goal, s->tip);
    if (far > 50.0f * size)
        for (uint32_t i = 0; i < 3; i++) s->tip[i] = goal[i] + (s->tip[i] - goal[i]) * 50.0f * size / far;
    len = qp_dist(at, s->tip) + 1e-6f;           /* never 0 */
    for (uint32_t i = 0; i < 3; i++) {
        d[i] = (s->tip[i] - at[i]) / len;
        s->tip[i] = at[i] + d[i] * 30.0f;
        s->vel[i] = (s->vel[i] + (goal[i] - s->tip[i]) * s_sway[k].pull) * s_sway[k].keep;
    }
    s->was = s->is;
    s->is = (int16_t)(int32_t)(atan2f_gu(dot(d, m + 8), dot(d, m + 4)) * 10430.378f);
}

/* the joints' own callback, after GU's (0xab1a0: it turns the joints a monster looks with) [0x5a2300] */
static void sway_joint(uint8_t *cb, uint8_t *joint, void *model)
{
    FN(void (*)(void *, void *, void *), 0xab1a0)(cb, joint, model);
    void *self = *(void **)(cb + 0x60);
    for (uint32_t k = 0; self && k < 2; k++) {
        if (joint[0x93] != s_sway[k].joint) continue;
        const struct sway *s = &FIELD(struct sway, self, QP_SWAY) + k;
        float a = (float)s->was + (float)(int16_t)(s->is - s->was) * FIELD(float, self, QP_T_FRAME) / 2.0f;
        float *m = (float *)(joint + 0x10), sn = sinf_gu(a * 9.58738e-05f), cs = cosf_gu(a * 9.58738e-05f);
        for (uint32_t i = 0; i < 3; i++) {
            float y = m[4 + i], z = m[8 + i];
            m[4 + i] = cs * y + sn * z;
            m[8 + i] = cs * z - sn * y;
        }
    }
}

void qp_sway_setup(void *self)
{
    static uint32_t vt[2 + 12];                  /* uEnemy's joint callback, slot 6 replaced */
    const uint32_t *gu = (const uint32_t *)MAIN(0x173474c) - 2;
    for (uint32_t i = 0; i < 2 + 12; i++) vt[i] = gu[i];
    vt[2 + 6] = (uint32_t)&sway_joint;
    FIELD(uint32_t, self, EN_JOINT_CB) = (uint32_t)&vt[2];
    uint8_t *j = FIELD(uint8_t *, self, 0x494);
    for (uint32_t n = FIELD(uint32_t, self, 0x490); n--; j += 0xa0)
        if (j[0x93] == s_sway[0].joint || j[0x93] == s_sway[1].joint)
            jointCall(j, (uint8_t *)self + EN_JOINT_CB);
}

/* ---- where the hunter on his back sits ----
 * GU holds them at one place of one joint (dttune +0xcc, copied to +0x7584 as he appears, read in every frame of a
 * mount by 0x2f6a34; C). Qurupeco's crest lies on his back when he stands and rises off it when he bows, so no such
 * place is always behind it. Here the hands, which GU's riding motions have 70 before the seat and 4 over it (measured
 * in the game), stay in the crest, and the body lies from there towards his waist. Nothing else reads the place, so it
 * is kept up all the time: GU's flag of a ridden monster (+0x7586) is not set yet when qp_frame runs (C: 0xadb3c). */
#define EN_SEAT   0x75a0       /* float x 3 in the joint's frame, +0x10 three angles: GU turns by x, then y, then z */
static void across(float *out, const float *a, const float *b)       /* the unit vector square to both */
{
    static const float zero[3];
    for (uint32_t i = 0; i < 3; i++) out[i] = a[(i + 1) % 3] * b[(i + 2) % 3] - a[(i + 2) % 3] * b[(i + 1) % 3];
    float len = qp_dist(zero, out);
    for (uint32_t i = 0; i < 3; i++) out[i] /= len;
}

static void seat(void *self)
{
    static const float zero[3], hands[3] = { 0.0f, 97.0f, -35.0f };  /* joint 2, his chest: in the crest */
    static const float lap[2] = { 74.0f, -45.0f };                   /* y and z on joint 1, his waist */
    float chest[16], waist[16], d[3], s[3], back[3], side[3], up[3], ahead[3], size;
    jointMtx(self, 2, chest);
    jointMtx(self, 1, waist);
    size = qp_dist(zero, chest);                                     /* a row of it is as long as he is big */
    for (uint32_t i = 0; i < 3; i++)
        d[i] = waist[12 + i] + lap[0] * waist[4 + i] + lap[1] * waist[8 + i] - chest[12 + i];
    for (uint32_t i = 0; i < 3; i++) {                               /* in the chest's frame */
        s[i] = dot(d, chest + 4 * i) / (size * size);
        back[i] = dot(waist + 4, chest + 4 * i);
    }
    for (uint32_t i = 0; i < 3; i++) ahead[i] = (hands[i] - s[i]) / qp_dist(hands, s);
    across(side, back, ahead);
    across(up, ahead, side);
    const float flat[3] = { side[0], side[1], 0.0f };
    const float turn[3] = { atan2f_gu(up[2], ahead[2]), atan2f_gu(-side[2], qp_dist(zero, flat)),
                            atan2f_gu(side[1], side[0]) };
    for (uint32_t i = 0; i < 3; i++) {
        FIELD(float, self, EN_SEAT + 4 * i) = hands[i] - (70.0f * ahead[i] + 4.0f * up[i]) / size;
        FIELD(uint32_t, self, EN_SEAT + 0x10 + 4 * i) = (uint16_t)(int32_t)(turn[i] * 10430.378f);
    }
}

void qp_frame(void *self)
{
    static const uint16_t timers[] = { QP_T_CALL, QP_T_9C, QP_T_A0, QP_T_FISH };
    for (uint32_t i = 0; i < sizeof timers / sizeof timers[0]; i++)
        timerDown(self, &FIELD(float, self, timers[i]), 1.0f);
    float *t = &FIELD(float, self, QP_T_FRAME);
    for (*t += FIELD(float, self, EN_DT); *t >= 2.0f; *t -= 2.0f) {                          /* 3U's frames of 1/30 s */
        colours(self);
        sway_step(self, 0);
        sway_step(self, 1);
    }
    /* 0x69c064: the end of motion 205, his throat's flinch in a song, is held (GU's this+0x13a0 = 3U's this+0xc68) */
    if (isMotionEnd(self) && curMotion(self) == MO(205)) FN(void (*)(void *), 0xc0644)(self);
    seat(self);
    qp_call_frame(self);
    fish(self);
    own_effects(self);
    ground_effects(self);
    looks(self);
}
