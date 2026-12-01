import sys,pickle
sys.path.insert(0,'/tmp')
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter as L
from parse import CANON
from build_data import build
from panel import build_panel,PANEL_TABS
import merge, build_data as BD
data,qa,tot,VER,KP,FLAGS,RES,UNRES=merge.merged()
VER=dict(VER)
for (y,c),p in KP.items():
    if y!=2024: continue
    sm=sum((dd.get(c) or 0) for (st,yy),dd in data.items() if yy==2024)
    rt=set(BD.RAWTOT.get((2024,p),[]))
    VER[(y,c)]=((sm in rt) or sm==0 if rt else None, sm, None)
EXCL=[]
for (y,k),(ok,sm,_) in sorted(VER.items()):
    if y==2024 and ok is False:
        EXCL.append((y,k,sm))
        for (st,yy),dd in data.items():
            if yy==2024: dd.pop(k,None)
vals,ptot=build_panel()
YEARS=[2022,2023,2024]
have24=any(y==2024 for (_,y) in data)
FONT='Arial'
HF=PatternFill('solid',start_color='0F3D3E'); SUB=PatternFill('solid',start_color='C8DCDA'); ALT=PatternFill('solid',start_color='EEF4F3')
hfont=Font(name=FONT,bold=True,color='FFFFFF',size=10); bfont=Font(name=FONT,size=10); bold=Font(name=FONT,size=10,bold=True)
thin=Side(style='thin',color='C8DCDA'); border=Border(bottom=thin)
def hdr(ws,row,labels,start=1,fill=HF,font=hfont):
    for i,l in enumerate(labels):
        c=ws.cell(row=row,column=start+i,value=l); c.fill=fill; c.font=font
        c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
STATE_ORDER=CANON
# ---------- feature columns (label,key)
def cols_for(prefix,label,keys):
    return [(f'{label} – {k[1]}',f'{prefix}_{k[0]}') for k in keys]
F=[]  # (group,label,key)
def add(group,label,key): F.append((group,label,key))
for k,l in [('fatal','Fatal accidents'),('grievous','Grievous-injury accidents'),('minor','Minor-injury accidents'),('noninjury','Non-injury accidents'),('total','Total accidents (Annex 7)')]: add('Severity of accidents',l,f'sev_{k}')
for k,l in [('06_09','06–09 h (day)'),('09_12','09–12 h (day)'),('12_15','12–15 h (day)'),('15_18','15–18 h (day)'),('18_21','18–21 h (night)'),('21_24','21–24 h (night)'),('00_03','00–03 h (night)'),('03_06','03–06 h (night)'),('unknown','Time unknown'),('total','Total')]: add('Accidents by time of day',l,f'time_{k}')
for g,p,n in (('Helmet non-use','helmet','Helmet'),('Seatbelt non-use','belt','Seatbelt')):
    for r,rl in (('drv','drivers'),('pas','passengers')):
        add(g,f'{n} non-use – {rl} killed',f'{p}_{r}_killed'); add(g,f'{n} non-use – {rl} injured (total)',f'{p}_{r}_inj_tot')
for a,al in (('urban','Urban'),('rural','Rural')):
    add('Urban / rural',f'{al} – accidents',f'{a}_acc'); add('Urban / rural',f'{al} – persons killed',f'{a}_killed'); add('Urban / rural',f'{al} – persons injured',f'{a}_inj_tot')
add('Urban / rural','Urban – fatal accidents','fatal_urban'); add('Urban / rural','Rural – fatal accidents','fatal_rural'); add('Urban / rural','Total fatal accidents (urban+rural)','fatal_total')
for k,l in [('valid','Valid permanent licence'),('learner',"Learner's licence"),('without','Without licence'),('others','Others / not known'),('total','Total')]: add('Driver licence – accidents',l,f'lic_{k}')
for k,l in [('overspeed','Over-speeding'),('drunk','Drunken driving / alcohol & drugs'),('wrongside','Driving on wrong side'),('redlight','Jumping red light'),('mobile','Use of mobile phone'),('other','Other violations')]:
    add('Traffic violations',f'{l} – accidents',f'v_{k}_acc'); add('Traffic violations',f'{l} – persons killed',f'v_{k}_killed'); add('Traffic violations',f'{l} – persons injured',f'v_{k}_inj_tot')
