"""Apply review edits.

Lines:  T<TAB>english<TAB>russian   -> every non-voice-over key with this English text
        K<TAB>keyprefix<TAB>russian -> keys starting with prefix (must be unambiguous per English text)
        V<TAB>keyprefix<TAB>russian -> same, but allowed for voice-over keys
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import locres, trdb
en = locres.load(os.path.join(HERE, 'out/work/x/WFO/Content/Localization/Game/en/Game.locres'))['items']
path = os.path.join(HERE, 'tr', 'ru.tsv'); table = trdb.load(path); n = 0; errs = []
for ln, line in enumerate(open(sys.argv[1], encoding='utf-8'), 1):
    line = line.rstrip('\n')
    if not line or line.startswith('#'): continue
    mode, what, ru = line.split('\t'); ru = trdb.unesc(ru); what = trdb.unesc(what) if mode == 'T' else what
    if mode == 'T': hits = [i for i in en if i['s'] == what and i['ns'] != 'VoiceOver']
    else: hits = [i for i in en if i['k'].startswith(what) and (mode == 'V' or i['ns'] != 'VoiceOver')]
    if not hits: errs.append(f'line {ln}: no match for {what!r}'); continue
    if mode != 'T' and len({i['s'] for i in hits}) > 1: errs.append(f'line {ln}: ambiguous prefix {what!r}'); continue
    for i in hits: table[(i['ns'], i['k'])] = (i['sh'], ru); n += 1
if errs: raise SystemExit('\n'.join(errs))
trdb.save(path, table); print('updated', n, 'entries')
