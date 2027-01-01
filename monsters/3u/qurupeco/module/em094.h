/* Qurupeco and Crimson Qurupeco: uEm094_00, the port of 3U's uEm003 (3DS vtable 0xb643d4, code 0x69a364..0x6a4d30),
 * which runs both monsters in 3U, as a new GU class derived from uFestaEnemy (Great Jaggi's uEm093_00 is the pattern).
 * Notes: monsters/3u/qurupeco/notes (actions.md). Marks in comments: C = read in code, S = strong, G = guess.
 *
 * Each 3U action handler becomes `void qp_<3U address>(void *self, ...)`, translated in 3U's call order with 3U's own
 * constants; the macros below turn them into GU's units. The class's own 3U fields [this+0x1e6c..0x1eac] live in our
 * block after the base object (QP_*); 3U's monster work W = [this+0x1a48] maps to GU's record only through the names
 * below, each with the 3U offset it stands for. */
#pragma once
#include "game.h"
#include "alloc.h"          /* allocations.toml (tools/alloc.py): QURUPECO_*, CRIMSON_QURUPECO_* */

#define EM094_ID      QURUPECO_EM_ID           /* 0x5e */
#define EM094_01_ID   CRIMSON_QURUPECO_EM_ID   /* 0x15e */
#define CRIMSON(self) (FIELD(uint16_t, self, EN_ID) == EM094_01_ID)   /* 3U W+3 == 51 */

/* ---- units: 3U counts 30 ticks a second and moves by speed x dt x 0.5, GU 60 and speed x dt (notes, Units; C) ---- */
#define T30(t)   ((t) * 2.0f)       /* timer */
#define V30(v)   ((v) * 0.5f)       /* speed */
#define A30(a)   ((a) * 0.25f)      /* acceleration */
#define W30(w)   ((w) / 2)          /* turn step, u16 angle: 3U 0x8392d8 step x dt x 0.5, GU 0xc0e78 step x dt */
#define MO(n)    ((uint32_t)((n) / 100 << 8 | (n) % 100))   /* 3U motion number, list x 100 + slot -> GU bank, slot */

/* ---- our fields after the base object (0xcac0 = work pointer, set by the constructor) ---- */
#define QP_BUSY     0xcac4   /* u16 action serial + 1 of the running handler (the AI does not think) */
#define QP_LASTACT  0xcac6   /* u16 last logged action */
#define QP_STRIKES  0xcac8   /* u8 [3U this+0x1e6c] rounds of the flint strike done (7/35) */
#define QP_SONG     0xcac9   /* u8 [this+0x1e78] flint song asked for, 0..5 */
#define QP_SONGRUN  0xcaca   /* u8 [3U W+0xde] flint song that runs, 1..6; every action start clears it */
#define QP_CALLED   0xcacb   /* u8 [this+0x1e85] he has called */
#define QP_JAGGI    0xcacc   /* u8 [this+0x1e89] he has called Jaggis */
#define QP_WALKED   0xcacd   /* u8 [this+0x1e87] he has walked to his singing place (2/6) */
#define QP_CALLING  0xcace   /* u16 the monster he called that has not been told to come yet, 0 = none */
#define QP_CALL_AREA 0xcafe  /* u8 where he called it to */
#define QP_YAW0     0xcad0   /* u32 [this+0x1e70] yaw when an action began */
#define QP_COLOURS  0xcad4   /* u8 x 8 [this+0x1e7c] fan colour (3), +6 pattern, +7 throat */
#define QP_CALL_EM  0xcadc   /* u16 [this+0x1e84] monster his call is for, as a GU ID; 0 = none */
#define QP_CALL_SM  0xcade   /* u16 [this+0x1e88] small one */
#define QP_T_CALL   0xcae0   /* float [this+0x1e8c] until he may call again */
#define QP_T_9C     0xcae4   /* float [this+0x1e9c] */
#define QP_T_A0     0xcae8   /* float [this+0x1ea0] */
#define QP_SPEEDK   0xcaec   /* float [this+0x1e98] factor of a lunge's speed, by distance */
#define QP_HITSER   0xcaf0   /* u16 [this+0x1e90] hit serial shared by the blasts of one attack */
#define QP_LEANMOT  0xcafd   /* u8 [3U this+0x1ea5] which lean motion layer 1 plays */
#define QP_FISHFX   0xcaf4   /* void * the fish in his beak, an effect without an end of its own */
#define QP_T_FISH   0xcaf8   /* float how long he holds it */
#define QP_SWAY     0xcb00   /* struct sway x 2 (em094_fx.c), 56 bytes: his crest and the tip of his beak */
#define QP_T_FRAME  0xcb38   /* float time not spent on 3U's frames yet */
#define QP_SIZE     (SIZE_uFestaEnemy + 0x80)

