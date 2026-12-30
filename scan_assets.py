"""Scan the game's IoStore assets for FText records (namespace, key, source text).

usage: python3 -I scan_assets.py /path/to/GravHounds
Writes cache/assettext.json, used by tests.py, tr_set.py and review.py.
Takes several minutes: every export chunk is decompressed with the game's own Oodle.
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import findrva, assettext


def main():
    game = sys.argv[1]
    exe = os.path.join(game, 'WFO/Binaries/Win64/WFOSteam-Win64-Shipping.exe')
    utoc = os.path.join(game, 'WFO/Content/Paks/pakchunk0-Windows.utoc')
    bin_ = os.path.join(HERE, 'keyscan')
    if not os.path.exists(bin_):
        subprocess.run(['gcc', '-O1', '-w', '-o', bin_, os.path.join(HERE, 'keyscan.c')], check=True)
    os.makedirs(os.path.join(HERE, 'cache'), exist_ok=True)
    raw = os.path.join(HERE, 'cache', 'keyctx.tsv')
    with open(raw, 'w') as out:
        subprocess.run([bin_, exe, f'{findrva.find_rva(exe):x}', utoc, utoc[:-5]], stdout=out, check=True)
    recs = assettext.parse(raw, utoc)
    json.dump(recs, open(os.path.join(HERE, 'cache', 'assettext.json'), 'w'))
    os.remove(raw)
    print(len(recs), 'text records')


if __name__ == '__main__':
    main()
