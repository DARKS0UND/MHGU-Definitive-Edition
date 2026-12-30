#!/usr/bin/env python3
"""i18n.py : keep the installer's translations, lang/installer_<code>.toml, in step with its source. Pure stdlib.

  python3 installer/tools/i18n.py           extract the strings and update every file: a new string is added empty, one
                                            no longer used goes, every other line stays as it is
  python3 installer/tools/i18n.py --check   fail when a file is invalid, lacks a string or has one no longer used;
                                            print how much of each file is translated

Strings come from installer/gui/ui/**.slint (@tr("text")) and installer/{gui,core}/src/**.rs (tr("text"),
trf("text", ...), trn("one", "many", n)). The files are one line per string, "English" = "translation"; one left empty
shows in English. gui/build.rs and gui/src/i18n.rs read them.
"""
import json, os, re, sys, tomllib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
LANG = os.path.join(ROOT, '..', 'lang')
LANGS = {'fr': 'French', 'de': 'German', 'es': 'Spanish', 'it': 'Italian', 'zh_TW': 'Traditional Chinese',
         'zh_CN': 'Simplified Chinese', 'ko': 'Korean'}     # gui/src/i18n.rs LANGS
HEADER = '''# %s: the installer's text, "English" = "translation", one line each; an empty translation shows in English.
# Keep the {}: the installer fills them, {} in order, {0} {1} by position. installer/tools/i18n.py adds the new strings.
'''
STR = r'"((?:[^"\\]|\\.)*)"'


def unescape(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c != '\\':
            out.append(c); i += 1; continue
        n = s[i + 1]
        if n == 'n': out.append('\n'); i += 2
        elif n == 't': out.append('\t'); i += 2
        elif n == 'u':
            j = s.index('}', i); out.append(chr(int(s[i + 3:j], 16))); i = j + 1
        elif n == '\n':
            i += 2
            while i < len(s) and s[i] in ' \t\n': i += 1
        else: out.append(n); i += 2
    return ''.join(out)


def files(top, ext):
    for d, _, fs in sorted(os.walk(top)):
        for f in sorted(fs):
            if f.endswith(ext): yield os.path.join(d, f)


def extract():
    """{string: the file that uses it first}, in that order"""
    found = {}
    def add(s, path):
        found.setdefault(unescape(s), os.path.relpath(path, ROOT).replace(os.sep, '/'))
    for p in files(os.path.join(ROOT, 'gui', 'ui'), '.slint'):
        t = open(p, encoding='utf-8').read()
        for m in re.finditer(r'@tr\(\s*' + STR, t):
            add(m.group(1), p)
    for top in (os.path.join(ROOT, 'core', 'src'), os.path.join(ROOT, 'gui', 'src')):
        for p in files(top, '.rs'):
            t = open(p, encoding='utf-8').read()
            for m in re.finditer(r'\btrf?\(\s*' + STR, t):
                add(m.group(1), p)
            for m in re.finditer(r'\btrn\(\s*' + STR + r'\s*,\s*' + STR, t):   # trn("one", "many", n): both
                add(m.group(1), p)
                add(m.group(2), p)
    return found


def load(path):
    """{English: (translation, its line)} of a file"""
    out = {}
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        where = 'lang/%s:%d: ' % (os.path.basename(path), n)
        try:
            entry = tomllib.loads(line)
        except tomllib.TOMLDecodeError as e:
            sys.exit(where + str(e))
        for en, text in entry.items():
            if not isinstance(text, str): sys.exit(where + 'not "English" = "translation"')
            if en in out: sys.exit(where + 'a second translation of "%s"' % en)
            out[en] = text, line.strip()
    return out


def write(path, name, found, old):
    out, last = [HEADER % name], None
    for s, src in found.items():
        if src != last:
            out.append('\n# %s\n' % src)
            last = src
        out.append((old[s][1] if s in old else json.dumps(s, ensure_ascii=False) + ' = ""') + '\n')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(out))


def main(check):
    found, bad = extract(), False
    for code, name in LANGS.items():
        path = os.path.join(LANG, 'installer_%s.toml' % code)
        old = load(path) if check or os.path.exists(path) else {}
        if check:
            for s in found.keys() ^ old.keys():
                print('lang/installer_%s.toml: %s "%s"' % (code, 'lacks' if s in found else 'no longer used:', s))
                bad = True
        else:
            write(path, name, found, old)
        print('%-6s %d of %d translated' % (code, sum(1 for s in found if s in old and old[s][0]), len(found)))
    if bad:
        sys.exit('run installer/tools/i18n.py')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a not in ([], ['--check']): sys.exit(__doc__)
    main(a == ['--check'])
