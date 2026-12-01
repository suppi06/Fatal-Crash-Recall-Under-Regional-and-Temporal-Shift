import re,json
CANON=['Andhra Pradesh','Arunachal Pradesh','Assam','Bihar','Chhattisgarh','Goa','Gujarat','Haryana','Himachal Pradesh','Jharkhand','Karnataka','Kerala','Madhya Pradesh','Maharashtra','Manipur','Meghalaya','Mizoram','Nagaland','Odisha','Punjab','Rajasthan','Sikkim','Tamil Nadu','Telangana','Tripura','Uttarakhand','Uttar Pradesh','West Bengal','Andaman & Nicobar Islands','Chandigarh','Dadra & Nagar Haveli and Daman & Diu','Delhi','Jammu & Kashmir','Ladakh','Lakshadweep','Puducherry']
ALIASES={'a & n islands':'Andaman & Nicobar Islands','a&n islands':'Andaman & Nicobar Islands','andaman & nicobar islands':'Andaman & Nicobar Islands','andaman and nicobar islands':'Andaman & Nicobar Islands','andaman & nicobar':'Andaman & Nicobar Islands',
 'd & n haveli and daman & diu':'Dadra & Nagar Haveli and Daman & Diu','d&n haveli and daman & diu':'Dadra & Nagar Haveli and Daman & Diu','dadra & nagar haveli and daman & diu':'Dadra & Nagar Haveli and Daman & Diu','d & n haveli & daman & diu':'Dadra & Nagar Haveli and Daman & Diu','dadra and nagar haveli and daman and diu':'Dadra & Nagar Haveli and Daman & Diu','d & n haveli':'Dadra & Nagar Haveli and Daman & Diu','daman & diu':'Dadra & Nagar Haveli and Daman & Diu','dadra & nagar haveli':'Dadra & Nagar Haveli and Daman & Diu',
 'jammu and kashmir':'Jammu & Kashmir','j & k':'Jammu & Kashmir','pondicherry':'Puducherry','orissa':'Odisha','delhi ut':'Delhi','nct of delhi':'Delhi','chhattisgarh':'Chhattisgarh','chattisgarh':'Chhattisgarh','uttrakhand':'Uttarakhand','haveli and daman':'Dadra & Nagar Haveli and Daman & Diu','haveli and':'Dadra & Nagar Haveli and Daman & Diu','nicobar islands':'Andaman & Nicobar Islands'}
LOW={c.lower():c for c in CANON}; LOW.update(ALIASES)
NAMES=sorted(LOW,key=len,reverse=True)
NUM=re.compile(r'^\(?-?[\d,]+(?:\.\d+)?\)?%?$')
def tonum(tok):
    t=tok.replace(',','').replace('(','').replace(')','').replace('%','')
    try: return float(t) if '.' in t else int(t)
    except: return None
def parse_text(txt):
    rows={}; total=None
    lines=txt.split('\n')
    for ln in lines:
        s=ln.strip()
        if not s: continue
        s2=re.sub(r'[|]',' ',s); s2=re.sub(r'\(\*+\)|\*','',s2)
        m=re.match(r'^(\d{1,2})?\s*([A-Za-z&][A-Za-z&. ]*?)\s+(-?\d[\d,.\s\-%]*)$',s2)
        if not m:
            m2=re.match(r'^(29|31)\s+(-?\d[\d,.\s\-%]*)$',s2)
            if m2:
                key=CANON[int(m2.group(1))-1]
                vals=[tonum(x) for x in m2.group(2).split()]; vals=[v for v in vals if v is not None]
                rows.setdefault(key,vals)
            continue
        name=re.sub(r'\s+',' ',m.group(2)).strip().lower(); name=re.sub(r'\s*&\s*',' & ',name)
        nums=m.group(3).split()
        if name in ('total','grand total','all india','india'):
            total=[tonum(x) for x in nums]; continue
        key=None; nas=0
        if name in LOW: key=LOW[name]
        else:
            for n in NAMES:
                if name.startswith(n) or name==n:
                    key=LOW[n]; nas=sum(1 for w in name[len(n):].split() if w=='na'); break
        if key is None: continue
        vals=[tonum(x) if x not in ('-','–') else 0 for x in nums]
        vals=[None]*nas+[v for v in vals if v is not None]
        if key not in rows: rows[key]=vals
    return rows,total
