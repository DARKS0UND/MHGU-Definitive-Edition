# Qurupeco's call, traced in MH3U and in GU

(C) confirmed, (S) strong, (G) guess. 3U addresses are the EUR 3DS code's; the Wii U code does the same. `this`
is the monster, W its work ([this+0x1a48] in 3U, [this+0x1428] in GU). Both monsters share all of it.

## What a player sees
He can only call a monster that belongs to the quest: one alive in another area, or one the quest holds back for him.
When he is the quest's only large monster, the game picks that extra monster at the quest start, from the quest's own
list: `quests.md` has every quest, its extra monsters and the ones GU lacks.

## Who can be called (3U)
- (C) The AI script asks his class: op `6f 00 q` (interpreter 0x847c5c, handler 0x84bb4c) calls vtable +0x130,
  0x69d6c0. Query 0 = the large monster to call, 1 = the small one, 2 = is the called one alive in his area now.
- (C) Query 0 (0x69c7a0; 0 while this+0x1e85 is set) picks at random among
  - the quest table's waiting entries (manager +0x1444, 128 of 84 bytes: +0 active, +2 em, +3 variant, +8 = 1 waiting,
    +0xa area, +0x50 not 0) whose way to his area exists (0x85541c), and
  - the live large monsters outside his area with a way to it (0x84dd38); one whose W+0xc is not 3 goes first.
- (C) Only these em numbers (0xc50348): 1, 2, 12, 8, 16, 6, 7, 62, 64, 4, 52, 5, 53, 58, 54, 9, 55, 56, 19, 57, 59,
  60, 41, 47, 46, 14, 45, 42, 43, 44, 71, 72.
- (C) Query 1 picks at random among the small entries of his own area with one of these (0xc5038a): 10 (variant 1),
  31, 17, 29, 11, 13, 21, 22, 76, 48.

## The action
- (C) The script starts category 1 with a number per monster (group 1 script 8; small: scripts 2 and 53). The notice
  slot (vtable +0xd0, 0x69dc80) stores the em number in this+0x1e84 (large, with a cooldown of 1350 frames in +0x1e8c)
  or +0x1e88 (small).
- (C) Large calls run 0x6a19e4, small ones 0x6a18b8: motion 200, 202, then action 1/22 (small: 1/21).
- (C) Each large call has a twin 1.5 times faster. 0x69c9fc swaps it in when he is nearly dead (0x82c4c8: his HP is at
  or below the share he limps from) or from High Rank on (manager +0x4044, actions.md Rank).
- (C) The cry is the called monster's own: sound call commands 0x15f / 0x161 play from the sound slot in this+0x1e68
  (play function 0x2cee78, flag 4), which 0x8580e0 loads for that monster.

## The arrival
- (C) Action 1/22 (0x69e294): his stay in the area is at least 900 frames more, this+0x1e85 = 1, +0x1e86 counts the
  calls. A waiting monster is spawned at its own place with the called mark (0x5bd0f0); a live one is marked by
  0x82a5e8: W+0xaf8 bit 0, W+0xaf9 = his area.
- (C) A marked monster's "where next" step (0x84e6dc) answers his area with reason 6; 0x82edec clears the mark on
  arrival.
- (C) A small call spawns up to 2 waiting small monsters of that kind in his area (action 1/21, 0x5bd0f0).

## GU has the same engine
- (C) 0xbe5ec(this, ID, area) is 3U's 0x82a5e8 step by step: same exclusions (states 11, 12, 14), reach test 0xb3120,
  mark W+0x5dc4 bit 0, area W+0x5dc5. GU's Seltas Queen calls her Seltas with it. It compares the whole 16-bit ID, the
  variant included, where 3U goes by em number.
- (C) GU's shared "next area" function 0xb8568 reads the mark first, with the same reason 6 (this+0x73f5): every large
  monster that uses it comes, no class needs a change.
- (C) The monster a quest holds back is GU's intruder. GU picks one of up to three when the quest starts (0x3ab588,
  kept in quest object +0x165d) and brings it at the minute in +0x165f, once fewer than two large monsters live
  (0x3a08e8). His quests name a minute that never comes, and his call sets it to now (`em094_song.c` `release`).
  Until it spawns the quest names one of the mod's own by its GU stand-in, so its ID goes through `standin_swap`.
- (C) He calls the one held back only where it may come (0x85541c: his area is in its list of the map), so Great Jaggi
  never in areas 8, 9 and 10 of the Deserted Island. GU's lists of its own monsters are 3U's, but they are in the
  monster's files, which GU loads when it comes. So the quest's package brings the lists of its extra monsters: section
  CA3U, `may_come` in `em094_song.c`.
- Difference from 3U: GU loads that monster only then, so it arrives some seconds after the call.
- Its voice: looks.md, Sounds.

## Online
Read in GU's code; not tried with two players yet.

- (C) One machine controls every large monster: the session host's (0xb167c). Only it runs his AI scripts. It sends each
  action to the others (0x76154, 0xcafe8), and there the action starts the same way (0xcc154, 0x755b4, slot 129). So a
  song and a call do their work on every machine.
- (C) The held-back monster is loaded by each machine at its own minute +0x165f, and the host spawns it once every
  member has said that it is ready (state 4 of 0x3a08e8: 0x3a4428, message 0x61). The call sets the minute on every
  machine.
- A machine that never heard the call would keep the monster from everybody, and MHGU Recomp's late join hands a
  newcomer the quest's start as it was, with the minute that never comes. So each action's message also says whether the
  monster was let go (`qp_net_get` / `qp_net_set`, GU slots 171 and 172).
- (C) Which monster is held back is the host's pick, sent with the quest's start (+0x165d, 0x3ad394).
- (C) The way he calls a live one over (0xbe5ec) counts on the machine that controls it, the same one.
- (C) The small ones: 0x6a4d8 tells the others itself (message 0x46), so only the controlling machine calls it, as GU's
  own monsters do.
- (C) A song's work on hunters and Palicoes: each machine does it for its own. On monsters: on all, and the controlling
  machine's health, rage and stamina count, sent with each action; sleep only starts there.
