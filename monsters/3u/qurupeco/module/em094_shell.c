/* em094_shell.c: what Qurupeco shoots: his spit and the splash it leaves, the blast of his flints and the wind of his
 * wings, on the core's shells (module/shell.h). 3U: classes 5, 1, 10 and 3 of its shared shells (notes/actions.md,
 * Shells); the spit is the class Delex's shot is in 4U (ems049_shot.c). Every machine posts its own from his actions,
 * as GU's monsters do. */
#include "game.h"
#include "util.h"
#include "shell.h"
#include "efx.h"
#include "em094.h"

/* one shell family per monster, in its own arc (tools/build_em094_arc.py); the hit records in this order */
static const struct shell_family s_family[2] = { { QP_SHELL_FILE, 175, "quru" }, { QP_SHELL_FILE_01, 175, "quru" } };
enum { SPIT, SPIT_DOWN, SPLASH, BLAST, BLAST_01, WIND, LANDING };

#define jointMtx    FN(void (*)(void *, uint32_t, float *), 0xc1660)     /* [0x199bac] rows x, y, z, position */
typedef uint32_t (*map_segment_t)(void *, const float *, const float *, uint32_t, float *, void *, uint32_t, uint32_t);
#define mapSegment  FN(map_segment_t, 0x1838fc)                          /* [0x957338] */
#define COL_MGR     (*(void **)MAIN(0x21270e0))
#define colFlags    FN(uint32_t (*)(void *), 0x4a2a8c)
#define shellMove   FN(void (*)(void *), 0x4a2304)                       /* slot 9: ends without its owner */
#define shellKill   FN(void (*)(void *), 0x4a247c)                       /* slot 16 */
#define shellSetup  FN(int (*)(void *, void *), 0x43b4bc)                /* slot 79 */
#define ATK_HIT     6                                                    /* 255 until the attack connects */
#define EFX_SCALE   0x320                                                /* float[3], times its record's (0x327948) */

#define S_KIND   (SHELL_FIELDS + 0x00)   /* u8 */
#define S_OVER   (SHELL_FIELDS + 0x01)   /* u8 1 = waits for its effect to end */
#define S_GROUP  (SHELL_FIELDS + 0x02)   /* u16 hit serial, 0xffff = its own */
#define S_LIFE   (SHELL_FIELDS + 0x04)   /* float ticks left */
#define S_EFX    (SHELL_FIELDS + 0x08)   /* void * the effect that follows it */
#define S_FROM   (SHELL_FIELDS + 0x10)   /* float[3] */
#define S_TO     (SHELL_FIELDS + 0x1c)   /* float[3] the capsule's other end */
#define S_VEL    (SHELL_FIELDS + 0x28)   /* float[3] */
#define S_SCALE  (SHELL_FIELDS + 0x34)   /* float */
#define S_SIZE   (SHELL_FIELDS + 0x40)
#define VEC(self, off) (&FIELD(float, self, off))

static shcls_t s_cls;
static void post(void *self, uint32_t kind, const float *from, const float *to, const float *vel, float scale, uint32_t group);

static void burst(void *self, void *owner, uint32_t file)
{
    efx_world(owner, QP_EFX(file), VEC(self, SH_POS), 0);
    shell_snd_pos(owner, 0x1b, VEC(self, SH_POS), FIELD(uint8_t, self, SH_AREA));
}

/* the glob quivers in flight: 3U's keys for its effect {frame, x and z, y}, over and over (0xc9d2e8, 0x3385f0) */
static void quiver(void *self)
{
    static const float key[5][3] = { { 0, 1, 1 }, { 6, 0.8f, 1.2f }, { 13, 1.2f, 0.8f }, { 20, 1, 1 }, { 21, 1, 1 } };
    char *e = FIELD(char *, self, S_EFX);
    float t = (T30(36.0f) - FIELD(float, self, S_LIFE)) / T30(1.0f), part;
    const float *k = key[0];

    if (!e) return;
    while (t >= 21.0f) t -= 21.0f;
    while (t >= k[3]) k += 3;
    part = (t - k[0]) / (k[3] - k[0]);
    FIELD(float, e, EFX_SCALE) = FIELD(float, e, EFX_SCALE + 8) = k[1] + (k[4] - k[1]) * part;
    FIELD(float, e, EFX_SCALE + 4) = k[2] + (k[5] - k[2]) * part;
}

