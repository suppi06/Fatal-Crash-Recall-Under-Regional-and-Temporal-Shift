import sys,pickle
sys.path.insert(0,'/tmp')
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
F,colof,row_of,flast,have24,qa,qr,EXCL,FLAGS,lab,VER=pickle.load(open('/tmp/meta.pkl','rb'))
wb=load_workbook('/tmp/stage1.xlsx')
FONT='Arial'; HF=PatternFill('solid',start_color='0F3D3E'); hf=Font(name=FONT,bold=True,color='FFFFFF',size=10); bf=Font(name=FONT,size=10); bb=Font(name=FONT,size=10,bold=True)
def sheet_table(name,headers,rows,widths):
    ws=wb.create_sheet(name)
    for i,h in enumerate(headers,1):
        c=ws.cell(1,i,h); c.fill=HF; c.font=hf; c.alignment=Alignment(wrap_text=True,vertical='center')
    for r,row in enumerate(rows,2):
        for i,v in enumerate(row,1):
            c=ws.cell(r,i,v); c.font=bf; c.alignment=Alignment(wrap_text=True,vertical='top')
    for i,w in enumerate(widths,1): ws.column_dimensions[chr(64+i)].width=w
    ws.freeze_panes='A2'; return ws
# Source map
src=[
('Total accidents / persons killed / persons injured by state','Annexures 2, 3, 4','2022: PDF pp.136-138; 2023: pp.141-146; 2024: pp.167-169','Panel_2019_2024'),
('Fatal accidents by state','Annexure 5','2022: p.139; 2023: p.147; 2024: p.170','Panel_2019_2024'),
('National Highway accidents, killed, fatal accidents','Annexures 9, 10, 12','2022: pp.143,144,146; 2023: pp.151,152,154; 2024: pp.174,175,177','Panel_2019_2024'),
('State Highway accidents, killed, fatal accidents','Annexures 14, 15, 17','2022: pp.154,155,157; 2023: pp.166,167,169; 2024: pp.185,186,188','Panel_2019_2024'),
('Accident type (fatal / grievous / minor / non-injury)','Annexure 7','2022: p.141; 2023: p.149; 2024: p.172','State_Year_Features'),
('Time of occurrence','Annexure 42','2022: p.204; 2023: p.236; 2024: p.235','State_Year_Features'),
('Helmet non-use','Annexure 37','2022: p.196; 2023: p.224; 2024: p.227','State_Year_Features'),
('Seatbelt non-use','Annexure 38','2022: p.197; 2023: p.225; 2024: p.228','State_Year_Features'),
('Urban / rural accidents','Annexure 39','2022: p.198; 2023: pp.226-227; 2024: p.229','State_Year_Features'),
('Fatal accidents urban / rural','Annexure 40','2022: p.199; 2023: p.228; 2024: p.230','State_Year_Features'),
('Driver licence type','Annexure 36','2022: p.195; 2023: p.223; 2024: p.226','State_Year_Features'),
('Traffic-rule violations','Annexure 35','2022: pp.193-194; 2023: pp.220-222; 2024: pp.224-225','State_Year_Features'),
('Road features','Annexure 22','2022: pp.164-167; 2023: pp.181-184; 2024: pp.194-195','State_Year_Features'),
('Weather condition','Annexure 25','2022: pp.172-173; 2023: pp.191-193; 2024: pp.200-201','State_Year_Features'),
('Impacting vehicle / object','Annexure 26','2022: pp.174-176; 2023: pp.194-198; 2024: pp.202-204','State_Year_Features'),
('Persons killed by road-user category','Annexure 29','2022: pp.181-182; 2023: pp.204-205; 2024: pp.208-209','State_Year_Features'),
]
sheet_table('Source_Map',['Data','Annexure (MoRTH report)','PDF page numbers in the uploaded files','Workbook sheet'],src,[52,26,70,24])
# Excluded
ex=[(y,lab.get(k,k),sm,'Sum of OCR-read state values did not match any printed national total, so the whole 2024 column was left blank rather than risk wrong numbers. Fill from the report PDF if needed.') for y,k,sm in EXCL]
sheet_table('2024_Excluded_Columns',['Year','Column','Sum of OCR values (not trusted)','Reason'],ex,[8,60,22,90])
# Flags
fl=[(st,y,lab.get(k,k),msg) for st,y,k,msg in FLAGS]
sheet_table('Source_Inconsistencies',['State / UT','Year','Column','Issue seen when checking the table against its own totals'],fl,[34,8,56,60])
# Dictionary
dd=[]
for g,l,k in F: dd.append((l,g,k))
sheet_table('Column_Guide',['Column (as shown in State_Year_Features row 2)','Group (row 1)','Internal key'],dd,[60,40,30])
# README
rd=wb['README']
lines=[
('Road accidents in India – state-wise dataset extracted from MoRTH reports',True),
('Source: Ministry of Road Transport and Highways, Transport Research Wing, "Road Accidents in India" 2022, 2023 and 2024 (the three PDFs provided).',False),
('Unit of data: state / UT level yearly counts (36 states and UTs). This is aggregate data, not individual accident records.',False),
('',False),
('Sheets',True),
('Panel_2019_2024 – accidents, fatal accidents, persons killed/injured, National and State Highway counts for each state and year (latest report used for each year). Ratio columns are formulas.',False),
('State_Year_Features – 2022-2024 state-year table of severity, time of day, helmet/seatbelt non-use, urban/rural, licence, violations, road features, weather, impacting vehicle, road-user deaths.',False),
('State_Descriptors – formulas that turn the counts into state profile ratios (highway share, night share, two-wheeler share of deaths, helmet non-use, over-speeding share, etc.) for the state-descriptor / meta-model idea.',False),
('QA_Checks – for every column: sum of the states (formula) against the national total printed in the report.',False),
('2024_Excluded_Columns – 2024 columns left blank because the scanned pages could not be read reliably.',False),
('Source_Inconsistencies – places where the report\'s own numbers do not add up (e.g. injured total ≠ grievous + minor).',False),
('Source_Map, Column_Guide – where each table came from and what each column means.',False),
('',False),
('How 2024 was read',True),
('The 2022 and 2023 annexures are text and were read directly. The 2024 annexures are scanned page images, so they were read with OCR. A 2024 column is kept only if the sum of its state values equals a national total printed in the report; otherwise the column is blank (see 2024_Excluded_Columns).',False),
('A few single cells in kept 2024 columns were repaired using row identities (e.g. total injured = grievous + minor). Spot-check important 2024 values against the PDF.',False),
('',False),
('Notes and limits',True),
('Dadra & Nagar Haveli and Daman & Diu is shown as one UT in all years. Ladakh has no values for years before it became a UT.',False),
('Other-road accidents in Panel_2019_2024 are calculated as total minus NH minus SH.',False),
('2022 weather columns do not reconcile to the printed national totals in the source tables themselves; values are as printed by state.',False),
('Blank cell = value not available or not trusted. It is not zero.',False),
('Manual corrections in Panel_2019_2024 (2024): Gujarat persons killed = 7,717 (read from the printed page); Delhi persons injured = 5,224 (OCR misread 3,224; the urban+rural table and the national total both confirm 5,224). Mizoram SH fatal accidents 2024 left blank (unreadable).',False),
]
for i,(t,b) in enumerate(lines,1):
    c=rd.cell(i,1,t); c.font=Font(name=FONT,size=12 if b else 10,bold=b); c.alignment=Alignment(wrap_text=True,vertical='top')
rd.column_dimensions['A'].width=140
wb.move_sheet('README',offset=-wb.index(wb['README']))
order=['README','Panel_2019_2024','State_Year_Features','State_Descriptors','QA_Checks','2024_Excluded_Columns','Source_Inconsistencies','Source_Map','Column_Guide']
wb._sheets=[wb[n] for n in order]
wb.save('/mnt/user-data/outputs/India_Road_Accidents_State_Data_2022-2024.xlsx')
print('saved')
