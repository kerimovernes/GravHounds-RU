import sys,re,json,collections
sys.path.insert(0,sys.argv[1]); import locres
d=locres.load(sys.argv[2]); it=d['items']
SKIPNS={'NiagaraWidgetTrackEditor','NiagaraUIRenderer','NiagaraWidgetDetailCustomization','NiagaraWidgetSpawnSection','StaticMeshLODSettings','K2Node','FBugSplatRuntimeModule'}
SK=re.compile(r"^(COSMO|Finn|Luna|Zane|Dozer|Selene|ECKO): (.+)$",re.S)
def esc(s): return s.replace('\\','\\\\').replace('\r','\\r').replace('\n','\\n').replace('\t','\\t')
ui={};vo=collections.defaultdict(dict)
for i in it:
    s=i['s']
    if i['ns'] in SKIPNS or not re.search('[A-Za-z]',s): continue
    if i['ns']=='VoiceOver':
        m=SK.match(s); vo[m.group(1)].setdefault(m.group(2),1)
    else: ui.setdefault(s,1)
ul=sorted(ui,key=lambda s:(s.lower()))
with open('tr/ui.tsv','w') as f:
    for n,s in enumerate(ul): f.write(f"u{n}\t{esc(s)}\n")
for k,v in vo.items():
    with open(f'tr/vo_{k}.tsv','w') as f:
        for n,s in enumerate(v): f.write(f"{k[0].lower()}{n}\t{esc(s)}\n")
print('ui',len(ul),sum(len(s) for s in ul)); print({k:(len(v),sum(map(len,v))) for k,v in vo.items()})