/* 0x9c9a58 of kinds 7 and 0x23; 1 = over */
static int fly(void *self, void *owner)
{
    float *pos = VEC(self, SH_POS), *prev = VEC(self, SH_POS2), *vel = VEC(self, S_VEL), dt = shell_dt(self), out[4];
    uint32_t info[32] = { 0 }, hit;

    if (shell_timer(self, VEC(self, S_LIFE))) return 1;
    quiver(self);
    for (int i = 0; i < 3; i++) prev[i] = pos[i];
    FIELD(float, self, SH_ATK0 + ATK_TIME) = 100.0f;            /* it hits for as long as it flies */
    if (FIELD(uint8_t, self, SH_ATK0 + ATK_HIT) != 255) { burst(self, owner, 1); return 1; }
    for (int i = 0; i < 3; i++) pos[i] += vel[i] * dt;
    if (FIELD(uint8_t, self, S_KIND) == SPIT_DOWN) vel[1] += A30(-2.0f) * dt;
    for (int i = 0; i < 2; i++) FIELD(uint32_t, self, SH_ANGLES + 4 * i) += (uint32_t)(int32_t)((float)W30(0x38e) * dt);
    hit = mapSegment(COL_MGR, pos, prev, FIELD(uint8_t, self, SH_AREA), out, info, 48, colFlags(self));
    if (!hit) return 0;
    for (int i = 0; i < 3; i++) pos[i] = out[i];
    burst(self, owner, hit & 0x22 ? 1 : info[2] & FLOOR_WATER ? 5 : CRIMSON(owner) && info[2] & FLOOR_LAVA ? 0x25 : 0);
    post(owner, SPLASH, pos, pos, 0, 1.0f, shell_group(self));
    return 1;
}

static int shell_setup(void *self, void *param)
{
    void *owner = FIELD(void *, param, 0xc);
    uint32_t kind = FIELD(uint8_t, self, S_KIND);
    const float *from = VEC(self, S_FROM), *to = VEC(self, S_TO);

    if (shellSetup(self, param) != 1) return 0;
    FIELD(uint8_t, self, SH_AREA) = (uint8_t)AREA(owner);
    for (int i = 0; i < 3; i++) {
        VEC(self, SH_POS)[i] = from[i];
        VEC(self, SH_POS2)[i] = to[i];
        FIELD(uint32_t, self, SH_ANGLES + 4 * i) = 0;
    }
    if (kind <= SPIT_DOWN) {                                     /* 0x84161c: no spit through a wall before his beak */
        const float *root = POS(owner);
        float chest[4] = { root[0], root[1] + 50.0f, root[2], 0.0f }, out[4];
        uint32_t info[32] = { 0 };
        if (mapSegment(COL_MGR, chest, from, AREA(owner), out, info, 48, colFlags(self))) return 0;
    }
    FIELD(float, self, SH_ATK0 + ATK_F14) *= FIELD(float, self, S_SCALE);
    shell_arm(&s_family[CRIMSON(owner)], self, kind, 31, 2, FIELD(uint16_t, self, S_GROUP));
    if (kind <= SPIT_DOWN) {
        FIELD(float, self, S_LIFE) = T30(36.0f);
        FIELD(void *, self, S_EFX) = efx_on(owner, QP_EFX(3), self);
        shell_snd_pos(owner, 0x1a, from, AREA(owner));
    }
    return 1;
}

static void shell_kill(void *self)
{
    void *e = FIELD(void *, self, S_EFX);
    if (FIELD(uint8_t, self, S_OVER)) return;
    shell_slots_off(self);
    if (!efx_alive(e)) { shellKill(self); return; }
    efx_finish(e);                                               /* the effect reads the shell until it has ended */
    FIELD(uint8_t, self, S_OVER) = 1;
    FIELD(float, self, S_LIFE) = 300.0f;
}

static void shell_move(void *self)
{
    void *owner = shell_owner(self);
    if (!efx_alive(FIELD(void *, self, S_EFX))) FIELD(void *, self, S_EFX) = 0;
    if (FIELD(uint8_t, self, S_OVER)) {
        if (FIELD(void *, self, S_EFX) && !shell_timer(self, VEC(self, S_LIFE))) return;
        efx_kill(FIELD(void *, self, S_EFX));
        FIELD(uint8_t, self, S_OVER) = 0;
        shellKill(self);
        return;
    }
    shellMove(self);
    if (!shell_live(self) || !owner || FIELD(uint8_t, self, S_OVER)) return;
    if (FIELD(uint8_t, self, S_KIND) <= SPIT_DOWN ? fly(self, owner) : !FIELD(uint8_t, self, SH_ATK0 + ATK_ACTIVE))
        shell_kill(self);
}

