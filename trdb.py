"""Key-based translation table.

tr/ru.tsv columns: namespace, key, source hash (hex), Russian text.
Escapes in text: \\n \\r \\t \\\\ . English text is never stored here; it is
read from the game's en/Game.locres at build time, and the source hash
detects strings changed by game updates.
"""
import re

HEADER = 'namespace\tkey\tsrchash\tru'


def esc(s):
    return s.replace('\\', '\\\\').replace('\r', '\\r').replace('\n', '\\n').replace('\t', '\\t')


def unesc(s):
    return re.sub(r'\\(.)', lambda m: {'n': '\n', 'r': '\r', 't': '\t', '\\': '\\'}[m.group(1)], s)


def load(path):
    out = {}
    with open(path, encoding='utf-8', newline='\n') as f:
        lines = f.read().split('\n')
    assert lines[0] == HEADER, 'bad header in ' + path
    for n, line in enumerate(lines[1:], 2):
        if not line:
            continue
        ns, key, sh, ru = line.split('\t')
        k = (unesc(ns), key)
        assert k not in out, f'{path}:{n}: duplicate key {k}'
        out[k] = (int(sh, 16), unesc(ru))
    return out


def save(path, table):
    rows = sorted(table.items(), key=lambda kv: (kv[0][0], kv[0][1]))
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(HEADER + '\n')
        for (ns, key), (sh, ru) in rows:
            f.write(f'{esc(ns)}\t{key}\t{sh:08x}\t{esc(ru)}\n')
