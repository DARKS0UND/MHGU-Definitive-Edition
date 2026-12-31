"""notes_em094.py : Qurupeco or Crimson Qurupeco in the Hunter's Notes large-monster list -> data file sections NOTE +
TXTA (gen/*-notes.sec; tools/notes4u.py for the tables and the format).

  notes_em094.py NAME          write the sections of package NAME (qurupeco, crimson_qurupeco)
  notes_em094.py NAME show     print them only

MH3U's list is 73 records of 6 bytes at 0xba338c {em, 1 = large, type, threat stars, u16}, text k of the list HNote
describing record k (C). Threat: its stars, the scale is GU's (C: Arzuros 3, Volvidon and Rathian 4, Diablos 5, Deviljho
6 in both). No tips page, MH3U has none. The rest of the record as GU's Yian Kut-Ku: bird wyvern, capturable, sizes.
Place: GU's large bird wyverns stand in the order the series got them (C), so Qurupeco comes after Deadeye Yian Garuga
and before Malfestio, and Crimson after him.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
import paths                                        # noqa: E402
sys.path.insert(0, paths.GU_PY)
sys.path.insert(0, HERE)
import alloc, items3u, items_em094, notes4u, quest3u        # noqa: E402

LIST, RECORDS = 0xba338c, 73
KUT_KU, GARUGA = (35, 0x8), (38, 0x412)     # GU list entry, em ID: the record's model, the place


def main():
    name = sys.argv.pop(1)
    em = items_em094.MONSTERS[name][0]
    data = quest3u.code()[LIST - quest3u.BASE:][:6 * RECORDS]
    k, = (k for k in range(RECORDS) if data[6 * k] == em)
    assert data[6 * k + 1] == 1 and all(notes4u.gu_record(entry)[1] == gu_em for entry, gu_em in (KUT_KU, GARUGA))
    _, _, kind, _, _, _, large, capturable, sizes, _ = notes4u.gu_record(KUT_KU[0])
    after = GARUGA[0] if name == 'qurupeco' else alloc.monster('qurupeco')['notes_entry']
    secs = notes4u.sections(name, kind, data[6 * k + 3], after, alloc.monster(name)['quests'][0],
                            desc=lambda t: t['HNote'][k], large=large, capturable=capturable, sizes=sizes,
                            msg=items3u.text_3u)
    notes4u.main(name, secs)


if __name__ == '__main__':
    main()
