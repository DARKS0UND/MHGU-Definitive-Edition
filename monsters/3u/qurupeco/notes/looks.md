# Qurupeco's looks and sounds

What 3U draws and plays for both Qurupeco, and what it becomes in GU. Built by `tools/build_em094_arc.py`. Addresses are
the 3DS version's. (C) confirmed in code or data, (S) strong, (G) guess.

## Sources
- **Model and materials from the 3DS version.** The Wii U has the same 6,476 triangles, 45 bones and materials (C).
- **Textures, animations, effects and sounds from the Wii U version.** Body and normal map are 1024x1024 there, 512x512
  on the 3DS. GU's own monsters are 1024x1024, so he has no HD version.
- 3U em003 is em094_00 here, Crimson's em051 is em094_01. Motion lists 000, 100 and 200 are GU's lists 0, 1 and 2.

## Normal map
One image, mirrored on the model. GU has it with green inverted: its Rathalos, Duramboros, Lagombi, Volvidon and
Lagiacrus all differ from the Wii U's that way (red correlates +0.65 to +0.95, green -0.69 to -0.96) (C). Its alpha is
the specular mask.

## Mesh groups
| Group | What | Shown |
|---|---|---|
| 0 | body | always |
| 1 / 2 | beak whole / broken | part 6, 3 breaks |
| 3 | closed eyelids | blinking, asleep |
| 4 / 5 | pale throat / red throat over it | 5 only while it fades (below) |
| 6 / 7, 8 / 9 | left and right wing flint whole / broken | parts 1 and 2, 1 break each |
| 10 | tail fan's scales, with gaps cut out by the texture | always |
| 11 | the whole fan under them | always |
| 12 | the pattern glowing on the fan | additive, black when off |
| 100 | shadow proxies | drawn into his shadow only, so the group must be on |

## Materials
Each has a GU material that Capcom made of a 3U one with the same settings (C).

| 3U material | GU's |
|---|---|
| body, `m03_tail_red` (group 11) | Rathian's body |
| `m02_bust` (group 5) | Khezu's blended, normal-mapped one, nearer by `RSMeshBias6` as in 3U |
| `m04_tail_moyou` (group 12) | Lagiacrus's glow |
| `tail` (group 10) | Rathian's wing: alpha test at 0x80 |
| `eye` | Volvidon's eye |

The four lit ones (the first, second and fourth row) share the shine of Rathian's body, as groups 5 and 10 lie in the
same plane as the body and the fan, and show his colours at 0.8 (`fDiffuseColor`; a deviation in number, not in looks).
GU's light on a monster is 1.8 where 3U's is about 1, and Capcom turned its brightest 3U monsters down the same way:
Lagombi 0.8, Barioth 0.8 and 0.9, Lagiacrus 0.85. At 1.0 Crimson's wings burnt out to white. In full light, measured
over the surface of the models (C):

| | Light reflected | Surface with a colour burnt out |
|---|---|---|
| Kirin, Blangonga | 0.85, 0.45 | 51, 17 % |
| GU's other large monsters | up to 0.29 | up to 13 % |
| Lagombi, Lagiacrus, Barioth | 0.23, 0.24, 0.24 | 0, 7, 4 % |
| Qurupeco at 1.0 / at 0.8 | 0.30 / 0.24 | 10 / 4 % |
| Crimson at 1.0 / at 0.8 | 0.31 / 0.25 | 28 / 16 % |

Opaque materials get a colour map without alpha: GU draws its transparent texels black, and the fan's lie under the
scales' gaps.

## Colours his class changes
Slot 55 (0x69d584, values from 0x6a4598), once per frame of 3U, 1/30 s (C). `qp_frame` counts these frames out of GU's
time, for the colours and for the sway below.

- **Fan** (material type 3), 0x10 per tick and channel: enraged (1.0, 0.35, 0.35), else exhausted (0.4, 0.5, 1.0), else
  white.
- **Pattern** (type 4), 0x20 per tick: full while the timer at W+0xa30 runs, else 0. It is the defence song's, 90 s.
- **Red throat** (type 2, group 5), 0x40 per tick, towards a curve of the motion's frame. At 0 the group is hidden.
  Frame: alpha, straight lines between, the last value holds before the first and after the last frame:

