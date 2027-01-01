# MH3U inputs and formats, against 4U

What a 3U port starts from. Every line is marked: (C) confirmed on the EUR ROM, (S) strong, (G) guess.

## The ROM
- (C) MH3U EUR, decrypted CCI (`dump/3u/3ds/base/*.3ds`): product CTR-P-AMHP, title 00040000000b1d00. `tools/ctr.py`
  reads it as is. No update was ever released, so code and RomFS both come from the base ROM.
- (C) Code: compressed `.code` in the ExeFS, ARMv6K like 4U. Segments: text 0x100000 (0x9ff5d0 bytes), rodata
  0xb00000 (0x834f0), data 0xb84000 (0x1351a8). `tools/setup.py 3u_exefs 3u_asm` writes `dump/3u/3ds/exefs/mem.bin`
  (flat from 0x100000), `dump/3u/3ds/mh3u.elf` and `dump/3u/3ds/mh3u.asm`; `tools/dis4u.py --3u ADDR` reads it.
- (C) The data is not complete in the file. 1,222 static constructors (words 0xafe2b8..0xaff5cc, each the function's
  distance from its word) write the rest at startup: every start position of monsters and hunters, the areas' exits and
  centres, some offsets of the monsters' spheres. In the file these are zero. `quest3u.code()` runs the constructors
  under unicorn (0.2 s) and returns the finished image: read tables at 0xb84000 and up from it, not from `mem.bin`.
- (C) Ghidra: `dump/3u/3ds/ghidra` (project `mh3u`, program `mh3u.elf`), seeded with the 19,835 `push {.., lr}` of
  `mh3u.asm` (`tools/ghidra_names.py project`, 558 s): 25,873 functions. No names or types are applied to it yet.
  The analysis logs 1,371 "function body repair failed due to overlap" errors (4U's: none): some 3U seeds start
  inside another function, so a seed is not always a function start there. The MCP server rea-3u-3ds reads it.

## RomFS layout (6,141 files, `dump/3u/3ds/romfs/`)
- (C) Not 4U's `data/` + `loc/` split: `arc/enemy/emNNN.arc` (em001..em085), `arc/stage`, `arc/player` (2,061),
  `arc/weapon`, `arc/sound`, `arc/ID` (per-language text arcs, `_eng/_fre/_ger/_ita/_spa`), `quest/{eu,btl,support}`,
  `sound/{bgm,call}`.
- (C) No `em_data.arc`: each monster's data is inside its own arc as separate files (EMS status, EMG, EML landing,
  EMM map positions, EMT turn positions, EAR area routes, HTD hit data, HTS hit sizes, BDD, ESQ).
