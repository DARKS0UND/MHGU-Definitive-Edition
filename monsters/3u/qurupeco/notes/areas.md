# Where he goes, traced in MH3U

(C) confirmed, (S) strong, (G) guess. 3U addresses are the EUR 3DS code's; the Wii U code is not compared yet. `this`
is the monster, W its work ([this+0x1a48]). Crimson Qurupeco runs the same code; his files differ in one own point
(Flooded Forest area 3, point 2).

`python3 tools/routes3u.py 3 MAP` prints his areas, ways, stay times, own points and patrols (MAP = 1 Deserted Island,
2 Sandy Plains, 3 Flooded Forest, 5 Volcano, 12 Misty Peaks; Crimson = 51).

## Sleeping and eating
Areas from his class (vtable slot 67, 0x69ea2c), the map numbers above:

| | Deserted Island | Sandy Plains | Flooded Forest | Volcano | Misty Peaks |
|---|---|---|---|---|---|
| sleeps when limping | 10 | 9 | 10 | 3 | 9 |
| eats | 12 | 9 | 3 | 3 | 7 |

- (C) Limping (0x852450): HP at or under the rank's limit in his status file. The order goes to W+0xf7 = 1, W+0xf9 = the
  reason (1 here), W+0xfa = the area.
- (C) Eating (0x854b10, reason 3): a 30 % chance when exhausted, 10 % under 200 stamina (table 0xc503a0). GU's
  `area_eat` holds the same row for its own monsters.

## Leaving
The same function decides, in this order: limping, eating, another monster, the stay time.
- (C) Another large monster in his area can make him leave (0x85554c). While the timer W+0x888 runs (S: dung bomb) this
  function sends him away at once.
- (C) While a monster he called is alive in his area (AI query 2) he leaves neither to eat nor because of another
  monster, unless that timer runs. His stay time still runs out (0x8507e0, reason 2).
- (C) The areas he may be sent to (the list 0x84dd38 tests) leave out Flooded Forest area 1, where he does patrol and
  stay, and Sandy Plains area 11, which he only passes. The Flooded Forest list also names areas 4 and 8: he has no
  way there.
- (S) He does not take off from one ledge, Deserted Island area 3 floor 1 (species row +0x40, 4U's list of the same
  form).
- (S) After his introduction scene (action 13/1 sets this+0x1e8a) he notices nobody and goes to Sandy Plains area 4
  (reason 10).