for k,l in [('straight','Straight road'),('curved','Curved road'),('bridge','Bridge'),('culvert','Culvert'),('pothole','Potholes'),('steep','Steep grade'),('roadworks','Ongoing road works'),('otherfeat','Other road feature')]:
    add('Road features',f'{l} – accidents',f'f_{k}_acc'); add('Road features',f'{l} – persons killed',f'f_{k}_killed'); add('Road features',f'{l} – persons injured',f'f_{k}_inj_tot')
for k,l in [('sunny','Sunny / clear'),('rain','Rainy'),('fog','Foggy & misty'),('hail','Hail / sleet'),('otherw','Other weather')]:
    add('Weather',f'{l} – accidents',f'w_{k}_acc'); add('Weather',f'{l} – persons killed',f'w_{k}_killed'); add('Weather',f'{l} – persons injured',f'w_{k}_inj_tot')
for k,l in [('ped','Pedestrian'),('bicycle','Bicycle'),('2w','Two-wheeler'),('auto','Auto-rickshaw'),('car','Car / taxi / van / LMV'),('truck','Truck / lorry'),('bus','Bus'),('nonmotor','Other non-motorised (e-rickshaw etc.)'),('other','Other / unknown')]:
    add('Impacting vehicle / object',f'{l} – accidents',f'i_{k}_acc'); add('Impacting vehicle / object',f'{l} – persons killed',f'i_{k}_killed')
for k,l in [('ped','Pedestrian'),('bicycle','Bicycle'),('2w','Two-wheeler'),('auto','Auto-rickshaw'),('car','Car / taxi / van / LMV'),('truck','Truck / lorry'),('bus','Bus'),('nonmotor','Other non-motorised'),('other','Other')]:
    add('Victims killed by road-user category',f'{l} – killed (total)',f'ru_{k}_total'); 
    if k in('2w','ped'): add('Victims killed by road-user category',f'{l} – killed (female)',f'ru_{k}_f')
# ---------- sheets
wb=Workbook()
# README placeholder first
rd=wb.active; rd.title='README'
# --- Panel sheet
pw=wb.create_sheet('Panel_2019_2024')
PC=[('acc','Total accidents'),('fatal','Fatal accidents'),('kill','Persons killed'),('inj','Persons injured'),('nh_acc','NH accidents'),('nh_fatal','NH fatal accidents'),('nh_kill','NH persons killed'),('sh_acc','SH accidents'),('sh_fatal','SH fatal accidents'),('sh_kill','SH persons killed')]
hdr(pw,1,['State / UT','Year']+[c[1] for c in PC]+['Other-road accidents (calc.)','Persons killed per 100 accidents','Fatal accidents % of total','NH share of accidents %','NH share of fatal accidents %','Source report(s)'])
pyears=[2019,2020,2021,2022,2023]+([2024] if have24 else [])
pyears=[y for y in range(2019,2025) if any((t,s,y) in vals for t,s in [('acc','Kerala')])]
r=2
def pick(tab,st,y):
    d=vals.get((tab,st,y))
    if not d: return None,None
    order=([y] if y in d else [])+sorted(r for r in d if r!=y)
    for rep in order:
        if d.get(rep) is not None: return d[rep],rep
    return None,None
for st in STATE_ORDER:
    for y in pyears:
        pw.cell(r,1,st); pw.cell(r,2,y); srcs=set()
        for j,(tab,_) in enumerate(PC):
            v,rep=pick(tab,st,y)
            if v is not None: pw.cell(r,3+j,v); srcs.add(rep)
        pw.cell(r,13,f'=IF(OR(C{r}="",G{r}="",J{r}=""),"",C{r}-G{r}-J{r})')
        pw.cell(r,14,f'=IF(OR(C{r}="",C{r}=0,E{r}=""),"",E{r}/C{r}*100)')
        pw.cell(r,15,f'=IF(OR(C{r}="",C{r}=0,D{r}=""),"",D{r}/C{r}*100)')
        pw.cell(r,16,f'=IF(OR(C{r}="",C{r}=0,G{r}=""),"",G{r}/C{r}*100)')
        pw.cell(r,17,f'=IF(OR(D{r}="",D{r}=0,H{r}=""),"",H{r}/D{r}*100)')
        pw.cell(r,18,', '.join(f'MoRTH {x}' for x in sorted(srcs)))
        r+=1
