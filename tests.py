"""Checks for the Russian localization. Run after build.py.

usage: python3 -I tests.py /path/to/GravHounds [outdir]
Exit code 1 on failures; warnings are printed but do not fail.
"""
import json
import os
import re
import struct
import sys
import unicodedata
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import locres, paklib, trdb, uehash  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402

LOC = 'WFO/Content/Localization/Game/en/Game.locres'
NAME = 'zz_RussianLoc_P'
SPEAKERS = {'COSMO': 'КОСМО', 'Finn': 'Финн', 'Luna': 'Луна', 'Zane': 'Зейн',
            'Dozer': 'Дозер', 'Selene': 'Селена', 'ECKO': 'ЭККО'}
# Latin words allowed to stay in Russian text (brands, tech, user's choice).
LATIN_OK = set('''AccelByte Airbnb Discord DLAA DLSS FXAA FPS GPU GUID GRAVHOUNDS Gravhounds HDR HostingPlayer
HostSession InferenceID Joy-Con LAN MapID MSAA NASCAR NIS NVIDIA PlayStation RHI RTX Reflex Ray Reconstruction
Image Scaling SMAA Steam Super Resolution Switch Nintendo TAA TSR Tinder Wi-Fi Xbox One Series X Y XP LVL CNN
GeForce Dynamic Vibrance Dual Shock DualSense BugSplat discord gg gravhounds Game Preview Rx Wi Fi ms D S
Ok OK Live PlayFab Esc Windows HUD GAME PREVIEW Playstation Joy-Cons RHI'''.split())
# Editor-only or non-player-facing namespaces that may stay English.
SKIP_NS = {'NiagaraWidgetTrackEditor', 'NiagaraUIRenderer', 'NiagaraWidgetDetailCustomization',
           'NiagaraWidgetSpawnSection', 'StaticMeshLODSettings', 'K2Node', 'FBugSplatRuntimeModule'}
# Phrases that must never appear (known context mistakes) -> reason.
FORBIDDEN = {
    r'\bПоезд\b': '`Train` here means upgrading a trait',
    r'ПЕРВЫЙ$|ФИНАЛ$': 'concatenated with ВОЛНА, must be feminine',
    r'Кофейн(ый|ого) кот': 'Coffee Cat is female (COSMO calls her "she")',
    r'ИССЛЕДОВАТЕЛЬСКАЯ ЛАБОРАТОРИЯ': 'overflows the Research Lab header',
}
TOKEN = re.compile(r'\{[^{}|]*\}|</?[A-Za-z0-9_.]*>|<text [^>]*>|\\[nrt]')


def placeholders(s):
    # Tags and line breaks must match exactly; argument names must be the same set
    # (a Russian rewrite may drop an ICU |plural() repetition of the same argument).
    s = re.sub(r'\|plural\([^)]*\)', '', s.replace('\r', '\\r').replace('\n', '\\n'))
    toks = TOKEN.findall(s)
    return (Counter(t for t in toks if not t.startswith('{')), {t for t in toks if t.startswith('{')})


class Report:
    def __init__(self):
        self.fail = []
        self.warn = []

    def f(self, name, msg):
        self.fail.append((name, msg))

    def w(self, name, msg):
        self.warn.append((name, msg))


