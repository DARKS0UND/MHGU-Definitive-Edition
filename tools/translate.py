"""translate.py : the mod's own text, lang/<code>.toml, for what 4U cannot give: its Chinese (4U has none), and in every
language the strings the mod adds itself, whose English is lang/en.toml.

  translate.py check [CODE ...]       every key the data files and quests need: missing, stale (its English changed
                                      since it was translated) and unused ones, characters GU's own text of that
                                      language never uses (its font may lack them); exit 1 on a missing or stale key
  translate.py check-file CODE        a PATCH language's file, without the game's files (CI, on a PR that changes it):
                                      its missing and stale keys as far as the repository tells, and texts the game
                                      would show broken; exit 1 on any
  translate.py worksheet CODE [FILE]  a local sheet for a translator (default dump/translate/<code>.json, never
                                      committed: it holds the English): each distinct English string once, with
                                      what it is, the keys that use it and its current translation
  translate.py apply CODE [FILE]      the filled sheet -> lang/<code>.toml's tables but [monsters] and [maps] (every
                                      key of a string, with its source hash)

lang/<code>.toml (codes: installer/gui/src/i18n.rs LANGS) holds only the mod's own text, keyed by stable IDs, never 4U's
or the English a string translates:
  [ui]        "<table>.<field>" = { text, en }                the module's own texts: UI_<TABLE> in module/out/lang.h
              (ui_header), one per language, the fields those of the C struct
  [packages]  "<package>.title" / ".subtitle" = { text, en }  the installer's card of a bundle, a utility package or a
              monster package with a card of its own (Apex): tools/release.py shown_names
  [monsters]  <allocations.toml entry> = "<name>"              (data file NAME)
  [maps]      <map package> = { board = "<board name>", full = "<full name>" }   board: the quest board's name (the
              installer shows it); English, French, German, Italian and Spanish take theirs from 4U, so their files
              hold only `full` (unused for now)
  [classes]   "<GU's English class>" = "<name>"                Korean only: the monster classes, for the installer (GU
              has its other languages')
  [text]      "<GMD>.<string index>" = { text = "...", en = "<hash>" }   data file TXTA strings (gear, skills, Notes,
              itemData, the stage name)
  [items]     "<GU item ID>.name" / ".desc" = { text, en }    data file ITEM records
  [quests]    "<quest ID>.<field>" = { text, en }             questData GMDs (fields: QUEST_FIELDS)
`en` = the first 8 hex digits of the English string's SHA-1 when it was translated: a changed English string makes
the key stale. lang/en.toml holds the mod's own English under the same keys, as plain strings; the builders read it
there (own). Chinese (GAME) needs every key; the others (LATIN) only those of lang/en.toml.
Korean (PATCH) is no GU language: a fan patch puts it in GU's English files (module/korean.c). lang/ko.toml, once there,
needs every key too, but those of what the patch translates itself (TXTD); tools/korean.py makes its files, and
tools/release.py gives the installer its names ([packages], [maps] board and [classes] are for that alone).
Line breaks are GU's \\r\\n, written "\\r\\n" in TOML. The data file languages chT / chS come from zh_TW / zh_CN
(portdata.py ZH, packed by portdata.pack); a key a file lacks shows English.
"""
import glob, hashlib, json, os, struct, sys, tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths

ROOT = paths.ROOT
LANG_DIR = os.path.join(ROOT, 'lang')
GAME = {'zh_TW': 'chT', 'zh_CN': 'chS'}     # translated code -> GU text language (portdata.ZH order)
PATCH = {'ko': 'kor'}                       # a fan patch's, in GU's English files; no GU text language (module/lang.h)
LATIN = {'en': 'eng', 'fr': 'fre', 'es': 'spa', 'de': 'ger', 'it': 'ita'}   # 4U's: need only the mod's own strings
# shared packages whose quests are the mod's own (no 4U quest): only these questData fields are new text, the others
# are GU's own in every language (shared/4u/apex_deviants/tools/build_quests.py)
OWN_TEXT = {'apex_deviants': ('title', 'client', 'desc')}
CODES = {lang: code for code, lang in (*LATIN.items(), *GAME.items(), *PATCH.items())}   # GU text language -> code
QUEST_FIELDS = ('title', 'client', 'desc', 'other', 'obj', 'fail', 'sub')   # questData GMD string order
_CACHE = {}


def src_hash(en):
    return hashlib.sha1(en.encode('utf-8')).hexdigest()[:8]