static void *shell_make(MtDTI *dti) { (void)dti; return shell_new(&s_cls); }
static MtDTI *shell_dti(void *self) { (void)self; return &s_cls.dti; }

static void shell_delete(void *self)
{
    efx_kill(FIELD(void *, self, S_EFX));
    shell_free(&s_cls, self);
}

static void post(void *self, uint32_t kind, const float *from, const float *to, const float *vel, float scale, uint32_t group)
{
    const struct shell_family *f = &s_family[CRIMSON(self)];
    void *param, *shell;
    if (!s_cls.registered)
        shell_register(&s_cls, f, "uShellEm094", S_SIZE, shell_make, shell_delete, shell_dti, shell_move, shell_setup,
                       shell_kill);
    if (!(param = shell_param(f, self, "shell"))) return;
    if (!(shell = shell_new(&s_cls))) { shell_param_free(param); return; }
    FIELD(uint8_t, shell, S_KIND) = (uint8_t)kind;
    FIELD(uint16_t, shell, S_GROUP) = (uint16_t)group;
    FIELD(float, shell, S_SCALE) = scale;
    for (int i = 0; i < 3; i++) {
        VEC(shell, S_FROM)[i] = from[i];
        VEC(shell, S_TO)[i] = to[i];
        VEC(shell, S_VEL)[i] = vel ? vel[i] : 0.0f;
    }
    shell_start(f, shell, param, "shell");
}

/* 0x63e724 from joint 4, (0, -20, 30) in its own frame */
void qp_spit(void *self, uint32_t kind, uint32_t pitch, uint32_t yaw)
{
    float m[16], from[3], p = (float)((pitch + FIELD(uint32_t, REC(self), REC_ANGLES)) & 0xffff) * (6.28318531f / 65536.0f);
    float vel[3] = { 0.0f, -V30(70.0f) * sinf_gu(p), V30(70.0f) * cosf_gu(p) };
    jointMtx(self, 4, m);
    for (int i = 0; i < 3; i++) from[i] = m[12 + i] - 20.0f * m[4 + i] + 30.0f * m[8 + i];
    qp_rot_y(vel, yaw + YAW(self));
    post(self, kind == 7 ? SPIT : SPIT_DOWN, from, from, vel, 1.0f, FIELD(uint16_t, self, QP_HITSER));
}

void qp_ahead(void *self, float x, float y, float z, float *out)
{
    out[0] = x; out[1] = y; out[2] = z;
    qp_rot_y(out, YAW(self));
    for (int i = 0; i < 3; i++) out[i] += POS(self)[i];
}

/* 0x63ce98 */
void qp_blast(void *self, float x, float y, float z)
{
    float at[3];
    qp_ahead(self, x, y, z, at);
    post(self, CRIMSON(self) ? BLAST_01 : BLAST, at, at, 0, 1.0f, 0xffff);
}

/* 0x63e180, where 3U puts both ends at height 38 of the map: his areas' floors lie at about 0 there, GU's need not */
void qp_wind(void *self)
{
    float from[3], to[3], size = sizeFactor(self);
    qp_ahead(self, 0.0f, 38.0f, 150.0f * size, from);
    qp_ahead(self, 0.0f, 38.0f, 500.0f * size, to);
    post(self, WIND, from, to, 0, size, 0xffff);
}

void qp_landing(void *self, float z)
{
    float at[3], size = 0.65f * sizeFactor(self);
    if (POS(self)[1] > GROUND(self) + 900.0f) return;
    qp_ahead(self, 0.0f, 0.0f, z * size, at);
    at[1] = GROUND(self);
    post(self, LANDING, at, at, 0, size, 0xffff);
}

/* His spit takes 30 off every resistance, its splash 10 [3U 0x9047d4]. GU keeps both states (0x2f38f8: hunter+0x3244 and
 * +0x3242), but its hit code only fills the second, with the record's status power (0x179684, 0x176888): that power tells
 * the spit's records (tools/build_em094_arc.py). Called as GU applies the ailments of a hit */
void quru_spat_on(void *hunter)
{
    int16_t *weak = &FIELD(int16_t, hunter, 0x3242);
    if (*weak != QP_STRONG) return;
    *weak = 0;
    FIELD(int16_t, hunter, 0x3244) = 1;
    logf("quru: a hunter's resistances fall by 30");
}
