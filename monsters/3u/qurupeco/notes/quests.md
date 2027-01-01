# Qurupeco's quests and the monsters in them (MH3U)

Qurupeco only calls monsters that are already in his quest (`call.md`). This is every MH3U quest with either Qurupeco,
the other monsters it brings, and which of those GU lacks, so that a later port can be added to these quests.

**Decision (maintainer, 2026-12-30):** only the two Qurupeco are ported now. A monster GU lacks is left out of the
quest, without a stand-in, until its own port exists.

Sources, all (C): the 365 quest files of the game and the 38 event quests (loader 0x15bc4c), the small monsters
(`quest/btl`, 0x3cb888), and the lists of extra monsters, which are in the code (0xc27900). 3U addresses are the EUR
3DS code's. "(mod)" = not in GU, ported by this mod (`IDs.md`); no mark = GU's own.

## Missing in GU: what a later port adds
### Large monsters
Only two are missing from his quests, both on the Flooded Forest:

| Monster | 3U em | 3U quest | GU quest | Chance | From | 3U stat rows | Size | Start area | Start position |
|---|---|---|---|---|---|---|---|---|---|
| Great Wroggi | 45 | 11306 | 10455 | 30 % | HR 3 | 40 / 61 / 34 | 100 | 2 | 4612, 110, 4308 |
| Green Nargacuga | 60 | 11612 | 11189 | 10 % | HR 7 | 51 / 89 / 82 | 100 | 7 | -1245.4, -2.5, -1404.3 |

When one of them is ported:
1. In its own `allocations.toml` entry, add the GU quest to `guest_in` and write a `[[monster.guest_add]]` for it: the
   first free intruder slot, `weight` = the chance, `area` and `pos` = the start above. Qurupeco's quest file stays
   as shipped (`module/quest.c`, `port_guest_add`). Examples: Tigerstripe Zamtrios in 11370, Red Khezu in 11368.
   The areas he may call it to are in the quest's data already, for that very slot (section CA3U, `call.md`).
2. Take `record` from a GU quest of the same star where a monster of its kind intrudes: 3U's stat rows are rows of 3U's
   table (0xc384a0), not of GU's.
3. Add its row to the monsters Qurupeco can call, `s_large` in `module/em094_song.c` (`s_small` for a small one): 3U's
   number, its two action numbers from the last table here, its GU ID. He plays its own roar.
4. Give it 3U's ways on the map, or it stands in its start area and never comes: on a ported map a `[port_routes]` entry
   in the map's `package.toml` (Pink Rathian's in `maps/3u/flooded_forest`), on GU's own maps a row in `PORTS` of
   `tools/routes3u.py` (Great Jaggi's, a port of 4U's that Qurupeco calls on the Deserted Island). The AI table of a
   port of 4U's knows nothing of a map of 3U's: it strolls there at random until its table has the cases of its 3U one
   (`routes3u.map_case`; `MAPS_3U` in Great Jaggi's arc builder, `VOLCANO_3U` in Stygian Zinogre's). The group 1 scripts
   those cases call need a look as well: 4U's may walk to the bed and the meal by a route of each of 4U's maps, and
   without MH3U's walk there (`WALKS_3U`) the monster turns to its food and stays where it is.
5. Update this file: take its line out of this table and its "not in GU" mark out of the quest tables.

`port_guest_add` refuses a quest that has no other extra monster. Both quests keep two others, so it works for both.

### Small monsters
They live in these quests (number of placements, and their areas as MH3U's files number them; the game's map has other
numbers, `tools/routes3u.py` DRAWN). A later port of one adds it to each of them:

| Monster | 3U quests |
|---|---|
| Fish | 01303: 4 (area 7, 12); 01605: 6 (area 2, 4); 01614: 6 (area 7, 12); 11105: 1 (area 12); 11306: 6 (area 2, 4, 6); 11612: 6 (area 2, 4, 6); 11640: 4 (area 7, 12); 20202: 4 (area 7, 12); 01906: 6 (area 7, 12); 11309: 2 (area 7) |
| Epioth | 01303: 2 (area 7); 01605: 2 (area 8); 01614: 2 (area 12); 11105: 2 (area 7); 11306: 2 (area 8); 11612: 2 (area 8); 01906: 2 (area 12); 11309: 2 (area 12); 11616: 2 (area 12) |
| Wroggi | 01605: 2 (area 7); 11306: 1 (area 7); 11612: 1 (area 7); 11732: 3 (area 2, 3) |
| Giggi | 01303: 2 (area 11); 11105: 2 (area 11); 11616: 2 (area 11) |

"Fish" are the schools in the water, not a monster to hunt. Of the four, Qurupeco can only call Wroggi. The quest
builder (`tools/build_em094_quest.py`, `esl`) goes by GU's monster names and leaves these out: a port of one adds its
name and ID to `ems` there, and builds these quests again.

## Quests to hunt him
"Extra monster" is the one he calls: the game picks one from the list when the quest starts, among those the hunter
rank allows. In a village quest "HR" is the village's progress instead (0x62b724 reads +0xb9f2 of the player for quests
1000 to 10999).

| 3U quest | Name | Rank | Map | Hunt | Extra monster |
|---|---|---|---|---|---|
| 01302 | Playing with Fire | village 3 Low | Sandy Plains | Qurupeco | Great Jaggi (mod) 100 %, from HR 2 |
| 01303 | Trapping a Trickster | village 3 Low | Deserted Island | Qurupeco | Great Jaggi (mod) 60 %, from HR 2; Rathian 40 %, from HR 4 |
| 01605 | Bye-Bye, Bloom | village 6 High | Flooded Forest | Crimson Qurupeco | Deviljho 70 %, from HR 6; Duramboros 30 %, from HR 8 |
| 01614 | Siren's Song | village 6 High | Deserted Island | 5 Qurupeco | Deviljho 50 %, from HR 6; Rathian 50 %, from HR 6 |
| 11105 | Playing with Fire | port 1 Low | Deserted Island | Qurupeco | Rathian 70 %, from HR 1; Arzuros 30 %, from HR 1 |
| 11305 | Noisy Neighbor | port 3 High | Misty Peaks | Qurupeco | Rathian 40 %, from HR 3; Arzuros 30 %, from HR 3; Nargacuga 30 %, from HR 5 |
| 11306 | Bye-Bye, Bloom | port 3 High | Flooded Forest | Crimson Qurupeco | Deviljho 40 %, from HR 3; Pink Rathian (mod) 30 %, from HR 3; **Great Wroggi (not in GU)** 30 %, from HR 3 |
| 11611 | Playing with Fire | port 6 G | Sandy Plains | Qurupeco | Deviljho 100 %, from HR 6 |
| 11612 | Bye-Bye, Bloom | port 6 G | Flooded Forest | Crimson Qurupeco | Duramboros 60 %, from HR 6; Pink Rathian (mod) 30 %, from HR 6; **Green Nargacuga (not in GU)** 10 %, from HR 7 |
| 11640 | [Advanced] Qurupeco Chorus | port 6 G | Deserted Island | 3 Qurupeco | Deviljho 65 %, from HR 6; Zinogre 30 %, from HR 7; Savage Deviljho 5 %, from HR 8 |
| 11732 | [Advanced] Crimson Crisis | port 7 G | Volcano | 3 Crimson Qurupeco | Stygian Zinogre (mod) 100 %, from HR 7 |
| 20315 | An Ominous Cry | event 7 G | Sandy Plains | Qurupeco | Savage Deviljho 100 %, from HR 6 |
| 20202 | Gathering of Songbirds | event 3 | Deserted Island | 2 Crimson Qurupeco + 2 Qurupeco | none |
| 11805 | Qurupeco Two-step | port 8 G | Land Arena | Qurupeco + Crimson Qurupeco | none |

- 01303 is a capture quest. 01614 ends with a Paw Pass Ticket: up to 5 Qurupeco, one after the other (S).
- 20202 and 11805 have no extra monster, and neither Qurupeco can call the other: no large call in these two.
- 11805 is a normal quest on the Land Arena, with the hunter's own gear: it is ported.
- Left out: event 61006 (Crimson Qurupeco and Pink Rathian, Land Arena), an arena challenge: the only file here with
  the five fixed equipment sets filled in.