def load(code):
    """lang/<code>.toml as a dict (empty without the file)"""
    if code not in _CACHE:
        p = os.path.join(LANG_DIR, code + '.toml')
        _CACHE[code] = tomllib.load(open(p, 'rb')) if os.path.exists(p) else {}
    return _CACHE[code]


def text(code, table, key, en=None):
    """the translation of key in [table] (a plain string or {text, en}), None without one"""
    v = load(code).get(table, {}).get(key)
    if isinstance(v, dict):
        v = v.get('text')
    return v or None


def own(lang, table, key):
    """the mod's own string for key in GU text language lang: its translation, else lang/en.toml's English"""
    en = text('en', table, key)
    if en is None: sys.exit('lang/en.toml: no [%s] %s' % (table, key))
    return text(CODES[lang], table, key) or en


def ui_header():
    """module/out/lang.h (module/build.py): UI_<TABLE> per table of [ui], the initializer of its C array of structs: a
    { .field = "text", ... } per language of portdata.TEXT_LANGS (module/items.c LANGS), then Korean (LANG_KO)"""
    import portdata
    fields = {}
    for key in load('en')['ui']:
        fields.setdefault(key.split('.')[0], []).append(key)
    out = ['/* lang.h: generated by module/build.py from lang/ [ui] (tools/translate.py) -- do not edit */',
           '#pragma once',
           '#define LANG_KO %d' % len(portdata.TEXT_LANGS), '#define LANG_N %d' % (len(portdata.TEXT_LANGS) + len(PATCH))]
    for table, keys in fields.items():
        rows = ['    { %s }' % ', '.join('.%s = %s' % (k.split('.')[1], json.dumps(own(lang, 'ui', k),
                                                                                   ensure_ascii=False)) for k in keys)
                for lang in (*portdata.TEXT_LANGS, *PATCH.values())]
        out.append('#define UI_%s { \\\n%s }' % (table.upper(), ', \\\n'.join(rows)))
    return '\n'.join(out) + '\n'


def game_text(lang, table, key, en, missing=None):
    """the string of GU language lang (chT / chS) for key: its translation, else the English (key added to missing)"""
    code = {v: k for k, v in GAME.items()}[lang]
    t = text(code, table, key)
    if t is None and missing is not None:
        missing.append('%s [%s] %s' % (code, table, key))
    return t if t is not None else en


# ---- the keys the mod needs ----
def needed(code=None):
    """[(table, key, English)] of every string of [ui], [packages], the data files and quests (their source sections and
    arcs); for a LATIN code only the mod's own (lang/en.toml's), and those GU left out in the West (TXTD, EVTQ: its
    Chinese has them; the Korean patch has TXTD's); for a PATCH code every line of every quest"""
    import alloc, arcpack, portdata
    en_own = load('en')
    out = [(table, k, en, True) for table in ('ui', 'packages') for k, en in en_own[table].items()]
    for m in alloc.data_entries():
        e = m['name']
        d = portdata.sec_dir(e)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not f.endswith('.sec'):
                continue
            b = open(os.path.join(d, f), 'rb').read()
            tag, body = b[:4].decode(), b[4:]
            if tag == 'NAME':
                out.append(('monsters', e, portdata.decode(tag, body)['name'][0], e in en_own['monsters']))
            elif tag == 'TXTA':
                for t in portdata.decode(tag, body):
                    for i, en in enumerate(t['text'][0]):
                        if en and t['gmd'] == 'monsterName':     # an appended name (portdata.name_section)
                            out.append(('monsters', e, en, e in en_own['monsters']))
                        elif en:
                            k = '%s.%d' % (t['gmd'], t['base'] + i)
                            out.append(('text', k, en, k in en_own['text']))
            elif tag == 'TXTD' and code in LATIN:
                for t in portdata.decode(tag, body):
                    out += [('text', '%s.%d' % (t['gmd'], i), en, True) for i, en in zip(t['index'], t['text'][0])]
            elif tag == 'EVTQ' and (code in LATIN or code in PATCH):
                for q in portdata.decode(tag, body):
                    out += [('quests', '%d.%s' % (q['quest'], f), en, True)
                            for path, _, arc in arcpack.read(q['arc'])[1] if path.startswith('eng\\quest\\questData\\')
                            for f, en in zip(QUEST_FIELDS, quest_strings(arc))]
            elif tag == 'ITEM':
                for gu, name, desc in item_texts(body, 0):
                    out += [('items', '%d.name' % gu, name), ('items', '%d.desc' % gu, desc)]
    seen, uniq = set(), []
    for t, k, en, own in [x if len(x) == 4 else x + (False,) for x in out] + quest_texts(code in PATCH):
        if (t, k) not in seen and (own or code not in LATIN):
            seen.add((t, k))
            uniq.append((t, k, en))
    return uniq


