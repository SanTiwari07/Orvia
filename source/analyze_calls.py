"""Recompute the NYCT aggregates in this research. No individual-level records requested.

python source/analyze_calls.py             Reproduce the summary from the saved aggregate snapshot.
python source/analyze_calls.py --refresh   Check public NY data against it. Never overwrite the snapshot.
"""
from pathlib import Path
import csv, sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence'/'nyct_monthly.csv'
fields=['month','reservations_received','reservations_answered','reservations_avg_speed_s','control_received','control_answered','control_avg_speed_s','planning_complaints','same_day_complaints']
def live():
    import requests
    def get(tid,params):
        r=requests.get('https://data.ny.gov/resource/'+tid+'.json',params=params,timeout=40)
        r.raise_for_status()
        return r.json()
    calls=get('6r5t-chrj',{'$limit':5000})
    complaints=get('re4e-8rv8',{'$where':"date >= '2026-01-01T00:00:00.000' AND date < '2026-12-01T00:00:00.000'",'$limit':50000})
    assert len(complaints)<50000 and len(calls)<5000
    assert max(x['date'][:10] for x in complaints)=='2026-11-30'
    missing=[x for x in complaints if not x.get('category')]
    print('Uncategorized records left out of category totals:',len(missing),'rows representing',sum(int(x['complaints']) for x in missing),'complaints')
    results=[]
    for m in range(1,12):
        ym=f'2026-{m:02d}'
        row={'month':ym}
        for typ,prefix in [('Reservations','reservations'),('Transit Control','control')]:
            matches=[x for x in calls if x['month'][:7]==ym and x['call_type']==typ]
            assert len(matches)==1
            x=matches[0]
            for name,target in [('calls_received','received'),('calls_picked_up','answered'),('average_answer_speed','avg_speed_s')]:
                row[prefix+'_'+target]=int(x[name])
        for cat,col in [('Travel Planning (Res)','planning_complaints'),('Travel Services (Same Day)','same_day_complaints')]:
            values=[int(x['complaints']) for x in complaints if x['date'][:7]==ym and x.get('category')==cat]
            assert values, (ym,cat)
            row[col]=sum(values)
        results.append(row)
    return results
def saved():
    with OUT.open(encoding='utf-8-sig',newline='') as fh:
        return [{k:v if k=='month' else int(v) for k,v in x.items()} for x in csv.DictReader(fh)]
def stats(rows):
    assert len(rows)==len(set(x['month'] for x in rows))==11
    for p in ['reservations','control']:
        rec=sum(r[p+'_received'] for r in rows)
        ans=sum(r[p+'_answered'] for r in rows)
        assert all(r[p+'_received']>=r[p+'_answered']>=0 for r in rows)
        print(p, 'received',f'{rec:,}', 'picked up', f'{ans:,}', 'difference',f'{rec-ans:,}','pickup share',f'{ans/rec:.2%}')
        print(p,'monthly answer speed, seconds', [r[p+'_avg_speed_s'] for r in rows])
    for c in fields[-2:]:
        print(c, sum(r[c] for r in rows))
    print('U07, U08 | Metropolitan Transportation Authority / State of New York | Jan-Nov 2026')
    print('The two complaint categories do not isolate wrong-trip changes. Calls do not count distinct riders.')
if __name__=='__main__':
    if '--refresh' in sys.argv or not OUT.exists():
        new=live()
        if OUT.exists():
            print('Public revision check:', 'same aggregates' if new==saved() else 'revised data, saved report values unchanged')
        else:
            with OUT.open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.DictWriter(f,fieldnames=fields)
                w.writeheader()
                w.writerows(new)
    stats(saved())

