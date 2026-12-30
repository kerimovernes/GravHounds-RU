import sys,struct,glob,os,re
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
root,outroot=sys.argv[1],sys.argv[2]
S='WFO/Content/ReleaseContent/UI/Foundation/Fonts/Saira/'
R='Engine/Content/Slate/Fonts/Roboto-%s.ttf'
W={'Regular':'Regular','Medium':'Medium','SemiBold':'Medium','Bold':'Bold','ExtraBold':'Black','Black':'Black'}
CHARS=[0x401,0x451,0x2116]+list(range(0x410,0x450))
cache={}
def rob(n):
    if n not in cache: cache[n]=TTFont(f'{root}/{R%n}')
    return cache[n]
for p in sorted(glob.glob(f'{root}/{S}*.ufont')):
    name=os.path.basename(p)[:-6]; weight=name.split('-')[1]
    raw=open(p,'rb').read(); n=struct.unpack('<I',raw[:4])[0]; tail=raw[4+n:]
    tmp=f'{outroot}/_t.ttf'; open(tmp,'wb').write(raw[4:4+n])
    f=TTFont(tmp,recalcTimestamp=False); r=rob(W[weight])
    su=f['head'].unitsPerEm; ru=r['head'].unitsPerEm
    cm=f.getBestCmap(); sh=f['hmtx']; rm=r['hmtx']; rc=r.getBestCmap()
    ys=f['OS/2'].sCapHeight/r['OS/2'].sCapHeight
    # horizontal scale: match Saira's average of H,n,o advance widths
    keys=[ord(c) for c in 'HEOnoea']
    xs=sum(sh[cm[k]][0] for k in keys)/sum(rm[rc[k]][0] for k in keys)
    gs=r.getGlyphSet(); order=f.getGlyphOrder(); glyf=f['glyf']; added=0
    for c in CHARS:
        if c in cm or c not in rc: continue
        gn=f'cyr{c:04X}'; rec=DecomposingRecordingPen(gs); gs[rc[c]].draw(rec)
        pen=TTGlyphPen(None); rec.replay(TransformPen(pen,(xs,0,0,ys,0,0)))
        g=pen.glyph(); order.append(gn); glyf[gn]=g
        g.recalcBounds(glyf)
        sh[gn]=(round(rm[rc[c]][0]*xs), g.xMin if g.numberOfContours else 0)
        for t in f['cmap'].tables:
            if t.isUnicode(): t.cmap[c]=gn
        added+=1
    f.setGlyphOrder(order)
    if 'post' in f: f['post'].formatType=3.0
    for t in ('DSIG','fpgm','prep','cvt ','hdmx','VDMX','LTSH'):
        pass
    f['OS/2'].ulUnicodeRange1|=1<<9
    f.save(tmp); b=open(tmp,'rb').read(); os.remove(tmp)
    dst=f'{outroot}/{S}{name}.ufont'; os.makedirs(os.path.dirname(dst),exist_ok=True)
    open(dst,'wb').write(struct.pack('<I',len(b))+b+tail)
    print(name,'added',added,'xs %.3f ys %.3f'%(xs,ys),len(b))
