# Qurupeco's actions in 3U

Every action of 3U's class `uEm003` (3DS addresses; both Qurupeco run it), for the C port. (C) read in code, (S) strong,
(G) guess. What an attack looks like is (S), from its motion and effects.

## Checked on the Wii U (C)
The Wii U class (method table 0x100371c0, code 0x2398818..0x23a66ac) has the same methods in the same slots, the same
constants and the same 32 reaction tables. The two values only one side shows are the same test or product written in
another way (0.4..0.75, x 0.005 and / 200).

## Units (C)
3U moves a monster by speed x dt x 0.5 (0x82cee4, 0x82b268), 4U and GU by speed x dt (4U 0x91150c, 0x955478; dt in 1/60
s). 3U's timers count 30 per second, motion frames 60 in every game. So for GU:

| 3U | GU |
|---|---|
| timer (W+0x28) | x 2 |
| speed (W+0x260) | x 0.5 |
| acceleration (W+0x270) | x 0.25 |
| speed from a curve (0x83c6e0, curve x motion speed x 2.0) | the curve without the 2.0 (GU 0xc10cc) |
| motion frame | as it is |

## Rank (C)
[0xc1bff8]+0x4044, set by 0x5c547c from a byte of the quest (file struct +0xf7, `quest3u.parse` field `class`: village
Low 0, hub Low 1, village High 2, hub High 3, G 4): 0 and 1 Low, 2 High, 3 G. GU's 0x3a8d68 answers 1, 3 and 5.
- High and G: songs 1/7.. and 1/9.. play at 1.2 (timer x 0.8333), and his calls become their fast twins (slot 51).
- G: the spits, the flint strikes and lunges (7/2 9 10 11 13 14 17 20 21 23..26 34) play at 1.2.

## Dispatcher
Slot 50 (0x69c29c), by category W+0xdf and number W+0xe0 (C):