/* ---- 3U's monster work in GU's record ---- */
#define REC(self)    FIELD(uint8_t *, self, EN_RECORD)
#define STEP(self)   FIELD(uint8_t, REC(self), REC_STEP0)          /* W+5 */
#define MODE(self)   FIELD(uint8_t, REC(self), REC_MODE)           /* W+0xdd, 4U W+0x1c9 */
#define STATE(self)  FIELD(uint8_t, REC(self), 0x1ba)              /* W+0xdc: 0 ground, 1 air, 2 water, 3 */
#define TIMER(self)  FIELD(float, REC(self), 0x1bc)                /* W+0x28 */
#define PARAM(self)  FIELD(uint8_t, REC(self), 0x5ccb)             /* W+0xe1, an action's parameter: AI op 0x60 sets
    it (0x84dd4; 3U 0x847c5c), GU sends it online with the action. 1 = the long song; the flint lunges left */
#define POS(self)    ((float *)(REC(self) + REC_POS_X))            /* W+0x38 */
#define VEL(self)    ((float *)(REC(self) + REC_VEL))              /* W+0x260 */
#define ACC(self)    ((float *)(REC(self) + REC_ACCEL))            /* W+0x270 */
#define YAW(self)    FIELD(uint32_t, REC(self), REC_YAW)           /* W+0x84 */
#define ANGLES(self) ((const void *)(REC(self) + REC_ANGLES))      /* W+0x80 */
#define TARGET(self) ((float *)(REC(self) + REC_TARGET))           /* W+0x288 */
#define GROUND(self) FIELD(float, REC(self), 0x5b4)                /* W+0x120 */
#define FLOOR(self)  FIELD(uint32_t, self, 0x1068)                 /* W+0x140 kind of ground, GU's bits (0x41d30): */
#define FLOOR_WATER  6u                                            /* [3U 0x406] */
#define FLOOR_LAVA   0x1040u                                       /* [3U 0x2080] S: GU's dust set 0x8 */
#define AREA(self)   FIELD(uint8_t, self, 0x1054)                  /* W+0xdb */
#define ACT(self)    FIELD(uint8_t, self, EN_ACT_CAT)              /* W+0xdf */
#define NUM(self)    FIELD(uint8_t, self, EN_ACT_NUM)              /* W+0xe0 */
#define HEIGHT(self) FIELD(float, REC(self), 0x5c)                 /* W+0x68: how much higher than his path he is */
#define STOPDIST(self) FIELD(float, REC(self), 0x1f0)              /* W+0x2a8 way left to go */
#define PITCHES(self) FIELD(uint8_t, REC(self), 0x342)             /* W+0x7c9: he may pitch this tick */
#define REC_ALERT    0x2c0                                         /* u8 W+0x381, 1 = he has noticed a hunter; read only */
#define REC_NO_CEIL  0x991                                         /* u8 W+0x259, no ceiling this tick (0xbf2e0) */
#define REC_OFF      0x3b4                                         /* u16 W+0x8b6, the body volumes that are off */
#define EN_LEAVING   0x73f0                                        /* u8 W+0xf4, on his way he is still in the old area */

/* ---- GU functions game.h does not have [3U address] ---- */
#define curveAt        FN(float (*)(float, const float *), 0x232e64)                         /* [0x58493c] */
#define curveSpeed     FN(float (*)(void *, const float *), 0xc10cc)                         /* [0x83c6e0] */
#define motionSpeed(self) FIELD(float, self, MOT_SPEED)                                      /* [this+0x284] */
#define frameAt        FN(int (*)(void *, float), 0xb0a30)                                   /* [0x83336c kind 0] */
#define spinWindow(self, f0, f1, angle) \
    FN(void (*)(void *, int32_t, float, float), 0x76e8c)(self, angle, f0, f1)                /* [0x830d24] */
#define sizeFactor     FN(float (*)(void *), 0xbecf0)                                        /* [0x83db3c] */
#define jointMtx       FN(void (*)(void *, uint32_t, float *), 0xc1660)                      /* [0x199bac] rows x, y, z,
                                                                                         * position */
