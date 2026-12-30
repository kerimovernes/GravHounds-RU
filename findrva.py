"""Find the RVA of OodleLZ_Decompress inside the game executable.

The function is located through RIP-relative LEA references to its own
error-message strings, then resolved to the enclosing function via .pdata.
"""
import bisect
import re
import struct
import sys

PATTERNS = (b'oo2::OodleLZ_Decompress\0',
            b'OODLE ERROR : OodleLZ_Decompress : decoder memory given')


def find_rva(exe_path):
    b = open(exe_path, 'rb').read()
    pe = struct.unpack_from('<I', b, 0x3c)[0]
    nsec = struct.unpack_from('<H', b, pe + 6)[0]
    opt = struct.unpack_from('<H', b, pe + 20)[0]
    secs = []
    for i in range(nsec):
        o = pe + 24 + opt + 40 * i
        name = b[o:o + 8].rstrip(b'\0').decode()
        vs, va, rs, rp = struct.unpack_from('<IIII', b, o + 8)
        secs.append((name, va, vs, rp, rs))

    def file_to_rva(off):
        for s in secs:
            if s[3] <= off < s[3] + s[4]:
                return off - s[3] + s[1]

    pdata = next(s for s in secs if s[0] == '.pdata')
    funcs = sorted(struct.unpack_from('<III', b, pdata[3] + i)[:2]
                   for i in range(0, pdata[4] - 11, 12))
    starts = [f[0] for f in funcs]
    text = next(s for s in secs if s[0] == '.text')
    code = b[text[3]:text[3] + text[4]]
    found = None
    for pat in PATTERNS:
        m = re.search(re.escape(pat), b)
        if not m:
            continue
        target = file_to_rva(m.start())
        hits = set()
        for mm in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', code):
            j = mm.start() + 3
            if text[1] + j + 4 + struct.unpack_from('<i', code, j)[0] == target:
                hits.add(funcs[bisect.bisect_right(starts, text[1] + j) - 1][0])
        if len(hits) != 1 or (found is not None and hits != {found}):
            raise SystemExit(f'ambiguous decoder location for {pat!r}: {sorted(map(hex, hits))}')
        found = hits.pop()
    if found is None:
        raise SystemExit('decoder not found')
    return found


if __name__ == '__main__':
    print(f'{find_rva(sys.argv[1]):x}')