def quest_strings(data):
    """a questData GMD's strings"""
    sys.path.insert(0, paths.GU_PY)
    import gmd
    return gmd.gmd_strings(data)


def item_texts(body, lang):
    """[(GU item ID, name, description)] of an ITEM section in language index lang"""
    import portdata
    n, rec = struct.unpack_from('<I', body, 0)[0], portdata.ITEM_REC
    s = lambda k: (lambda o: body[o:body.index(b'\0', o)].decode())(
        struct.unpack_from('<I', body, 4 + rec * n + 4 * k)[0])
    return [(struct.unpack_from('<H', body, 4 + rec * i)[0], s(2 * (lang * n + i)), s(2 * (lang * n + i) + 1))
            for i in range(n)]


def quest_texts(every=False):
    """[('quests', '<ID>.<field>', English, own)] of every shipped quest arc's English questData GMD (the monsters' and
    the maps' Harvest Tours, the shared packages' quests); own: an OWN_TEXT field, the only ones of such a quest
    unless every (GU's own lines there have no Korean either)"""
    sys.path.insert(0, paths.GU_PY)
    import gmd
    from arc import arc_entries, arc_read
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'monsters', '*', '*', 'romfs', 'nativeNX', 'loc', 'arc', 'quest', 'q*.arc')) +
                    glob.glob(os.path.join(ROOT, 'maps', '*', '*', 'romfs', 'nativeNX', 'loc', 'arc', 'quest', 'q*.arc')) +
                    glob.glob(os.path.join(ROOT, 'shared', '*', '*', 'romfs', 'nativeNX', 'loc', 'arc', 'quest', 'q*.arc'))):
        d = open(p, 'rb').read()
        own = OWN_TEXT.get(os.path.basename(p.split(os.sep + 'romfs' + os.sep)[0]))
        for e in arc_entries(d):
            if e[0].startswith('eng\\quest\\questData\\questData_'):
                qid = int(e[0].rsplit('_', 2)[-2])
                for f, en in zip(QUEST_FIELDS, gmd.gmd_strings(arc_read(d, e))):
                    if en and (every or own is None or f in own): out.append(('quests', '%d.%s' % (qid, f), en, own is not None))
    return out


# ---- checks ----
_GU_CHARS = {}


def gu_chars(lang):
    """every character GU's own text of lang (chT / chS) uses: its resident arc, its loose GMDs and every quest's"""
    if lang not in _GU_CHARS:
        import portdata
        sys.path.insert(0, paths.GU_PY)
        import gmd
        from arc import arc_entries, arc_read
        from romfs import RomFS
        rom = RomFS(paths.GU_ROMFS)
        chars = set(portdata.zh_text(rom, lang)[1])
        for name in rom.files:
            if name.startswith('/nativeNX/%s/' % lang) and name.endswith('.gmd'):
                for s in gmd.gmd_strings(rom.read(name)): chars.update(s)
            elif name.startswith('/nativeNX/loc/arc/quest/q') and name.endswith('.arc'):
                d = rom.read(name)
                for e in arc_entries(d):
                    if e[0].startswith(lang + '\\quest\\questData\\'):
                        b = arc_read(d, e)
                        if b[:4] == b'GMD\0':
                            for s in gmd.gmd_strings(b): chars.update(s)
        _GU_CHARS[lang] = chars
    return _GU_CHARS[lang]


def check(codes=None):
    """{code: {'missing': [...], 'stale': [...], 'unused': [...], 'glyphs': [...]}}"""
    out = {}
    for code in codes or sorted(GAME) + sorted(LATIN) + [c for c in PATCH if load(c)]:
        need = needed(code)
        tr = load(code)
        r = dict(missing=[], stale=[], unused=[], glyphs=[])
        keys = set()
        for table, key, en in need:
            keys.add((table, key))
            v = tr.get(table, {}).get(key)
            if v is None:
                r['missing'].append('[%s] %s' % (table, key))
            elif isinstance(v, dict) and v.get('en') and v['en'] != src_hash(en):
                r['stale'].append('[%s] %s' % (table, key))
        for table in TRANSLATED + ('monsters',):
            r['unused'] += ['[%s] %s' % (table, k) for k in tr.get(table, {}) if (table, k) not in keys]
        if code in GAME:
            chars = gu_chars(GAME[code])
            for table, vals in tr.items():
                for k, v in vals.items():
                    s = ''.join(x for f, x in v.items() if f != 'en') if isinstance(v, dict) else v
                    bad = sorted(c for c in set(s) - chars if not c.isascii())
                    if bad: r['glyphs'].append('[%s] %s: %s' % (table, k, ''.join(bad)))
        out[code] = r
    return out


