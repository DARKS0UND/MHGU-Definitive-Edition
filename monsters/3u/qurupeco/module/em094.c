/* em094.c: the class uEm094_00 of Qurupeco and Crimson Qurupeco, and the action framework (Great Jaggi's gj.c is the
 * pattern). 3U's dispatcher (slot 50, 0x69c29c) runs category 0 -> 0x82a6b8, 1 -> 0x69aa58, 2 -> 0x6a4964,
 * 3 -> 0x69f47c, 4 -> 0x69a364, 7 -> 0x69b368, 10 -> 0x69b844, 11 -> 0x8326dc, 12 -> 0x69ef64; 5, 6, 8 and 9 are empty
 * (C). */
#include "game.h"
#include "util.h"
#include "port.h"
#include "efx.h"
#include "em094.h"

MtDTI g_em094_dti;
static uint32_t s_dti_vt[2 + 3];                 /* 2 header words + 3 slots */
static uint32_t s_vt[2 + VT_uFestaEnemy_SLOTS];

/* GU's AI picks a new action about every 5 s even while one runs: it waits as long as the action's serial is ours */
static void busy(void *self)
{
    FIELD(uint16_t, self, QP_BUSY) = (uint16_t)(FIELD(uint16_t, self, EN_ACT_SERIAL) + 1);
}

/* GU slot 253: only the AI's own question (0x82538, back to 0x82554) hears of it */
static int think_blocked(void *self)
{
    if (__builtin_return_address(0) == (void *)MAIN(0x82554) &&
        FIELD(uint16_t, self, QP_BUSY) == (uint16_t)(FIELD(uint16_t, self, EN_ACT_SERIAL) + 1)) return 1;
    return think_blocked_base(self);
}

void qp_begin(void *self)
{
    busy(self);
    STEP(self) = 1;
}

void qp_chain(void *self, uint32_t cat, uint32_t num)
{
    setActionNext(self, cat, num);
    busy(self);
}

void qp_end(void *self) { VCALL0(self, SLOT_ACTION_END); }
void qp_end_hover(void *self) { VCALL0(self, SLOT_ACTION_END_3); }
void qp_end_air(void *self) { VCALL0(self, SLOT_ACTION_END_6); }

int qp_timer(void *self) { return timerDown(self, &TIMER(self), 1.0f); }

static float root(float d)                         /* no libm in the module (vsqrt as other ports) */
{
    __asm__("vsqrt.f32 %0, %0" : "+t"(d));
    return d;
}

float qp_dist_xz(const float *a, const float *b)
{
    float x = b[0] - a[0], z = b[2] - a[2];
    return root(x * x + z * z);
}

float qp_dist(const float *a, const float *b)
{
    float x = b[0] - a[0], y = b[1] - a[1], z = b[2] - a[2];
    return root(x * x + y * y + z * z);
}

void qp_rot_y(float *v, uint32_t angle)
{
    float r = (float)(angle & 0xffff) * 9.58738e-05f, s = sinf_gu(r), c = cosf_gu(r), x = v[0], z = v[2];
    v[0] = c * x + s * z;
    v[2] = c * z - s * x;
}

/* the quest's four places: GU 0x274ce4's list; 0x49240 = the member has left the quest [3U 0x8959c0, 0x5c0700] */
void *qp_hunter(uint32_t i)
{
    uint8_t *pl = *(uint8_t **)(*(uint8_t **)MAIN(0x1885b58) + 0x1c + 4 * i);
    return pl && !FN(int (*)(uint32_t), 0x49240)(pl[0x1051]) ? pl : 0;
}

/* of the class uPlayer, DTI main+0x1898670 (Gogmazios' hunter_at) */
int qp_is_hunter(void *pl)
{
    const uint8_t *d = ((const uint8_t *(*)(void *))(*(uint32_t **)pl)[SLOT_GET_DTI])(pl);
    for (; d; d = *(const uint8_t **)(d + 0x10))
        if (*(const uint32_t *)(d + 4) == *(const uint32_t *)MAIN(0x1898674)) return 1;
    return 0;
}

