"""Write a local review sheet (English + Russian + asset context). Not for the repo."""
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import locres, trdb
OUT = os.path.join(HERE, 'out', 'work', 'x', 'WFO/Content/Localization/Game/en/Game.locres')
items = locres.load(OUT)['items']; table = trdb.load(os.path.join(HERE, 'tr', 'ru.tsv'))
ctx = collections.defaultdict(set)
for a in json.load(open(os.path.join(HERE, 'cache', 'assettext.json'))):
    ctx[a['key']].add(a['asset'].rsplit('/', 1)[-1].replace('.uasset', '').replace('.umap', ''))
with open(sys.argv[1], 'w', encoding='utf-8') as f:
    for i in items:
        k = (i['ns'], i['k'])
        ru = table.get(k, (0, ''))[1]
        f.write('\t'.join([trdb.esc(i['ns']), i['k'], ','.join(sorted(ctx.get(i['k'], [])))[:90], trdb.esc(i['s']), trdb.esc(ru)]) + '\n')