| Motion | Curve | Else |
|---|---|---|
| 5 | 154: 0, 166: 255, 214: 255, 246: 0 | 0 |
| 200 | 0: 0, 10: 255, 180: 255 | 255 |
| 201 | 0: 255, 42: 0 | 0 |
| 202 | 0: 255, 218: 255 | 0 |
| 203 | 0: 0, 18: 255, 254: 255 | 255 |
| 204 | 0: 255, 148: 255, 186: 0 | 0 |
| 205 | 0: 255, 72: 255 | 255 |
| 218 | 0: 0, 56: 0, 64: 255, 184: 255, 198: 0 | 0 |
| 220 | 0: 255, 46: 0 | 0 |
| 225 | 0: 0, 24: 0, 58: 255, 112: 255, 150: 0 | 0 |

## What sways
Two of his joints run after a point on a spring (joint kind 2, species row +0x94; C): the crest of his back (130,
carried by the chest 2) and the soft end of his beak (137, by the head 3). 0x5a24d8 per 3U frame, for a joint at A
with the up axis Y of the joint that carries it:

    tip += velocity;   goal = A + Y * 30 * size;   tip no farther than 50 * size from goal
    tip = A + 30 * direction(tip - A);   velocity = (velocity + (goal - tip) * pull) * keep

pull / keep are 0.25 / 0.2 and 0.3 / 0.5 (records 0xc43b72, rows 0xc43cfc). The joint then turns about its own x axis by
the angle of the tip in the carrier's y-z plane (0x5a2300). GU has nothing like it (Great Maccao's crest is a chain
file), so `em094_fx.c` does the same through GU's joint callback (this+0xb740, slot 6).

## Effects
3U starts a motion's effects from a sequence file (`tools/efl3u2gu.py` `esq`), GU from a PSL and a PEL
(`motion_effects`).

- **His own effects** are 3U's files at 3U's frames, joints and offsets: 36 starts for Qurupeco, 56 for Crimson.
- **Ground dust is GU's own**, at 3U's moments: 3U's common effects as Capcom replaced them on the 18 monsters both
  games have. Settings and size are Yian Kut-Ku's, scaled as 3U scales his. 3U has one effect per kind of ground, GU one
  for all.
- **011 and Crimson's 021** are white in the file and take the ground's colour, 012 and 022 the water's (C). The ground
  ones use GU's map palette, as its own dust does.
- **Started by his class** instead of the sequence (slot 39, 0x69ccd8):

| Motion | Frame | File | Where |
|---|---|---|---|
| 200 | 148, 164 | 004 | model (0, 610, 80) |
| 203 | 238 | 010 | head (0, 50, 150) |
| 211 | 18 | 011 on land, 012 in water, Crimson 027 in lava | body, on the ground |
| 227 | 48 | 007, x 0.8 | model (25, 120, 175) |
| 238 | 54 | Crimson 021, x 1.1 | model (0, 0, -200), 70 degrees |
| 5, 28, 43 | from the start, every 16 | Crimson common 081, 082 | head |

## Music
Neither has a battle theme: 3U's choice (0x31e5d0) gives em 3 and 51 the map's (table 0xb02ed0 by stage), and so does
GU's (0x4e60d4) for every monster number outside 12..88 (C).

## Sounds
- Both have the Wii U's waves (48 kHz). Crimson's bank holds everything he uses, his thunder and flash sounds included.
- 14 requests have no wave in 3U either, or only one of the Wii U's subwoofer, and are left out; 18 for Crimson.
- **He calls with the called monster's own voice** (motion 200 a small one, 202 a large one). 3U plays requests
  201..204, in a long song 206..209, from that monster's bank (0x8580e0, 0x88db98), which 3U made for him: the waves
  of the small ones are named `peri_mane`, "Peco imitation". In GU that monster is not there yet when he cries, so
  his own bank holds these waves for the monsters of his quests (`CALLED` in `tools/build_em094_arc.py`). A port that
  adds one of the monsters of `quests.md` adds it there too; any other gets the cry 3U keeps for a voice that is not
  loaded.
- Sounds that go with one of his effects (slot 38, 0x69c410, asked for effects of the sequence file only) are in his PTS
  list: 25, 28 and GU's nearest common sounds for 3U's bank 7 (012, 013, 014, 016 and Crimson's 027).

## Differences from 3U
- Ground dust is GU's, and so is the blur of Crimson's roar, at 1.1 of his size.
- The effects of a broken part are GU's.
- The notes of a song keep the last colour of the ramp 3U runs them through (0xb0b380).
- The Wii U's subwoofer and surround layers have no GU counterpart.