plast=r-1
for row in pw.iter_rows(min_row=2,max_row=plast):
    for c in row:
        c.font=bfont
        if c.column in (14,15,16,17): c.number_format='0.0'
        elif c.column>=3 and c.column<=13: c.number_format='#,##0'
pw.freeze_panes='C2'; pw.column_dimensions['A'].width=34; pw.column_dimensions['B'].width=7
for c in range(3,19): pw.column_dimensions[L(c)].width=14
pw.column_dimensions['R'].width=18; pw.row_dimensions[1].height=45
# --- Features sheet
fw=wb.create_sheet('State_Year_Features')
hdr(fw,1,['State / UT','Year']+[f[0] for f in F],fill=SUB,font=bold)
hdr(fw,2,['','']+[f[1] for f in F])
fw.row_dimensions[2].height=62
row_of={}
r=3
for st in STATE_ORDER:
    for y in YEARS:
        if y==2024 and not have24: continue
        fw.cell(r,1,st); fw.cell(r,2,y); row_of[(st,y)]=r
        d=data.get((st,y),{})
        for j,(g,l,k) in enumerate(F):
            v=d.get(k)
            if v is not None: fw.cell(r,3+j,v)
        r+=1
flast=r-1
for row in fw.iter_rows(min_row=3,max_row=flast):
    for c in row: c.font=bfont; c.number_format='#,##0'
fw.freeze_panes='C3'; fw.column_dimensions['A'].width=34; fw.column_dimensions['B'].width=7
for c in range(3,3+len(F)): fw.column_dimensions[L(c)].width=13
colof={k:L(3+j) for j,(g,l,k) in enumerate(F)}
# --- Descriptors sheet (formulas)
dw=wb.create_sheet('State_Descriptors')
DESC=[
 ('Fatal accidents % of all accidents',lambda c,r:f"=IFERROR({c['sev_fatal']}/{c['sev_total']}*100,\"\")"),
 ('Persons killed per 100 accidents',lambda c,r:f"=IFERROR(SUMIFS(Panel_2019_2024!$E:$E,Panel_2019_2024!$A:$A,A{r},Panel_2019_2024!$B:$B,B{r})/{c['sev_total']}*100,\"\")"),
 ('Highway (NH) share of accidents %',lambda c,r:f"=IFERROR(SUMIFS(Panel_2019_2024!$G:$G,Panel_2019_2024!$A:$A,A{r},Panel_2019_2024!$B:$B,B{r})/{c['sev_total']}*100,\"\")"),
 ('State Highway (SH) share of accidents %',lambda c,r:f"=IFERROR(SUMIFS(Panel_2019_2024!$J:$J,Panel_2019_2024!$A:$A,A{r},Panel_2019_2024!$B:$B,B{r})/{c['sev_total']}*100,\"\")"),
 ('Rural share of accidents %',lambda c,r:f"=IFERROR({c['rural_acc']}/({c['urban_acc']}+{c['rural_acc']})*100,\"\")"),
 ('Night-time share of accidents % (18–06 h)',lambda c,r:f"=IFERROR(({c['time_18_21']}+{c['time_21_24']}+{c['time_00_03']}+{c['time_03_06']})/{c['time_total']}*100,\"\")"),
 ('Two-wheeler share of persons killed %',lambda c,r:f"=IFERROR({c['ru_2w_total']}/SUMIFS(Panel_2019_2024!$E:$E,Panel_2019_2024!$A:$A,A{r},Panel_2019_2024!$B:$B,B{r})*100,\"\")"),
 ('Pedestrian share of persons killed %',lambda c,r:f"=IFERROR({c['ru_ped_total']}/SUMIFS(Panel_2019_2024!$E:$E,Panel_2019_2024!$A:$A,A{r},Panel_2019_2024!$B:$B,B{r})*100,\"\")"),
 ('Helmet non-use: deaths per 100 two-wheeler deaths',lambda c,r:f"=IFERROR(({c['helmet_drv_killed']}+{c['helmet_pas_killed']})/{c['ru_2w_total']}*100,\"\")"),
 ('Seatbelt non-use: deaths per 100 car-occupant deaths',lambda c,r:f"=IFERROR(({c['belt_drv_killed']}+{c['belt_pas_killed']})/{c['ru_car_total']}*100,\"\")"),
 ('Over-speeding share of accidents %',lambda c,r:f"=IFERROR({c['v_overspeed_acc']}/{c['sev_total']}*100,\"\")"),
 ('Drunk-driving share of accidents %',lambda c,r:f"=IFERROR({c['v_drunk_acc']}/{c['sev_total']}*100,\"\")"),
 ('Learner / no-licence share of accidents %',lambda c,r:f"=IFERROR(({c['lic_learner']}+{c['lic_without']})/{c['lic_total']}*100,\"\")"),
 ('Curved-road share of accidents %',lambda c,r:f"=IFERROR({c['f_curved_acc']}/{c['sev_total']}*100,\"\")"),
 ('Pothole share of accidents %',lambda c,r:f"=IFERROR({c['f_pothole_acc']}/{c['sev_total']}*100,\"\")"),
 ('Rain / fog share of accidents %',lambda c,r:f"=IFERROR(({c['w_rain_acc']}+{c['w_fog_acc']})/{c['sev_total']}*100,\"\")"),
 ('Night highway hint: night share × NH share /100',lambda c,r:None),
]
DESC=DESC[:-1]
hdr(dw,1,['State / UT','Year']+[d[0] for d in DESC]); dw.row_dimensions[1].height=62
r=2
for st in STATE_ORDER:
    for y in YEARS:
        if y==2024 and not have24: continue
        fr=row_of[(st,y)]
        dw.cell(r,1,st); dw.cell(r,2,y)
        c={k:f"State_Year_Features!{v}{fr}" for k,v in colof.items()}
        for j,(n,fn) in enumerate(DESC):
            cell=dw.cell(r,3+j,fn(c,r)); cell.number_format='0.0'
        r+=1