def repo_need(code):
    """{(table, key): the hash of its English, None if not known here} of a PATCH code's strings (needed), from the
    repository alone: lang/zh_CN.toml's (4U's text), lang/en.toml's [ui], [packages] and [quests], every line of the
    OWN_TEXT packages' quests, and the monster packages' classes"""
    import alloc
    need = {(t, k): v.get('en') if isinstance(v, dict) else None
            for t in ('monsters', 'maps', 'text', 'items', 'quests') for k, v in load('zh_CN')[t].items()}
    need.update({('classes', c): None for c in {paths.package_toml(p).get('class') for p in alloc.packages()} if c})
    for t in ('ui', 'packages', 'quests'):
        for k, en in load('en')[t].items(): need.setdefault((t, k), src_hash(en))
    for s in alloc.load()['shared']:
        if s['name'] in OWN_TEXT:
            for q in s['quests']:
                for f in QUEST_FIELDS: need.setdefault(('quests', '%d.%s' % (q, f)), None)
    return need


DESC_LINES, DESC_WIDTH = 7, 42      # a quest description's box: GU's lines, and its widest Chinese line (a Latin letter
                                    # 1, a Chinese or Korean one 2)
ARMOR_LINES, ARMOR_WIDTH = 3, 42    # an armor description's: GU's lines, and the widest that stays in the gear page's
                                    # panel (seen in game, #128: it does not shrink a wider one, as the Item Pouch does)


def check_file(code):
    """[problem] of a PATCH code's lang/<code>.toml, without the game's files"""
    path = os.path.join(LANG_DIR, code + '.toml')
    if not os.path.exists(path): return ['no such file']
    try: tr = load(code)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e: return ['not valid TOML: %s' % e]
    out = []
    for (table, key), en in repo_need(code).items():
        v, at = tr.get(table, {}).get(key), '[%s] %s: ' % (table, key)
        s = v.get('board' if table == 'maps' else 'text') if isinstance(v, dict) else v
        if not isinstance(s, str) or not s:
            out.append(at + 'no translation')
            continue
        if isinstance(v, dict) and en and v.get('en') != en:
            out.append(at + 'en = "%s", its English is now "%s"' % (v.get('en'), en))
        if '\\r' in s or '\\n' in s:
            out.append(at + 'the game would show the line break as letters: write \\r\\n with one backslash each')
        if table == 'ui' and s.count('#') != text('en', table, key).count('#'):
            out.append(at + 'must keep the # (the game puts a number there)')
        if table == 'quests' and key.endswith('.desc'):
            box = 'the quest board', DESC_LINES, DESC_WIDTH
        elif table == 'text' and key.startswith(('armorSeriesData.', 'otArmorData.')):
            box = 'the gear page', ARMOR_LINES, ARMOR_WIDTH
        else:
            continue
        lines = s.replace('\r', '').split('\n')
        wide = max(sum(1 if ord(c) < 0x1100 else 2 for c in line) for line in lines)
        if len(lines) > box[1] or wide > box[2]:
            out.append(at + '%d lines, the widest %d: %s has room for %d of %d (a Korean letter is 2)'
                       % (len(lines), wide, *box))
    return out


def kind(table, key):
    """what a key is, for the translator: the GMD or table and the field"""
    if table == 'text':
        return key.rsplit('.', 1)[0]
    return '%s %s' % (table, key.rsplit('.', 1)[-1]) if table in TRANSLATED else table


