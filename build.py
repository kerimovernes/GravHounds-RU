import sys,os,re,glob,struct
sp=sys.argv[1]; sys.path.insert(0,sp); import locres,locwrite,mkpak
SRC=f'{sp}/x/WFO/Content/Localization/Game/en/Game.locres'; OUTPAK=sys.argv[2]; SRT=sys.argv[3]
SK=re.compile(r"^(COSMO|Finn|Luna|Zane|Dozer|Selene|ECKO): (.+)$",re.S)
NAMES={'COSMO':'КОСМО','Finn':'Финн','Luna':'Луна','Zane':'Зейн','Dozer':'Дозер','Selene':'Селена','ECKO':'ЭККО'}
def un(s): return re.sub(r'\\(.)',lambda m:{'n':'\n','r':'\r','t':'\t','\\':'\\'}[m.group(1)],s)
def rd(p):
    o={}
    if os.path.exists(p):
        for l in open(p,encoding='utf-8',newline='\n'):
            l=l.rstrip('\n')
            if '\t' in l: k,v=l.split('\t',1); o[k]=un(v)
    return o
def pairs(prefix):
    src=rd(f'{sp}/tr/{prefix}.tsv'); ru={}
    for p in sorted(glob.glob(f'{sp}/tr/{prefix}.ru*.tsv')): ru.update(rd(p))
    return {src[k]:v for k,v in ru.items() if k in src}
ui=pairs('ui'); vo={k:pairs('vo_'+k) for k in NAMES}
d=locres.load(SRC); strs=list(d['strs']); miss=0;done=0;bad=[]
vostr=set(i['idx'] for i in d['items'] if i['ns']=='VoiceOver')
ARG=re.compile(r'\{[^{}]*\}|</?[A-Za-z0-9_.]*>|<text [^>]*>')
for n,(s,rc) in enumerate(strs):
    t=None
    if n in vostr:
        m=SK.match(s)
        if m and m.group(2) in vo[m.group(1)]:
            tr=vo[m.group(1)][m.group(2)]; t=f'{NAMES[m.group(1)]}: {tr}'; s=m.group(2)
    elif s in ui: t=ui[s]
    if t is None:
        if re.search('[A-Za-z]',s): miss+=1
        continue
    done+=1
    if sorted(ARG.findall(s))!=sorted(ARG.findall(t)) and not re.search(r'\|plural',s): bad.append((s,t))
    strs[n]=(t,rc)
print('translated table entries',done,'of',len(strs),'; untranslated with letters',miss,'; markup mismatches',len(bad))
for a,b in bad[:60]: print('  MISMATCH',repr(a[:140]),'=>',repr(b[:140]))
LOC='WFO/Content/Localization/Game/en/Game.locres'
os.makedirs(os.path.dirname(f'{sp}/out/pak/{LOC}'),exist_ok=True)
locwrite.write(d,strs,f'{sp}/out/pak/{LOC}')
chk=locres.load(f'{sp}/out/pak/{LOC}'); assert [ (i['ns'],i['k'],i['sh']) for i in chk['items']]==[(i['ns'],i['k'],i['sh']) for i in d['items']]; assert chk['entries']==d['entries']
files={}
for root,_,fn in os.walk(f'{sp}/out/pak'):
    for x in fn:
        p=os.path.join(root,x); files[os.path.relpath(p,f'{sp}/out/pak')]=open(p,'rb').read()
if os.path.exists(SRT): files['WFO/Content/Movies/Intro/GH_introWIP_en.srt']=open(SRT,'rb').read()
print('pak bytes',mkpak.build(files,OUTPAK),'files',len(files))
