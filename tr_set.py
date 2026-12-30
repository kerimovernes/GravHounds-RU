"""Apply translation edits by key.

usage: python3 -I tr_set.py edits.tsv
edits.tsv lines: namespace<TAB>key<TAB>russian   (namespace may be empty; escapes \\n \\r \\t)
The source hash is taken from the game's locres, or from cache/assettext.json for keys
that only exist in assets.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import locres, trdb, uehash
OUT = os.path.join(HERE, 'out', 'work', 'x', 'WFO/Content/Localization/Game/en/Game.locres')
en = {(i['ns'], i['k']): i for i in locres.load(OUT)['items']}
asset = {}
p = os.path.join(HERE, 'cache', 'assettext.json')
if os.path.exists(p):
    for a in json.load(open(p)):
        if a.get('src') is not None: asset.setdefault((a['ns'] or '', a['key']), a['src'])
path = os.path.join(HERE, 'tr', 'ru.tsv'); table = trdb.load(path); n = 0
for line in open(sys.argv[1], encoding='utf-8'):
    line = line.rstrip('\n')
    if not line or line.startswith('#'): continue
    ns, key, ru = line.split('\t')
    k = (trdb.unesc(ns), key)
    if k in en: sh = en[k]['sh']
    elif k in asset: sh = uehash.str_crc32(asset[k])
    else: raise SystemExit(f'unknown key {k}')
    table[k] = (sh, trdb.unesc(ru)); n += 1
trdb.save(path, table); print('applied', n, 'total', len(table))
