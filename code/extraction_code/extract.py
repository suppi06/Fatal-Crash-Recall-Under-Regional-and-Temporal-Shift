import sys,json,os
sys.path.insert(0,'/tmp')
from parse import *
P={y:json.load(open(f'/tmp/pages{y}.json')) for y in (2022,2023)}
def get(y,page):
    if y==2024:
        f=f'/tmp/o24/{page}.txt'
        return open(f).read() if os.path.exists(f) else ''
    return P[y][page-1]
# table -> {year: pages}
T={
 'sev':{2022:[141],2023:[149],2024:[172]},
 'acc':{2022:[136],2023:[141],2024:[167]},
 'kill':{2022:[137],2023:[143],2024:[168]},
 'inj':{2022:[138],2023:[145],2024:[169]},
 'fatal':{2022:[139],2023:[147],2024:[170]},
 'nh_acc':{2022:[143],2023:[151],2024:[174]},
 'nh_kill':{2022:[144],2023:[152],2024:[175]},
 'nh_fatal':{2022:[146],2023:[154],2024:[177]},
 'sh_acc':{2022:[154],2023:[166],2024:[185]},
 'sh_kill':{2022:[155],2023:[167],2024:[186]},
 'sh_fatal':{2022:[157],2023:[169],2024:[188]},
 'time':{2022:[204],2023:[236],2024:[235]},
 'helmet':{2022:[196],2023:[224],2024:[227]},
 'belt':{2022:[197],2023:[225],2024:[228]},
 'ur':{2022:[198],2023:[226,227],2024:[229]},
 'ur_fatal':{2022:[199],2023:[228],2024:[230]},
 'viol':{2022:[193,194],2023:[220,221,222],2024:[224,225]},
 'feat':{2022:[164,165,166,167],2023:[181,182,183,184],2024:[194,195]},
 'weather':{2022:[172,173],2023:[191,192,193],2024:[200,201]},
 'impact':{2022:[174,175,176],2023:[194,195,196,197,198],2024:[202,203,204]},
 'lic':{2022:[195],2023:[223],2024:[226]},
 'regveh':{2022:[192],2023:[219],2024:[223]},
}
def run(tab,y):
    pages=T[tab][y]; per=[]
    for p in pages:
        r,tot=parse_text(get(y,p)); per.append((r,tot))
    return per
if __name__=='__main__':
    for tab in T:
        for y in (2022,2023,2024):
            if y==2024: 
                if not all(os.path.exists(f'/tmp/o24/{p}.txt') for p in T[tab][y]): print(tab,y,'pending'); continue
            per=run(tab,y)
            info=[]
            for r,tot in per:
                miss=[c for c in CANON if c not in r]
                ncols=sorted(set(len(v) for v in r.values()))
                info.append((len(r),ncols,len(tot) if tot else None,len(miss)))
            print(tab,y,info)
