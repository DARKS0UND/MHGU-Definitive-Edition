"""quest_extras.py : what clearing a quest gives, from GU main 1.4 and its scripts (read-only).

  python3 tools/study/quest_extras.py [OUT.json]     default dump/study/quest_extras.json (never in git)

{"arts": {quest: [art]}, "ingredients": {quest: [ingredient]}, "unlocks": {quest: [quest]}}, for quest board markers
like the Forge plugin Key Quest Markers' orange and blue ones. Nothing in the mod reads it.

- Hunter Arts: 0x3efb30(results, art) says whether an art (table\\hunterArtsData, 191, learned map save+0xd24) can be
  learned: a cleared quest (0x523da4), a story flag or a hunt count. It runs under unicorn for each art, with one
  quest cleared or one story flag set at a time.
- Ingredients: 45 (map save+0x97c, set by 0x3f1380), given by a talk record's second action 17..21 = a category's
  first ingredient + the record's value (0x247f80..0x247fb8).
- Unlocks: script\\check_quest_unlocked's rules (0x76 = a cleared quest, 0x41 = a story flag).
A story flag counts for the quests its talk records ask for, through the flags they ask for in turn. A rank's key
quests asked for as a whole (conditions 0xd / 0xe) are no quest's own gift and are left out.
"""
import collections, json, os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import paths  # noqa: E402
from quest4u import arc_files  # noqa: E402
sys.path.insert(0, paths.GU_PY)
from romfs import RomFS  # noqa: E402
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_READ  # noqa: E402
from unicorn.arm_const import (UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_SP)  # noqa: E402

ARTS, ART_CHECK, QUEST_CLEARED = 191, 0x3efb30, 0x523da4
INGREDIENT_BASE = {17: 0, 18: 9, 19: 19, 20: 29, 21: 39}
SCRIPT, TALK = 0x5f6a387f, 0x1a3e9cba           # arc types of the scripts and the NPCs' talk records
IMG_END, BSS = 0x2147000, 0x1840000
RESULTS, OBJECTS, STACK, RET = 0x30000000, 0x31000000, 0x3f000000, 0x3d000000
STORY_FLAGS = 0x500                             # the save's flag bits


def script_rules(d):
    """check_quest_unlocked: [(quests, cleared quests asked for, story flags asked for)]; a rule = 0x23, 0xe [WORK0]
    quest (one or more), conditions, 3"""
    rules, p, cur = [], 8, None
    for _ in range(struct.unpack_from('<I', d, 4)[0]):
        op, p = d[p + 4], p + 5
        a, b = (x.decode('ascii') for x in d[p:].split(b'\0', 2)[:2])
        p += len(a) + len(b) + 2
        if op == 0x23:
            cur = ([], [], [])
        elif cur and op == 0x0e and a == '[WORK0]' and b:
            cur[0].append(int(b))
        elif cur and op in (0x76, 0x41) and a.isdigit():
            cur[1 if op == 0x76 else 2].append(int(a))
        elif cur and op == 3:
            rules.append(cur)
            cur = None
    return rules


def talk_records(d):
    """an NPC's talk: [(cleared quests, story flags asked for, story flags set, (second action, value))]; 37 bytes
    each, a record with kind 0 (byte 5) carries on the one before"""
    out = []
    for i in range(struct.unpack_from('<I', d, 4)[0]):
        r = d[8 + 37 * i:8 + 37 * i + 37]
        if r[4] != 1:
            continue
        conds = [struct.unpack_from('<3H', r, 9 + 6 * k) for k in range(3)]
        act = struct.unpack_from('<5H', r, 27)
        if r[5] or not out:
            out.append(([], [], [], []))
        # param 10002..10004: + 10000 / 11000 / 12000 (0x2451c8, its table for condition 0xb)
        out[-1][0].extend(v + {10002: 10000, 10003: 11000, 10004: 12000}.get(p, 0) for t, p, v in conds
                          if t in (0xb, 0x12))
        out[-1][1].extend(p for t, p, v in conds if t in (1, 0x10))
        if act[0] == 1:
            out[-1][2].append(act[1])
        out[-1][3].append((act[2], act[4]))
    return out


