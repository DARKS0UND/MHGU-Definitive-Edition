# Flooded Forest (MH3U map 3, m03) as a GU stage alias

MH3U's second map, for Crimson Qurupeco's quests. State: 0.1.0, played in game once (2026-12-31), what that showed is
fixed since.

Marks: C = confirmed in code or data, S = strong (a precedent or a second source), G = guess. 3U addresses are the 3DS
version's. How a 3U map is read and built, and what both maps have in common (light, breakables, sounds, footsteps,
echo, map screens, gathering), is in `maps/3u/sandy_plains/notes/sandy-plains.md` and `notes/3u-formats.md`. Here is
what is particular to this map; its settings are in `tools/build_flooded_forest.py` and `package.toml`.

## 1. Host and numbers
- GU stage 13 (the Primal Forest, which stays untouched) -> folder m39.
- 3U's files number the areas otherwise than its map: files 0 1 3 5 6 7 8 9 10 = areas 0 1 4 2 8 7 6 9 10
  (`routes3u.DRAWN`). Files 2 and 4 = areas 3 and 5 are left out (section 2). Every number below is a drawn one.
- Ways: 0 to 1; 1 to 2, 7, 8; 2 to 4; 4 to 6, 7; 7 to 9; 8 to 9; 9 to 10 (two exits side by side); 7 down to 6.
- Hidden area: the upper ledge of 6 with three High / G Rank gathering points, reached by a random start only.
- No hot or cold area.

## 2. Without swimming
GU's hunters cannot swim, so the water one swims in is closed, as Capcom closed the Deserted Island's (GU m06a10):
- Closed areas: 3 and 5, which are all under water, and every way through water: 0 to 6, 6 to 8, and those to 3 and 5.
- The deep water of 0, 1, 4, 6 and 8 is there to look at. It ends where 3U ends it for whoever walks: 3U has a wall of
  its own along the drop, 0x40000491 on the land's side and 0x40000451 on the water's (C). The first becomes Capcom's
  invisible wall (0x2000051, from 1000 below to 8000 above), the second lets everything pass, and the bed is a floor
  nobody stands on at -50 (`stage3u.close_water`). The ledge of 6 has no such wall: there it is the edge its monsters
  stop at (0x40000433).
- The drop from 7 ends in the lake of 6 in 3U. Here it lands on the ledge, where one arrives from 4.
- The plants under water are left out with it, and the Ludroths that start in the lakes of 4 and 8.

A walk over the built collision, from every arrival: each area's ways and gathering points can be reached and nobody
gets into the deep water. The exceptions are the drop (a fall), the hidden ledge and one point of area 10, which
stands inside the walls of a giant tree in 3U too.

## 3. Steps, cliffs and rocks
Found and built as on the Sandy Plains (its section 3):
- steps to climb in the camp, in 1 (one is the way up to 8), in 9 (the way up to 10) and in 10;
- vines in 8, up to its ledge, the way back to 1: A takes hold of them, as of the Deserted Island's; the strips beside
  them hold only who climbs, as in 3U;
- one cliff to jump off, the east side of 7;
- six breakables: one in 2, two in 8, one in 9, two in 10.

## 4. Looks and sound
- The water's surface is a model of its own in 3U (`mNNaXXd-suimen`, named in the area's list of files). Here it is part
  of the area's model, as in Capcom's areas, with 3U's textures and flow. Capcom's own have GU's reflections.
- What 3U shows only to a diver is left out: the plants and the mist of the lake's bed, its dirt, the surface from below
  (camp, 4, 6 and 8; `notes/3u-formats.md`, Maps). In GU they shone through the water of area 6.
- 27 placed effects in the camp (torches, the fire, the falls' spray and mist, falling drops), 1 to 11 in areas 2, 6, 8
  and 9 (falls, spray, mist, waves, drops). Those that 3U starts anew after a random time come in a fixed round of
  sixteen different waits (`map3u.restarts`).
- Themes: battle request 82 (BGM 0x915), jingle 72.
- Whole map: MH3U's picture without areas 3 and 5; the others keep their numbers. The drop 7 -> 6 has GU's dotted arrow.

## 5. The monsters that come here
Rathian, Pink Rathian, Deviljho, Duramboros, Crimson Qurupeco, with 3U's areas, odds, stay times, rounds and beds:

| | stays in | sleeps / eats in |
|---|---|---|
| Rathian, Pink Rathian | 1, 2, 4, 7, 9, 10 | 10 / 4 |
| Deviljho | 1, 2, 4, 7, 9, 10 | 10 / 4 |
| Duramboros | 1, 2, 7, 10 | 10 / 2 |
| Crimson Qurupeco | 2, 4, 7, 9, 10 | 10 / 4 |

- **Plesioth and Gobul cannot come**: all their ways lead through the closed water (C, `em_gmv` and the area lists).
  Great Wroggi and Green Nargacuga could; GU lacks them. Whoever ports one adds it to the quests of
  `monsters/3u/qurupeco/notes/quests.md`.
- Rathian and Pink Rathian walk the round of area 2 from the end they are at, as in 3U (`module/patrol4u.c` NEAR). At
  one stop each in 1, 4 and 7 they do not walk over to look at a spot: GU's table has other scripts under those numbers.
- The walls across areas 1 and 4 (40000c33) hold Gobul alone in 3U, and nobody here (`stage3u.wall_words`): the rounds
  of Deviljho, Rathian, Pink Rathian and Crimson in area 4 and Deviljho's way to 7 lead through them.
- Leaving area 4, Crimson picks one of five areas with equal odds in 3U. GU's record holds four: he does not turn
  straight back to the one he came from, and from elsewhere the last one (10) is out (`routes3u._four`).

## 6. Harvest Tours
MH3U's five, on the boards where GU has a tour of the Marshlands, the closest map, which is also their template:

| MH3U | large monsters | GU |
|---|---|---|
| 01301, village 3* | none | 354, village 3* |
| 01602, village 6* (High) | Great Wroggi, Plesioth: neither can come | 852, village 8* |
| 11104, port 1* | none | 10241, hub 2* |
| 11304, port 3* (High) | Rathian 60 %; Plesioth's 40 % stay empty | 10589, hub 5* |
| 11604, port 6* (G) | Great Wroggi, Gobul: neither can come | 11188, hub G2 |

## 7. Deviations from MH3U
Those of the Sandy Plains (its section 9), and:
- no swimming: areas 3 and 5, the lakes, their plants and fish, Epioth, the lakes' Ludroths; the drop from 7 lands on
  land;
- the breakables' dust and the fixed round of the restarting effects;
- what MH3U makes in code (`notes/3u-formats.md`): the faint rain everywhere but in 8, the macaws of 4, the fish under
  the water of 4, 6 and 8. Capcom's Deserted Island has lost its own such things too, a flag and leaves (S);
- Crimson's choice of areas after area 4, and the Rathians' look at three spots (section 5).

## 8. Open
- The Korean name (수몰된 숲) is not checked against a Korean release.
- HD pack: the new map pictures (`ui\map\m39aNN`) need a grab and an upscale before its next build.
