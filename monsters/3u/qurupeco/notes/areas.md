# Where he goes, traced in MH3U

(C) confirmed, (S) strong, (G) guess. 3U addresses are the EUR 3DS code's; the Wii U code does the same. Area numbers
are those of 3U's files; on the Sandy Plains and in the Flooded Forest the map it draws has others, which GU's areas
take (`tools/routes3u.py DRAWN`). `this` is the monster, W its work ([this+0x1a48]). Crimson Qurupeco runs the same
code; his files differ in one own point (Flooded Forest area 3, point 2).

`python3 tools/routes3u.py 3 MAP` prints his areas, ways, stay times, own points and patrols (MAP = 1 Deserted Island,
2 Sandy Plains, 3 Flooded Forest, 5 Volcano, 12 Misty Peaks; Crimson = 51).

## Sleeping and eating
Areas from his class (vtable slot 64, 0x69ea2c), the map numbers above:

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

## In GU
GU's engine has 3U's routing in a newer form: `tools/routes3u.py` writes his areas, ways, stay times, own points and
patrols into GU's files, with 3U's numbers. The Misty Peaks have the same area numbers in both games. The Deserted
Island was reshaped:

| 3U area | 1 | 2 | 3 | 4 | 5 | 6 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|
| GU area | 1 | 3 | 2 | 7 | 5 | 9 | 6 | 8 | 4 | 10 |

3U's areas 7 and 8, both under water, are gone. The Sandy Plains take the numbers 3U draws:

| 3U file area | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GU area | 0 | 1 | 2 | 3 | 4 | 5 | 8 | 9 | 10 | 7 | 11 | 6 |

How he takes off, crosses and lands is GU's engine, and so is the
choice to leave (0xb8568: limping, eating 0xb8034, another monster 0xb75f4, stay time). Beside a monster he called,
`qp_call_frame` keeps the timers of the second and the third running (this+0x73fc, this+0x7400).

(C) His stay time is this+0x740c outside a fight and this+0x7408 in one (3U W+0x3b4, W+0x3ac). GU halves the first for
every monster of a quest with more than one large one (0xc87a8), as MH4U does (0x932f54); MH3U does not (0x844904).
`whole_stay` undoes it for him and for the monster he called: a called Great Jaggi went after 15 s instead of 30.
