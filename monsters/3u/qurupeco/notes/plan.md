# Qurupeco and Crimson Qurupeco (MH3U): port plan and study

The first MH3U port. Two packages, `qurupeco` (3U em003) and `crimson_qurupeco` (3U em051), on one class, released
together, with their maps `maps/3u/sandy_plains` and `maps/3u/flooded_forest` (maintainer, 2026-12-30). Every line is
marked (C) confirmed, (S) strong or (G) guess; 3U addresses are the EUR 3DS code's (`dump/3u/3ds/mh3u.asm`).

## Reserved IDs
Next free values on 2026-12-30. They go into `allocations.toml` with the class skeleton (step 1): an entry without its
class stops `module/build.py`.

| | Qurupeco | Crimson Qurupeco |
|---|---|---|
| em_id | 0x5e (GU compares no em 94: `tools/xref.py gu em 94`, C) | 0x15e, variant 1: one class runs both, as in 3U |
| registry_index | 177 | 178 |
| file_ids | 0x111c0..0x111ff | 0x11200..0x1123f |
| name_entry | 284 | 285 |
| ui_icon | 229 | 230 |
| notes_entry | 152 | 153 |
| save | "lease" | "lease" |

The registry and file pools of `[pools]` grow with the entries (registry_index past 176).

## The 3U side
- (C) Both run on `uEm003`, a direct child of `uEnemy` (object size 0x1fb0, `uEnemy` 0x1e70). There is no `uEm051`: the
  class compares em number 0x33 in 0x69a364, 0x69aa58, 0x69d43c and 0x6a0c88.
- (C) Class table 0xb643e0 (`uEnemy`'s 0xb67878), 84 slots, 28 overridden. 4U's slot numbers do not carry over: slot
  44 (0x69c580) only resets fields here, 4U dispatches the actions there.
- (S) Class code about 0x6921b4..0x6a1200. A switch of up to 108 cases at 0x69aa58 and one of 39 at 0x69b368 are the
  attack and movement handlers.
- (C) The class code points to no table that starts like a list of monster IDs. (G) The monster he calls is picked
  from quest or stage data, or by code outside the class: open, the first study item.
- (C) AI (EMC): version 0x20110601, 13 groups. 87 of em003's 99 scripts parse exactly with GU's instruction length
  table (main 0x1732c8c), 246 of 246 for 4U's Rathian: a few 3U instructions have another length.

## Assets
- (C) The 3DS and Wii U models are the same mesh: 45 bones, 6,476 triangles, all 2,764 vertex positions common (the
  Wii U one is cut into triangle lists). The model comes from the 3DS file, whose vertex formats (0xF606F017,
  0x01B36016) `tools/mod4u2gu.py` reads.
- (C) Textures come from the Wii U: body and normal map 1024x1024 (3DS 512x512), effect textures twice as wide and high.
- (C) Sounds: `arc/sound/se/em/em003/snd_em003.arc` and `snd_em051.arc` hold MADP waves, one SREQ and one or two SNDB,
  4U's types; the Wii U arcs are four times larger.

## Quests
(C) The quest files that name one of them (the objective's monster is the em ID after the words 0x00080900 0x00020000):

| 3U quest | target | map |
|---|---|---|
| 01302 | Qurupeco | Sandy Plains |
| 01303 | Qurupeco (capture) | open |
| 01605 | Crimson Qurupeco | Flooded Forest |
| 01614 | several, Qurupeco among them | Deserted Island |
| 11105 | Qurupeco | Deserted Island |
| 11305 | Qurupeco | Misty Peaks |
| 11306, 11612 | Crimson Qurupeco | Flooded Forest |
| 11611 | Qurupeco | Sandy Plains |
| 11640 | several, Qurupeco among them | open |
| 11732 | several, Crimson Qurupeco among them | open |
| 11805 | (S) an arena quest: not ported | |

Maps are read from the quest texts; the map field is not decoded yet. The 38 event quests are still to be checked.
GU has the Deserted Island (map 6) and the Misty Peaks (map 4), not the Sandy Plains or the Flooded Forest.
