import sys;sys.path.insert(0,sys.argv[1]);import locres,locwrite
src=sys.argv[2];d=locres.load(src);locwrite.write(d,d['strs'],'out/rt.locres')
a=open(src,'rb').read();b=open('out/rt.locres','rb').read();print('roundtrip identical',a==b,len(a),len(b))
if a!=b:
    i=next(k for k in range(min(len(a),len(b))) if a[k]!=b[k]);print(i,a[i-16:i+32].hex(),b[i-16:i+32].hex())
