import sys,os,json
sys.path.insert(0,'/tmp')
from extract import *
from parse2 import parse_text2
# block spec: list of (prefix, [fields]) ; field '_r' = rank col (dropped)
B5=['acc','killed','inj_g','inj_m','inj_tot']
def blk(prefix,fields=B5): return (prefix,fields)
OS7=['acc','_r','killed','_r','inj_g','inj_m','inj_tot']
SPEC={}
SPEC['sev']={y:[[('sev',['fatal','grievous','minor','noninjury','total'])]] for y in (2022,2023,2024)}
SPEC['time']={y:[[('time',['06_09','09_12','12_15','15_18','18_21','21_24','00_03','03_06','unknown','total'])]] for y in (2022,2023,2024)}
HELM=[('drv',['killed','_r','inj_g','inj_m','inj_tot']),('pas',['killed','_r','inj_g','inj_m','inj_tot'])]
SPEC['helmet']={y:[[('helmet_'+a,f) for a,f in HELM]] for y in (2022,2023,2024)}
SPEC['belt']={y:[[('belt_'+a,f) for a,f in HELM]] for y in (2022,2023,2024)}
UR=[blk('urban'),blk('rural'),blk('urbrur_total')]
SPEC['ur']={2022:[UR],2023:[UR[:2],[UR[2]]],2024:[UR]}  # per-page
SPEC['ur_fatal']={y:[[('fatal_urban',['n']),('fatal_rural',['n']),('fatal_total',['n'])]] for y in (2022,2023,2024)}
SPEC['lic']={y:[[('lic',['valid','learner','without','others','total'])]] for y in (2022,2023,2024)}
V=lambda n:(n,B5)
SPEC['viol']={2022:[[('v_overspeed',OS7),V('v_drunk'),V('v_wrongside')],[V('v_redlight'),V('v_mobile'),V('v_other')]],
              2023:[[('v_overspeed',OS7),V('v_drunk')],[V('v_wrongside'),V('v_redlight')],[V('v_mobile'),V('v_other')]]}
SPEC['viol'][2024]=SPEC['viol'][2022]
F=lambda a,b:[V(a),V(b)]
SPEC['feat']={y:[F('f_straight','f_curved'),F('f_bridge','f_culvert'),F('f_pothole','f_steep'),F('f_roadworks','f_otherfeat')] for y in (2022,2023)}
SPEC['feat'][2024]=[F('f_straight','f_curved')+F('f_bridge','f_culvert'),F('f_pothole','f_steep')+F('f_roadworks','f_otherfeat')]
SPEC['weather']={2022:[[('w_sunny',OS7),V('w_rain'),V('w_fog')],[V('w_hail'),V('w_otherw')]],
                 2023:[[('w_sunny',OS7),V('w_rain')],[V('w_fog'),V('w_hail')],[V('w_otherw')]]}
SPEC['weather'][2024]=SPEC['weather'][2022]
I4=['acc','killed','inj_g','inj_m']
SPEC['impact']={2022:[[('i_ped',I4),('i_bicycle',I4),('i_2w',I4),('i_auto',I4)],[('i_car',I4),('i_truck',I4),('i_bus',I4)],[('i_nonmotor',I4),('i_other',I4),('i_total',I4)]],
                2023:[[('i_ped',I4),('i_bicycle',I4)],[('i_2w',I4),('i_auto',I4)],[('i_car',I4),('i_truck',I4)],[('i_bus',I4),('i_nonmotor',I4)],[('i_other',I4),('i_total',I4)]]}
SPEC['impact'][2024]=SPEC['impact'][2022]
MFT=['m','f','total']
RU1=[('ru_ped',MFT),('ru_bicycle',MFT),('ru_2w',MFT+['_r']),('ru_auto',MFT),('ru_car',MFT)]
RU2=[('ru_truck',MFT),('ru_bus',MFT),('ru_nonmotor',MFT),('ru_other',MFT)]
SPEC['roaduser']={y:[RU1,RU2] for y in (2022,2023,2024)}
T['roaduser']={2022:[181,182],2023:[204,205],2024:[208,209]}
def flat(blocks):
    cols=[]
    for pre,fields in blocks:
        for f in fields: cols.append(None if f=='_r' else (pre+'_'+f if f!='n' else pre))
    return cols