## Quests he intrudes in
Here he is one of the possible intruders, and he can call the quest's own monster. "Comes" is the chance that there is
an intruder at all (header byte +0x21f), "Intruder" the share of each.

| 3U quest | Name | Rank | Map | Hunt | Intruder | Comes |
|---|---|---|---|---|---|---|
| 01906 | Azure Attack | village 9 High | Deserted Island | Azure Rathalos (mod) | Deviljho 50 %, from HR 6; Qurupeco 50 %, from HR 6 | 50 % |
| 11309 | Reel in a Rathian | port 3 High | Deserted Island | Rathian | Deviljho 70 %, from HR 3; Qurupeco 30 %, from HR 3 | 50 % |
| 11616 | The Cherry Blossom Queen | port 6 G | Deserted Island | Pink Rathian (mod) | Zinogre 60 %, from HR 7; Qurupeco 40 %, from HR 6 | 80 % |

Everyone else in these three is in GU or in the mod.

## How the extra monster works
- (C) Six bytes of the quest header, +0x21f..+0x224: chance of an intruder, chance of the next one (S), 1, how many at
  most (S), the number of the list, and 1 when the extra monster is Qurupeco's. A normal intruder is drawn once when the
  quest starts, and comes after 2 minutes. That last byte is set on exactly 12
  quests of the 403: the 12 where he is the only large monster (the game tests that itself, 0x62f5e0).
- (C) For those, 0x62b724 picks one monster of the list by weight at the quest start, among those whose minimum hunter
  rank the host has. 0x631014 creates it as type 3: loaded, but waiting and inactive.
- (S) Only his call brings it in (`call.md`): the other code that wakes waiting monsters is other monsters' own calls
  and the stages' scripted scenes.
- (C) A list is 30-byte records, closed by a 0: em, stats (+2..+12), start point (+14), type (+16), weight (+20),
  minimum hunter rank (+28). Start points: 0xc38348, per monster and map, 56 bytes each: area (+9), kind (+12),
  position (+16). The positions are zero in the exe: a static constructor writes them at startup (`tools/quest3u.py`
  `code()` runs the constructors, `start_point()` reads a point).

## Monsters he can call
(C) His own two lists (0xc50348, 0xc5038a) and the action (category 1) that calls each: normal, and 1.5 times faster
when he is nearly dead or at quest rank 2 and up. Most are in none of his quests, so in GU he only needs those of the
tables above. A later port of another one is added here only if one of his quests holds it. There is also a call for
Lagiacrus (33 / 35), but he is not in the list, so it is never picked.

| Monster | 3U em | In GU | Actions | In his quests |
|---|---|---|---|---|
| Rathian | 1 | yes | 13 / 26 | 01303, 01614, 11105, 11305, 11309 |
| Rathalos | 2 | yes | 14 / 27 | - |
| Great Jaggi | 12 | mod | 8 / 25 | 01302, 01303 |
| Barroth | 8 | yes | 15 / 28 | - |
| Royal Ludroth | 16 | yes | 16 / 29 | - |
| Diablos | 6 | yes | 17 / 30 | - |
| Deviljho | 7 | yes | 34 / 36 | 01605, 01614, 11306, 11611, 11640, 01906, 11309 |
| Pink Rathian | 62 | mod | 39 / 65 | 11306, 11612, 11616 |
| Azure Rathalos | 64 | mod | 40 / 66 | 01906 |
| Gigginox | 4 | **no** | 41 / 67 | - |
| Baleful Gigginox | 52 | **no** | 42 / 68 | - |
| Barioth | 5 | yes | 43 / 69 | - |
| Sand Barioth | 53 | **no** | 44 / 70 | - |
| Black Diablos | 58 | mod | 45 / 71 | - |
| Jade Barroth | 54 | **no** | 46 / 72 | - |
| Uragaan | 9 | yes | 47 / 73 | - |
| Steel Uragaan | 55 | **no** | 48 / 74 | - |
| Purple Ludroth | 56 | **no** | 49 / 75 | - |
| Agnaktor | 19 | yes | 50 / 76 | - |
| Glacial Agnaktor | 57 | **no** | 51 / 77 | - |
| Nargacuga | 59 | yes | 54 / 80 | 11305 |
| Green Nargacuga | 60 | **no** | 55 / 81 | 11612 |
| Zinogre | 41 | yes | 56 / 82 | 11640, 11616 |
| Nibelsnarf | 47 | yes | 57 / 83 | - |
| Duramboros | 46 | yes | 58 / 84 | 01605, 11612 |
| Great Baggi | 14 | **no** | 59 / 85 | - |
| Great Wroggi | 45 | **no** | 60 / 86 | 11306 |
| Arzuros | 42 | yes | 61 / 87 | 11105, 11305 |
| Lagombi | 43 | yes | 62 / 88 | - |
| Volvidon | 44 | yes | 63 / 89 | - |
| Savage Deviljho | 71 | yes | 104 / 105 | 11640, 20315 |
| Stygian Zinogre | 72 | mod | 106 / 107 | 11732 |

