import sys,os,collections
sys.path.insert(0,'/tmp')
from extract import *
from parse2 import parse_text2
PANEL_TABS={'acc':'Total accidents','kill':'Persons killed','inj':'Persons injured','fatal':'Fatal accidents',
 'nh_acc':'NH accidents','nh_kill':'NH persons killed','nh_fatal':'NH fatal accidents','sh_acc':'SH accidents','sh_kill':'SH persons killed','sh_fatal':'SH fatal accidents'}
def years_vals(tab,y,prev=None):
    rows,total=(parse_text2 if y==2024 else parse_text)(get(y,T[tab][y][0]))
    mode=collections.Counter(len(v) for v in rows.values()).most_common(1)[0][0]
    out={}
    for st,v in rows.items():
        if all(x==0 for x in v[:4]) and len(v)>=4: yv=[0]*4
        else:
            v=list(v)
            if len(v)<mode and prev and st in prev and y==2024:
                sc0=sum(1 for i,yr in enumerate(range(y-3,y+1)) if v[:4][i:i+1] and v[i] is not None and prev[st].get(yr)==v[i]) if len(v)>=4 else -1
                best=(sc0,v[:4]) if len(v)>=4 else None
                for pos in range(4):
                    cand=(v[:pos]+[None]+v[pos:])[:4]
                    sc=sum(1 for i,yr in enumerate(range(y-3,y+1)) if cand[i] is not None and prev[st].get(yr)==cand[i])
                    if best is None or sc>best[0]: best=(sc,cand)
                v=best[1]; v=v+[None]*(4-len(v))
            yv=v[:4]
        out[st]=dict(zip(range(y-3,y+1),yv))
    tv=None
    if total:
        tt=list(total)[:4]; tv=dict(zip(range(y-3,y+1),tt))
    return out,tv
def realign(out24,out23):
    return out24
def build_panel():
    vals={}  # (tab,state,year)->{report: value}
    totals={}; prev23={}
    for tab in PANEL_TABS:
        for rep in (2022,2023,2024):
            if rep==2024 and not all(os.path.exists(f'/tmp/o24/{p}.txt') for p in T[tab][2024]): continue
            out,tv=years_vals(tab,rep,prev23.get(tab))
            if rep==2023: prev23[tab]=out
            for st,d in out.items():
                for yr,v in d.items(): vals.setdefault((tab,st,yr),{})[rep]=v
            if tv:
                for yr,v in tv.items(): totals.setdefault((tab,yr),{})[rep]=v
    vals.setdefault(('kill','Gujarat',2024),{})[2024]=7717  # read manually from printed Annexure 3 (2024 report p.115)
    vals.setdefault(('inj','Delhi',2024),{})[2024]=5224  # OCR misread 3,224; urban+rural table and national total confirm 5,224
    return vals,totals
if __name__=='__main__':
    vals,totals=build_panel()
    mism=[(k,v) for k,v in vals.items() if len(set(x for x in v.values() if x is not None))>1]
    print(len(vals),len(mism)); print(mism[:15])
    print(totals[('acc',2022)],totals[('acc',2021)],totals[('kill',2022)])
