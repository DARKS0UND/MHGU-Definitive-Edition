"""name_em094.py : Qurupeco's and Crimson Qurupeco's names -> data file section TXTA (gen/TXTA-name.sec,
tools/portdata.py name_section).

  name_em094.py qurupeco|crimson_qurupeco

Appended to monsterName (allocations.toml name_entry). Names: 3U's own in its five languages (C, list `Monster` by em
number); the others are in lang/ [monsters].
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
import paths                                        # noqa: E402
sys.path.insert(0, paths.GU_PY)
sys.path.insert(0, HERE)
import alloc, gmd, items3u, items_em094, portdata   # noqa: E402
from items4u import LANGS                           # noqa: E402
from romfs import RomFS                             # noqa: E402


def main():
    name = sys.argv[1]
    em, entry, rom = items_em094.MONSTERS[name][0], alloc.monster(name)['name_entry'], RomFS(paths.GU_ROMFS)
    names = [items3u.text_3u(lang)['Monster'][em] for lang in LANGS]
    for lang, n in zip(LANGS, names):
        assert n not in gmd.gmd_strings(rom.read('/nativeNX/%s/GUI/06_msg/monsterName_%s.gmd' % (lang, lang))), n
    sec = portdata.name_section(name, entry, names, rom)
    print('wrote', portdata.write_section(name, sec, 'name'), '(name entry %d = %s)' % (entry, ' / '.join(names)))


if __name__ == '__main__':
    main()
