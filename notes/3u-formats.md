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
  the two games: a copied number gives another reaction.
- (C) The status file (EMS) and the species row in 3U's code (table `0xc1c008`, [em][variant]) are 4U's etd and emd in
  an older form; `tune()` and `base()` in `tools/emdata3u.py` write GU's dttune and dtbase from them. 3U reads the file
  as `status()` does (`0x29c744`, equal on all 85 files) and uses it through `0x84d3d0`; GU's twin is `0x71078`.
  - Times are frames at 30 a second in 3U, 60 in GU: ailments, rage, traps. Stamina amounts and base HP stay the same.
  - 3U has one sight angle and a row of its own for flash bombs; GU has four angles in each sight row (`0xc3144`): sight
    across and up, flash across and up. An angle of 0 is a monster that is never blinded (Crimson Qurupeco).
  - Limp and capture limits: Low, High, G in 3U; Low, High, High, G, G in GU.
  - Not in 3U, so a choice for each port: the kinsect extract of each part, blast (GU set new numbers in place of
    slime's), the mounting data, the collision spheres' height (0 in 3U), GU's flag bits.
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
- (C) Textures: format 11 = BC1, 12 = BC3 (the 3DS's ETC1 / ETC1A4 numbers), no mip offset table, GX2-tiled.
  `tools/tex.py` untiles them and `wiiu_to_gu` moves the BC blocks to GU's layout unchanged (83 textures of em001,
  em003, em012 and em051; their shared mips match the 3DS ones).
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
