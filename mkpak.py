import struct,hashlib,os,sys,zlib
MAGIC=0x5A6F12E1
def fnv64path(path,seed):
    h=(0xcbf29ce484222325+seed)&(2**64-1)
    for b in path.lower().encode('utf-16le'):
        h^=b; h=(h*0x100000001b3)&(2**64-1)
    return h
def fstr(s):
    b=s.encode()+b'\0'; return struct.pack('<i',len(b))+b
def fname(s):
    b=s.encode(); return struct.pack('<i',len(b))+b
def build(files,out,ver=12):
    # files: {relpath: bytes}
    seed=zlib.crc32(os.path.basename(out).lower().encode('utf-16le'))
    w=bytearray(); enc=bytearray(); offs={}
    for path in sorted(files):
        d=files[path]; off=len(w); sha=hashlib.sha1(d).digest()
        w+=struct.pack('<QQQI',0,len(d),len(d),0)+sha+b'\0'+struct.pack('<I',0)+d
        offs[path]=len(enc)
        enc+=struct.pack('<III',(1<<31)|(1<<30)|(1<<29),off,len(d))
    # path hash index
    phi=bytearray(struct.pack('<Q',len(files))) if False else bytearray(struct.pack('<I',len(files)))
    for p,o in offs.items(): phi+=struct.pack('<Qi',fnv64path(p,seed),o)
    # full directory index
    dirs={}
    for p,o in offs.items():
        dn,fn=p.rsplit('/',1); dirs.setdefault(dn+'/',{})[fn]=o
        parts=dn.split('/')
        for i in range(1,len(parts)): dirs.setdefault('/'.join(parts[:i])+'/',{})
    dirs.setdefault('/',{})
    fdi=bytearray(struct.pack('<I',len(dirs)))
    for dn,fl in dirs.items():
        fdi+=fstr(dn)+struct.pack('<I',len(fl))
        for fn,o in fl.items(): fdi+=fname(fn)+struct.pack('<i',o)
    phi+=fdi
    base=len(w)
    def prim(po,fo):
        i=bytearray(fstr('../../../'))+struct.pack('<IQ',len(files),seed)
        i+=struct.pack('<IQQ',1,po,len(phi))+hashlib.sha1(phi).digest()
        i+=struct.pack('<IQQ',1,fo,len(fdi))+hashlib.sha1(fdi).digest()
        i+=struct.pack('<I',len(enc))+enc+struct.pack('<I',0)
        return i
    plen=len(prim(0,0)); po=base+plen; fo=po+len(phi)
    pi=prim(po,fo)
    w+=pi+phi+fdi
    foot=b'\0'*16+b'\0'+struct.pack('<IIQQ',MAGIC,ver,base,len(pi))+hashlib.sha1(pi).digest()
    foot+=b'Oodle'.ljust(32,b'\0')+b'\0'*(32*4)
    w+=foot
    open(out,'wb').write(w)
    return len(w)