def worksheet(code, path=None):
    """dump/translate/<code>.json: one entry per distinct English string {id, kind, en, keys, text, was} (text = the
    current translation of its first key, '' without; was = the same, for apply); a translator fills `text`, then
    `apply` writes lang/<code>.toml"""
    path = path or os.path.join(ROOT, 'dump', 'translate', code + '.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    groups = {}
    for table, key, en in needed(code):
        if table == 'monsters':
            continue                                  # names: hand-kept with their sources in lang/<code>.toml
        g = groups.setdefault((kind(table, key), en), dict(kind=kind(table, key), en=en, keys=[], text=''))
        g['keys'].append('%s:%s' % (table, key))
        g['text'] = g['text'] or text(code, table, key) or ''
    out = [dict(id=i, **g, was=g['text']) for i, g in enumerate(groups.values())]
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return path, len(out), sum(1 for g in out if g['text'])


def toml_str(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\r', '\\r').replace('\n', '\\n') + '"'


def apply(code, sheet):
    """lang/<code>.toml's TRANSLATED tables from a filled worksheet (entries without text are left out); the
    file's head, [monsters] and [maps] are kept as they are, and so are the hand comments of the generated tables
    (table_comments) and the keys' own texts of an entry whose text is still its `was`"""
    en = {(table, key): e for table, key, e in needed(code)}
    vals = {}
    for g in json.load(open(sheet, encoding='utf-8')):
        if not g.get('text'):
            continue
        for k in g['keys']:
            table, key = k.split(':', 1)
            if (table, key) in en:   # an entry left as it was keeps each key's own text: they may differ on purpose
                vals.setdefault(table, {})[key] = g['text'] == g.get('was') and text(code, table, key) or g['text']
    p = os.path.join(LANG_DIR, code + '.toml')
    head = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    kept = {}
    for table in TRANSLATED:                          # drop the generated tables, keep the rest verbatim
        i = head.find('\n[%s]' % table)
        if i >= 0:
            j = head.find('\n[', i + 1)
            kept[table] = table_comments(head[i + 1:j if j >= 0 else len(head)])
            head = head[:i] + (head[j:] if j >= 0 else '\n')
    body = head.rstrip('\n') + '\n'
    for table in TRANSLATED:
        if table not in vals:
            continue
        title, rows, last = kept.get(table, (None, {}, []))
        body += '\n' + (title or '[%s]                     # generated by tools/translate.py apply: edit there or here, '
                                 'keep `en`' % table) + '\n'
        for key in sorted(vals[table], key=sort_key):
            above, tail = rows.get(key, ([], ''))
            body += ''.join(c + '\n' for c in above)
            body += '%s = { text = %s, en = "%s" }%s\n' % (toml_str(key), toml_str(vals[table][key]),
                                                           src_hash(en[table, key]), tail)
        body += ''.join(c + '\n' for c in last)
    tomllib.loads(body)
    open(p, 'w', encoding='utf-8').write(body)
    _CACHE.pop(code, None)
    return p, sum(len(v) for v in vals.values())


TRANSLATED = ('ui', 'packages', 'text', 'items', 'quests')


def table_comments(section):
    """a generated table's hand comments, for apply to write back: (its header line, key -> (the comment lines above
    its row, the rest of its row after the inline table: spaces and comment), the comment lines after the last row).
    A row's text may hold braces and #: the inline table ends at the brace that closes it outside a string"""
    lines = section.split('\n')
    rows, above = {}, []
    for line in lines[1:]:
        if line.strip().startswith('#'):
            above.append(line)
        elif line.strip():
            depth, quoted, k = 0, False, 0
            while k < len(line):
                c = line[k]
                if quoted:
                    k += c == '\\'
                    quoted = c != '"'
                elif c == '"':
                    quoted = True
                elif c in '{}':
                    depth += 1 if c == '{' else -1
                    if depth == 0:
                        break
                k += 1
            (key,) = tomllib.loads(line[:k + 1])
            rows[key] = (above, line[k + 1:].rstrip())
            above = []
    return lines[0], rows, above


def sort_key(k):
    a, b = k.rsplit('.', 1)
    return (a, int(b)) if b.isdigit() else (a, b)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['worksheet'] and len(a) >= 2:
        print('wrote %s: %d strings, %d translated' % worksheet(a[1], a[2] if len(a) > 2 else None))
    elif a[:1] == ['apply'] and len(a) >= 2:
        print('wrote %s: %d keys' % apply(a[1], a[2] if len(a) > 2 else os.path.join(ROOT, 'dump', 'translate', a[1] + '.json')))
    elif a[:1] == ['check-file'] and len(a) == 2 and a[1] in PATCH:
        bad = check_file(a[1])
        for x in bad: print('lang/%s.toml: %s' % (a[1], x))
        print('lang/%s.toml: %d problem(s)' % (a[1], len(bad)))
        sys.exit(1 if bad else 0)
    elif a[:1] == ['check']:
        bad = 0
        for code, r in check(a[1:] or None).items():
            print('%s: %d missing, %d stale, %d unused, %d with unseen glyphs' % (
                code, len(r['missing']), len(r['stale']), len(r['unused']), len(r['glyphs'])))
            for k in ('stale', 'unused', 'glyphs'):
                for x in r[k][:20]: print('  %s %s' % (k, x))
            bad += len(r['missing']) + len(r['stale'])
        sys.exit(1 if bad else 0)
    else:
        sys.exit(__doc__)
