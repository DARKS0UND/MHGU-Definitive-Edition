# Qurupeco's and Crimson Qurupeco's gear

Five armor sets (Blademaster and Gunner, 50 pieces) and 45 weapons in seven classes. MH3U has no Insect Glaive, Charge
Blade or Palicos, so he has none. Both monsters' gear is in the `qurupeco` package: Crimson's weapons are branches and
later steps of Qurupeco's. The rules and the choices are in the tools' docstrings: `tools/gear3u.py` (MH3U's tables),
`gear_em094.py` (armor), `gear_weapons_em094.py` (weapons). C = read in data or code. Not tested in game yet.

## Armor
| Set | Materials | Rarity | GU models (Blademaster, Gunner) | Levels of | Defense, first level |
|---|---|---|---|---|---|
| Qurupeco | his, Low Rank | 2 | 25, 26 | Kut-Ku | 18 / 8 |
| Qurupeco S | his, High Rank | 5 | 25, 26 | Kut-Ku S | 44 / 22 |
| Qurupeco U | Crimson's, High Rank | 6 | 570, 571 | Lagiacrus S | 49 / 24 |
| Qurupeco X | his, G Rank | 8 | 572, 573 | Kut-Ku X | 99 / 60 |
| Qurupeco Z | Crimson's, G Rank | 9 | 567, 569 | Lagiacrus X | 119 / 72 |

Skill points, resistances, slots, dye, price and armor sounds are MH3U's (C). Defense goes by GU's sets of the
same rarity, as for every port (tools/gear4u.py `gu_defense`), so Z stands above X; MH3U gives both the same.

## Weapons
SnS 5, Hammer 12, Heavy Bowgun 6, Switch Axe 6, Gunlance 6, Bow 5, Hunting Horn 5, in 11 lines. Sharpness, affinity,
slots, element, ammo, coatings, shells, charges and horn notes are MH3U's (C). Attack goes by what GU asks for
a weapon's other values, as for every port (`notes/gear-weapons.md` section 8, Attack): in G Rank 180 to 250 in MH3U,
280 to 320 here; below it MH3U's numbers are near GU's (C) and stay or gain a little.

## Looks and sounds
- Models from the 3DS version, textures (128x128 on both) and recordings from the Wii U version.
- The colours stay at full brightness, unlike the monsters' own (`looks.md`, Materials): in the hunters' light 78 of the
  80 armor files and all weapons reflect less than the brightest 3 % of GU's do (C, 235 and 225 of GU's measured).
- Model numbers: MH3U's where GU has them free, else others (`build.py` ARMOR, WEAPONS). They are no MH4U numbers, so
  the lists of the MH4U converters that go by number do not hold them: the swords' oil layer comes from `--oil-from`.
- Feathers sway: MH3U moves a helm's loose feathers in code, GU through a file in the armor's arc, which
  `tools/gear3u.py` writes from MH3U's own table (its docstring, Armor joints). Two hanging feathers of two joints: the
  men's Qurupeco / U helm and both sexes' X / Z caps; one of two joints: the men's Qurupeco / U cap; one single joint:
  the women's X / Z helm; a plume standing up: the women's Qurupeco / U helm and the men's X / Z helm. The women's
  Qurupeco / U cap is stiff in MH3U too.
- Helms: which hair and face parts stay visible is GU's per-helm file (XFS), taken from a GU helm. The men's helms and
  the women's hat cover all hair; the women's headbands keep it, their jester cap keeps the hair at the neck
  (`build.py` XFS_FROM).
- Weapon sounds: GU's files of the class with MH3U's recordings; Hunting Horn +3.5 dB, Gunlance +3.4 dB, Bow +2.5 dB,
  the difference between both games' weapons of those classes. The other classes are as loud as GU's.

## Deviations
- The first weapons of five lines are upgrades of other weapons in MH3U. They are forged here, from that upgrade's
  materials: GU's own weapons stay untouched.
- Upgrades into other monsters' weapons (Lagiacrus, Rathalos, Zinogre, Brachydios, Uragaan, Plesioth, Nibelsnarf) are
  not ported; two gunlances that MH3U holds but never lets a player make are left out.
- No scraps: MH3U has none, and GU itself leaves them out for 264 weapons.
- Materials GU lacks:

| MH3U | here |
|---|---|
| Killer Beetle | Hercudrome |
| Gobul Spike, Spike+, Surspike | Volvidon Claw, Claw+, Talon |
| Gobul Lantern, Lantern+, Beacon | Volvi Rickrack, Volvidon Carapace, Large Volvi Rickrack |
| Piel, Fine Gobul Fin | Volvidon Cortex |
| B.Giggi Talon | Zinogre Hardclaw |
| Indigo Tusks+ | Amber Fang+ |
| Gracium | Fucium Ore |
| Rugged Pleura, Scalding Pleura | Scalding Pleura+, Flame Sac |

- The feathers hang and swing by GU's rules: gravity and a cone that keeps them off the hunter, where MH3U pulls them
  toward a rest direction and off a plane. The pose at rest is MH3U's.
- The smoke from the vent of the second gunlance model sits 9 cm off: GU places it by model number.