def art_conditions():
    """{art: (quests, story flags)}, each enough on its own"""
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(0, IMG_END)
    uc.mem_write(0, open(paths.GU_MAIN, 'rb').read()[:IMG_END])
    for base, size in ((RESULTS, 0x1000), (OBJECTS, 0x1000000), (STACK - 0x10000, 0x10000), (RET, 0x1000)):
        uc.mem_map(base, size)
    uc.reg_write(UC_ARM_REG_C1_C0_2, 0xf << 20)
    uc.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
    objects, asked, flag_bytes, cleared = {}, set(), set(), set()

    def quest_cleared(uc_, addr, size, _):
        q = uc.reg_read(UC_ARM_REG_R1)
        asked.add(q)
        uc.reg_write(UC_ARM_REG_R0, int(q in cleared))
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def global_read(uc_, access, addr, size, value, _):     # a null singleton gets a zeroed object
        if size == 4 and addr not in objects and uc.mem_read(addr, 4) == bytes(4):
            objects[addr] = OBJECTS + 0x10000 * len(objects)
            uc.mem_write(addr, struct.pack('<I', objects[addr]))

    def object_read(uc_, access, addr, size, value, _):
        o = (addr - OBJECTS) & 0xffff
        if size == 1 and STORY_FLAGS <= o < STORY_FLAGS + 0x100:
            flag_bytes.add(addr)

    uc.hook_add(UC_HOOK_CODE, quest_cleared, begin=QUEST_CLEARED, end=QUEST_CLEARED)
    uc.hook_add(UC_HOOK_MEM_READ, global_read, begin=BSS, end=IMG_END - 1)
    uc.hook_add(UC_HOOK_MEM_READ, object_read, begin=OBJECTS, end=OBJECTS + 0xffffff)

    def learned(art):
        uc.reg_write(UC_ARM_REG_SP, STACK - 0x1000)
        uc.reg_write(UC_ARM_REG_R0, RESULTS)
        uc.reg_write(UC_ARM_REG_R1, art)
        uc.reg_write(UC_ARM_REG_LR, RET)
        uc.emu_start(ART_CHECK, RET, count=100000)
        if uc.reg_read(UC_ARM_REG_PC) != RET:
            sys.exit('quest_extras: art %d: 0x3efb30 did not return' % art)
        return uc.reg_read(UC_ARM_REG_R0) == 1

    out = {}
    for art in range(ARTS):
        asked.clear(), flag_bytes.clear(), cleared.clear()
        if learned(art):
            continue                            # known from the start
        quests, flags = [], []
        for q in sorted(asked):
            cleared.clear()
            cleared.add(q)
            if learned(art):
                quests.append(q)
        cleared.clear()
        for a in sorted(flag_bytes):
            for bit in range(8):
                uc.mem_write(a, bytes([1 << bit]))
                if learned(art):
                    flags.append(8 * (((a - OBJECTS) & 0xffff) - STORY_FLAGS) + bit)
            uc.mem_write(a, b'\0')
        out[art] = (quests, flags)
    return out


def main(out_path):
    files = arc_files(RomFS(paths.GU_ROMFS).read('/nativeNX/loc/arc/village/common.arc'))
    files.update(arc_files(RomFS(paths.GU_ROMFS).read('/nativeNX/loc/arc/npc/talk.arc')))
    rules = script_rules(files['script\\check_quest_unlocked'][1])
    talk = [r for t, d in files.values() if t == TALK for r in talk_records(d)]
    setters = collections.defaultdict(list)
    for r in talk:
        for f in r[2]:
            setters[f].append(r)

    def behind(quests, flags, seen=()):
        """the quests a condition stands for: its own, else those behind its story flags"""
        if quests:
            return set(quests)
        return {q for f in flags if f not in seen for r in setters[f] for q in behind(r[0], r[1], seen + (f,))}

    arts, ingredients, unlocks = (collections.defaultdict(set) for _ in range(3))
    for art, (quests, flags) in art_conditions().items():
        for q in set(quests) | behind([], flags):
            arts[q].add(art)
    for quests, flags, _, acts in talk:
        for op, v in acts:
            if op in INGREDIENT_BASE:
                for q in behind(quests, flags):
                    ingredients[q].add(INGREDIENT_BASE[op] + v - 1)
    for ids, quests, flags in rules:
        for q in behind(quests, flags):
            unlocks[q].update(i for i in ids if i != q)
    out = {n: {str(q): sorted(v) for q, v in sorted(t.items()) if v}
           for n, t in (('arts', arts), ('ingredients', ingredients), ('unlocks', unlocks))}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    for n, t in out.items():
        print('%s: %d quests give %d' % (n, len(t), len({x for v in t.values() for x in v})))
    print('wrote', out_path)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(paths.DUMP, 'study', 'quest_extras.json'))