| Small monster | 3U em | In GU | Action |
|---|---|---|---|
| Jaggi | 10 | yes | 7 |
| Melynx | 31 | yes | 23 |
| Ludroth | 17 | yes | 31 |
| Rhenoplos | 29 | yes | 32, 103 |
| Jaggia | 11 | yes | 91 |
| Baggi | 13 | **no** | 92 |
| Uroktor | 21 | yes | 93 |
| Delex | 22 | mod | 94 |
| Bullfango | 76 | yes | 95 |
| Wroggi | 48 | **no** | 96 |

## In GU
Built by `tools/build_em094_quest.py` (rules: the repo's `tools/quest3u2gu.py`). A quest keeps its star and its rank
class (High stays High, G stays G), and moves only when GU opens the map later: the Deserted Island is there from
village 3, village 8 for High Rank, hub 2, hub 5 for High Rank and G2. Village 6 is Low Rank in GU, so 01605 is one star
higher. The maps this mod adds open with the quests on them.

| 3U quest | GU quest | Board | Map | Stats like GU's |
|---|---|---|---|---|
| 01303 | 352 | village 3 | Deserted Island | 333 (Kut-Ku); Great Jaggi 327, Rathian 334 |
| 01302 | 353 | village 3 | Sandy Plains | 333; Great Jaggi 327 |
| 01614 | 851 | village 8 | Deserted Island | 936; Deviljho 622, Rathian 801 |
| 01906 | 952 | village 9 | Deserted Island | Azure Rathalos 936; Deviljho 622, Qurupeco 921 |
| 11105 | 10240 | hub 2 | Deserted Island | 10222; Rathian 10201, Arzuros 10217 |
| 11305 | 10453 | hub 4 | Misty Peaks | 10409; Rathian and Nargacuga 10403, Arzuros 10430 |
| 11309 | 10587 | hub 5 | Deserted Island | Rathian 10532; Deviljho 10524, Qurupeco 10507 |
| 20202 | 10588 | hub 5 | Deserted Island | 10542, at 40 % size |
| 11611 | 11184 | hub G1 | Sandy Plains | 11107; Deviljho 11107 |
| 11640 | 11182 | hub G2 | Deserted Island | 11232; Deviljho 11210, Zinogre 11203, Savage Deviljho 11307 |
| 11616 | 11183 | hub G2 | Deserted Island | Pink Rathian 11235; Zinogre and Qurupeco 11203 |
| 20315 | 11185 | hub G2 | Sandy Plains | 11235; Savage Deviljho 11307 |
| 11805 | 11187 | hub G3 | GU's Arena | 11348 (one of two targets), both |
| 01605 | 755 | village 7 | Flooded Forest | 709; Deviljho 622, Duramboros 701 |
| 11306 | 10455 | hub 4 | Flooded Forest | 10415; Deviljho 10415, Pink Rathian 10403 |
| 11612 | 11189 | hub G1 | Flooded Forest | 11107; Duramboros and Pink Rathian 11117 |
| 11732 | 11190 | hub G2 | Volcano | 11232; Stygian Zinogre 11203 |

- **Stats.** (C) A 3U quest names rows of one table of multipliers (0xc384a0, HP in %), and each of his one-target hunts
  has the usual rows of its star (village 3: 12 / 5 / 3, port 1: 20 / 15 / 14, port 3: 37 / 52 / 34, port 6: 53 / 87 /
  82). GU has the same table with its own rows per star (em_nando_tbl), so he takes those of the GU hunt named above:
  the same place in the game, not the same number.
- **20202 is two waves of two** (0x6309a8: the last byte of a monster's row is its wave), a Crimson and a normal one
  each, all at 40 % size. GU's hunt-a-thon form (questData +0x10 = 5) does the same.
- **11805** has the goal (C) of every 3U hunt of several monsters that are there at once (0x40001, 108 quests), here one
  for each of the two: GU's two-target form (questData +0x1D = 1, as its 11306).
- **01614** is GU's "until the time is up, or a Paw Pass Ticket" form, 11640 its "n one after the other".
- **Who holds back the called monster:** GU's intruder slots, with a first minute of 255 (`call.md`).
- **Start.** (C) Every monster starts at its 3U start point. GU's ground has the same height there within 14 units;
  only in the Misty Peaks' area 8 GU has a mound, 89 high, and the monster stands on it. The start point also has a
  kind, which picks his rounds (AI op 0x63): GU's quest files have no place for it, so his class sets it (`em094.c`
  `spawn_setup`).
- **Supply boxes** are 3U's. In High Rank it gives slots 0 to 7 (the maps) at the start and the rest later, at a time it
  draws; 01614 gives the ticket after 2 Qurupeco (`quest/support/supp%03d.supp`, number at the header's `hfa` + 2, kind
  at + 4). GU has the same three ways.
- **Rewards** are 3U's two rows with their chances. The entry 3U always gives (chance 0) needs a chance in GU, whose
  draw finds it with a roll of 0 (0x38211c): its own when 3U lists it twice, else 1 % of the likeliest one's.
- **"Other monsters"** on the quest's page does not exist in 3U: as GU does, one grazer and one hunter of the quest.
- **The village quests open late.** By the mod's own rule (`tools/quest_gates.py`) a village quest waits until every GU
  monster in it has been met: 353 for Great Maccao only, so it is the first of his quests a new save can play; 352 for
  Great Maccao and Rathian (so village 4), 755 for Deviljho and Duramboros, 851 for Deviljho and Rathian, 952 for
  Rathalos and Deviljho.

Differences from 3U:
- In G Rank 3U gives nothing at the start, not even the maps. No GU box starts empty: the maps are there.
- Torches (GU has no dark areas), and two reward items GU has nothing like (Bathycite Ore, the event's own ticket) are
  left out; their chance goes to the likeliest item of the row. Bone Husk S and L are GU's Bone Husk, Cactus Flower its
  Gloamgrass Root.
- 11805's Land Arena (3U map 8) is not in GU, whose Arena (stage 9) is another building: MH3U's two start points lie
  under its stands. The two start where Rathalos and Rathian do in GU's own quest 639. GU's monsters there have no
  records for that map in their area files, so he needs none.
- 3U's rank or progress for each extra monster is only kept in the hub, for the ones that need more than the quest's own
  star (Nargacuga in 10453, Savage Deviljho in 11182). GU's village quests have no such gate.
- 3U's two Ludroth of the island's areas 7 and 8 have no place: GU's island does not have these areas. Nor do those
  that start in the closed lakes of the Flooded Forest.
- 10455 and 11189 keep the chance of the monster GU lacks empty, as the MH4U ports do: there Crimson has nobody to call
  in 30 % and 10 % of the hunts, until its port takes the free slot.

## Open
- MH3U's Moga Woods is a free hunt, not a quest file: whether he calls there from another list is not looked at.
