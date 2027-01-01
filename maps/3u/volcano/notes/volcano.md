# Volcano (MH3U map 5, m05) as a GU stage alias

MH3U's third map here, for Crimson Qurupeco's quest 11190. GU has a Volcano too, the one of the older games. Both
are called Volcano (the maintainer's choice, 2027-01-01): the quest card's picture and the map tell them apart. State:
0.1.0, played in game twice (2026-12-31, 2027-01-01), what the first showed is fixed since.

Marks: C = confirmed in code or data, S = strong (a precedent or a second source), G = guess. 3U addresses are the 3DS
version's. How a 3U map is read and built, and what these maps have in common (light, breakables, sounds, footsteps,
echo, map screens, gathering), is in `maps/3u/sandy_plains/notes/sandy-plains.md` and `notes/3u-formats.md`. Here is
what is particular to this map; its settings are in `tools/build_volcano.py` and `package.toml`.

## 1. Host and numbers
- GU stage 12 (the Volcanic Hollow, which stays untouched) -> folder m40.
- 3U's files number the areas otherwise than its map: files 0 to 10 = areas 0 2 1 3 5 6 4 7 8 10 9 (`routes3u.DRAWN`).
  Every number below is a drawn one.
- Ways: 0 to 1, 2; 1 to 2, 3; 2 to 4; 3 to 4, 5; 4 to 7; 5 to 6, 7, 8; 6 to 7; 7 to 8; 8 to 9; 9 to 10; 10 down to 5.
- Heat: 5, 6, 7 hot; 8, 9, 10 very hot (C, the stage records' +0x2c).
- Hidden area: a ledge far below 9 (y -6100) with three High / G Rank gathering points, reached by a random start only.
  One leaves it over its edge and lands in 8.

## 2. Lava
- 3U says in the kind of a ground (word 1 of its collision group) what lava does, GU too, with other numbers
  (`stage3u.LAVA`): ground a monster splashes on in 3, 4, 5, 7, 8 and 10, ground that burns a hunter in 5, 7, 8 and 10.
- GU's own Volcanic Hollow has bursts out of the ground in areas 2, 8 and 9 (`table\stage\geyserPointData`, read for
  stage 12 only, 0x4fddec). MH3U has none: the three lists are empty here.
- The roofs of 7 and 10 (kind 0x10) keep a flyer under them, in both games.

## 3. Steps, cliffs and rocks
Found and built as on the Sandy Plains (its section 3):
- a stair of two steps to climb in 3, on the way to 5;
- two cliffs to jump off: the west side of 10 (down to 5) and the hidden ledge of 9 (down to 8);
- three breakables: one in 1, two in 5.

## 4. Looks and sound
- The pool of area 4 is a model of its own in 3U, part of the area's here. One fishes in it (3U's list, spot 6).
- The light of 5 to 10 is strong and red, dimmed by the rule of every 3U map (`map3u.BODY_LIGHT`): on hunters the most
  in 7, to 0.55, on monsters in 8, to 0.66. In 9 it comes from below, from the lava (C, its direction in the area's
  filter).
- Placed effects: in the camp a glow, ash, haze and the summit's eruption, two in 3, in 9 the haze, three small
  eruptions and the great one, in 10 three small and a great one. The great ones are columns up to 42,000 wide, which GU
  cannot draw as MH3U does (`notes/3u-formats.md`, strips). Those that 3U starts anew after a random time come in a
  fixed round of sixteen different waits (`map3u.restarts`).
- The ore only this map has (3U's look 18, `m05i-t-kouseki4`) stands at one spot of 10 and on the hidden ledge, in the
  slot of GU's hive, which no point here uses.
- Themes: battle request 84 (BGM 0x916), jingle 74.
- Whole map: MH3U's picture. The drop 10 -> 5 has GU's dotted arrow.

## 5. The monsters that come here
Deviljho, Uragaan, Volvidon, Stygian Zinogre and Crimson Qurupeco, with 3U's areas, odds, stay times, rounds and beds:

| | stays in | sleeps / eats in |
|---|---|---|
| Deviljho | 1, 2, 3, 4, 5, 7 | 5 / 3 |
| Uragaan | 4, 5, 6, 7 | 6 / 4 |
| Volvidon | 3, 4, 5, 6, 7, 8 | 5 / 4 |
| Stygian Zinogre | 5, 6, 7, 8 | 8 / 8 |
| Crimson Qurupeco | 1, 2, 3, 4, 6, 8 | 3 / 3 |

- Stygian Zinogre's rounds turn to the next stop and look around with 3U's scripts 23 and 43. GU has others under those
  numbers; here they are 86 and 87, which his MH4U rounds have for the same two things (`routes3u.INSTEAD`).
- Stygian Zinogre is MH4U's. His MH4U table has other rounds for GU's Volcano and none in its area 5, so to his AI this
  map is 241 (`ai_stage_maps`), with the case of his MH3U table: the rounds, and the bed and the meal in area 8
  (`build_em057_01_arc.py VOLCANO_3U`). Coming into an area he does nothing special, as in MH3U.
- A hungry Deviljho or Stygian Zinogre goes after small monsters first in 3U too (the latter in area 5); here GU's own
  hunger does that.
- GU's area files have no record of map 12 for Rathian, whose files the builder starts from: Deviljho's are taken.

## 6. Harvest Tours
MH3U's five, on the boards where GU has a tour of its own Volcano, which is also their template:

| MH3U | large monsters | GU |
|---|---|---|
| 01501, village 5* | none | 451, village 4* |
| 01801, village 8* (High) | Deviljho 50 %, Uragaan 50 % | 853, village 8* |
| 11201, port 2* | none | 10351, hub 3* |
| 11402, port 4* (High) | Volvidon 70 %, Uragaan 30 % | 10590, hub 5* |
| 11701, port 7* (G) | Uragaan 80 %, Volvidon 20 %, 80 % that one comes | 11191, hub G2 |

## 7. Deviations from MH3U
Those of the Sandy Plains (its section 9), and:
- the great eruption of 9 has neither its rumble nor its shake of the camera (3U: 85 frames after each start, 0x2c3f80;
  GU's effects reach the sounds of hunters, of monsters and the common ones, 0x4f0088, not the area's), and two of its
  spark trails narrow again while they fade, where 3U's go on widening (they pass GU's limit by growing);
- the fixed round of the restarting effects;
- the lightning on the horizon of 0, 2, 3 and 4, which MH3U makes in code (`notes/3u-formats.md`);
- one placed sound of 3 names a wave neither version of MH3U has: left out;
- Wroggis: GU has none, their places in the quests stay empty.

## 8. Open
- HD pack: the new map pictures (`ui\map\m40aNN`) need a grab and an upscale before its next build.
