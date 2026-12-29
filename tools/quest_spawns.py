"""quest_spawns.py : nativeNX/mhgu_de/quest_spawns.bin: the monsters, maps and frenzy crystals of the mod's quests as
the game shows them, for other mods (issue #125: a quest file names GU stand-ins; COMPATIBILITY.md, "Quest data for
other mods", has the format). The mod itself never reads it.

No rule of the mod is written here: the module just built (module/out/subsdk1.elf) runs under unicorn, and its own hooks
are asked about each quest file that ships. So a quest, a monster, a map or a swap rule added, changed or removed is in
the file at the next install (module/build.py install) or release (tools/release.py package), with nothing to edit. GU
is not there: main is empty memory that holds the few fields those hooks read, and a hook that starts to need more of GU
stops the build here instead of writing a wrong row.
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths, portdata
from quest4u import QD_INTRUDE, arc_files

FILE = 'nativeNX/mhgu_de/quest_spawns.bin'
MODULE_OUT = os.path.join(paths.ROOT, 'module', 'out')
VERSION = 1                                 # of every table: raised only when a field changes its meaning
DROPS = 5                                   # entries of a DROP row

MODULE, STACK, RET = 0x10000000, 0x7F000000, 0x7FFF0000
QUEST, REC, STAGE, ARGS = 0x20000000, 0x20002000, 0x20003000, 0x20004000    # the quest object, its record, ...
MAIN_SIZE = 0x2147000
FS_ENTRY_TYPE = 0x13F049C                   # nn::fs::GetEntryType(type, path) (module/port.c)
QUEST_MGR, STAGE_MGR = 0x188AD90, 0x188CA48   # -> the quest object, -> the object with the stage byte +0x48 (port.c)
CRYSTAL_COND = 240                          # module/frenzy.c frenzy_crystal_group_c


class Module:
    """the built module on a game that has only the files {RomFS path: source}"""
    def __init__(self, files):
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_INTR, UC_PROT_ALL, UC_PROT_READ, UC_PROT_WRITE
        from unicorn import arm_const as A
        self.A = A
        with open(os.path.join(MODULE_OUT, 'symbols.txt'), encoding='utf-8') as f:
            self.syms = {name: int(off, 16) for _, off, name in map(str.split, f)}
        with open(os.path.join(MODULE_OUT, 'subsdk1.elf'), 'rb') as f:
            elf = f.read()
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        uc.ctl_set_cpu_model(A.UC_CPU_ARM_MAX)
        uc.reg_write(A.UC_ARM_REG_C1_C0_2, uc.reg_read(A.UC_ARM_REG_C1_C0_2) | (0xF << 20))   # CPACR: VFP / NEON
        uc.reg_write(A.UC_ARM_REG_FPEXC, 0x40000000)
        phoff, phentsize, phnum = struct.unpack_from('<I', elf, 0x1C)[0], *struct.unpack_from('<HH', elf, 0x2A)
        for i in range(phnum):
            typ, off, vaddr, _, filesz, memsz = struct.unpack_from('<6I', elf, phoff + i * phentsize)
            if typ == 1:                                                  # PT_LOAD (link.ld: page-aligned)
                uc.mem_map(MODULE + vaddr, (memsz + 0xFFF) & ~0xFFF)
                uc.mem_write(MODULE + vaddr, elf[off:off + filesz])
            elif typ == 2:                                                # PT_DYNAMIC
                dyn = dict(struct.unpack_from('<II', elf, off + k) for k in range(0, filesz, 8))
        for a in range(MODULE + dyn[17], MODULE + dyn[17] + dyn[18], 8):  # DT_REL, DT_RELSZ
            at, info = struct.unpack('<II', uc.mem_read(a, 8))
            assert info == 23, 'module/out/subsdk1.elf: relocation type %d' % info   # R_ARM_RELATIVE
            uc.mem_write(MODULE + at, struct.pack('<I', (self.u32(MODULE + at) + MODULE) & 0xFFFFFFFF))
        self.main = self.u32(MODULE + self.syms['g_main_base'])
        uc.mem_map(self.main, MAIN_SIZE, UC_PROT_READ | UC_PROT_WRITE)    # a call into GU stops the emulation
        uc.mem_protect(self.main + (FS_ENTRY_TYPE & ~0xFFF), 0x1000, UC_PROT_ALL)
        uc.mem_write(self.main + FS_ENTRY_TYPE, struct.pack('<I', 0xE12FFF1E))   # bx lr
        for base, size in ((QUEST, 0x5000), (STACK - 0x100000, 0x100000), (RET, 0x1000)):
            uc.mem_map(base, size)
        for ptr, at in ((QUEST_MGR, QUEST), (STAGE_MGR, STAGE)):
            uc.mem_write(self.main + ptr, struct.pack('<I', at))

        def entry_type(uc, *_):
            there = self.text(uc.reg_read(A.UC_ARM_REG_R1)).removeprefix('app:/') in files
            uc.mem_write(uc.reg_read(A.UC_ARM_REG_R0), struct.pack('<I', 1))     # DirectoryEntryType_File
            uc.reg_write(A.UC_ARM_REG_R0, 0 if there else 1)
        uc.hook_add(UC_HOOK_CODE, entry_type, begin=self.main + FS_ENTRY_TYPE, end=self.main + FS_ENTRY_TYPE)
        uc.hook_add(UC_HOOK_INTR, lambda *_: None)                        # logf's svc

    def u32(self, a):
        return struct.unpack('<I', self.uc.mem_read(a, 4))[0]

    def text(self, a):
        return bytes(self.uc.mem_read(a, 128)).split(b'\0')[0].decode()

    def call(self, name, *args):
        from unicorn import UcError
        A, uc = self.A, self.uc
        for r, v in zip((A.UC_ARM_REG_R0, A.UC_ARM_REG_R1, A.UC_ARM_REG_R2), args): uc.reg_write(r, v)
        uc.reg_write(A.UC_ARM_REG_SP, STACK - 0x100)
        uc.reg_write(A.UC_ARM_REG_LR, RET)
        try:
            uc.emu_start(MODULE + self.syms[name], RET, count=10_000_000)
        except UcError as e:
            sys.exit('quest_spawns: %s: %s at module + 0x%x (it needs more of GU than tools/quest_spawns.py gives it)'
                     % (name, e, uc.reg_read(A.UC_ARM_REG_PC) - MODULE))
        assert uc.reg_read(A.UC_ARM_REG_PC) == RET, (name, 'does not return')
        return uc.reg_read(A.UC_ARM_REG_R0)

    def hook(self, name, **regs):
        """hook function name on saved registers (r0..r5): (its result, the registers after it)"""
        self.uc.mem_write(ARGS, struct.pack('<8I', *(regs.get('r%d' % k, 0) for k in range(8))))
        return self.call(name, ARGS), struct.unpack('<8I', self.uc.mem_read(ARGS, 32))

    def quest(self, qid, qd):
        """(GU stage, stage folder or 0, intruder chance, [(slot, monster, file ID, state, weight, drops)]) of a quest"""
        rec = bytearray(0x110)              # GU's cQuestData of the file (module/main.c port_intruder_strip)
        rec[0x2C] = qd[0x2E]                # the reward rank: 1 Low, 2 High, 4 G
        rec[0xD6:0xDF] = qd[QD_INTRUDE:QD_INTRUDE + 9]
        named = [struct.unpack_from('<H', qd, 0x64 + 13 * s)[0] for s in range(5)]
        for s in range(5): struct.pack_into('<H', rec, 0x64 + 14 * s, named[s])
        self.uc.mem_write(QUEST, bytes(0x2000))
        self.uc.mem_write(QUEST + 0xA4, struct.pack('<I', REC))
        self.uc.mem_write(QUEST + 0xE0, struct.pack('<I', qid))
        self.uc.mem_write(REC, bytes(rec))
        self.uc.mem_write(STAGE + 0x48, qd[0x14:0x15])
        self.hook('frenzy_subq_init_c', r4=QUEST)                         # the quest start: intruders added, taken out
        after = bytes(self.uc.mem_read(REC, len(rec)))
        out = []
        for s in range(5):
            em, weight = struct.unpack_from('<H', after, 0x64 + 14 * s)[0], after[0xDA + s] if s >= 2 else 0
            if not em or (s >= 2 and rec[0xDA + s] and not weight): continue   # empty, or an intruder taken out
            monster = self.hook('quest_prep_c', r1=em)[1][1] & 0xFFFF
            state = self.call('frenzy_quest_look', qid, monster, s)
            out.append((s, monster, named[s], state, weight, self.drops(monster) if state else ()))
        alias = self.call('port_running_alias')                           # struct port_stage: its map package's name
        return qd[0x14], paths.package_toml(self.text(self.u32(alias)))['folder'] if alias else 0, after[0xD6], out

    def drops(self, monster):
        """((chance, count, item), ...) of the monster's frenzy crystals in the running quest"""
        self.uc.mem_write(ARGS + 0x40, struct.pack('<IH', 0, monster))
        handled, regs = self.hook('frenzy_crystal_group_c', r0=ARGS + 0x40, r1=CRYSTAL_COND)
        assert handled, 'frenzy_crystal_group_c: another CRYSTAL_COND'
        out = []
        while regs[0]:
            e = struct.unpack('<BBH', self.uc.mem_read(regs[0] + 4 * len(out), 4))
            if e[0] == 255: break
            out.append(e)
        assert len(out) <= DROPS, ('%x' % monster, out)
        return tuple(out)


