import struct
class R:
    def __init__(s,b): s.b=b;s.p=0
    def u32(s): v=struct.unpack_from('<I',s.b,s.p)[0];s.p+=4;return v
    def i32(s): v=struct.unpack_from('<i',s.b,s.p)[0];s.p+=4;return v
    def i64(s): v=struct.unpack_from('<q',s.b,s.p)[0];s.p+=8;return v
    def fs(s):
        n=s.i32()
        if n==0: return ''
        if n>0: v=s.b[s.p:s.p+n-1].decode('latin-1' if False else 'utf-8','replace'); s.p+=n; return v
        v=s.b[s.p:s.p-2*n-2].decode('utf-16le'); s.p+=-2*n; return v
def load(path):
    b=open(path,'rb').read(); r=R(b)
    magic=b[:16]; r.p=16; ver=b[16]; r.p=17
    assert magic.hex()=='0e147475674a03fc4a15909dc3377f1b',magic.hex()
    stroff=r.i64()
    entries=r.u32() if ver>=2 else None
    q=r.p; r.p=stroff; strs=[]
    for _ in range(r.i32()):
        s=r.fs(); rc=r.i32() if ver>=2 else 1; strs.append((s,rc))
    r.p=q
    ns=r.u32(); out=[]
    for _ in range(ns):
        nh=r.u32() if ver>=1 else 0; ns_=r.fs(); nk=r.u32()
        for _ in range(nk):
            kh=r.u32() if ver>=1 else 0; k=r.fs(); sh=r.u32(); idx=r.i32()
            out.append(dict(nh=nh,ns=ns_,kh=kh,k=k,sh=sh,idx=idx,s=strs[idx][0]))
    return dict(ver=ver,entries=entries,items=out,nstr=len(strs),strs=strs)