#define qp_stop        FN(void (*)(void *), 0x7a8a0)                                         /* [0x839968] */
#define posStep        FN(void (*)(void *), 0x7b5f8)                                         /* [0x82b268] */
#define rotateVelFloor FN(int (*)(void *, const void *, uint32_t, float), 0x7d8cc)           /* [0x839514] */
#define accelVelFloor  FN(int (*)(void *, const void *, uint32_t, float), 0x7d994)           /* [0x839ea0] */
#define landed         FN(int (*)(void *, float), 0xbf5a0)                                   /* [0x83369c] */
#define vertSet        FN(void (*)(void *, float), 0xbf7bc)                                  /* [0x833d88] */
#define turnToTarget3  FN(int (*)(void *, uint32_t, uint32_t), 0x76d64)                      /* [0x83d884] pitch, yaw */
typedef void (*tgt_update_t)(void *, const float *, float *, uint8_t *, uint8_t *, uint8_t *, uint8_t *, float *, uint16_t *);
#define tgtUpdate      FN(tgt_update_t, 0xc4ba8)                                             /* [0x842a7c] */
#define areaCeiling    FN(float (*)(uint32_t), 0x49794)                                      /* [0x64325c] */
#define itemDrop       FN(void (*)(void *, const float *, uint32_t, uint32_t), 0xac0ec)      /* [0x829620] */
#define staminaAdd     FN(void (*)(void *, int32_t), 0xbd494)                                /* [0x8345f8] */
#define sleepStart     FN(void (*)(void *), 0xbd5ac)                                         /* [0x31be10] */
#define sleepTick      FN(void (*)(void *, int32_t, int32_t, float), 0x9ce9c)                /* [0x83c79c] n HP every t
                                                                                             * ticks up to a share of max */
#define sleepEnd       FN(void (*)(void *, uint32_t, uint32_t), 0xbd614)                     /* [0x8440a4] */
#define partBreaks     FN(uint32_t (*)(void *, uint32_t), 0x9d428)                           /* [0x8559a4] */
#define isExhausted    FN(int (*)(void *), 0x816d0)                                          /* [0x844100] */
#define isEnraged      FN(int (*)(void *), 0x8172c)                                          /* [0x82adb0] */
#define shotsOff       FN(void (*)(void *), 0xc03a0)   /* for two frames: rec+0x5dec, slot 198 [0x8462a4] */
#define hitPart        FN(uint32_t (*)(void *), 0x9e994)   /* part whose flinch runs, 0..7, on every machine [W+0x8b1] */
#define qp_hit_serial() FN(uint32_t (*)(void *), 0x16b920)(*(void **)MAIN(0x1857830))        /* [0x98209c] */
#define attackOff(self, slot) (FIELD(uint8_t, REC(self), 0x99d + 184 * (slot)) = 0)          /* [0x82c1c4] */
#define noticeNobody   FN(void (*)(void *), 0xbd540)                                         /* [0x833af4] until his next
                                                                                         * action: 0xc3d08 [0x82bc14] */

/* the quest's rank class: 0, 1 low, 3 high, 5 G [3U *(0xc1bff8)+0x4044: 0, 1 low, 2 high, 3 G] */
#define questRank()    FN(int32_t (*)(void *), 0x3a8d68)(*(void **)MAIN(0x188ad90))
#define camEvent     FN(void (*)(void *, uint32_t, uint32_t, uint32_t, float), 0xaa418)       /* (self, kind, 255, 0, 0) */
/* a move over several areas is not over yet [W+0xaec is not his area]: GU's arrival puts its destination to 255
 * (0xb5e8c). Not the copy +0x73f9: it keeps the old one where module/area4u.c ends a move in an area on the way */
#define qp_leaves(self) (FIELD(uint8_t, self, 0x73f6) != 255)

/* a flight (3U 0x84704c, 0x847134): the motion he glides on, the one that gains speed, two for his turns, and speeds */
typedef struct { seq_entry glide, beat; uint16_t lean_l, lean_r; float top, least; } fly_rec;
#define flyStart       FN(void (*)(void *, const fly_rec *), 0x7d24c)
#define flyStep        FN(int (*)(void *, uint32_t, const fly_rec *), 0x7d2ec)

