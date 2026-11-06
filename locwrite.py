import struct
def fs(s):
    if s=='' : return struct.pack('<i',1)+b'\0'
    if all(ord(c)<128 for c in s):
        b=s.encode()+b'\0'; return struct.pack('<i',len(b))+b
    b=s.encode('utf-16le')+b'\0\0'; return struct.pack('<i',-(len(b)//2))+b
def write(d,strs,path,magic=bytes.fromhex('0e147475674a03fc4a15909dc3377f1b')):
    body=bytearray(); groups=[]; 
    for it in d['items']:
        if not groups or groups[-1][0]!=(it['nh'],it['ns']): groups.append(((it['nh'],it['ns']),[]))
        groups[-1][1].append(it)
    body+=struct.pack('<I',len(groups))
    for (nh,ns),its in groups:
        body+=struct.pack('<I',nh)+fs(ns)+struct.pack('<I',len(its))
        for it in its:
            body+=struct.pack('<I',it['kh'])+fs(it['k'])+struct.pack('<Ii',it['sh'],it['idx'])
    hdr=magic+bytes([d['ver']]); off=len(hdr)+8+4+len(body)
    tbl=bytearray(struct.pack('<i',len(strs)))
    for s,rc in strs: tbl+=fs(s)+struct.pack('<i',rc)
    open(path,'wb').write(hdr+struct.pack('<qI',off,d['entries'])+body+tbl)