int qp_hunter_near(void *self, float d)
{
    for (uint32_t i = 0; i < 4; i++) {
        void *pl = qp_hunter(i);
        if (pl && AREA(pl) == AREA(self) && qp_dist(POS(self), &FIELD(float, pl, 0x40)) < d) return 1;
    }
    return 0;
}

static void log_action(void *self, int known)
{
    static uint32_t s_n;
    uint16_t a = (uint16_t)(0x8000 | ACT(self) << 8 | NUM(self));
    if (FIELD(uint16_t, self, QP_LASTACT) == a) return;
    FIELD(uint16_t, self, QP_LASTACT) = a;
    if (++s_n <= 600)
        logf("quru: %x action %u/%u%s state %u mode %u motion %x pos %d %d %d area %u here %u", (uint32_t)self, ACT(self),
             NUM(self), known ? "" : " NOT HANDLED", STATE(self), MODE(self), curMotion(self), (int)POS(self)[0],
             (int)POS(self)[1], (int)POS(self)[2], AREA(self), FIELD(uint8_t, self, EN_CONTROLLED));
}

static void act_run(void *self)
{
    uint32_t cat = ACT(self), num = NUM(self);
    int known = 0;

    switch (cat) {
    case 0:  known = qp_cat0(self, num); break;
    case 1:  known = qp_cat1(self, num); break;
    case 2:  known = qp_cat2(self, num); break;
    case 3:  known = qp_cat3(self, num); break;
    case 4:  known = qp_cat4(self, num); break;
    case 7:  known = qp_cat7(self, num); break;
    case 10: case 11: case 12: known = qp_react(self, cat, num); break;
    case 17: action_base17(self); return;
    }
    log_action(self, known);
    if (!known) qp_end(self);                    /* an action that never ends freezes the AI */
}

static void state_frame(void *self) { qp_frame(self); }

/* GU slot 118 [3U slot 48, 0x69bf34]: his whole mesh, his eyelids (states 1 shut, 2 open, as Barioth's 0xe680b0), what
 * sways on him, and a short fade when he comes later than the quest's start. The drool is GU's own (0xa4274) */
#define eyelids FN(void (*)(void *, int32_t, int32_t, int32_t), 0x71454)
#define fadeTo  FN(void (*)(float, float, void *), 0xbef30)          /* alpha, ticks [0x82bb34] */
static void spawn_setup(void *self, uint32_t later)
{
    uint32_t map = port_ai_stage(self, FIELD(uint8_t, self, EN_STAGE)), area = AREA(self);
    applyPartsState(self, 0);
    /* Which of his rounds he walks (AI op 0x63): 3U's start points say it (0xc38348, byte +12), 1 at the island's areas
     * 10 and 5 (GU's 8 and 5) and at the Sandy Plains' 6 (8 on the map). GU's quest files cannot: 0x3aadcc gives every
     * monster 0 */
    if (map == 6 ? area == 8 || area == 5 : map == 0xf4 && area == 8) FIELD(uint8_t, REC(self), 0x5cba) = 1;
    eyelids(self, 2, 1, -1);
    qp_sway_setup(self);
    if (!later) return;
    fadeTo(0.0f, 0.0f, self);
    fadeTo(1.0f, T30(10), self);
}

/* GU slot 137 [3U slot 58, 0x69e9a0]: his first action when he comes into a quest that runs */
static void entry(void *self, uint8_t *cat, uint8_t *num)
{
    *cat = 12;
    *num = 0;
    POS(self)[1] += 5000.0f;
    restApply(self, restValue(self));
}

/* GU slot 143 [3U slot 63, 0x69e928]: a flinch of his throat stops a flint song and gives the hunters its effect */
static int breaks_off(void *self, uint32_t part)
{
    if (part != 5) return 0;
    if (curMotion(self) == MO(202)) return 1;
    if (ACT(self) != 1) return 0;
    switch (NUM(self)) {
    case 9: case 19: case 20: case 38: case 101: case 102: return 1;
    }
    return 0;
}

/* GU slot 145 [3U slot 64, 0x69e72c] */
static int on_ground(void *self) { return STATE(self) == 0; }

