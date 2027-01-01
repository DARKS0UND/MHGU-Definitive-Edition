# What's new, per release

tools/release.py puts the section of the core version being packaged into the release text ("What's new"). Two
groups, **New** (something added) and **Fixed** (what works now, not what was broken), one short plain line each,
written for players; write the section before `release.py package`.

## v7.0.0
**New**
- Qurupeco and Crimson Qurupeco, the mod's first monsters from MH3U.
- Both Qurupecos' call brings another large monster of the quest to their side, from Great Jaggi to Savage Deviljho.
- MH3U's Sandy Plains, Flooded Forest (without its underwater areas) and Volcano, with 15 Harvest Tours.
- MH4U's Awaken: some ported weapons hide their element or status until you have the skill. It comes from ported armor,
  three new jewels and Enlightened Blade.
- Ported weapons and armor have been rebalanced.
- The installer has a tab for Monkbreh's HD Project: HD gear, monsters and menus for the original game.
- The ported maps have map screens in GU's style, and areas with a marked monster light up.
- 22 maps have a picture of their own on the quest cards.
- The ported monsters' icons have GU's tone, and are newly drawn in the HD textures.
- Online, partners see each change of your gear as you make it.
- For other mods: a way to ask whether this one is running (COMPATIBILITY.md).

**Fixed**
- Strolling monsters go to every point of their round, instead of standing still on one spot.
- 40 ported quests use the monster sizes MH4U gives them.
- Light streaks missing from MH4U effects show, such as the Wystone's blue ribbons and Gogmazios' laser.
- The Wystone's glow shows in fights with Ash Kecha Wacha, Red Khezu, Purple Gypceros and Emerald Congalala.
- A Palico set on the Palico Board stands by you at every Item Box.
- The Korean translation is improved.

## v6.3.1
**Fixed**
- Purple-lib's Mod Options opens again, instead of the game's own Options.
- "Bad Hair Day: Iodrome" and three more High Rank quests from MH4U pay High Rank materials, not G-rank ones.

