import sys,shutil,os,itertools,copy
sys.path.insert(0,'/tmp')
import build_data as BD
BPAGES=[202,203,204,208,226,227,228,229,230,235]
CHOICE={202:'b',203:'a',204:'b',208:'b',226:'a',227:'b',228:'b',229:'a',230:'a',235:'b'}
def setpass(sel):
    for p in BPAGES:
        src='/tmp/o24b' if sel[p]=='b' else '/tmp/o24a'
        shutil.copy(f'{src}/{p}.txt',f'/tmp/o24/{p}.txt')
def full_build():
    d,qa,tot=BD.build()
    return d,qa,tot,copy.deepcopy(BD.build.ver),dict(BD.build.keypage),list(BD.build.flags),dict(BD.build.rawtot) if hasattr(BD.build,'rawtot') else None
def merged():
    setpass(CHOICE); d1,qa,tot,ver1,kp,flags,_=full_build()
    alt={p:('a' if CHOICE[p]=='b' else 'b') for p in BPAGES}
    # alt only meaningful if alt file valid
    for p in BPAGES:
        if p==203 or p==209: alt[p]=CHOICE[p]
    setpass(alt); d2,_,_,ver2,_,_,_=full_build()
    setpass(CHOICE); d1,qa,tot,ver1,kp,flags,_=full_build()
    # raw totals tokens
    rt=BD.RAWTOT
    resolved=0; unresolved=0
    cols=set()
    for (st,y),dd in d1.items():
        if y!=2024: continue
        for c,v in dd.items():
            v2=d2.get((st,y),{}).get(c)
            if v2 is not None and v2!=v: cols.add(c)
    for c in sorted(cols):
        if ver1[(2024,c)][0] is True: continue
        p=kp[(2024,c)]; toks=set(rt.get((2024,p),[]))
        conf=[st for (st,y),dd in d1.items() if y==2024 and d2.get((st,y),{}).get(c) not in (None,dd.get(c))]
        base=sum((dd.get(c) or 0) for (st,y),dd in d1.items() if y==2024)
        if len(conf)>14 or not toks: unresolved+=1; continue
        found=None
        for mask in itertools.product((0,1),repeat=len(conf)):
            s=base
            for m,st in zip(mask,conf):
                if m: s+=(d2[(st,2024)][c]-(d1[(st,2024)].get(c) or 0))
            if s in toks and s!=0:
                if found is not None and found!=mask: found='amb'; break
                found=mask
        if found and found!='amb':
            for m,st in zip(found,conf):
                if m: d1[(st,2024)][c]=d2[(st,2024)][c]
            resolved+=1
        else: unresolved+=1
    return d1,qa,tot,ver1,kp,flags,resolved,unresolved