/* ---- em094.c ---- */
void qp_begin(void *self);                       /* step 1, and the AI waits */
void qp_chain(void *self, uint32_t cat, uint32_t num);
void qp_end(void *self);                         /* slot 247: on the ground [0x82d1cc] */
void qp_end_hover(void *self);                   /* slot 248: at his rest height [0x858b6c] */
void qp_end_air(void *self);                     /* slot 249 [0x82b7dc] */
int  qp_timer(void *self);                       /* counts TIMER down; 1 once it is over */
float qp_dist(const float *a, const float *b);
float qp_dist_xz(const float *a, const float *b);
void qp_rot_y(float *v, uint32_t angle);
void *qp_hunter(uint32_t i);                     /* hunter or Prowler i, 0..3, of the quest; 0 = none, or gone */
int  qp_is_hunter(void *pl);                     /* not a Prowler */
int  qp_hunter_near(void *self, float d);        /* one of them in his area is nearer than d */
void em094_register_class(void);

int qp_cat0(void *self, uint32_t num);
int qp_cat1(void *self, uint32_t num);
int qp_cat2(void *self, uint32_t num);
int qp_cat3(void *self, uint32_t num);
int qp_cat4(void *self, uint32_t num);
int qp_cat7(void *self, uint32_t num);
int qp_react(void *self, uint32_t cat, uint32_t num);   /* 10, 11 and 12 (em094_react.c) */

/* ---- em094_song.c ---- */
int  qp_large_call(void *self);                  /* 0x69e750 == 1: a large monster's call runs */
int  qp_sings_long(void *self);                  /* 0x69ec38 */
uint32_t qp_sound_cond(void *self, uint32_t var);        /* slot 282 */
int  qp_cond(void *self, uint32_t id);           /* slot 133 */
int  qp_tough(void *em);                         /* the defence song works on this monster [3U W+0xa30 > 0] */
void qp_tough_reset(void);
void qp_call_frame(void *self);
void qp_action_start(void *self, uint32_t cat, uint32_t num);
void qp_action_remap(void *self, uint8_t *cat, uint8_t *num);
void qp_area_change(void *self);                 /* slot 138 */
void qp_net_get(void *self, uint8_t *out, uint32_t size);      /* slot 171 */
void qp_net_set(void *self, uint8_t *in, uint32_t size);       /* slot 172 */

/* ---- em094_shell.c ---- */
/* the same names in tools/build_em094_arc.py: the shell family's file ID in each arc, the first of its new files, and
 * the status power of the spit's records */
#define QP_SHELL_FILE    0x111c0u
#define QP_SHELL_FILE_01 0x11200u
#define QP_STRONG        0x5e
#define QP_RAMPAGE       18u    /* his attack record of MO(326) (tools/mount_em094.py), behind 3U's */
void qp_spit(void *self, uint32_t kind, uint32_t pitch, uint32_t yaw);
void qp_blast(void *self, float x, float y, float z);
void qp_wind(void *self);
void qp_landing(void *self, float z);            /* 0x82adcc: the wind of a landing */
void qp_ahead(void *self, float x, float y, float z, float *out);   /* a point turned with him, from his root */

/* ---- em094_fx.c ---- */
/* records of his PEL (list 2, tools/build_em094_arc.py) */
#define QP_EFX(file) (5000u + (file))            /* his effect with that 3U number, for a place given here */
#define QP_SEQ(file) (5100u + (file))            /* the same at its place in his motion [3U's sequence record] */
#define QP_NOTES     5200u                       /* + song: the notes of 203, one colour per song */
#define QP_MARK      5300u                       /* + 4 * kind + part: what a song shows on a monster */
#define QP_FISH      5220u                       /* the fish in his beak */
#define QP_LIGHT     5222u                       /* the light of his flash */
void qp_fx_at(void *self, uint32_t file, float x, float y, float z);         /* group 3, at an offset turned with him */
void qp_last_blast(void *self);                                              /* 0x69c158 */
void qp_flash_light(void *self, float x, float y, float z);                  /* 0x162120 */
void qp_flash(void *self, float x, float y, float z, float radius);          /* 0x5c8c5c */
void qp_bite(void *self, uint32_t ticks);                                    /* 0x1663e0 */
void qp_song_fx(void *self, void *em, uint32_t kind);                        /* 0x16206c: what a song shows on a monster */
void qp_sway_setup(void *self);
void qp_frame(void *self);                                                   /* once per tick */