- (C) A monster arc holds no sound bank (4U's SNDB / SREQ); the sounds are under `arc/sound`.
- (C) `tools/emdata3u.py` turns the attack table (HTD), hit sizes (HTS) and body volumes (BDD) into GU's, checked by
  rebuilding GU's own files of 18 monsters (`selftest`). What an attack does to the hunter is numbered differently in
  the two games: a copied number gives another reaction. Joint 1000 of a hit size is the thing itself (every shot's);
  GU's number for it is 255 (`0x16e038`), and with 1000 the shot flies through the hunter.
- (C) The status file (EMS) and the species row in 3U's code (table `0xc1c008`, [em][variant]) are 4U's etd and emd in
  an older form; `tune()` and `base()` in `tools/emdata3u.py` write GU's dttune and dtbase from them. 3U reads the file
  as `status()` does (`0x29c744`, equal on all 85 files) and uses it through `0x84d3d0`; GU's twin is `0x71078`.
  - Times are frames at 30 a second in 3U, 60 in GU: ailments, rage, traps. Stamina amounts and base HP stay the same.
  - 3U has one sight angle and a row of its own for flash bombs; GU has four angles in each sight row (`0xc3144`): sight
    across and up, flash across and up. An angle of 0 is a monster that is never blinded (Crimson Qurupeco).
  - Limp and capture limits: Low, High, G in 3U; Low, High, High, G, G in GU.
  - Not in 3U, so a choice for each port: the kinsect extract of each part, blast (GU set new numbers in place of
    slime's), the mounting data, the collision spheres' height (0 in 3U), GU's flag bits.
  - Mounting is newer than 3U, so its body volumes lack the flag that lets a hit from a jump build a mount up (GU
    `+10` bit `0x200`, read by `0x9dc98`): without it the monster flinches from jumps but is never mounted, whatever its
    dttune says. `bodydata(d, off)` sets it on all volumes but those of the joints in `off`: shins, feet, the end of
    the tail. What else a mount takes: `porting-guide.md`, "Mounting is newer than 3U".
  - Part breaks (row `+0x88`), look and jaw joints (`+0x94`) and carve points (table `0xc21d98`) make GU's dtbparts:
    `parts()`. 3U numbers what a break is to the rewards per monster, GU by kind (1 = head): each port maps it.
  - Mesh groups that swap on a break or a cut (row `+0x90`, read by `0x852118`) have 4U's conditions: `part_rows()`.
  - Not carried over: where the slime shows on each part, 3U's hunter status bits in the target weights (GU numbers its
    own: translate them with the monster's class).
- (C) Areas: the lists of 4U's emd (hops, areas it may be sent to, ledges, stay times) are in the species row, its own
  points in the EMM file, its patrols in the EAR file. `tools/routes3u.py` returns them in the shapes of
  `tools/routes4u.py` and `tools/patrol4u.py`, whose GU writers take them. EML (landings) has no reader in 3U.
- (C) Quests: `quest/eu/q_NNNNN.quest` (365 files and `quest.list`), magic `QTDS`; `tools/quest3u.py` reads them in the
  order of the game's loader (0x15bc4c). 353 end where the loader stops and have their small monsters in
  `quest/btl/q_NNNNN.quest_btl` (`QTDB`); the 12 arena challenges (60000..60011) hold them in the quest file, then five
  equipment sets of 172 bytes, as every event quest does (empty sets outside the arena).
- (C) A quest can bring monsters its file does not name: the header byte +0x223 picks a list in the code (0xc27900).
- (C) Texts (`arc/ID`, GMD): the header is shorter than GU's, so `tools/gulib/gmd.py` does not read them;
  `quest3u.gmd_texts` does.

## Containers and file versions (u16 after the magic; Rathian em001 against 4U em001)
| kind | 3U | 4U | GU |
|---|---|---|---|
| ARC container | 0x10 | 0x13 | 0x11 |
| MOD model | 230 | 230 | |
| MRL materials | 32 | 32 | |
| TEX texture | 165 | 165 | |
| EAN | 2340 | 2340 | |
| LMT animation | 66 | 67 | |
| EFL effect | 1558 | 4356 | |
| EMC AI bytecode | 1537 | 2052 | |
| MSS | 1028 | 291 | |

- (C) `tools/arcpack.py` reads the 0x10 container (78 entries in em001).
- (S) The model, material and texture converters (`tools/mod4u2gu.py`, `mrl*.py`, `tex.py`) take 3U files with
  little change: same versions. Untried.
- (C) LMT 66 (3DS) and 67 (Wii U, 4U, GU) have the same structure; only the rotation keys of buffer types 11..13
  differ: 66 stores plain 14-bit values / 4095, 67 scales 14 bits by the track's bounds block. The Wii U lists
  are the source: `tools/lmt.py from_wiiu` (209 lists of 85 monster arcs; headers and event blocks as on the 3DS).
- (C) EMC (AI scripts): 4U's file and instruction numbers; 14 instructions are one argument shorter (the target slot,
  0 in every script GU kept), one longer, three hold values GU renumbered. `tools/emc3u.py` turns them into GU's: 1,070
  of the 1,099 scripts GU kept from 3U with the same instructions come out equal (`selftest`).
- (C) EFL and EAN (effects): the Wii U's files have GU's layout, big-endian (EFL 0x30120306, GU 0x20120306; EAN the same
  0x20120224). `tools/efl3u2gu.py` reorders them; the 3DS's EFL is an older version with the same blocks and is only
  used to check it (`selftest`). The Wii U's effect textures are twice as large and its billboard sizes half of the
  3DS's, so all three come from the Wii U.
- (C) GU keeps the width of a strip (EFL unit type 1) x 16 in 16 bits (0xaba5cc): one wider than 2,047 wraps round and
  shows as a thin line. GU's own are 1,500 wide at most. Of MH3U's, twenty are wider: 17 of the Volcano's eruptions (up
  to 42,000), em041_025, em041_026 and em072_025 (2,300). `tools/efl3u2gu.py` sheet() makes sheets (type 2) of them,
  which have no such limit: upright on their foot and turned to the camera about their own axis, like the strip. On film
  the same line drawn both ways is the same picture.
- (C) A strip cuts its picture out of the texture in pixels (EAN frame's x, y, w, h: 0xab956c), a sheet in fractions of
  it (the frame's UVs). The Volcano's two fire clouds name an EAN that doesn't fit their texture: whole as strips, a
  quarter as sheets, so sheet() gives them an EAN of one cell. Seen with a texture of four colours.
- (C) A strip that adds light (blend 0, the top byte of a unit's first word) shows nothing in GU while the u16 at +0x16
  of its unit is 0, as it is in all but one of MH3U's 1,745 effects (and in nearly all of MH4U's). GU copies it to the
  fourth byte of the strip's vertices (0xa59bd8, 0xa74838, 0xaba5cc); it may be (G) the depth over which an effect
  fades where it meets the ground. On film: with 0 only alpha (blend 1) and no blend (16) show, of the eight tried;
  with 1 to 255 adding shows as well. Sheets and billboards show with 0 too. 241 of MH3U's 416 strips aren't alpha, 6
  of GU's 421, all six with a value: `tools/efl3u2gu.py` gives MH3U's the least of these, 5, `tools/efl4u2gu.py` MH4U's
  too.
- (C) MRL (3DS): 4U's layout and constants, other record numbers (3U's own shader package). `tools/mrl.py` picks the
  package by the hash in the file: all 409 enemy files read with a blend state and a colour map in every material.
- (C) ESQ (`effect\esq\em\emNNN`, 0x20110217; `tools/efl3u2gu.py` esq()): which effect a monster plays, when and where;
  the same content in both versions. A row per motion names the records that always play, those of each ground (land,
  water, lava) and the steps. 3U has no MEF file and no effect events in its LMTs. GU's own versions of 3U's monsters
  play other effects at other times (Duramboros), so there is no converted file to compare with. motion_effects() makes
  GU's PSL and PEL of it. For the common dust, GU has one record (cm202) where 3U has one per ground: DUST, read off the
  18 monsters both games have, at the same frame of the same motion.
- (S) PEL record +0x5c bit 0 = placed on the ground, 3U's flag 1 and 4U's MEF flag 2. Of GU's monster records, 80 to
  94 % of its ground dust have it (cm202_001, 002, 006, 020, 021, 080), 16 % of the monsters' own effects and 2 % of
  the roars. Rathian's wing-beat dust has it on a joint up to 318 units above the ground. The code that reads it is not
  found.
- (C) An EFL whose header block (+0x2c) has bit 4 is multiplied by a colour of the map when it plays (3DS 0x2701c0):
  byte +0xe 1 the ground's, 2 the water's.

## The Wii U version (`dump/3u/wiiu/`)
- (C) MH3U Wii U EUR, decrypted folders (`code/ content/ meta/`, as dumpling writes them): the game in `base/`, the
  v32 update in `update/` (its code, 25 `arc/ID` text arcs, 4 `arc/sound/se` arcs, the Japanese keyboard dictionary;
  every other file comes from `base/`). `nativeCafe/` has the 3DS RomFS layout: the same 85 `arc/enemy` arcs, the
  same entry names and types (em001: 78 entries in both).
- (C) Larger assets, same models (em001 against the 3DS em001; Rathian):

  | | 3DS | Wii U |
  |---|---|---|
  | body texture `em001_BM` | 512x512 | 2048x1024, 12 mips |
  | normal map `em001_NM_MIRROR` | 512x512 | 1024x1024 |
  | effect textures | 32x32 .. 256x256 | twice as wide and high |
  | textures of the arc, decompressed | 0.88 MB | 5.0 MB |
  | models (MOD), decompressed | 303 KB | 307 KB |
  | `sound/` | 536 MB, `.mca` | 1.8 GB, `.dspw` |
  | `arc/stage` | 145 MB | 428 MB |

- (C) Every file is big-endian: the ARC magic reads `\0CRA`, its entry table and the files inside are byte-swapped
  (TEX: `\0XET`, its header words the 3DS bit fields in big-endian order). MOD is version 230 and LMT 67 there
  (4U's LMT version); EAN, EFL, EMC and the other versions sit at another offset and are not compared yet.
- (C) ARC: the size field is size << 3 | flags (3DS: size | flags << 29); `tools/arcpack.py` reads both.
- (C) Textures: format 11 = BC1, 12 = BC2 (the 3DS's ETC1 / ETC1A4 numbers; ETC1A4's 4-bit alpha stays 4-bit), no mip
  offset table, GX2-tiled. `tools/tex.py` untiles them and `wiiu_to_gu` moves the BC blocks to GU's layout, the colours
  unchanged (83 textures of em001, em003, em012 and em051; their shared mips match the 3DS ones) and BC2's alpha as
  BC3's: GU has no BC2 texture. Format 3 = RGBA8, not compressed: the maps' mist, smoke and light shafts, named
  `.._GSM_HQ` where the 3DS has `.._BM`.
- (C) Sounds (`arc/sound/se/em/<family>/snd_<em>.arc`): GU's own types, big-endian. Waves are DSPW (mono Nintendo
  DSP-ADPCM, 48 kHz; the 3DS's MADP are 8..22 kHz and shorter), banks SBKR version 2 (GU 4), requests SRQR version 5
  (GU's), sound calls MSS 0x20110404. `tools/snd3u2gu.py` converts them; its header has the field widths, the
  distance curves and the measured 5 dB between the two games.
- (C) Distance curves: 3U `sound/initial.scsr` (Wii U, 423 sets), GU `sound\initial` (539 sets): request words 14 / 15
  index them, so the numbers differ per game.
- (C) Code: `update/code/MH3G_Cafe_EU.rpx` (v32), a PowerPC ELF with zlib-compressed sections, linked at 0x02000000
  (text, 0x11962fc bytes) and 0x10000000 (rodata, data); only the calls and data reads of the system libraries are
  left to the loader (7,189 calls, 14 data imports). `tools/rpx2elf.py` (`tools/setup.py 3u_wiiu_elf`) inflates it
  into `dump/3u/wiiu/mh3u_wiiu.elf` and points each imported call at a stub named after the function
  (`OSGetCurrentThread`, `GX2...`): 600 of them. No game function names (628 symbols, all imports).
- (C) Ghidra: `dump/3u/wiiu/ghidra` (project `mh3u_wiiu`), language `PowerPC:BE:32:default` (Ghidra's own pick,
  e500, has no FPU), seeded with every `stwu r1,-n(r1)` (or the `mflr r0` just before it): 50,270 seeds, 71,921
  functions after the auto-analysis (about 7 minutes, no error in the log). The MCP server rea-3u-wii reads it;
  rea-3u-3ds reads the 3DS project.
- (S) Ghidra has no Gekko / Broadway / Espresso language: the paired-single instructions (`psq_l`, `ps_*`) decode
  as bad data, so a function using them is cut there. Trace a behaviour in the 3DS code first; use the Wii U code to
  confirm it on the version the assets come from.

## Where monsters walk
The readers are `tools/routes3u.py` (areas, rounds, ways) and `tools/quest3u.py start_point` (starts). W = the
monster's work, [this+0x1a48].
- (C) `em_gmv00` (EMG 0x20110227) = 4U's emd word 19, the ways out of an area that AI op 0x06 walks. Header {magic,
  version, maps + 1, 0}; per map {u32 map, u32 offset, u32 areas + 1, 0}, closed by 0xff; per area {u32 area, u32
  ways, u32 offset, 0}; per way {u32 next area (252 = a walk inside this one), u32 offset of its steps, u8 own point
  it comes out at, u8 0, u16 facing there (65536 = one turn), 0}. Its steps, **the exit first**: 12 bytes {u32 own
  point, f32 radius, u8 script of group 2, u8 level of the ground there, u8 start flag, u8 branch}, closed by 0xffff.
  A flyer's file is empty. The level is bits 8 to 14 of the ground's word 2 (the monster's W+0x142): 1 on the ledges of
  map 1 areas 2 and 3 and map 12 area 9; the steps of another level than its own are not looked at (0x830184).
- (C) Op `06 n mode` (0x84e788): n = the way, ff = the first one to the next area (0x84ffd0). It starts at the first
  step it can see without the start flag, else at the exit; a step is reached within its radius or after 10 tries. At
  the end (0x833390) the monster is in the next area at the way's own point. As 4U's 0x9459c4 / 0x930264.
- (C) There is no way graph: a walk heads straight for its step. Most monsters go through the stage's walls on it: each
  walk in the step scripts of both Deviljho, Great Jaggi, Volvidon, Duramboros and Stygian Zinogre calls 0x83db24, which
  sets W+0x259, and 0x83344c then skips the stage's collision for the frame (4U's W+0x978, GU's record +0x918). Diablos
  and Uragaan keep it on. Some ways do cross a wall: Great Jaggi's from area 2 to 4 of the Sandy Plains at (347, -1069).
  In GU only Volvidon's walks still switch it off; `routes3u.THROUGH` does it for the others (`module/area4u.c`,
  AW_NO_COLL). For another walker, look for that call in the walks its step scripts play.
- (C) Op `36 n flags` (0x849eec, 0x845298): walks round n of the area. Flag 1 = backwards, 2 = backwards when W+0xe6
  bit 0 is set, 4 = from the nearest point. After the last point the round is dropped (0x847be0) and the script picks
  the next one. This walk, too, goes through the walls for both Deviljho (2/0, 2/6, 2/9), Great Jaggi (2/4), Volvidon
  (7/105) and Duramboros (2/24), not for Stygian Zinogre (2/21): `routes3u.ROUNDS_THROUGH`, `module/patrol4u.c
  patrol4u_frame`. No round crosses a wall that stops a monster, but the way to its first point does where a monster
  comes in outside the wall around the walkable ground (27 of 147 arrivals on the three maps ported).
- (C) Op `01 a b c d` (0x842a7c), the target, b = 5: c 8 = own point d; 0x0a = 500 ahead, d / 256 of a turn from where
  it looks; 0x0b = the same as a direction of the map; 0x0c / 0x0d = d x 100 away.
- (C) Op 0x03 (0x841a4c): `03 01 Z` goes to area Z, `03 02 Z` stops at the first area on the way it may stay in. 4U's
  kind 6 does not exist yet. Class condition `6f 00` is always 0 (0x84d8e0 has no such case).
- (C) Which area it sleeps and eats in is in the class's code, vtable slot 64.
- (C) A monster that is called (`monsters/3u/qurupeco/notes/call.md`) walks area by area, one way a hop; a flyer flies
  straight there. GU's reason for it is 6 (monster `+0x73f5`), and GU has no exits for that reason in an area file made
  from 3U's or 4U's: `routes3u.ways` writes them and `module/area4u.c` picks the next area.
- (C) The far point of an exit, which a walker heads for, lies inside the exit's circle on Capcom's maps, about 600 from
  its edge and on the ground (`map3u.points`). A walker goes all the way to it and only then changes areas: the
  circle's middle, 30,000 behind the wall of the Sandy Plains' area 4, held a Great Jaggi at that wall for good.

## Maps
`tools/stage3u.py` reads them, `tools/map3u.py` builds a GU map of one, `maps/3u/sandy_plains/notes/sandy-plains.md`
says what came of the first. All in the code: the stage structs (word at 0x5aebf4 + 12 x (map - 1)) with each area's
place on the whole map, hunters' start, ground colour (+0x20), heat (+0x2c: 1 hot, 2 cold, 3 very hot, 4 very cold),
exits and breakables.
- (C) The files number the areas of maps 1, 2, 3 and 5 otherwise than the map the game draws (`routes3u.DRAWN`).
- (C) `mNN_000` is the list of the breakables' dust, not of the map's own effects; `mNN_100` the sun's.
- (C) No map has a night version, on neither console.
- (C) An area's list of files is `stage\mNNd\mNNaXXd\mNNaXXd` of type 0x486b233a in its arc (XFS,
  `mStageResourcePath`): the area's model, the model of its water surface (`..-suimen`, map 2 `.._suimen`, or empty),
  the ground's and the walls' collision, the filter, then the schedulers. GU has no such list: Capcom made the water
  a part of the area's own model (m04a05d, m06a02d).
- (C) Of the models whose object has `mPartsChange`, 3U shows mesh group 1 while the camera is above the water, 2 while
  it is under (height below 0 in an area with water), group 0 always (0x870b64, 0x25684c): group 2 is the plants and
  the mist of a lake's bed and the surface from below. Drawn in GU it shines through the water, later in rank than the
  surface, so `map3u.UNDER_WATER` leaves it out; Capcom's Deserted Island (GU m06) has none of it either. An area's own
  model goes the same way where its surface has a group 2 (S, by what is in it: map 3 file area 08). Elsewhere groups
  are the states of a breakable or the pictures of a flag.
- (C) Collision: one part a file and no mark for steps or for edges one jumps off, which GU needs
  (`stage3u.mark_edges` finds them by shape). Group word 3, bits 8.. = the number of the area's breakable the group
  belongs to; 0x644e4c drops the group when it breaks. GU drops a whole part instead (0x4ffdc4), 2n - 1 while
  breakable n stands: `stage3u.split_parts`.
- (C) Walls 40000491 / 40000451 (the two faces) follow the edge where the deep water begins: who walks stops there,
  who swims does not (the hunter's masks, 0x8b24a0). Their bit 8 is for a hunter who is not climbing: 4000053d, a strip
  on both sides of a vine and 50 in front of it, holds only who climbs. Capcom's is 0201007f on GU's Deserted Island
  (m01a11, m06a04).
- (C) Word 0 of a collision group, its low bits, says who passes: 0 the camera, 1 hunters, 2 monsters, 5 companions,
  10 projectiles (GU's bit 6), for walls and floors: some floors are the monsters' only, over the hunters'. Two more for
  walls, from the mask of a monster (0x846878, GU 0xbd814): 11 every monster but the species with flag 0x100, Gobul, in
  posture 4, 12 the large ones, not in actions of category 11 (GU's bit 9). 40000411 is the invisible wall around the
  ground one walks on, 40001411 the same where large monsters come and go (the Volcano), 40000c33 one for Gobul (the
  Flooded Forest); Capcom never marked one as a step.
- (C) The games test that word against a mask in two ways: in 3U (0x16e66c) any bit they share opens the wall, in 4U
  (0x2b9f48) and GU (0x181358) bits 0 to 15 open it and 16 to 19 close it, whatever else is shared. GU's masks have 3U's
  bit 11 as bit 18, so GU can hold every monster but one species, not that species alone: `stage3u.wall_words` opens
  such a wall to all monsters.
- (C) Word 1 of a ground group is its kind, GU's is word 2 (`stage3u.ground_words`):

  | 3U | GU | |
  |---|---|---|
  | 0 | 1 | dry |
  | 1 | 0x2000 | the bed of deep water |
  | 2 / 4 | 2 / 4 | the bed / the surface of shallow water (the ground search 0x95a468) |
  | 0x10 | 0x10 | the roof over a flyer (the same) |
  | 0x80 | 0x40 | lava that splashes (0x69cedc; GU 0xc09908) |
  | 0x200 | 0x100 | lava that burns a hunter (0x8f7d68, 0xa39a04) |
  | 0x2000 | 0x1000 | the height of the lava (0x95a468) |
  | 0x4000 | 0x2000 | the floor far below a cliff: nobody stands on it |
- (C) Materials: word 7 bit 20 = cut out by the texture's alpha, bits 8 to 15 the reference, 16 to 19 the depth bias, 24
  to 27 the pass. 4U has the cut-out in bit 24, with the reference in the same place.
- (C) A vertex colour byte x is the factor x / (255 - x) in GU (grey textures filmed at ten levels, within 2 %) and in
  the vertex shaders of 3U and 4U (c / (1.001 - c), in their `.lfx` packages). Pictures of 3U's Wii U version show the
  Volcano's shaded rock lighter, as x / 127.5 (S: three spots, within about a tenth; the reason isn't known). Its maps
  get that shade, 255c / (c + 127.5) (`stage4u2gu.VCOL_3U`). 4U's keep their bytes, as Capcom's own ones in GU do.
- (C) A lit material (`CBMaterialStd`) holds its own light in floats 0 to 2, its diffuse colour in 4 to 6 and its
  transparency in 7. The light on it ends at 1 in 3U and does not in GU, so glow, falls and mist, which are added to the
  picture and lie over each other, burn out white. Capcom made its own constant (the Misty Peaks' `taki2_BM`,
  `sora_BM`): `stage4u2gu.constant_3u`. Water surfaces, which are painted over, stayed lit.
- (C) Such a layer is added to the picture's colours in 3U, to light in GU: over dark ground its strength a (vertex
  alpha x transparency) shows as a ** (1 / 2.2). `stage4u2gu.ADDED_3U` takes it to the power of 2.2. Capcom copied
  vertex alpha and vertex colour as they were on the Misty Peaks: one came out stronger, the other darker.
- (C) A material that scrolls names four texture slots, each with a switch: the picture moves with the first one that
  is on, often not slot 0 (`mrl_anim.parse`).
- (C) The area's screen filter (`..-f`) differs between the consoles: the Wii U's has other fog, a colour correction and
  heat haze (`sdl.from_wiiu`). Its bloom has no threshold: a blur of the whole picture, 0.3 of it, over the picture.
- (C) Where a High or G Rank quest starts: the header's `hfa[5]` = 1 draws an area from the map's second list
  (`0xbeb110`, {u8 weight, u8 file area} closed by 0xff), the entry of weight 5 is the hidden start, which a hunter with
  skill 26 always gets. GU has the same rule and the same shape of table (`0x3ad988`, `0x1753b60` + 12 x stage).
- (C) An area's own effects are schedulers `mNNaXXd_000` of the class uStageEffect (0x6e8b3bd3): list, place, turn
  (radians), scale, colour, and the limits of a random wait before each new start. mSpecialFlag (+0x22c) 3, the
  Volcano's eruption, also shakes the camera and plays request 15 of the area's bank 85 frames after a start (0x2c3f80).
  The wait counts in the frames of the effect files, 60 a second, as GU's schedulers do.
- (C) An effect's elements (EFL) carry two masks, the first words of their time block; a record (PEL +0x48, +0x4c) plays
  the elements its own masks share a bit with. The eruptions' elements have mask 2, so a record with mask 1, right for
  most monster effects, shows nothing. The one record a scheduler posts in GU (`effect\pel\em\em088_00u` key 600) asks
  for all of them: `map3u.POSTED`.
- (C) In GU such an effect belongs in one of the area's five sets (`-a00` .. `-a04`), which play and begin again
  (uScheduler, 0x966164); one that goes on has a set no quest sees the end of (`map3u.FOREVER`). The filter's scheduler
  (`-f`) is of another class: uMhScheduler plays only the section the stage asks for, of 13 it gets from 0x4fe75c, and
  rests at frame 0 in an ordinary area (0x5187f8). What one puts there never starts, at whatever length.
- (C) The 3DS's arcs of the Volcano's files 4 to 7 hold effects no list names; the Wii U's lack them.
- (C) Some scenery is in no map file: 0x6420e0(_, map, file) makes it in code, from the model paths at 0xb00d94. In the
  Flooded Forest rain before the camera (0x160460, `m03d-s00`; files 0 to 5 and 7 to 10, off under some roofs), schools
  of fish (0x15ff48, `m03d-s01`; 2, 3, 4, 6, 8) and macaws (0x160ac4, `m03d-s02`; 2, 3), in the Volcano lightning on the
  horizon (0x16014c, `m05-s00`; 0, 1, 3, 6). For the Sandy Plains it calls two empty functions. Not ported.
- (C) Fish: 0x1e2230 puts five in the water, each drawn from the spot's list for the rank (pointers 0xc4bfdc + 12 x
  spot + 4 x rank), 0x1dfc50 draws anew by the bait. A list is {u32 chance, u32 item, 0 = none} closed by 255. Spots:
  0 = map 1 area 0, 1 = map 1 area 12, 2 = map 2 area 9, 3 and 4 = map 3 areas 0 and 3, 5 = map 4 area 0, 6 = map 5
  area 6, 7 and 8 = map 12 areas 6 and 7.
- (C) A Harvest Tour is a quest whose goal is (2, 1028, 1), the Paw Pass Ticket. Maps 2, 3 and 5 have five each.
- (C) An area's sounds are outside its arc, numbered as the files: the placed ones in `sound/call/map/NN/mNN_aAAd.mse`,
  their bank in `arc/sound/se/map/NN`, the echo presets and footsteps of the map in `arc/sound/se/map/map_NN.arc`. The
  Wii U has more of them than the 3DS; those it replaced are still listed, switched off. The code plays the breakables'
  (0x2d3894, by map, area and breakable) and picks the echo (0xbeb900: the preset of the drawn area number).
- (C) The type of a ground (collision group word 2, low byte) is the number of a footstep bank, `snd_FSnn_<name>` in
  that `map_NN.arc`. GU's (word 1, low byte) are too, with its own numbers: `arc/player/com/fs/NN.arc`. `stage3u.GROUND`
  matches them by name. GU loads five banks an area, by the list `table\snd_fs_aseNN` in the stage's arc (0x4e98ac): a
  type the list lacks sounds like its first one, so a map needs its own list (`map3u.footsteps`), not its host's.

## Event (DLC) quests
- (C) A 3U save (`system`, `user1`, `user2`) is plain and holds no quest file: downloaded quests live in extdata.
- (C) The server copies (github.com/GrenderG/goshawk, `files/3ds/mh3gu_eu/`) use 4U's DLC scheme (download handler
  0x23929c: Blowfish on little-endian words, SHA-1 and size footers), keyed by the DLC server's login answer;
  goshawk's 3U key opens none of them, and Capcom's original key is not published, so they are not usable.
- (C) The game keeps the quests it downloaded in its extdata, decrypted. A 2017 EU extdata backup (`dump/3u/extdata/`:
  card1..3, cardbox, cec, phrase1..3, quest1..4, system) holds all 38 EU event quests (`q_20102..q_20324`,
  `q_61000..q_61009`) in plain `QTDS` form: `questN` = a 0x28-byte header, then slots of 0x2010 bytes (0x2000 of
  the downloaded buffer, then its file name, NUL-padded to 0x10); quest1 holds 20, quest2 8, quest3 none, quest4
  10. Names, lengths and size footers equal the server copies, and their texts have the ROM quests' layout.
- (S) The game changes the quest after its SHA-1 check: no stored copy matches its own SHA-1, and no single
  changed byte explains it, so some fields (more than one byte) are rewritten before saving. Compare with the ROM
  quests' fields before relying on any flag-like field of a DLC quest.
