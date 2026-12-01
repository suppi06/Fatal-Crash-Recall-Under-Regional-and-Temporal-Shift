import re
from parse import CANON,LOW,NAMES,tonum
NUMRE=re.compile(r'^\d[\d,]*(\.\d+)?$')
def clean_tok(t):
    t=t.strip('|;:.')
    return t
def parse_text2(txt):
    rows={}; total=None; pos={}; lines=txt.split('\n'); used=set()
    for li,ln in enumerate(lines):
        s=ln.replace('|',' ').replace('(*)','').replace('*','')
        low=re.sub(r'\s*&\s*',' & ',s.lower())
        low=re.sub(r'\s+',' ',low)
        best=None
        for n in NAMES:
            m=re.search(r'(?<![a-z])'+re.escape(n)+r'(?![a-z])',low)
            if m and m.start()<=14:
                best=(n,m); break
        tail=None; key=None
        if best:
            key=LOW[best[0]]; tail=low[best[1].end():]
        else:
            m=re.match(r'^\s*total\b(.*)$',low)
            if m and 'accident' not in low[:20]:
                tail=m.group(1)
                toks=[clean_tok(x) for x in tail.split()]
                vals=[tonum(x) if NUMRE.match(x) else None for x in toks if x not in ('',)]
                if len([v for v in vals if v is not None])>=3: total=vals
                continue
            m=re.match(r'^\s*\S{0,3}\s*(29|31)\s*$',low)  # wrapped
            m2=re.match(r'^\s*(29|31)[.\s]+(-?[\d,.\s]+)$',low)
            if m2:
                key=CANON[int(m2.group(1))-1]; tail=m2.group(2)
            else: continue
        nas=len(re.findall(r'\bna\b',tail[:6]))
        toks=[clean_tok(x) for x in tail.split()]
        toks=[x for x in toks if x!='' and x.lower()!='na']
        vals=[]
        for x in toks:
            if NUMRE.match(x): vals.append(tonum(x))
            elif x in ('-','–','—'): vals.append(0)
            elif re.search(r'[A-Za-z0-9$§]',x): vals.append(None)
        vals=[None]*nas+vals
        if sum(v is not None for v in vals)<2: continue
        if key not in rows: rows[key]=vals; pos[key]=li
    # gap fill for rows whose name OCR failed
    for i,c in enumerate(CANON):
        if c in rows or i==0 or i==len(CANON)-1: continue
        a=pos.get(CANON[i-1]); b=pos.get(CANON[i+1])
        if a is None or b is None or b-a<2: continue
        for li in range(a+1,b):
            toks=[clean_tok(x) for x in lines[li].replace('|',' ').split()]
            if len([t for t in toks if NUMRE.match(t)])<3: continue
            alpha=[k for k,t in enumerate(toks[:6]) if re.search(r'[A-Za-z]',t) and not NUMRE.match(t) and t.lower()!='na']
            start=(alpha[-1]+1) if alpha else 1
            vals=[]
            for x in toks[start:]:
                if NUMRE.match(x): vals.append(tonum(x))
                elif x in ('-','–','—'): vals.append(0)
                elif re.search(r'\d',x) or re.fullmatch(r'[A-Za-z$§]{1,3}',x): vals.append(None)
            rows[c]=vals; pos[c]=li; break
    return rows,total
