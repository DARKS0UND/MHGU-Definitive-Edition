# Sandy Plains (MH3U map 2, m02) as a GU stage alias

The first map from MH3U, for Qurupeco's quests. State: 0.1.0, played in game once (2026-12-31), what that showed is
fixed since.

Marks: C = confirmed in code or data, S = strong (a precedent or a second source), G = guess. 3U addresses are the 3DS
version's.

Tools: `tools/stage3u.py` (3U's files and code tables in the shapes the MH4U map tools read), `tools/map3u.py` (builds
the map; also for later 3U maps), `tools/mapui3u.py` (map screens), `tools/routes3u.py` (the monsters' ways),
`tools/quest3u2gu.py` (tours). Only this map's settings are in `tools/build_sandy_plains.py` and `package.toml`.

## 1. Host and numbers
- GU stage 5 (the Dunes) -> folder m38. Both have 12 areas (0 = camp), and the Dunes stay untouched.
- 3U's **files** number the areas otherwise than the map it **draws**; GU's numbers are the drawn ones, as in Capcom's
  own Deserted Island (`routes3u.DRAWN`): files 0 1 2 3 4 5 6 7 8 9 10 11 = areas 0 1 2 3 4 5 8 9 10 7 11 6. Every
  number below is a drawn one.
- Ways: 0 to 1, 7; 1 to 2, 4; 2 to 3, 7; 3 to 4; 4 to 5, 6, 8; 5 to 6, 7, 9; 6 to 7; 7 to 10, 11 (two exits); 8 to 9,
  10; 9 to 10; 10 down to 11. From the exit lists in 3U's code (`stage3u.exits`): its reader gives all 29 exits of the
  Misty Peaks as Capcom's conversion has them (C).
- Area 6 has a high ledge with three High / G Rank gathering points and no way up: a hidden area, reached by a random
  start only, as area 11 of GU's Dunes.
- Hot: 8, 9, 10 (the area records' +0x2c). 3U has no night version of any map, on neither console (C): no night here.

## 2. Looks
- Models and light come from the 3DS files (the Wii U has the same meshes, big-endian), textures and effects from the
  Wii U, 2 or 4 times larger (its blocks move over without loss; mist and light shafts are not compressed there at
  all). Cube maps are the 3DS's. Of the light, the area's screen filter (`..-f`) is the Wii U's: other fog, a colour
  correction, and heat haze in the hot areas, which the 3DS lacks (`sdl.from_wiiu`; every other scheduler of the three
  maps is the same on both, C).
- The water of 6 and 7 is a model of its own in 3U (`..d_suimen`). Here it is part of the area's model, as in Capcom's
  areas.
- 3U draws its ground unlit, from textures and vertex colours. Capcom's Misty Peaks do the same in GU with the shader
  functions `FConstantColor` / `FConstantOutputLite`: so do we, no light of ours touches the ground. The same goes for
  what stands on it, but for a few models 3U lights: only those are in the light group of GU's stage
  (`map3u.light_group`), whose light blackened the far side of the others. The others cast no shadow either: it would
  fall on that far side too, and 3U draws them in the same passes as the ground. GU has two switches for it, the
  meshes' passes and the object's `mDrawMode`, which go together in Capcom's maps (`map3u.DRAW_MODE`).
- Vertex colours carry all of 3U's shade, and the two games read the same byte otherwise: 3U as x / 127.5, GU's stage
  shader as x / (255 - x) (C: grey textures filmed in GU at ten levels, within 2 %). Copied, a shade of 64 came out at
  a third of its texture's brightness, not half, and the Volcano's rock nearly black. `stage4u2gu.VCOL_3U` converts
  them.
- 3U lays a blur of the whole picture over it, 0.3 of it (0.25 in three areas), with no threshold: its glow over dark
  ground, too. GU's bloom adds about three times as much for the same colour, so it gets a third (`map3u.filter_3u`).
  The ground and the rock of the Volcano's areas 7, 8 and 10, filmed from where the maintainer's pictures of MH3U were
  taken, come within 10 of 255 (C).
- What 3U adds to the picture (falls, glow, mist) is unlit here and has its strength converted: GU adds it to light and
  the layers would run together to white (`notes/3u-formats.md`, Maps).
- Monsters and hunters are lit by 3U's lights with the strengths Capcom gave them on the 18 areas of 3U it converted
  (`map3u.filter_3u`, on the Misty Peaks' m04a01 filter). GU's second light shines from opposite the first, 3U's from
  anywhere, so both can add up. Where they come to more than 2.0, both are dimmed alike: past it GU's bloom burnt
  hunters (area 9, 2.9) and Crimson Qurupeco's wings white. 2.0 is the most a hunter's side gets in 191 of GU's 192
  areas, and a monster's in 117 of the 120 areas with two such lights (C; the others have a spot light on monsters).
- A shadow leaves 0.3 of the ground's colour (on dark ground it looks black): 3U's own value, and the one Capcom kept
  on the Misty Peaks.
- Which surface casts and takes shadows, and the drifting or fading scenery: by the rules of the Misty Peaks and the
  Deserted Island. Every moving piece keeps its own loop length (five schedulers a map area, `area_sets`).
- Insects (3, 5) and the four sand falls (11) are data: GU's class `uFestActorModel` posts the effects of a
  `ProofEffectList`, which Capcom used once (m27d/a01). Dust on the ground takes 3U's own colour of the area.

## 3. Collision and breakables
3U's collision has no marks for the steps hunters climb and the cliffs they jump off; GU needs them.
`stage3u.mark_edges` finds both by shape:
- A step is a wall 60 to 400 high between two floors: Capcom's choice in 138 of the 186 places on the two maps both
  games have. Here in areas 7 and 10.
- A cliff to jump off is a low lip with nothing behind it, above an exit that lies deeper: 55 of Capcom's 64. Here the
  drop from 10 to 11.

The slope of 10 has two floors, one for hunters and one for monsters (word 0 of the group says who falls through), and
lies behind an invisible wall for hunters, in 3U as here.

The walls and floors of the breakables are parts of their own, which GU takes away with the rock
(`stage3u.split_parts`).

Nine rocks and pillars in GU's own system (`table\stage\kowareObjData`): 3U's shapes, strength and falling motion.
Areas 1 (k01), 4 (k01 to k03), 7 (k03) and 8 (k01 to k04).
- Area 7 uses slot 3: GU's code keeps 1 and 2 of area 7 for the Dunes' caving floor (0x512b20, 0x513260).
- `hold_kobj_areas`: 3U starts with them whole, GU's quest start (command 0) would break them.

## 4. Sound
Each area has 3U's own ambience and the map its jingle and battle theme (requests 71 and 81), at the level measured on
six themes both games have. The theme (BGM 0x914) plays for monsters without one of their own, as in 3U.

The sounds placed in the areas are the Wii U's, which has more of them than the 3DS and better waves: the wind at the
camp, water in area 3, the falls and the stream of 6 and 7, falling sand in 6, 9, 10 and 11. Areas 1, 2, 4, 5 and 8
have none in 3U either. The nine breakables play the sound 3U gives each (`stage3u.BREAK_SOUND`), from the area's own
bank, as GU does (0x4ef334): with the Dunes' numbers those of areas 1, 4 and 8 would be silent. Levels are measured on
the Misty Peaks, which both games have (`tools/snd3u2gu.py`).

Footsteps: every ground has the sound of its name in 3U (sand, cracked soil, wet sand, planks ..; GU has no cracked
soil: rock). Each area loads those of its own grounds: with the Dunes' list, some ground in ten of the twelve areas
sounded like another one.

Echo: both games give an area the reverb preset of its number. Ours are GU's own from the Misty Peaks, matched by how
wet 3U's is: the caves (5, 6, 7 and 11) and the camp's zone echo, the open areas hardly do.

## 5. Map screens
Drawn in GU's way (`tools/mapui3u.py`, `tools/mapstyle.py`), as Capcom drew MH3U's Misty Peaks for GU (DEVIATION:
MH3U's have thin grey ways, darker colours and smaller numbers):
- Whole map: MH3U's own picture from the Wii U at 0.8 (256 x 256, GU's size: the corner map cuts it by its own pixels,
  so a larger picture shows the wrong part). Areas a quarter brighter except the sand, dotted ways in the areas'
  colours, GU's numbers next to MH3U's places. The corners of the ways are in `package.toml` (`ways`); the drop
  10 -> 11 and the climb 11 -> 10 are two one-way lines, as in MH3U. No way runs behind an area, a number or the camp's
  icon (the tool stops at one): 1 - 2 goes round the icon, which MH3U has on it.
- One area: MH3U has no such picture. It is the ground that can be walked, in the whole map's colours, with GU's arrows,
  numbers and camp icons. A way one cannot come back by (0 -> 7) has GU's dotted arrow.

## 6. Gathering and fishing
- 3U has one set of points per rank, GU one for all with a list per rank. The points and pick counts are High Rank's
  (they differ from Low Rank's at two points), the lists each rank's own.
- Items GU lacks: Bughopper -> Stinkhopper, Airweed -> Antidote Herb, Pelagicite Ore -> Bealite Ore, Bathycite Ore ->
  Fucium Ore, Bone -> Mystery Bone, Golden Bone -> Auristone Piece. Killer Beetle, Cactus Flower and the Hrd / Hvy
  Armor Spheres only have another name in GU.
- Fishing in area 7. GU looks the fish up by map in `quest\fishData`, and an alias would read the Dunes' rows, which
  have none for area 7. `module/fish3u.c` (hook 0x3b52dc) answers from section FI3U: 3U's lists by rank and bait
  (0xc4bff4). GU has no Whetfish or Tuna Bait. Its Palicoes' golden-fish catch (bait 4), which 3U has not, gives the
  golden ones of the spot in GU's own proportion.

## 7. The monsters that come here
Diablos, Volvidon, both Deviljho, Great Jaggi, both Qurupeco. They take 3U's areas, stay times and odds, sleeping and
eating spots with the facing, walking rounds, and ways out of each area:

| | sleeps / eats in | leaves by |
|---|---|---|
| Diablos | 11 / 9 | digs where it stands |
| Volvidon | 7 / 9 | walks |
| Deviljho, Savage | 7 / 8 | walks; digs on the way from 4 to 7 and 7 to 3 |
| Great Jaggi | 5 / 5 | walks; limping, through the holes in the rock (2, 3 -> 4, 4 <-> 5, 9 -> 5) |
| Qurupeco, Crimson | 7 / 7 | flies |

- A round can be chosen by the area a monster came from and by chance (Volvidon, Great Jaggi) or walked backwards half
  the time (Diablos): section PT4U, `module/patrol4u.c chosen()`.
- The build stops when a visitor would have no way out of an area (`map3u.check_moves`).
- GU's Diablos and Great Jaggi draw from a short list of attacks when the target stands in a tight place, which GU
  knows by the host's number (7, 10 and a ledge of 5 on the Dunes). 3U has no such rule, so there is no such place on
  its maps (`module/stage_alias.c stage_tight_c`).
- Great Jaggi is MH4U's. His MH4U table has no case for this map, so it got those of his MH3U table: the rounds, and the
  bed and the meal in area 5 (`build_em093_arc.py MAPS_3U`). He enters without an entrance, as in MH3U.

## 8. Harvest Tours
MH3U's five, on the boards where GU has a tour of the Dunes, which is also their template (stat rows, money):

| MH3U | large monsters | GU |
|---|---|---|
| 01201, village 2* | none | 240, village 2* |
| 01601, village 6* (High) | Diablos 40 %, Great Jaggi 60 % | 754, village 7* |
| 11103, port 1* | none | 10133, hub 1* |
| 11303, port 3* (High) | Volvidon | 10454, hub 4* |
| 11603, port 6* (G) | Volvidon | 11186, hub G1 |

50 minutes, 3U's texts, supplies (no Torch: GU has no dark areas), rewards and small monsters. The Paw Pass Ticket comes
after two minutes in 3U and is in the box from the start here, as in GU's own tours.

## 9. Deviations from MH3U
- GU's sun (in the areas where 3U shows one, not on 3U's spots of the sky). GU's bloom, at 3U's strength.
- One set of lights where GU has three; the light 3U ties to the camera is part of the others. Fog type 1 read as linear
  (S).
- Breakables: GU's dust (larger, at 3U's place); two joined shapes are one capsule; they do not tremble before they fall
  as in 3U.
- Placed sounds: two of each at once, as in GU (3U: mostly one, a few up to eight). The echo has GU's values.
- The camera's collision plane is Capcom's of m04a00 in every area.
- The area pictures are drawn by the build (section 5).
- Pick counts at two gathering points in Low Rank; the item substitutes and the fish above.
- A hungry Deviljho goes after small monsters by GU's rule. Both Deviljho look around with GU's odds; Great Jaggi sets
  off with his MH4U motion.
- A digging monster goes down where it stands and does not show the way under the sand to the end of 3U's route (S).

## 10. Open
- `m02-ana`, an animated hole in 3U's `m02.arc`: what loads it is not traced, so it is not shipped.
- No balloon.
- HD pack: the new map pictures (`ui\map\m38aNN`) need a grab and an upscale before its next build.
