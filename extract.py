import sys,struct,subprocess,os
sp=sys.argv[3]; sys.path.insert(0,sp)
import paklib,findrva
P,exe=sys.argv[1],sys.argv[2]; outdir=sys.argv[4]; want=sys.argv[5:]
ix=paklib.read_index(P); f=open(P,'rb'); RVA=f'{findrva.find_rva(exe):x}'
for w in want:
    e=ix['files'][w]; dst=os.path.join(outdir,w); os.makedirs(os.path.dirname(dst),exist_ok=True)
    f.seek(e['off']); h=f.read(53+4+16*max(e['nb'],1)+5)
    if e['cm']==0:
        open(dst,'wb').write(h[:0]); f.seek(e['off']+53); open(dst,'wb').write(f.read(e['un'])); print(w,'raw');continue
    n=struct.unpack_from('<I',h,48)[0]; 
    tmp=dst+'.blk'; rem=e['un']
    with open(tmp,'wb') as o:
        for i in range(n):
            s,en=struct.unpack_from('<QQ',h,52+16*i); f.seek(e['off']+s); d=f.read(en-s); raw=min(rem,e['bs'] or rem); rem-=raw
            o.write(struct.pack('<II',len(d),raw)+d)
    r=subprocess.run([os.path.join(sp,'oodec'),exe,RVA,tmp,dst],capture_output=True,text=True); print(w,r.returncode,r.stdout.strip(),r.stderr.strip()); os.remove(tmp)