def main():
    game = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'out')
    r = Report()
    src = locres.load(os.path.join(out, 'work', 'x', LOC))
    table = trdb.load(os.path.join(HERE, 'tr', 'ru.tsv'))
    en = {(i['ns'], i['k']): i for i in src['items']}
    import build
    overrides = build.load_hash_overrides(os.path.join(HERE, 'tr', 'asset_hash.tsv'))
    for k, (old, new) in overrides.items():
        if k in en and en[k]['sh'] == old:
            en[k] = dict(en[k], sh=new)
        elif k in en:
            r.f('override', f'{k}: stock hash changed, review tr/asset_hash.tsv')
    ctx_path = os.path.join(HERE, 'cache', 'assettext.json')
    asset_src = {}
    if os.path.exists(ctx_path):
        for a in json.load(open(ctx_path)):
            if a.get('src') is not None:
                asset_src.setdefault(a['key'], a['src'])

    # 1. every translation belongs to a current source string
    for k, (sh, ru) in table.items():
        if k in en:
            if en[k]['sh'] != sh:
                r.f('stale', f'{k}: source changed since translation')
        elif k[1] in asset_src:
            if uehash.str_crc32(asset_src[k[1]]) != sh:
                r.f('stale', f'{k}: asset source changed since translation')
        elif asset_src:
            r.f('orphan', f'{k}: key not found in game')
        else:
            r.w('asset-only', f'{k}: run scan_assets.py to verify this asset-only key')

    # 2. coverage of player-facing strings
    for k, i in en.items():
        if k in table or k[0] in SKIP_NS or not re.search('[A-Za-z]{2}', i['s']):
            continue
        words = [w.rstrip('-') for w in re.findall(r'[A-Za-z][A-Za-z\-]*', re.sub(r'\{[^}]*\}|<[^>]*>', '', i['s']))]
        words = [w for w in words if w != 'x']
        if not words or all(w in LATIN_OK for w in words):
            continue
        r.f('untranslated', f'{k}: {i["s"][:80]!r}')

    texts = {}
    for k, (sh, ru) in table.items():
        s = en[k]['s'] if k in en else asset_src.get(k[1], '')
        texts[k] = (s, ru)

    for k, (s, ru) in texts.items():
        # 3. markup, arguments, line breaks
        if placeholders(s) != placeholders(ru):
            r.f('markup', f'{k}: {s[:60]!r} -> {ru[:60]!r}')
        if s.count('\n') != ru.count('\n') and '\n' in s:
            r.w('linebreaks', f'{k}: {s.count(chr(10))} vs {ru.count(chr(10))}: {ru[:60]!r}')
        # 4. edge whitespace must be preserved (UI concatenation relies on it)
        if (s[:1].isspace(), s[-1:].isspace()) != (ru[:1].isspace(), ru[-1:].isspace()):
            r.f('whitespace', f'{k}: {s!r} -> {ru!r}')
        # 5. voice-over speaker prefix
        if k[0] == 'VoiceOver':
            m = re.match(r'^([A-Za-z]+): ', s)
            if m and not ru.startswith(SPEAKERS.get(m.group(1), '?') + ': '):
                r.f('speaker', f'{k}: {ru[:40]!r}')
        # 6. leftover Latin words
        plain = re.sub(r'\{[^}]*\}|<[^>]*>|\|plural\([^)]*\)|https?://\S+|discord\.gg/\S+', '', ru)
        plain = re.sub(r'\d+[A-Za-z]+-?', '', plain)   # 3D-, 2X, 30S
        plain = re.sub(r'\[[A-Z/]{1,5}\]', '', plain)  # key hints like [A/D], [E]
        for wd in re.findall(r'[A-Za-z][A-Za-z\-]*', plain):
            if wd.rstrip('-') not in LATIN_OK and wd != 'x':
                r.f('latin', f'{k}: {wd!r} in {ru[:70]!r}')
                break
        # 7. known context mistakes
        for pat, why in FORBIDDEN.items():
            if re.search(pat, ru):
                r.f('forbidden', f'{k}: {ru[:60]!r} ({why})')
        # 8. typography
        if '  ' in ru.strip() and '  ' not in s:
            r.w('double space', f'{k}: {ru[:60]!r}')
        if re.search(r'\s[,.!?:;]', ru) and not re.search(r'\s[,.!?:;]', s):
            r.w('space before punctuation', f'{k}: {ru[:60]!r}')
        # 9. overflow risk for short UI labels (buttons, headers, tabs)
        if k[0] != 'VoiceOver' and 0 < len(s) <= 24 and '\n' not in s:
            limit = max(int(len(s) * 1.7), len(s) + 8)
            if len(ru) > limit:
                r.w('long label', f'{k}: {len(s)}->{len(ru)} {s!r} -> {ru!r}')
        if s.isupper() and any(c.isalpha() for c in s) and ru != ru.upper():
            r.w('case', f'{k}: source is uppercase: {ru[:50]!r}')

    # 10. every character used must exist in every patched font
    used = set(''.join(ru for _, ru in table.values()))
    used = {c for c in used if not unicodedata.category(c).startswith('C')}
    stage = os.path.join(out, 'work', 'pak')
    font_dir = os.path.join(stage, 'WFO/Content/ReleaseContent/UI/Foundation/Fonts/Saira')
    fonts = sorted(os.listdir(font_dir))
    if len(fonts) != 18:
        r.f('fonts', f'expected 18 Saira faces, found {len(fonts)}')
    for fn in fonts:
        raw = open(os.path.join(font_dir, fn), 'rb').read()
        n = struct.unpack('<I', raw[:4])[0]
        if len(raw) != n + 8:
            r.f('fonts', f'{fn}: bad ufont container')
            continue
        import io
        cmap = TTFont(io.BytesIO(raw[4:4 + n])).getBestCmap()
        missing = sorted(c for c in used if ord(c) not in cmap and not c.isspace())
        if missing:
            r.f('glyphs', f'{fn}: missing {"".join(missing)!r}')

    # 11. built locres and pak
    built = locres.load(os.path.join(stage, LOC))
    b = {(i['ns'], i['k']): i for i in built['items']}
    for k, i in en.items():
        if k not in b or b[k]['sh'] != i['sh']:  # i['sh'] already includes overrides
            r.f('locres', f'{k}: missing or hash changed in built locres')
    for i in built['items']:
        if uehash.text_key_hash(i['k']) != i['kh'] or uehash.text_key_hash(i['ns']) != i['nh']:
            r.f('locres', f'{i["k"]}: bad key hash')
    for k, (sh, ru) in table.items():
        if k in b and b[k]['s'] != ru:
            r.f('locres', f'{k}: built text differs from table')
    pak = os.path.join(out, NAME + '.pak')
    ix = paklib.read_index(pak)
    if ix['ver'] != 12 or ix['mount'] != '../../../':
        r.f('pak', f'version {ix["ver"]} mount {ix["mount"]!r}')
    if LOC not in ix['files']:
        r.f('pak', 'locres missing from pak')
    f = open(pak, 'rb')
    for k, e in ix['files'].items():
        f.seek(e['off'] + 53)
        data = f.read(e['un'])
        disk = os.path.join(stage, k)
        if os.path.exists(disk) and open(disk, 'rb').read() != data:
            r.f('pak', f'{k}: content differs from staged file')
    utoc = open(os.path.join(out, NAME + '.utoc'), 'rb').read()
    if len(utoc) != 144 or utoc[:16] != b'-==--==--==--==-' or not os.path.exists(os.path.join(out, NAME + '.ucas')):
        r.f('iostore', 'utoc/ucas missing or malformed (game ignores the pak without them)')

    by = Counter(n for n, _ in r.fail)
    for n, msg in r.fail:
        print('FAIL', n, msg)
    for n, msg in r.warn:
        print('WARN', n, msg)
    total = len(texts)
    print(f'\n{total} translations checked; failures: {dict(by) or 0}; warnings: {dict(Counter(n for n, _ in r.warn)) or 0}')
    return 1 if r.fail else 0


if __name__ == '__main__':
    sys.exit(main())