dlast=r-1
for row in dw.iter_rows(min_row=2,max_row=dlast):
    for c in row: c.font=bfont
dw.freeze_panes='C2'; dw.column_dimensions['A'].width=34; dw.column_dimensions['B'].width=7
for c in range(3,3+len(DESC)): dw.column_dimensions[L(c)].width=15
# --- QA sheet
qw=wb.create_sheet('QA_Checks')
hdr(qw,1,['Column (State_Year_Features)','Year','Sum of states (formula)','Printed national total matched','Difference','Status'])
qr=2
lab={k:(g+': '+l) for g,l,k in F}
for y in YEARS:
    if y==2024 and not have24: continue
    for g,l,k in F:
        v=VER.get((y,k))
        if v is None: continue
        ok,sm,_=v; col=colof[k]
        qw.cell(qr,1,lab[k]); qw.cell(qr,2,y)
        qw.cell(qr,3,f'=SUMIFS(State_Year_Features!{col}$3:{col}${flast},State_Year_Features!$B$3:$B${flast},B{qr})')
        if y==2024 and ok is False: status='EXCLUDED - OCR could not be verified'; qw.cell(qr,6,status)
        else:
            if ok: qw.cell(qr,4,sm)
            qw.cell(qr,5,f'=IF(D{qr}="","",C{qr}-D{qr})')
            qw.cell(qr,6,f'=IF(D{qr}="","{"source total does not reconcile" if ok is False else "no printed total located"}",IF(E{qr}=0,"OK","CHECK"))')
        qr+=1
for row in qw.iter_rows(min_row=2,max_row=qr-1):
    for c in row: c.font=bfont
    for c in row[2:5]: c.number_format='#,##0'
qw.column_dimensions['A'].width=70
for c in 'BCDEF': qw.column_dimensions[c].width=22
qw.freeze_panes='A2'
pickle.dump((F,colof,row_of,flast,have24,qa,qr,EXCL,FLAGS,lab,VER),open('/tmp/meta.pkl','wb'))
wb.save('/tmp/stage1.xlsx')
print('saved',flast,plast,dlast,qr,have24,len(F))