/* GU slot 198 (0x16dd90, Kushala's wind): 2 = the shot is turned away, by the volume of Crimson's tail fan that GU counts
 * while shotsOff runs (its flag 0x8000 from tools/emdata3u.py) [3U 0x9843bc, monster 51 only] */
static int turns_away(void *self, const uint8_t *volume)
{
    (void)self;
    return *(const uint16_t *)(volume + 10) & 0x8000 ? 2 : 0;
}

static void *ctor(void *self)
{
    uFestaEnemy_ctor(self);
    FIELD(uint32_t, self, 0) = (uint32_t)&s_vt[2];
    FIELD(uint32_t, self, EN_WORK) = FIELD(uint32_t, self, EN_RECORD) + 96;
    for (uint32_t o = SIZE_uFestaEnemy + 4; o < QP_SIZE; o++) FIELD(uint8_t, self, o) = 0;
    FIELD(uint8_t, self, QP_LEFT) = 1;           /* 3U 0x829a50 */
    for (uint32_t i = 0; i < 3; i++) FIELD(uint8_t, self, QP_COLOURS + i) = 255;             /* his fan [0x69c580] */
    return self;
}

static void *new_instance(MtDTI *dti)
{
    (void)dti;
    void *a = get_allocator(&g_em094_dti);
    void *(*alloc)(void *, uint32_t, uint32_t, uint32_t) = (*(void ***)a)[0x20 / 4];
    void *mem = alloc(a, QP_SIZE, 16, g_em094_dti.w[7]);
    return mem ? ctor(mem) : 0;
}

static void delete(void *self)
{
    qp_tough_reset();
    efx_kill(FIELD(void *, self, QP_FISHFX));
    uFestaEnemy_dtor(self);
    void *a = get_allocator(&g_em094_dti);
    void (*release)(void *, void *) = (*(void ***)a)[0x34 / 4];
    release(a, self);
}

static MtDTI *get_dti(void *self)
{
    (void)self;
    return &g_em094_dti;
}

void em094_register_class(void)
{
    const uint32_t *base_vt = (const uint32_t *)VT_uFestaEnemy, *base_dvt = (const uint32_t *)DTIVT_uEm001_00;

    for (int i = 0; i < 2 + VT_uFestaEnemy_SLOTS; i++) s_vt[i] = base_vt[i - 2];
    s_vt[2 + SLOT_DTOR_DELETE] = (uint32_t)&delete;
    s_vt[2 + SLOT_GET_DTI] = (uint32_t)&get_dti;
    s_vt[2 + SLOT_ACTION] = (uint32_t)&act_run;
    s_vt[2 + SLOT_STATE_FRAME] = (uint32_t)&state_frame;
    s_vt[2 + SLOT_THINK_BLOCKED] = (uint32_t)&think_blocked;
    s_vt[2 + SLOT_AI_COND] = (uint32_t)&qp_cond;
    s_vt[2 + SLOT_ACTION_START] = (uint32_t)&qp_action_start;
    s_vt[2 + 127] = (uint32_t)&qp_action_remap;
    s_vt[2 + SLOT_SPAWN_SETUP] = (uint32_t)&spawn_setup;
    s_vt[2 + 137] = (uint32_t)&entry;
    s_vt[2 + 138] = (uint32_t)&qp_area_change;
    s_vt[2 + 143] = (uint32_t)&breaks_off;
    s_vt[2 + 171] = (uint32_t)&qp_net_get;
    s_vt[2 + 172] = (uint32_t)&qp_net_set;
    s_vt[2 + 145] = (uint32_t)&on_ground;
    s_vt[2 + 198] = (uint32_t)&turns_away;
    s_vt[2 + 282] = (uint32_t)&qp_sound_cond;

    for (int i = 0; i < 2 + 3; i++) s_dti_vt[i] = base_dvt[i - 2];
    s_dti_vt[2 + 2] = (uint32_t)&new_instance;
    MtDTI_ctor(&g_em094_dti, "uEm094_00", DTI_uFestaEnemy, QP_SIZE, 0, 0, 0);
    g_em094_dti.w[0] = (uint32_t)&s_dti_vt[2];
}
