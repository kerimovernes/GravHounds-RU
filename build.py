"""Build the Russian mod from a local GRAVHOUNDS install.

usage: python3 -I build.py /path/to/GravHounds [outdir]

Produces <outdir>/zz_RussianLoc_P.{pak,utoc,ucas}. English text is read from the
game; tr/ru.tsv holds only keys, source hashes and Russian text.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import locres, locwrite, mkpak, mkutoc, paklib, trdb, findrva  # noqa: E402

LOC = 'WFO/Content/Localization/Game/en/Game.locres'
SRT = 'WFO/Content/Movies/Intro/GH_introWIP_en.srt'
SAIRA = 'WFO/Content/ReleaseContent/UI/Foundation/Fonts/Saira/'
ROBOTO = ['Engine/Content/Slate/Fonts/Roboto-%s.ttf' % w for w in ('Regular', 'Medium', 'Bold', 'Black')]
NAME = 'zz_RussianLoc_P'


def extract(game, work):
    pak = os.path.join(game, 'WFO/Content/Paks/pakchunk0-Windows.pak')
    exe = os.path.join(game, 'WFO/Binaries/Win64/WFOSteam-Win64-Shipping.exe')
    oodec = os.path.join(HERE, 'oodec')
    if not os.path.exists(oodec):
        subprocess.run(['gcc', '-O1', '-w', '-o', oodec, os.path.join(HERE, 'oodec.c')], check=True)
    files = paklib.read_index(pak)['files']
    want = [LOC] + ROBOTO + [k for k in files if k.startswith(SAIRA) and k.endswith('.ufont')]
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'extract.py'), pak, exe, HERE, os.path.join(work, 'x')] + want,
                       capture_output=True, text=True, check=True)
    bad = [l for l in r.stdout.splitlines() if not (' 0 ok ' in l or l.endswith(' raw'))]
    if bad:
        raise SystemExit('extraction failed:\n' + '\n'.join(bad))


def load_hash_overrides(path):
    """Keys whose asset source differs from the stock locres source (stock locres
    hash -> hash of what the asset really contains); without this the engine
    rejects the entry and shows English."""
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding='utf-8').read().split('\n')[1:]:
            if line:
                ns, key, old, new = line.split('\t')
                out[(trdb.unesc(ns), key)] = (int(old, 16), int(new, 16))
    return out


def build_locres(src_path, table, out_path, overrides=None):
    d = locres.load(src_path)
    overrides = overrides or {}
    entries, used, stale = [], set(), []
    for i in d['items']:
        k = (i['ns'], i['k'])
        text, sh_out = i['s'], i['sh']
        if k in overrides and overrides[k][0] == i['sh']:
            sh_out = overrides[k][1]
        if k in table:
            sh, ru = table[k]
            if sh == sh_out:
                text = ru
                used.add(k)
            else:
                stale.append(k)
        entries.append((i['ns'], i['k'], sh_out, text))
    # Texts present in game assets but never gathered into the stock locres.
    known = {(i['ns'], i['k']) for i in d['items']}
    added = [k for k in table if k not in known]
    for k in sorted(added):
        sh, ru = table[k]
        entries.append((k[0], k[1], sh, ru))
        used.add(k)
    locwrite.write_entries(entries, out_path, d['ver'])
    return len(used), len(added), stale


def main():
    game = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'out')
    work = os.path.join(out, 'work')
    stage = os.path.join(work, 'pak')
    os.makedirs(os.path.join(stage, os.path.dirname(LOC)), exist_ok=True)
    extract(game, work)
    subprocess.run([sys.executable, os.path.join(HERE, 'mkfonts.py'), os.path.join(work, 'x'), stage],
                   check=True, capture_output=True)
    table = trdb.load(os.path.join(HERE, 'tr', 'ru.tsv'))
    overrides = load_hash_overrides(os.path.join(HERE, 'tr', 'asset_hash.tsv'))
    used, added, stale = build_locres(os.path.join(work, 'x', LOC), table, os.path.join(stage, LOC), overrides)
    print(f'translations applied {used} (of which added keys {added}); stale {len(stale)}')
    for k in stale:
        print('  STALE (source changed by a game update):', k)
    files = {}
    for root, _, names in os.walk(stage):
        for n in names:
            p = os.path.join(root, n)
            files[os.path.relpath(p, stage)] = open(p, 'rb').read()
    files[SRT] = open(os.path.join(HERE, 'tr', 'intro_ru.srt'), 'rb').read()
    os.makedirs(out, exist_ok=True)
    size = mkpak.build(files, os.path.join(out, NAME + '.pak'))
    open(os.path.join(out, NAME + '.utoc'), 'wb').write(mkutoc.empty_utoc())
    open(os.path.join(out, NAME + '.ucas'), 'wb').close()
    print(f'{NAME}.pak {size} bytes, {len(files)} files -> {out}')
    return 1 if stale else 0


if __name__ == '__main__':
    sys.exit(main())