def quest_files(files):
    """{quest: questData} of every quest in files: the quest files and the event quests in data files (EVTQ)"""
    out = {}
    for rel, src in files.items():
        if re.fullmatch(r'nativeNX/loc/quest/questData/questData_\d{7}\.ext', rel):
            with open(src, 'rb') as f: out[int(rel[-11:-4])] = f.read()
        elif re.fullmatch(r'nativeNX/mhgu_de/\w+\.bin', rel):
            for tag, b in portdata.read(src)[1]:
                for e in portdata.decode(tag, b) if tag == 'EVTQ' else ():
                    out[e['quest']] = arc_files(e['arc'])['loc\\quest\\questData\\questData_%07d' % e['quest']][1]
    return out


def table(tag, fmt, rows):
    s = portdata.Section(tag)
    s.u32(VERSION, len(rows), struct.calcsize(fmt))
    for r in rows: s.raw(struct.pack(fmt, *r))
    return tag.encode(), s.bytes()


def write(path, files, release):
    """quest_spawns.bin of release at path, from the files of the mod: {RomFS path: source file}"""
    game, quests, spawns, drops = Module(files), [], [], []
    for qid, qd in sorted(quest_files(files).items()):
        stage, folder, chance, bosses = game.quest(qid, qd)
        quests.append((qid, stage, folder, chance))
        for slot, monster, named, state, weight, d in bosses:
            if d and d not in drops: drops.append(d)
            spawns.append((qid, monster, named, drops.index(d) + 1 if d else 0, slot, state, weight))
    flat = [[v for e in d + ((0, 0, 0),) * (DROPS - len(d)) for v in e] for d in drops]
    v = [int(x) for x in release.split('-')[0].split('.')]
    with open(path, 'wb') as f:
        f.write(portdata.container('quest_spawns', v[0] << 16 | v[1] << 8 | v[2], 0, [
            (b'RELE', release.encode() + b'\0'), table('QUST', '<IBBBx', quests), table('SPWN', '<IHHHBBB3x', spawns),
            table('DROP', '<' + 'BBH' * DROPS, flat)]))
    print('%s: %d quests, %d monsters, %d crystal lists' % (os.path.basename(path), len(quests), len(spawns), len(drops)))
