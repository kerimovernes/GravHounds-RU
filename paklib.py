import struct
MAGIC=0x5A6F12E1
class R:
    def __init__(s,b): s.b=b; s.p=0
    def u32(s): v=struct.unpack_from('<I',s.b,s.p)[0]; s.p+=4; return v
    def i32(s): v=struct.unpack_from('<i',s.b,s.p)[0]; s.p+=4; return v
    def u64(s): v=struct.unpack_from('<Q',s.b,s.p)[0]; s.p+=8; return v
    def raw(s,n): v=s.b[s.p:s.p+n]; s.p+=n; return v
    def fstr(s):
        n=s.i32()
        if n==0: return ''
        if n>0: return s.raw(n).rstrip(b'\0').decode('utf-8','replace')
        return s.raw(-n*2)[:-2].decode('utf-16le')
def read_index(path):
    f=open(path,'rb'); f.seek(0,2); sz=f.tell(); f.seek(sz-2048); t=f.read()
    i=t.rfind(struct.pack('<I',MAGIC))
    ver,io,isz=struct.unpack_from('<IQQ',t,i+4)
    comp=[t[i+44+32*k:i+76+32*k].rstrip(b'\0').decode() for k in range(5)]
    f.seek(io); r=R(f.read(isz))
    mount=r.fstr(); n=r.i32(); seed=r.u64()
    if r.i32(): r.u64(); r.u64(); r.raw(20)
    assert r.i32()==1
    do,ds=r.u64(),r.u64(); r.raw(20)
    enc=r.raw(r.i32())
    f.seek(do); d=R(f.read(ds))
    out={}
    for _ in range(d.i32()):
        dn=d.fstr()
        for _ in range(d.i32()):
            fn=d.fstr(); o=d.i32()
            e=R(enc); e.p=o
            b=e.u32()
            off=e.u32() if b&(1<<31) else e.u64()
            un=e.u32() if b&(1<<30) else e.u64()
            cm=(b>>23)&0x3f
            cs=un
            if cm: cs=e.u32() if b&(1<<29) else e.u64()
            nb=(b>>6)&0xffff; bs=b&0x3f
            bs=e.u32() if bs==0x3f else bs<<11
            enc_f=(b>>22)&1
            blocks=[]
            if nb>0 and not(nb==1 and not enc_f):
                blocks=[e.u32() for _ in range(nb)]
            out[(dn+fn).lstrip('/')]=dict(off=off,un=un,cs=cs,cm=cm,nb=nb,bs=bs,enc=enc_f,blocks=blocks)
    return dict(ver=ver,mount=mount,comp=comp,files=out,n=n)