def fit(vals,cols):
    n=len(cols); ranks=[i for i,c in enumerate(cols) if c is None]
    if len(vals)==n: return vals,None
    if len(vals)==n-len(ranks):
        out=[];it=iter(vals)
        for c in cols: out.append(None if c is None else next(it))
        return out,None
    return None,f'len {len(vals)} vs {n}'
def repair(d,flags,st,y):
    keys=list(d)
    def trio(a,g,m):
        vals=[d.get(a),d.get(g),d.get(m)]
        if vals.count(None)==1:
            if vals[0] is None and vals[1] is not None and vals[2] is not None: d[a]=vals[1]+vals[2]
            elif vals[1] is None and vals[0] is not None and vals[2] is not None: d[g]=vals[0]-vals[2]
            elif vals[2] is None and vals[0] is not None and vals[1] is not None: d[m]=vals[0]-vals[1]
        elif None not in vals and vals[0]!=vals[1]+vals[2]:
            flags.append((st,y,a,'injured total != grievous+minor')); 
    for k in keys:
        if k.endswith('_inj_tot'):
            pre=k[:-8]; trio(k,pre+'_inj_g',pre+'_inj_m')
    def total(tk,parts):
        vs=[d.get(p) for p in parts]; t=d.get(tk)
        if t is None and None not in vs: d[tk]=sum(vs)
        elif t is not None and vs.count(None)==1:
            i=vs.index(None); d[parts[i]]=t-sum(x for x in vs if x is not None)
        elif t is not None and None not in vs and sum(vs)!=t: flags.append((st,y,tk,'sum of parts != total'))
    total('time_total',[f'time_{k}' for k in ('06_09','09_12','12_15','15_18','18_21','21_24','00_03','03_06','unknown')])
    total('lic_total',[f'lic_{k}' for k in ('valid','learner','without','others')])
    total('sev_total',[f'sev_{k}' for k in ('fatal','grievous','minor','noninjury')])
    for m in ('acc','killed','inj_tot','inj_g','inj_m'):
        if f'urbrur_total_{m}' in d: total(f'urbrur_total_{m}',[f'urban_{m}',f'rural_{m}'])
    if 'fatal_total' in d: total('fatal_total',['fatal_urban','fatal_rural'])
def build():
    data={}; qa=[]; tot={}; flags=[]; rawtot={}; keypage={}
    for tab,spec in SPEC.items():
        for y in (2022,2023,2024):
            pages=T[tab][y]
            if y==2024 and not all(os.path.exists(f'/tmp/o24/{p}.txt') for p in pages): continue
            for pi,p in enumerate(pages):
                blocks=spec[y][pi]; cols=flat(blocks)
                rows,total=(parse_text2 if y==2024 else parse_text)(get(y,p))
                miss=[c for c in CANON if c not in rows]
                if miss: qa.append((tab,y,p,'missing states',miss))
                if total: rawtot[(y,p)]=[x for x in total if x is not None]
                for st,vals in rows.items():
                    if tab=='ur_fatal' and len(vals)==2: vals=[vals[0],None,vals[1]]
                    v,err=fit(vals,cols)
                    if err: qa.append((tab,y,p,st,err)); continue
                    for c,x in zip(cols,v):
                        if c: data.setdefault((st,y),{})[c]=x; keypage[(y,c)]=p
                if total:
                    v,err=fit(total,cols)
                    if v: 
                        for c,x in zip(cols,v):
                            if c: tot.setdefault(y,{})[c]=x
    for (st,y),d in data.items(): repair(d,flags,st,y)
    build.flags=flags
    ver={}
    for (y,c),p in keypage.items():
        sm=sum((dd.get(c) or 0) for (s,yy),dd in data.items() if yy==y)
        rt=rawtot.get((y,p))
        if rt is None: ver[(y,c)]=(None,sm,None)
        else: ver[(y,c)]=(sm in set(rt) or sm==0,sm,None)
    global RAWTOT; RAWTOT=rawtot
    build.ver=ver; build.keypage=keypage
    return data,qa,tot
if __name__=='__main__':
    data,qa,tot=build()
    print(len(data)); 
    for q in qa: print(q)
    import pickle; pickle.dump((data,qa,tot),open('/tmp/data.pkl','wb'))
