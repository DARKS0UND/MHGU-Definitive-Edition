# Qurupeco's actions in 3U

Every action of 3U's class `uEm003` (3DS addresses; both Qurupeco run it), for the C port. (C) read in code, (S) strong,
(G) guess. What an attack looks like is (S), from its motion and effects.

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
[0xc1bff8]+0x4044, set from the quest's rank byte by 0x5c547c: Low 0, High 1, G 2 (bytes 2 and 3), 3 for byte 4 and up.
- Above 1: songs 1/7.. and 1/9.. play at 1.2 (timer x 0.8333).
- At 3 only: the spits, the flint strikes and lunges (7/2 9 10 11 13 14 17 20 21 23..26 34) play at 1.2.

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
| 10 | 0x69b844 | reactions: 0x82ef88 with his own tables for 23..30, 35, 93, 120, 122..124, 126, 127, 132 |
| 11 | 0x8326dc | death, tables 0xc4fef8, 5: 0xc4ff10, 15: 0xc4ff48, 26: 0xc4ff60, 28: 0xc4ff78 |
| 12 | 0x69ef64 | number 0 only |
| 13 | 0x6a0194, 0x6a0758 | introduction scene |

An action ends in one of three ways: on the ground (0x82d1cc), in the air (0x82b7dc), landed (0x858b6c).

## Category 1
| Number | Handler | What |
|---|---|---|
| 0 1 2 3 5 | in the switch | motions 5, 0x12, 0x7c, 0xdd (no restart), 0x14 |
| 4, 24 | 0x6a14c0 | eats: motion 0x13 for 300 ticks, 4: bites at frames 96 and 264 (0x1663e0), then 1/5 (24: 1/98) |
| 6 | 0x6a162c | sleeps: motion 0x17, 0x18 for 1800 ticks while healing (0x83c79c, half his health), 0x19. Wakes for a hunter he may notice (0x83bc80) within 3000 |
| 7 23 31 32 91..96 103 | 0x6a18b8 | song: motion 200 for 150 ticks (300 when singing long), then 1/21 (motion 201) |
| 8 13..17 25..30 33..36 39..90 104..107 | 0x6a19e4 | call of one monster: motion 200, at frame 68 motion 202 for the rest of 110 ticks (220 long) / motion speed, then 1/22 (motion 0xdc, the call itself: notes/call.md). Second argument 1: at 1.5 |
| 9 19 20 38 101 102 | 0x6a1bb8 | flint song: this+0x1e78 = 0..5, motion 203 for 210 ticks (315 long), then 1/18 (motion 0xcc) |
| 10 11 12 | 0x6a1ce8 | motions 0xe6, 0xe7, 0xe8 |
| 37, 100 | 0x6a1dac | motion 0x11 until its end or 65535 ticks (100: 20) |
| 97 98 99 | in the switch | 1 / 5 / 3-like with W+0x7eb or W+0x958 set: motions 0x12, 0x14, 1 |

"Long" (0x69ec38): 0x69e750 or one of 1/9 19 20 38, with the action's parameter W+0xe1 at 1.

## Category 2
| Number | Handler | What |
|---|---|---|
| 0, 8, 10, 13 | 0x6a0858 | walks to the target: motion 6, turns by 0x40; stops 300 short (8, 13: at it; 10: at it, at most 700). 13 sets W+0x7eb |
| 3, 9, 11 | 0x6a0958 | the same with motion 7 |
| 1, 14 | in the switch | turn sequence 0xb0b268 (14 sets W+0x7eb) |
| 2, 12, 15 | in the switch | turn sequence 0xb0b2a8 (15 sets W+0x7eb) |
| 4, 5 | 0x69bbf4 | leaps back into the air: motion 0xd6 on the ground, 0xd7 in the air with speed curve 0xc50178, then 0x1b slowing by 0.5; 5 stays in the air, 4 hovers twice and lands (0xd8, 0xd9). At rank 3 at 1.2 |
| 6 | 0x6a0a50 | walks with motion 0xd0, 0xd4 / 0xd5 blended in by how hard he turns (0x836c04), turns by 0x100, stops with 0xda |
| 7 | 0x6a0c88 | leaps back and turns: motion 0xcf, speed -15.5 x motion speed x 2 along his facing until frame 78, turns 0x4000 over frames 60..84 and again over 84..96; then motion 0xdb, drops an item at frame 32 (0x829620, kind 100) (S), then 0x6b |
| 16 | in the switch | runs at the target (motion 8) and brakes (9), without an attack |

## Category 3
Read so far (0x69f47c):

| Number | Handler | What |
|---|---|---|
| 0 | 0x69ecd4 | |
| 1 | 0x69ee3c | |
| 2, 15, 16 | 0x69ef64 | (0, 1, 2), also 12/0 |
| 3 | 0x69f118 | |
| 4 | in the switch | hovers: motion 0x1f, leans into the turn (0x836c04) |
| 5, 9 | 0x69f22c | (0, 1) |
| 6, 13 | 0x69f8a8 | (0, 1) |
| 7 | in the switch | hovers and turns to the target by 0x200: motion 0x1b |
| 8 | 0x69fa60 | |
| 10 | in the switch | motion 0x2d, with W+0x7eb |
| 11 | in the switch | motion 0x1f for 60 ticks, then thinks again |
| 12 | 0x69feac | |
| 14 | 0x6a0038 | |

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
| 35 | 0x6a3d30 | **Crimson's flash:** motion 0xea, up to twice more while 0x8559a4 allows it, then 0xec: light at frame 38 at (0, 290, 210), blinds within 2000 at frame 54 (0x5c8c5c), attack 0xd at frame 95 |
| 36, 37 | 0x6a4058 | climbs to 250..300 (motions 0x2a, 0x44, 0x1b), flies to 600 from the target, spits three times in the air (pitch 0x3555 0x31c7 0x2fa5), hovers for three wing beats |
| 38 | in the switch | motion 0xe1 |

Each spit, lunge and flight attack costs 12 stamina (0x8345f8(-12)).