## v6.3.0
**New**
- Korean: with the [Korean fan patch](https://github.com/ZellD-0371/MHGU-KoreanPatch), the mod's own text shows in
  Korean, translated by DARKS0UND. The installer speaks it too.
- Options > Game has a "Quest End Skip" row: On, No Banner (the skip without its countdown) or Off.

**Fixed**
- The Battlequarters' camp has no more gaps in its ground, walls and crates, and its stairs have real steps.
- The skill list no longer goes empty with the Arcana skill.
- Gendrome no longer gets stuck when he leaves area 3 of the Sunken Hollow.
- A ported monster held at a wall on its way to another area gives up after 10 seconds.
- On the Sunken Hollow, monsters that fly to another area take off as in MH4U, instead of vanishing.
- On the Sunken Hollow, Khezu and Red Khezu leave the caves over the ceiling, and no longer cling to the webs.
- Red Khezu's electric walk crackles and flashes as in MH4U, and his colours stay right while charged and once dead.
- Red Khezu's electric balls and Apex Zinogre's orb deal thunder damage and can cause Thunderblight.
- Stygian Zinogre: the lightning of his charged front slam shows, and the smoke on his back moves.
- Berserk Tetsucabra, Stygian Zinogre and Great Jaggi no longer snore twice at once.
- Windows: a taskbar pin or desktop shortcut of the installer still works after it updates itself.

## v6.2.0
**New**
- Key and urgent quests carry a badge on the village and hub boards, red until cleared.
- L + R + + skips the wait after a quest, and a banner counts that wait down.
- A character saved in Bherna's hub or the Hunter's Pub loads back in that hub.
- "USJ: Tigrex 3D" on hub G★4, and MH4U's Star Knight set and sword, made from the rewards of the two USJ quests.
- Every ported monster's roar shows GU's roar blur.

**Fixed**
- The fourth Shrouded Nerscylla comes in "Metroid: Looming Shadows".
- Ported helms no longer hide the hunter's head, and show the right face and hair.
- Broken rocks no longer count as hunts of ported monsters. Counts already in a save stay as they are.
- Hunts of Apex monsters and G-rank Crimson Fatalis count on their base monster's page.
- HD textures: no more see-through specks on monsters and armor.
- Blade oils light the blade of ported Sword & Shields.
- Gogmazios: the tar on his body flows and shines as in MH4U, and lies on the body.
- Gogmazios: his wings no longer shine white, and his slam and the fallen Dragonator's effects end on time.
- The Dragonship's cannons hurt Dah'ren Mohran.
- Great Jaggi's head break shows a burst, not poison bubbles.
- The missing attack effects of six ported monsters show, such as Gogmazios' charge at the mouth.
- Monster shadows on the ported maps no longer turn the ground black.
- The Battlequarters and the Great Desert have MH4U's fog, and Wolf's Maw's beam is violet there again.
- Wystones can no longer be used while drowsy.
- The result screen's + plays one sound, not all of them at once.
- Harvest Tours: the second intruder still comes for a player who left and joined again.

## v6.1.0
**New**
- 138 more MH4U quests: caravan quests on the village boards, guild and event quests on the hub, from Low Rank to
  G★4.
- 22 of them star ported monsters, from Gogmazios to Pink Rathian.
- Ported and Apex monsters show up in these quests as second targets and intruders, and monsters come frenzied where
  MH4U has them.
- MH4U's hunt-a-thons.
- Purple Gypceros has MH4U's frenzy look.
- The new quests are in Traditional and Simplified Chinese too.
- An HD texture pack for the ported monsters, maps and effects: the installer adds it, and it shows while an HD
  texture mod is installed. We recommend [Monkbreh's HD Textures](https://github.com/Monkbreh/MHGU-HD-Project), which
  it is designed to go along.
- Hunting Horn melodies on the quest HUD.
- The Palico Board on A at every Item Box.
- 200 My Sets, on 25 pages of the Equipment Box.
- Oroshi Kirin's frost patch turns hunters into snowmen.
- Tower Summit plays MH4U's battle theme for monsters without their own.
- Berserk Tetsucabra in the Ring Hollow on hub G★3.
- Ported weapons are upgrade trees with levels, like GU's own; weapons in older saves become levels of their tree.
- The 15 MHXX event quests GU left out, on the hub: USJ, Sanrio, Capcom, Macross Delta and Hunter x Hunter, with their
  armor, weapons and Palico gear.
- Their Guild Card titles and backgrounds, at the Trader.
- The result screen's + button also saves the game, for a real quick return to the hub.
- With "Offer pre-releases" on, the installer offers its own pre-releases too.
- For other mods: a file that lists the monsters and map of every quest of the mod, described in
  [COMPATIBILITY.md](https://github.com/Scrimas/MHGU-Definitive-Edition/blob/main/COMPATIBILITY.md#quest-data-for-other-mods).

**Fixed**
- The Battlequarters' keep behind the north ledge is back.
- Shadows in the dark corner of the Battlequarters' area 3 no longer glow.
- Delivery quests show their item on the quest board, not a monster.
- No Low Rank quests on the maps GU opens in High Rank; 4U quests sit at their MH4U star.
- Great Jaggi's Steppe quests are High Rank, with High Rank rewards.
- Every ported quest counts toward its board star's clear award.
- Imported quests have MH4U's own supply boxes: Hot Drinks on cold maps, traps for a capture.
- Capture quests are listed as Capture, not Hunting.
- Importing an MHX save puts its Palico gear in the Palico box.
- Oroshi Kirin's ice burst hits where it is drawn.
- GU's own Chinese names for Konchu, Cephalos, Aces and the Elder Hall.
- The smithy's gold crown follows GU's rule on ported weapons.
- The armor of eight ported monsters, Najarala Z's among them, has no more holes.
- Dust and sand on the ported maps have MH4U's colours, and debris no longer glows white.
- Ported monsters' steps raise only the ground they stand on.
- Stygian Zinogre's charge fades at the tips, and his tail attacks on the Frozen Seaway throw ice.
- Emerald Congalala's eyes are no longer red while he is calm.
- Great Jaggi's head can be broken, for King's Frill.
- Molten Tigrex's head breaks when its wound shows, and Tower Summit's theme plays in his quests.
- Dalamadur's attacks no longer hurt his other half.
- Dah'ren Mohran: the inhaled sand stops with his beam, and the HUD map shows the second area.
- Dah'ren Mohran: a hunter who faints stays in the camp, and the rock in the ship no longer shows there.
- The Everwood's HUD map opens on the current area.
- Frenzied and Apex monsters have their MH4U voices.
- Frenzy smoke stays purple while the monster is enraged, and no longer goes missing beside a subspecies.
- Khezu and Red Khezu have MH4U's frenzy look, and a frenzied Brute Tigrex has red eyes.
- Red Khezu comes frenzied as an intruder in "Serpent Serenade".
- Frenzied and Apex Tigrex, and frenzied Brute Tigrex, throw MH4U's frenzy rocks.
- Molten Tigrex's claw explosions show and sound on every hit, in MH4U's colours.
- The effects of eight ported monsters are no longer too bright.
- Sunken Hollow's columns break after half the damage, as in MH4U.
- The Special Permit costs stay on the quest counter after the Apex Deviant tab.

## v6.0.1
**Fixed**
- Hunters no longer fall off Dah'ren Mohran and Dalamadur as the monster moves: better ground tracking.
- Dah'ren Mohran's rocks can be broken, block the hunter and switch off the deck station they land on.
- Dah'ren Mohran can be carved from the deck, and his arms can be climbed while he leans on the ship.
- The ballistas in Dah'ren Mohran's second area no longer move the hunter to the other area.
- Dah'ren Mohran's gauge says Dragonship, the rope puts the weapon away, and holding a button on the tilted deck
  crawls back up.
- A Prowler on the sand burrows back onto the deck.
- Molten Tigrex shows his glowing veins, throws every rock, and has MH4U's hitzones and rage attack.
- Brute Tigrex shows his part breaks, cut tail and rage veins.
- Tigrex U, Dah'ren Mohran's Yamato / Mutsu and Molten Tigrex's armor show on the hunter.
- Dalamadur's quests have MH4U's supply box, and his armor shows its dagger and face.
- The frenzied Tigrex and Great Jaggi leave their areas of the Ancestral Steppe as in MH4U.
- Monsters that leap at the end of their MH4U route leap on every map.
- Delex has a Monster List page, and ported monsters open in the Monster List during quests too.
- Ash Kecha Wacha's triple spit plays its sound for every ball.
- Everwood mining no longer gives Large Snowclods and Alchemy Whetstones.
- Harvest Tours put the Paw Pass Tickets in the box at the start.
- Quests sit on their right boards: the frenzied Zamtrios quest on village ★8, Brute Tigrex's and Dah'ren Mohran's
  village High Rank quests on ★9, "The Sky Is Falling" on hub G★4.

## v6.0.0
**New**
- 11 new monsters from MH4U, with their quests, weapons and armor: Great Jaggi, Dah'ren Mohran, Rusted Kushala Daora,
  Ash Kecha Wacha, Plum Daimyo Hermitaur, Emerald Congalala, Berserk Tetsucabra, Oroshi Kirin, White Monoblos, Brute
  Tigrex and Molten Tigrex.
- New MH4U maps: Great Desert, Tower Summit, Everwood and Dunes (Night), and the Battlequarters' fourth area.
- Ported monsters patrol and move between areas as in MH4U.
- MH4U Palico gear: the Dalamadur, Monoblos and Gogmazios sets and weapons.
- Ported weapons and armor give Palico scraps, and ported weapon trees link to each other as in MH4U.
- Prowlers can use Wystones.
- Every village Item Box opens the full box.
- The result screen's + button sends the rewards to the box and returns to the hub.
- A new title screen.
- MHGU Recomp 0.22.4 or later is needed.

**Fixed**
- Manage Wystones is now in Item Box > Manage Equipment, and works with the Frontier weapons / monsters mod.
- Works with 403JT's Magnet Spike + Tonfas and purplefin's WishFinder.
- Frenzied and Apex Gravios' broken chest no longer shows holes.
- Black Diablos' Switch Axe has its MH4U paralysis phial.
- The installer also cleans a removed monster's items from the save.

## v5.0.0
**New**
- Apex Deviants: All 18 Deviants turned into Apex. Harder than ever.
- Wystones are reworked for every frenzied and Apex monster: 15 stones, each with a bonus and a drawback, and any
  active stone stops deflects.

**Fixed**
- Apex Tidal Najarala fires her water jet while Apex.

## v4.1.1
**Fixed**
- Fixed FPS drops at smithy and Melding Pot

## v4.1.0
**New**
- Frenzied and Apex monsters leave virus puddles that infect hunters standing in them.
- Installer updates download only the files that changed.

**Fixed**
- The frenzy overcome and Apex weakening count only while a Wystone is active.
- Apex monsters' hard parts deflect attacks again, Mind's Eye included.
- Apex Rajang no longer gets stuck in the floor and lifts his boulder.
- Apex Diablos dives and bursts out with her Apex attacks.
- Apex Tigrex uses his Apex attacks.
- Apex Zinogre fires his Apex thunderbug orbs.
- Apex Deviljho's big stomp shows its long quake.
- Frenzied monsters keep their frenzy effects after an Apex quest of the same species.

## v4.0.2
**New**
- The Equipment Box holds 4000 pieces on PC and emulators (the Switch keeps 2000).

**Fixed**
- Heaven's Mount plays MH4U's battle theme and quest-start jingle.
- The installer lists its licenses in Settings.
- Tetsucabra's boulder stays visible.
- Frenzied Khezu's lightning shows for the whole hunt.
- Zamtrios' frenzy mist ends with him.
- The MH4U frenzied Tetsucabra and Zamtrios quests are High Rank 6, with High Rank rewards.
- Quests depart and towns load faster on MHGU Recomp.
- The Battlequarters' sky no longer blinks.

## v4.0.1
**New**
- The Item Box has twice MHGU's room: up to 4600 slots.

**Fixed**
- Apex Deviljho's stomps and breath hit.
- The Item Box's Provision Division row shows its text.
- Compatibility with the Switch Axe Amped plugin (MHGU Recomp 0.21.4 or later).
- The installer's What's new scrolls to its end.
- The installer's monster cards list all their quests, and its map cards show the whole map.

## v4.0.0
**New**
- Black Diablos, with his MH4U AI and attacks, 3 quests from MH4U, his armor and weapons.
- Blue Yian Kut-Ku, with his MH4U AI and attacks, 3 quests, his armor and weapons.
- Red Khezu, with her MH4U AI and attacks, 5 quests from MH4U, her armor and weapons.
- Purple Gypceros, with his MH4U AI and attacks, 3 quests from MH4U, his armor and weapons.
- Pink Rathian, with her MH4U AI and attacks, 5 quests from MH4U, her armor and weapons.
- Azure Rathalos, with his MH4U AI and attacks, 9 quests from MH4U, his armor and weapons.
- The Frenzy Virus: frenzied monsters as in MH4U, in 29 quests from MH4U, with Pure Frenzy Crystals.
- Apex monsters: Apex Rajang, Deviljho, Zinogre, Gravios, Diablos, Tidal Najarala, Tigrex and Seregios, in 15
  quests from MH4U, and Wystones to fight them.
- Sunken Hollow, MH4U's map, with 3 Harvest Tours.
- The mod is one download: one zip for everything, and the installer installs all of it.
- The installer shows each monster's quests and maps and what is new since your last install, and is translated.
- A Discord server for help, bug reports and hunting parties: https://discord.gg/9J4H4x8Fzc (the installer's
  Discord button opens it).

**Fixed**
- Course Correction can bring a frenzied Tigerstripe Zamtrios, as in MH4U.
- Crimson Fatalis (4U)'s armor and Fatalis Menace Soul take B.Gravios Pallium, as in MH4U.
- Ported quests whose MH4U intruders MHGU lacks bring the others as often as in MH4U.
- Crimson Fatalis (4U)'s heat haze is at full strength in its zone only.

## v3.1.1
**Fixed**
- Compatibility with the FFXIVGenU music mod.
- Towns and the Gathering Hub load faster.
- Advanced: Escaped Convicts: the Queen's Desert Seltas shows up.
- The Tigrex and Zinogre in Black Gravios' and Stygian Zinogre's quests no longer have Hyper icons on the quest board.
- The installer fits small and scaled screens.

## v3.1.0
**New**
- Crimson Fatalis from MH4U's G rank, as *Crimson Fatalis (4U)* next to MHGU's own, with its MH4U AI and attacks
  (heatwaves, a scorching heat zone, permanent rage on event quest), 3 G★4 quests from MH4U (*Advanced: A Final 
  Battle Cry* and the events *Beyond the Crimson Veil* and *A Feast for the Departed*), the Wroth armor and the 
  8 weapons MHGU lacks.
- The Hub has room for more quests: up to 1024 loaded (MHGU: 864) and 255 per star board (MHGU: 99).

**Fixed**
- Ported bowguns shoot like their MH4U selves: rapid fire, crouching fire, internal ammo, recoil, reload and
  deviation are MH4U's, no longer borrowed from the MHGU bowgun they're built on.
- Dalamadur's and Gogmazios' armor sit where MHGU would put them: EX Rebellion above HR Rebellion, and the X and Z
  sets a little sturdier.
- Desert Seltas Queen is as tough as in MH4U: her quests are balanced against MH4U's and MHGU's own Queen hunts.
- Desert Seltas and the Queen play their attack effects in full. After a water burst, the Queen fires three water
  shots correctly 
- Stygian Zinogre roams, eats and sleeps on Heaven's Mount where he does in MH4U, and his charged spikes glow as in
  MH4U.
- Effects MH4U shows only in some moves or states (a severed tail, G rank, a broken part) show only then: Black
  Gravios, Stygian Zinogre, Tidal Najarala, Shrouded Nerscylla, Desert Seltas Queen, Gogmazios and Dalamadur.
- Dalamadur's meteors explode where they land.
- 13 ported quests draw their reward lists fully at random, as in MH4U.
- The installer shows Gogmazios' icon on his card, and the Desert Seltas card leads with the Queen.

## v3.0.0
**New**
- Desert Seltas and Desert Seltas Queen, ported by @Rukasu1609, with their MH4U AI and attacks, 6 quests from MH4U
  (G★1, G★3 and Village★10), their armor and weapons.
- Your MHGU save stays clean: everything the mod adds (items, gear, jewels, quest clears, monster records) now
  lives in its own files next to it (`mhgu_de_1.bin` to `mhgu_de_3.bin`), so MHGU never meets an item it doesn't
  know, even without the mod. Your save moves over by itself the first time you save, or when the installer (it
  updates itself) installs this release: it backs your saves up first. On an emulator the mod also keeps a copy of
  your save from before, `system_premigration`. Not tested on a real Switch: back up with JKSV or Checkpoint first.
- Harvest Tours on Heaven's Mount: MH4U's three tours (Village ★8, Hub ★5, G★3), with MH4U's intruders at MH4U's
  odds. On the Hub ★5 tour an intruder shows up half the time: Rathalos, Deviljho or, rarely, Savage Deviljho, and
  sometimes a second one later, as in MH4U.
- The installer has a Harvest Tours card: tick it to get every map with tours, even without its monster. A monster
  that needs one of those maps brings its tours too.
- Everything the mod adds speaks MHGU's two Chinese languages too (Traditional and Simplified): monster names,
  quests, items, gear and Hunter's Notes. It was in English, since MH4U was never released in Chinese.
- Ported quests sit among MHGU's quests of their star board, next to the quests of the monster they're based on,
  instead of at the end of the list.
- The installer speaks your language (English, French, German, Italian, Spanish and both Chinese), shows each
  monster's name and class as the game does, and puts itself in the Start Menu (Windows) or your app menu (Linux).
- The installer runs on ARM too: Windows 11 on ARM and Linux on ARM.
- For installing by hand, one all-in-one zip holds everything: one download, one extract.

**Fixed**
- Gathering on Heaven's Mount gives the right items: MH4U's lists, with MHGU's closest item where MHGU lacks one.
- Supply rockets land where you can reach them on Battlequarters, Speartip Crag and Heaven's Mount.
- Battlequarters' Demolisher fires as in MH4U: the red lightning while it charges, the fireball at the muzzle, the
  red shot flying into the arena and its explosion in front of the fixed Dragonator, all with their sounds.
- The Demolisher's and the floor cannons' button prompts show plain when they're ready, with the red cross when not.
- Stygian Zinogre's *Advanced: Mega Hunt-a-thon* clears when every monster is down, and its Seltas Queen and Seltas
  arrive together, as in MH4U.
- Gogmazios' Charge Blade no longer crashes the game in its draw attacks.
- Ported village quests stay off the Hunt of the Day until their star is unlocked.

## v2.0.0
**New**
- MH4U Port is now **MHGU Definitive Edition**, and so is its mod folder. The installer removes the old `MH4U Port`
  folder; if you extract the zips by hand, delete `MH4U Port` first, or the game loads the mod twice.
- The MHGU Definitive Edition Installer (Windows, Linux): it downloads the monsters you tick into Ryujinx, the yuzu
  family or an SD card, with the maps they need, and updates or removes them. Get it from
  [MHGU-Definitive-Edition](https://github.com/Scrimas/MHGU-Definitive-Edition/releases/latest).
- The zips now have a repository of their own,
  [MHGU-Definitive-Edition-Packages](https://github.com/Scrimas/MHGU-Definitive-Edition-Packages/releases).
- Tidal Najarala, ported by @Rukasu1609, with her water jet and scales, 2 hub quests from MH4U, her armor, weapons and
  a Hunter's Notes page.
- Shrouded Nerscylla, ported by @Rukasu1609, with her MH4U bite, 3 quests from MH4U, her armor, weapons and a Hunter's
  Notes page.
- The ported arenas are downloads of their own: Battlequarters (Gogmazios), Speartip Crag (Dalamadur) and Heaven's
  Mount (Stygian Zinogre). A monster whose arena is missing stays off instead of loading a missing stage.

**Fixed**
- Sorting the item box works when it holds items from a newer release of the mod: they stay at the end of the box.

## v1.9.0
**New**
- Monoblos, ported by @Rukasu1609, with his MH4U AI and attacks, 6 quests from MH4U (High and G rank, village and
  hub), his Mono S / Mono X armor, 14 weapons in 5 lines and a Hunter's Notes page.
- Black Gravios now has his Hunter's Notes page.
- Ported monsters that MHGU has no record slot for keep their own hunt and capture counts and crown sizes in your save.

**Fixed**
- Ported weapons and armor are listed in the smithy among MHGU's gear of the same rarity.

## v1.8.0
**New**
- Black Gravios, ported by @Rukasu1609, with his 8 quests from MH4U, his Gravios U / Gravios Z armor and 6 weapon
  lines. He has no Hunter's Notes page yet.
- The mod can now be built on Windows as well as Linux.

**Fixed**
- The mod no longer stops the Damage Numbers plugin (Forge) from showing its numbers.
- Gogmazios' tar now shows MH4U's tar icon on the HUD instead of MHGU's web icon.
- Gogmazios no longer skips his second phase when a flinch interrupts his rage roar.
- Dalamadur's fallen meteor scales now show, so you can mine Shattered Omen from them during the fight.

## v1.7.3
**Fixed**
- The mod now works together with the Key Quest Markers plugin (Forge).
- Gogmazios fights a hunter on the side walls as in MH4U: he stands up and uses his tar body shake, his sweeping
  downward laser and his wing scrape, instead of repeating bites and wing slams at the wall.
- Gogmazios' quests now have their full MH4U supply box (First-aid Med+, Rations, Cleansers, ammo and more), with
  Quagmire Quarrel and Act of Gog each getting their own.
- Gogmazios closes his eyes when he dies.
- Stygian Zinogre howls on his charged roar and leaves no charged aura behind when he changes area.
- Stygian Zinogre's quests give only their MH4U rewards (no MHGU tickets or Valstrax materials), and their texts
  name the monsters you actually meet.
- Stygian Zinogre's body marks glow brighter, as in MH4U.
- Stygian Zinogre and Tigerstripe Zamtrios now get a kill cam when the hunt ends.

## v1.7.2
**New**
- Building the mod yourself and contributing are now much easier: one setup script prepares everything from your
  own game dumps, and CONTRIBUTING.md on GitHub walks you through it (what to dump, how to build and test, how to
  report bugs or port a monster).

**Fixed**
- Every ported quest now uses the quest format of MHGU 1.4, the game version the mod is made for. With the game set
  to Chinese, these quests show their English text.
- Gogmazios no longer carries behaviour settings inherited from Kushala Daora (the MHGU monster his data is built
  on) where MH4U has none of its own.

## v1.7.1
**Fixed**
- Gogmazios' tar now covers you in black tar, as in MH4U, instead of white spider web.
- Gogmazios' arm slams no longer throw white "snow" debris.
- Dalamadur's fire breath charges at his mouth again (it showed in the wrong place).
- Stygian Zinogre's horns, spikes and tail now show breaks and the tail cut, and he no longer starts the hunt in his charged state.
- Stygian Zinogre's discharge effect plays once instead of looping every few seconds.
- Heaven's Mount and Speartip Crag: the camp rock is gone, the camp exits work, and vines and lighting look as in MH4U.
- Grey rock chunks from Gogmazios', Dalamadur's and Stygian Zinogre's attacks are no longer shown (they rendered white in MHGU).

## v1.7.0
**New**
- Stygian Zinogre, with his 11 quests from MH4U (Hub High Rank, G★4, Village ★10 and the event quest A Song of
  Extremes), his Zinogre U / Zinogre Z armor, 37 weapons in 12 Brimstren lines and his Hunter's Notes entry.
- Heaven's Mount, his MH4U arena, with its weather, music and breakable rocks (used by his Heaven's Mount quests).

**Fixed**
- Effects attached to a monster's body (roars and similar) now move with it, as in MH4U, for every ported monster.

## v1.6.1
**Fixed**
- The game now launches on yuzu and Eden (it hung on the loading screen). Thanks to a developer of the MH4U HD
  project for the fix.

## v1.6.0
**New**
- Dalamadur, Shah Dalamadur and Tigerstripe Zamtrios have their own icons.
- Tigerstripe Zamtrios moved up to G★3, with more health and better rewards.

**Fixed**
- Hunter's Notes size records now show the new monsters' icons and their sizes (they showed rocks and wrong values).
- Standing on Dalamadur's back above the lake no longer hurts you.
- Running off Dalamadur's back triggers the jump animation, so you can climb onto the nearby wall.
- Dalamadur now moves elsewhere on time: flinching or toppling him no longer resets his countdown.
- Tigerstripe's water beam now inflicts water (it inflicted iceblight, which was wrong).
