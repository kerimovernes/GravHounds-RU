import struct
import uehash

MAGIC = bytes.fromhex('0e147475674a03fc4a15909dc3377f1b')


def fs(s):
    if s == '':
        return struct.pack('<i', 1) + b'\0'
    if all(ord(c) < 128 for c in s):
        b = s.encode() + b'\0'
        return struct.pack('<i', len(b)) + b
    b = s.encode('utf-16le') + b'\0\0'
    return struct.pack('<i', -(len(b) // 2)) + b


def write_entries(entries, path, ver=3):
    """Write a version-3 locres. entries: list of (namespace, key, source_hash, text).

    Namespaces keep first-seen order; identical texts share one string-table slot.
    """
    groups = {}
    for ns, key, sh, text in entries:
        groups.setdefault(ns, []).append((key, sh, text))
    table, index, refs = [], {}, {}
    body = bytearray(struct.pack('<I', len(groups)))
    count = 0
    for ns, items in groups.items():
        body += struct.pack('<I', uehash.text_key_hash(ns)) + fs(ns) + struct.pack('<I', len(items))
        for key, sh, text in items:
            if text not in index:
                index[text] = len(table)
                table.append(text)
            i = index[text]
            refs[i] = refs.get(i, 0) + 1
            body += struct.pack('<I', uehash.text_key_hash(key)) + fs(key) + struct.pack('<Ii', sh, i)
            count += 1
    hdr = MAGIC + bytes([ver])
    off = len(hdr) + 8 + 4 + len(body)
    tbl = bytearray(struct.pack('<i', len(table)))
    for i, s in enumerate(table):
        tbl += fs(s) + struct.pack('<i', refs[i])
    with open(path, 'wb') as f:
        f.write(hdr + struct.pack('<qI', off, count) + body + tbl)


def write(d, strs, path):
    """Legacy writer: rewrite a loaded locres replacing its string table."""
    write_entries([(i['ns'], i['k'], i['sh'], strs[i['idx']][0]) for i in d['items']], path, d['ver'])