| Category | Handler | What |
|---|---|---|
| 0 | 0x82a6b8 | waits (every monster's) |
| 1 | 0x69aa58 | stands: songs, calls, eating, sleep |
| 2 | 0x6a4964 | walks and turns on the ground |
| 3 | 0x69f47c | moves in the air, area moves |
| 4 | 0x69a364 | take-off, landing, falls |
| 7 | 0x69b368 | attacks |
| 10 | 0x69b844 | reactions, see Reactions below |
| 11 | 0x8326dc | death, tables 0xc4fef8, 5: 0xc4ff10, 15: 0xc4ff48, 26: 0xc4ff60, 28: 0xc4ff78 |
| 12 | 0x69ef64 | number 0 only |
| 13 | 0x6a0194, 0x6a0758 | the scene of his first hunt; not ported, as with the other ports' story scenes |

An action ends in one of three ways: on the ground (0x82d1cc), in the air (0x82b7dc), landed (0x858b6c).

## Category 1
| Number | Handler | What |
|---|---|---|
| 0 1 2 3 5 | in the switch | motions 5, 0x12, 0x7c, 0xdd (no restart), 0x14 |
| 4, 24 | 0x6a14c0 | eats: motion 0x13 for 300 ticks, 4: bites at frames 96 and 264 (0x1663e0), then 1/5 (24: 1/98) |
| 6 | 0x6a162c | sleeps: motion 0x17, 0x18 for 1800 ticks while healing (0x83c79c, half his health), 0x19. On a ledge (slot 76's question 4, 0x6a1780) a hunter in his area (0x83bc80) within 3000 wakes him, nowhere else |
| 7 23 31 32 91..96 103 | 0x6a18b8 | song: motion 200 for 150 ticks (300 when singing long), then 1/21 (motion 201) |
| 8 13..17 25..30 33..36 39..90 104..107 | 0x6a19e4 | call of one monster: motion 200, at frame 68 motion 202 for the rest of 110 ticks (220 long) / motion speed, then 1/22 (motion 0xdc, the call itself: notes/call.md). Second argument 1: at 1.5 |
| 9 19 20 38 101 102 | 0x6a1bb8 | flint song: this+0x1e78 = 0..5, motion 203 for 210 ticks (315 long), then 1/18 (motion 0xcc) |
| 10 11 12 | 0x6a1ce8 | motions 0xe6, 0xe7, 0xe8 |
| 37, 100 | 0x6a1dac | motion 0x11 until its end or 65535 ticks (100: 20) |
| 97 98 99 | in the switch | 1 / 5 / 3-like with W+0x7eb or W+0x958 set: motions 0x12, 0x14, 1 |

"Long" (0x69ec38): 0x69e750 or one of 1/9 19 20 38, with the action's parameter W+0xe1 at 1. The scripts of his calls
(g1 s2, s8, s10, s53) set it with op 0x60: 1 once his beak is broken (question 7 below), else 0, so a broken beak gives
more time to stop him: 5.7 s instead of 3.3 for a fast call, 8.8 instead of 5.8 for a flint song (measured in GU, High
Rank). The flint series counts its lunges in the same byte. GU has both, the op (0x84dd4) and the byte (rec+0x5ccb), and
sends it to the other players with every action (0xcb330, 0xcc154).

## Category 2
| Number | Handler | What |
|---|---|---|
| 0, 8, 10, 13 | 0x6a0858 | walks to the target: motion 6, turns by 0x40; stops 300 short (8, 13: at it; 10: at it, at most 700). 13 sets W+0x7eb |
| 3, 9, 11 | 0x6a0958 | the same with motion 7 |
| 1, 14 | in the switch | turn sequence 0xb0b268 (14 sets W+0x7eb) |
| 2, 12, 15 | in the switch | turn sequence 0xb0b2a8 (15 sets W+0x7eb) |
| 4, 5 | 0x69bbf4 | leaps back into the air: motion 0xd6 on the ground, 0xd7 in the air with speed curve 0xc50178, then 0x1b slowing by 0.5; 5 stays in the air, 4 hovers twice and lands (0xd8, 0xd9). In G Rank at 1.2 |
| 6 | 0x6a0a50 | walks with motion 0xd0, 0xd4 / 0xd5 blended in by how hard he turns (0x836c04), turns by 0x100, stops with 0xda |
| 7 | 0x6a0c88 | leaps back and turns: motion 0xcf, speed -15.5 x motion speed x 2 along his facing until frame 78, turns 0x4000 over frames 60..84 and again over 84..96; then motion 0xdb, drops an item at frame 32 (0x829620, kind 100) (S), then 0x6b |
| 16 | in the switch | runs at the target (motion 8) and brakes (9), without an attack |

## Category 3
From 0x69f47c:

| Number | Handler | What |
|---|---|---|
| 0 | 0x69ecd4 | takes off and goes on: motion 0x2a on the ground, 0x44 rising with speed y from curve 0xc4fba0 (kept over his rest height by 0x839514), 0x1b turning by 0x100, then 3/2 |
| 1 | 0x69ee3c | takes off: 0x2a, 0x44, ends landed (0x858b6c, the hover state) |
| 2, 15, 16 | 0x69ef64 | flies his route (0x8509a0, 0x850a50, motion 0x1b) until 0x83369c says he is there, then comes down: 0x1b, 0x2e in the air, 0x41 on the ground. 15 sets W+0x7eb, 16 also the sleep flag. Also 12/0 |
| 3 | 0x69f118 | flies to the target: motion 0x1b, speed 30, acceleration 0.5, at most 60, turns by 0x80 |
| 4 | in the switch | hovers: motion 0x1f, leans into the turn (0x836c04) |
| 5, 9 | 0x69f22c | flies to a point by sequence 0xb0b328 (0x847134), kept over his rest height. 5 ends in think 3/11 at the point. 9 ends in 3/10 in the area he wants (W+0xaec) and starts again elsewhere; with W+0x381 at 1 and 0x8565d8 true it breaks off into 3/8 once the point is within sqrt(0x4b742401) = 4000 units (0x585f30 = squared distance, S) |
| 6, 13 | 0x69f8a8 | rises out of sight: motion 0x1b with speed y from curve 0xc50078, after two rounds 0x84d790 / 0x84d7e4; ends landed (hover) at the area's height (0x64325c) - 1000, at least 2000 over the ground; 13: 1600 over the target |
| 7 | in the switch | hovers and turns to the target by 0x200: motion 0x1b |
| 8 | 0x69fa60 | dive to the target: 0x2d; 0x3d with the target 500 x size higher, turning by 0x100 until frame 30, then speed 5, acceleration 3, at most 70, turns by 0x80; 200 short of it 0x2d braking by 3.2, from frame 30 by 6.8; 0x1b once at his rest height |
| 10 | in the switch | motion 0x2d, with W+0x7eb |
| 11 | in the switch | motion 0x1f for 60 ticks, then thinks again |
| 12 | 0x69feac | flies on after an area move: motion 0x3d, from frame 70 speed 5, acceleration 3, at most 90, then thinks again (3/11) |
| 14 | 0x6a0038 | goes to the target's height: 95 % of the difference per tick, at most 60, until within 50 or 100 ticks; ends landed (hover) |
| 17..21 | | 7, 3, 12, 1, 13 again with W+0x7eb and the sleep flag set (0x843c20) |

## Category 4
| Number | Handler | What |
|---|---|---|
| 0, 3, 10, 13 | in the switch | motions 0x2a, 0x1b (stands up in the air), 0x2b, 0x1c |
| 1, 14 | 0x6a0ec0 | motion 0x2e in the air, then 0x41 on the ground |
| 2, 15 | 0x6a0f8c | motion 0x1b; from frame 30 speed y +5 and acceleration y -0.2 (x motion speed x 2) until frame 76; ends landed |
| 4, 6 | in the switch | sequences 0xb0b2e8, 0xb0b354 |
| 5, 12 | 0x6a10e8 | flies at the target: motion 0x1b, stops 200 (12: 500) short, speed 40, acceleration 1, at most 70 |
| 7 | 0x6a120c | motion 0x21, then 0x42 in the air with speed z from curve 0xc50138 |
| 8, 9, 11 | 0x6a1348 | backs away in the air: motion 0x1b; 8: speed z -20, acceleration 0.3, 22 ticks; 9, 11: -22, 0.15, 30 ticks; 8 and 11 go on with 4/1 |

## Category 7
Attack = `attackEx(slot, record)` (0x844a38) with the record of his attack data.

| Number | Handler | What |
|---|---|---|
| 0 | in the switch | motion 0x2f, attack 1 |
| 1 | 0x6a1e80 | tail fan: motion 0x32, attack 3, speed by curve 0xc50320, turns -0x7333 over frames 18..56. **Crimson, not exhausted:** motion 0xee, attacks 0xe and 0xf, 0x11 at frame 54, turns shots away (0x8462a4, 2 ticks) in frames 40..70 |
| 2, 17 | 0x6a228c | spits in the air: motion 0xdf, shells at frames 126, 130, 134 from joint 4 (0, -20, 30); pitch 0x271c 0x271c 0x238e (17: 0x11c7 0xe39 0xc17), yaw 0xe38f 0xf1c8 0 |
| 3 4 5 6 18 22 | 0x6a24c0 | runs at the target: motion 8, attack 4 (slot 0, 3); stop distance +300, -250, -100 (at most 800), -1600, -500, +300; 5 falls on his neck (motion 0x40, attack off at frame 120), 6 goes on with 4/7, 18 with a category 7 action, the others brake (motion 9) |
| 7 | 0x6a2850 | motion 0xde, attacks 6, 7, 8 one after the other, turns by 0x60 until frame 20 |
| 8 | 0x6a29b4 | body attack in the air: motion 0x36, attack 5, speed 12 (nearer than 500: distance x 0.06, nearer than 300: 0), turns by 0x40 until frame 60 |
| 9 23 24 27 28 | 0x6a2b14 | strikes his flints: motion 0xeb (24, 23: 0xce; 28: 0xe9) with effect 008 at frames 24, 36, 88; turns by 0x600 over frames 76..104; then 3, 2 or 1 lunges: 7/13, 7/25 or 7/29 |
| 13 14 25 26 29 30 | 0x6a3484 | flint lunge: motion 0xe0 (14, 26, 30: 0xe2 first, then 0xe0), speed curve 0xc501a0 x a factor by distance (0x844004(4, 0.8, 300)); at frame 24 the blast (0x63ce98 kind 0, Crimson 1) at (0, 80, 230), 29 and 30 attack 0xc instead; ends at frame 32 into the next lunge, or 7/15, 7/38 or 2/4 |
| 19 31 32 33 | 0x6a38dc | strikes in place: motion 0xe3; at frame 46 the blast at (25, 120, 175), 31 and 33 attack 0xb instead; 32 and 33 turn by 0x300 until frame 30 |
| 10 11 16 | 0x6a2f38 | motion 0xd1, then 0xd3 in the air with speed curve 0xc50150; at frame 16 shells from (0, 38, 150) to (0, 38, 500); 10 lands (motion 0xd2), 11 stays in the air, 16 goes on with 4/8 |
| 12 | 0x6a330c | flying attack: motion 0x38, attack 2, vertical curve 0xc500c8 (kept in -100..0), speed curve 0xc500f0, turns by 0x100 until frame 50 |
| 15 | in the switch | last blast of the lunges: effect 007 and sound at (0, 80, 230) (0x69c158), motion 0xe1 |
| 20 21 34 | 0x6a3a64 | spits on the ground: motion 0xe4 (34: 0xed), shells at frames 100, 108, 118 from joint 4; pitch as 2 (20) or 17 (21), 34: 0xfc73 0xf8e5 0xf556 with shell kind 0x23 instead of 7 |
| 35 | 0x6a3d30 | **Crimson's flash:** motion 0xea, once more when both his wings are broken (0x8559a4), then 0xec: light at frame 38 at (0, 290, 210), blinds within 2000 at frame 54 (0x5c8c5c), attack 0xd at frame 95 |
| 36, 37 | 0x6a4058 | climbs to 250..300 (motions 0x2a, 0x44, 0x1b), flies to 600 from the target, spits three times in the air (pitch 0x3555 0x31c7 0x2fa5), hovers for three wing beats |
| 38 | in the switch | motion 0xe1 |

Each spit, lunge and flight attack costs 12 stamina (0x8345f8(-12)).

## Songs
W+0xde holds the flint song that runs: 1/9 -> 1, 1/19 -> 2, 1/20 -> 3, 1/38 -> 4, 1/101 -> 5, 1/102 -> 6. Every action
start clears it (slot 52 0x69dc80, all C):
- **Finished** (1/18 starts): 0x846928(this, area, kind) works on every living monster in his area, himself too.
- **Broken off by a flinch of the throat** (part 5): slot 63 answers 1 for it while he sings, so 0x84f2c0 starts 10/93
  (0x854134: 0x58 + part, on the ground) in place of an ordinary flinch. The hunters in his area get the song instead
  (0x893224); of songs 5 and 6 the monsters of other species fall asleep.

| Song | Monsters | Hunters, when broken off |
|---|---|---|
| 1 | + 3 % of their full health (0x8394a8) | + 50 health |
| 2 | W+0xa30 = 2700 ticks: cut, impact and shot hitzones 15 lower, at least 0 (0x983be0, 0x983ec0), and no hit counts as a deep one (0x9840c0); his tail pattern is lit by the same timer | defence + 20 for 5400 ticks (0x8d5694) |
| 3 | + 600 rage points to all but himself (0x8457ec = GU 0xbcc04) | attack up for 5400 ticks (0x8d5044) |
| 4 | large ones: + 100 stamina, or 900 ticks off their exhaustion | stamina does not drop for 5400 ticks |
| 5 | all fall asleep, 150..450 ticks (0x82ce50, 0x84cbd8) | - |
| 6 | the same, but not his own species | - |

Songs 5 and 6 also put the hunters (0x893224 kind 4 -> 0x8cd520, 240..540 ticks) and their companions (0x65c668 kind 11)
to sleep when finished, and start a timer of 3600 ticks (this+0x1ea0, AI query 11). Both monsters' tables have them, in
one script: g1 s79.

## What the class hooks do
| 3U slot | Function | What (C) |
|---|---|---|
| 37 | 0x69c5f8 | loads one of his own effect files; 0x11..0x14 0x16 (Crimson also 0x21 0x22) with flag 2 |
| 38 | 0x69c410 | sounds that go with an effect: files 8 and 0x15 -> 25, 7 -> 28, 0x12 0x13 0x14 0x16 0x27 -> (7, file) |
| 39 | 0x69ccd8 | effects placed by code: 4 scaled by his size; 7 only while not exhausted (Crimson: only in actions 0x13 and 0x20), with sound 28; 0x10 shows the notes of the song that runs (0xb0b380[this+0x1e78]); Crimson's 0x21 becomes 0x22 on water, 0x26 needs lava; 0x81 and 0x82 are Crimson's |
| 45, 46 | 0x69a92c, 0x69e9ec | load and free his effect files: 16, Crimson 23 |
| 47 | 0x69c580 | clears his own fields |
| 48 | 0x69bf34 | spawn: joint callbacks (the sway), a short fade-in when he comes later than the quest's start, the drool of his exhaustion at joint 4 |
| 49 | 0x69c064 | per frame: counts down this+0x1e8c, +0x1e9c, +0x1ea0; at the end of motion 205 starts the next without a blend |
| 51 | 0x69c9fc | changes the action asked for: nearly dead (0x82c4c8, at or below the HP share he limps from) or High Rank and up: calls 8 13..17 33 34 39..64 104 106 become their fast twins (25..30 35 36 65..90 105 107); nearly dead: walks 2/0 8 10 become 2/3 9 11. Any call sets this+0x1e9c = 900 |
| 52 | 0x69dc80 | action start: which monster a call is for (this+0x1e84, small ones +0x1e88), the songs above, 2/6 and 1/22 keep him in the area (W+0x3ac at least 2700 / 900), 3/9 sets W+0xf6. At his death every monster still waiting for his call comes to his area, when [0xc3b978]+0x191 is 1 (meaning not read) |
| 53 | 0x69cfd8 | per frame: smoke of rage at the head (common effect 0x084 at joint 3, scale 0.8), the effects of his motions, dust and shakes at landings (0x82adcc 0.65, 0x82cd88) |
| 55 | 0x69d584 | colours, looks.md |
| 58 | 0x69e9a0 | first action when he comes into a running quest: from 5000 up, action 12/0 (0x834610) |
| 59 | 0x69cf88 | area change: forgets the call, this+0x1e8c = 1350 |
| 63 | 0x69e928 | does a flinch of this part break off what he does: 1 for part 5 while a flint song or motion 202 runs |
| 64 | 0x69e72c | 1 on the ground |
| 67 | 0x69ea2c | where to go: notes/areas.md |
| 76 | 0x69d6c0 | AI queries, below |
| 79 | 0x69d43c | the conditions of his motions' sounds: 6 no call runs, 7 a large one, 8 a small one; in motions 200 and 202 also 9 the called monster's voice is not loaded, 10 it is and the song is long, 11 it is and the song is not. 53 (Qurupeco) and 54 (Crimson) are in 3U's shared part (0x84d8e0) |

## AI queries
Instruction `6f 00 q` asks slot 76 (all C):

| q | 1 when |
|---|---|
| 0 | a large monster can be called: its number (notes/call.md) |
| 1 | a small one can: its number |
| 2 | the monster he called is here |
| 3 | he has walked to his singing place (2/6) |
| 4 | on the ground, on the ledge of map 1 area 3 or map 12 area 9 (the ground's level, W+0x142 & 0x7f, is 1) |
| 5 | he may call: this+0x1e8c has run out, one can come, and his health is between 40 and 75 % or at most 30 % (Crimson 50 and 90 %, 40 %) |
| 6 | 1 above 85 % health, 2 below 30 % (Crimson, or High Rank and up: 95 %, 45 %) |
| 7 | his beak is broken: 3 breaks of part 6 (W+0x8e8) |
| 8 | the kind of his start point (W+0x10, also AI op 0x63) is 2 or 3; his are 0 and 1 |
| 9 | bit 0x80 of W+0x140 is set, the ground he stands on (S); no script of his asks |
| 10, 11 | the timers this+0x1e9c, +0x1ea0 have run out |

Question 12 is ours: his spit still works on the hunter he is after (3U's own op `4b` 0x0c).

## Reactions
0x69b844 has tables for 33 numbers, 0x8326dc for death; every other number of category 10 ends the action. The player is
3U 0x8326e0 = 4U 0x9197c0 = GU 0xa134c, the table format 4U's (monsters/4u/delex/tools/react_delex.py).

Both games choose a reaction by the same list of kinds, 3U 0x84f2c0 on W+0x8ac and GU 0x9a828 on rec+0x3ae, but start
other numbers (all C unless marked):

| Kind | 3U number | GU number | Qurupeco (motions of 3U) |
|---|---|---|---|
| 3 flinch, ordinary | 23 + part; in the air 35 | 7; 8, 9 | parts 0 1 2 7: 101; 3, 4 legs: falls, 102 104 106 or 103 105 107; 5 throat: falls longer; 6 beak: 100; air: falls, 112 113 105 107 |
| 3, strong (3U slot 63, GU 143) | 88 + part | 20; 21, 22 | throat only (93): 205, his song breaks off |
| 4 | 122, held 185 | 29, held 99 | 116, then 24 while it lasts (123 -> 30, 186 -> 100) |
| 5 | 124, held 187 | 31, held 101 | 115 |
| 7 | 126, 127 by side; held 188 | 32; held 102 | falls on that side |
| 4, 5, 7 in the air | 132 | 37 | the air fall |
| 8 | 120 | 27 | 101 |
| 9 | 159, 160; held 183 | 68, 69; held 97 | 25 124 |
| 10 | 168; in the air 169 | 82; 83 | 108; the air fall |
| 11 | 175 | 89 | 117 14 |
| 12, and getting out | 182, 184 | 96, 98 | 127; 68 27 46 65, flying out |
| 13 | 191 | 110 | 108 115 |
| what follows 5, 7 and 13 (S) | 141, 142, 193 | 42, 43, 112 | 131 124; 124 |
| 1, death (category 11) | default; in the air 5; held 15 | 0; 1; 7 | 125; 112 113 114; 130 |
| 6, captured (category 11, S) | 26; held 28 | 16; 18 | 116 24; 130 |

GU's part numbers sit in rec+0x3b2, so his tables of the ordinary flinch are picked by the part inside number 7.

**What changes in the tables** (C, 13 monsters both games have): blend and start frame become floats; the wait of op 3
doubles (30 to 60 per second); a launch {velocity, acceleration} becomes a / 4 and v / 2 - a / 4 (GU adds the
acceleration before it moves), as Capcom's own Great Jaggi shows (38, -5 to 20.25, -1.25); all else stays.

**Numbers only GU has** (mounting and topples), after GU's Yian Kut-Ku (C: `0xd5263c`, tables `0x17a2b30..`), whose
motions of list 3 are mostly the same animations as Qurupeco's list 1. 3xx = list 3, which `tools/mount_em094.py` makes:

| GU | Table |
|---|---|
| 148 | a fall after hits from jumps: 102, 4 s, 104, 106 |
| 150 | the same out of the air |
| 155, 157 | the hunter gets on: 329, he goes down; out of the air 112 and 113 |
| 187, 188 | lies there 3 s (105); gets up without a hunter (107) |
| 161, 162 | gets up with the hunter on his back: camera shot 4, 325; in the air shot 2, 323, he sinks, 324 |
| 171, 173 | has thrown the hunter off: 328, and turns round |
| 167 | the hunter wins: 102, 10 s, 104, 106, 124 |
| 169, 197 | back on his feet: 124 |
| 189, 190 | 1 s, 100 |

## Shells
Four of 3U's shared shell classes, each with a kind number (all C, read and run; records from `arc/shell/shell.arc`,
`shell\<class>\shl_hitdata` and `shl_hitsize`). A shell moves like a monster, speed x dt x 0.5. The time window of a
record is in 1/60 s, as in GU (0x985eb4 counts it with the frame time).

| Shell | Posted by | Record | What |
|---|---|---|---|
| spit | 0x63e724, class 5 kind 7 | 5/7: power 40, sphere 90 | from joint 4, speed 70 along the angles of the action plus his own |
| falling spit | the same, kind 0x23 | 5/0x23: the same | speed 70, and 2.0 down per 1/30 s |
| splash | the spit, 0x63e4ac, class 1 kind 0xe | 1/0xe: frames 4..28, power 20, sphere 205 | where a spit lands; same hit group as the spit, so it never hits twice |
| flint blast | 0x63ce98, class 10 kind 0, Crimson 1 | 10/0: frames 4..14, power 50, sphere 190; 10/1: capsule 260 | a point in front of him, given by the action |
| wind | 0x63e180, class 3 kind 7 | 3/7: frames 0..10, power 0, capsule 500 | from 150 to 500 ahead x his size, 38 up; blows hunters away |

- **Spit, start** (0x9d1ce8): own effect 003 follows it (both kinds) and quivers by keys of its own (0xc9d2e8), sound
  0x1a. It hits for as long as it flies, 36 ticks, then it is gone without a trace, its effect too (0x9d19c4 kills it
  at once: its glob is a model and would hang in the air). A wall in its way ends it.
- **Spit, on a hunter** (0x9047d4): 30 off each of the five resistances for 120 s, the splash 10.
- **Spit, end** (0x9c9a58): on a hunter effect 001, on a wall 001 and the splash, on the ground 000 and the splash; on
  water 005; Crimson on lava 025. Sound 0x1b.

## In GU
`module/em094*.c`; the comment of each function names its 3U one. His class overrides these slots (S, matched by what
calls them):

| 3U | 48 | 49 | 50 | 51 | 52 | 58 | 59 | 63 | 64 | 76 | 79 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GU | 118 | 119 | 125 | 127 | 129 | 137 | 138 | 143 | 145 | 133 | 282 |

- **Songs** use GU's functions for each effect: health 0x2a4804, attack 0x301e90, defence 0x301f2c, stamina 0x2a70d0,
  sleep as a hit gives it (0x2f3eac), rage 0xbcc04. Song 2 has none: `quru_tough_row_c` takes the 15 off the hitzone
  row GU reads (0xbab74).
  GU's companions are the Palicoes: any sleep in their gauge ([this+0x3328]+0x660) lays them down (0x112b610).
- **The spit's state on a hunter** is still in GU, both strengths (hunter +0x3244 the 30, +0x3242 the 10, 0x2f38f8),
  with its icon. GU's hits only give the weaker one, so his shells set them.
- **Left to GU's engine:** the breath of his rage and the drool of his exhaustion (0xa4274), broken part effects, dust.
- **Flash bombs** use the angle of his status file: Crimson's is 0, he is never blinded.
- **Start point's kind** (AI op 0x63): 3U's table names it per point, a GU quest has no place for it. `spawn_setup` sets
  1 in the areas whose point has it.
- **His swollen throat** has a sphere of its own (body record 1: part 5, radius 105). It is there only while the throat
  shows at least half red: bit 0x8000 of W+0x8b6 (0x69d584) = GU rec+0x3b4.
- **Jaggis he called** do not run from him (3U 0x5c13f8 asks 0x69d558, Crimson's do): `quru_calm`, in GU's rule for a
  pack with a leader (0x65548). The quests mark the Jaggis that wait for his call with a 1 (3U 0xc5038a); Great Jaggi's
  own have a 0.
- **His first pant** (1/37) clears the bit that asks for it (3U 0x84e1b4 = GU 0xc2660).
- **Flying out** (3/9): 3U's W+0xf6 = 1 is GU's this+0x73f2, which nothing in GU reads.
- **Mounting** is newer than 3U. In GU it is a set that belongs together: motions, a camera list, a grip, the shaking by
  motion and frame, a script and reactions. Both Qurupeco have Yian Kut-Ku's, made to fit them (`tools/mount_em094.py`):
  - Ridden, he runs Kut-Ku's script (group 13): his own tail swipe, once and 1.3 times as fast, with the camera close on
    the hunter (1/111, shot 0), and the rampage that shakes them (1/110, motion 326, shot 5).
  - Motions 323..326, 328 and 329 are Kut-Ku's, carried over joint by joint. The 17 reactions that Capcom keyed for both
    birds give the turn between each pair of joints and the size (0.567); the feet are put where Kut-Ku's are, and each
    motion starts and ends in Qurupeco's own stand or lying pose.
  - The hunter sits behind his crest and has their hands in it. GU keeps a rider at one place of one joint (dttune
    +0xcc, read in every frame: C, `0x2f6a34`). Kut-Ku's place, over the chest, is in Qurupeco's neck, and no other
    stays behind the crest: it lies on his back when he stands and rises off it when he bows. So `seat()`
    (`module/em094_fx.c`) moves it in every frame: the hands stay at a place of his chest joint, and the body lies
    towards a place of his waist joint. While the crest stands up in the rampage, the legs hang off his back.
    A Prowler sits at the same place, as on most of GU's monsters (C: 72 of 93 seats; 10 to 15 higher on the others).
  - The camera list is Kut-Ku's too, as far away in the world as around him (x 0.72, his scale in GU; Qurupeco's is 1),
    so the hunter is as large. GU puts a shot where the monster stands, turned as he faced when it began, times his
    scale (C: `0x1e1dc`), and runs it as fast as his motion, two ticks ahead of it (C: `0x1df60`).
  - The swipe's shot is a close one. It is mirrored, as his swipe is, and it follows the hunter: Qurupeco first winds up
    48 degrees the other way and then turns to 244, Kut-Ku turns evenly to 156, and Qurupeco's back goes up and down
    three times as far. It is also turned 70 degrees round the hunter and raised: from Kut-Ku's side his long neck
    swings through the picture and hides them. Drawn from the models at every frame, 84 % of the hunter is free on
    average and never less than 68 % (Kut-Ku's own shot: 83 %, and his wing hides them for 14 of the 121 frames).
  - A hit from a jump counts on his head, neck, trunk, wings, thighs and the root of his tail, as on GU's own monsters,
    not on shins, feet and the tail's end (`NOT_MOUNTED`; C: a mount in the game on both).
- A Kinsect gets Yian Kut-Ku's extracts from the same parts, and blastblight works on him as on GU's other monsters
  from 3U.
- **Only Crimson roars** (C): attack record 16, the one that makes hunters cover their ears, is his alone, in 1/0, 3/10
  and 3/13. Qurupeco's same three actions have none, in 3U too.

Differences from 3U:
- Songs 5 and 6 put a Palico to sleep for GU's own 11 s (0x1157814). Cha-Cha and Kayamba slept 8 to 18 s.
- On a monster toughened by song 2 a hit that lands on a soft part still stops the blade for a moment (3U 0x9840c0).
- Crimson's open tail fan turns away shots (GU counts volumes with flag 0x8000 for that, slot 198). In 3U the same
  sphere (0x9843bc) stops blades too.
- The wind of his leap back starts 38 over the floor he stands on. 3U's starts at height 38 of the map, where its
  floors are.
- 3/4 (hovers, leaning into his turns) and 1/103 (Rhenoplos' call, but nobody comes) are not there: no script of either
  monster starts them.
- He leaves an area in the middle of a fight one action later than in 3U: GU asks between two actions.
