"""Map .utoc entry index -> package path using the container directory index."""
import struct,sys
def read(path):
    u=open(path,'rb').read()
    hs,te,cb,cbs,mc,ml,bs,dsz,pc=struct.unpack_from('<9I',u,20)
    seeds,=struct.unpack_from('<I',u,84);np_,=struct.unpack_from('<I',u,96)
    p=hs+te*12+te*10+seeds*4+np_*4+cb*cbs+mc*ml
    d=u[p:p+dsz];q=0
    def i32():
        nonlocal q;v=struct.unpack_from('<i',d,q)[0];q+=4;return v
    def fstr():
        nonlocal q;n=i32()
        if n>=0: s=d[q:q+n].rstrip(b'\0').decode('utf-8','replace');q+=n;return s
        s=d[q:q-2*n].decode('utf-16le').rstrip('\0');q+=-2*n;return s
    mount=fstr()
    dirs=[struct.unpack_from('<4I',d,q+16*i) for i in range(i32())];q+=16*len(dirs)
    files=[struct.unpack_from('<3I',d,q+12*i) for i in range(i32())];q+=12*len(files)
    strs=[fstr() for _ in range(i32())]
    NONE=0xffffffff;out={}
    def walk(di,prefix):
        name,child,sib,ff=dirs[di]
        path=prefix+(strs[name]+'/' if name!=NONE else '')
        f=ff
        while f!=NONE:
            fn,nxt,ud=files[f];out[ud]=path+strs[fn];f=nxt
        c=child
        while c!=NONE:
            walk(c,path);c=dirs[c][2]
    walk(0,mount)
    return out
if __name__=='__main__':
    m=read(sys.argv[1]);print(len(m));[print(k,v) for k,v in list(m.items())[:5]]
