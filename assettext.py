"""Parse FText records (namespace, key, source) captured by keyscan around each key."""
import struct,sys,json,collections
sys.path.insert(0,'.');import tocdir,locres,uehash
def fstr_at(b,p):
    n=struct.unpack_from('<i',b,p)[0]
    if n==0: return '',p+4
    if 0<n<20000:
        raw=b[p+4:p+4+n]
        if len(raw)<n or raw[-1]!=0: return None,p
        return raw[:-1].decode('utf-8','replace'),p+4+n
    if -20000<n<0:
        raw=b[p+4:p+4-2*n]
        if len(raw)< -2*n or raw[-2:]!=b'\0\0': return None,p
        return raw[:-2].decode('utf-16le','replace'),p+4-2*n
    return None,p
def ns_before(b,kp):
    # namespace FString ends exactly at kp; try plausible lengths
    for L in range(1,300):
        p=kp-4-L
        if p<0: break
        if struct.unpack_from('<i',b,p)[0]==L and b[kp-1]==0:
            s=b[p+4:kp-1]
            try: return s.decode('ascii')
            except: pass
        q=kp-4-2*L
        if q>=0 and struct.unpack_from('<i',b,q)[0]==-L and b[kp-2:kp]==b'\0\0':
            return b[q+4:kp-2].decode('utf-16le','replace')
    return None
def parse(path_keyctx,utoc):
    paths=tocdir.read(utoc);out=[]
    for line in open(path_keyctx):
        e,k,off,h=line.rstrip('\n').split('\t');b=bytes.fromhex(h);kp=int(off)
        src,_=fstr_at(b,kp+37)
        out.append(dict(asset=paths.get(int(e),'?'),key=k,ns=ns_before(b,kp),src=src))
    return out
