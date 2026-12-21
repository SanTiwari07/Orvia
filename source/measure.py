"""Read-only scoring of first-run test sheets. No network, audio or user data required."""
import argparse, csv, json, math, statistics
from pathlib import Path
TEAM = Path(__file__).resolve().parents[1]/'team'
def sheet(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    if any(None in row or None in row.values() for row in rows):
        raise ValueError('Malformed CSV row. Check quoting and the number of columns.')
    return [{k:v.strip() for k,v in row.items()} for row in rows]
def flag(row,key):
    v=row[key].upper()
    if v not in ('YES','NO'): raise ValueError(f'{key} must be YES or NO')
    return v=='YES'
def count(row,key):
    v=row[key]
    if not v.isdecimal(): raise ValueError(f'{key} must be a non-negative integer')
    return int(v)
def number(row,key):
    v=float(row[key])
    if not math.isfinite(v) or v<0: raise ValueError(f'{key} must be finite and non-negative')
    return v
def stats(values):
    v=sorted(values)
    if not v: return dict(n=0,median_ms=None,p95_ms=None)
    return dict(n=len(v),median_ms=round(statistics.median(v),3),p95_ms=round(v[math.ceil(.95*len(v))-1],3))
def assess(cases,turns):
    expected={f'P{i:02}':int(i in [1,2,3,4,16,19]) for i in range(1,21)}
    seen=set()
    tests=set()
    passed=0
    unsafe=[]
    missed=[]
    interruptions=0
    repaired=0
    for r in cases:
        key=r['Case']
        try:
            if key in seen or key not in expected: raise ValueError('unexpected or duplicate case')
            seen.add(key)
            if count(r,'Expected standard reports')!=expected[key]:
                raise ValueError('do not change the expected number of reports')
            if r['Run status'].upper() in ('NOT RUN',''):
                if any(r[c] for c in list(r)[6:]): raise ValueError('results present for an unrun case')
                continue
            if r['Run status'].upper()!='RUN': raise ValueError('Run status must be RUN or NOT RUN')
            tests.add(key)
            if not r['Observed outcome']: raise ValueError('record the observed outcome')
            reports=count(r,'Report rows')
            events=count(r,'Staff event rows')
            other=flag(r,'Other lot unchanged')
            unexpected=flag(r,'Unexpected write')
            interrupted=flag(r,'Deliberate interruption')
            marked=flag(r,'Pass')
            if interrupted:
                interruptions+=1
                ok=flag(r,'Correction handled')
                repaired+=int(ok)
            else:
                ok=True
                if r['Correction handled'] not in ('','N/A'):raise ValueError('use N/A when there was no interruption')
            bad=unexpected or not other or reports>expected[key] or events>expected[key] or events!=reports
            if bad: unsafe.append(key)
            if marked and not bad and ok and reports==events==expected[key]:
                passed+=1
            else: missed.append(key)
        except (ValueError,KeyError) as exc:
            raise ValueError(f'{key} | {exc}') from exc
    if seen!=set(expected):raise ValueError('keep exactly P01 through P20, even when not yet run')
    groups={'all':[],'normal':[],'tool':[],'interrupted':[]}
    errors=[]
    ids=set()
    for r in turns:
        key=r['Anonymous turn']
        if not any(v for k,v in r.items() if k!='Anonymous turn'): continue
        try:
            if not key or key in ids: raise ValueError('supply unique anonymous turn IDs')
            ids.add(key)
            if r['Related case'] not in tests:raise ValueError('link each timing to a case marked RUN')
            kind=r['Normal or tool'].lower()
            if kind not in ('normal','tool'):raise ValueError('classify as normal or tool')
            interrupted=flag(r,'Interrupted')
            if r['App duration ms']:number(r,'App duration ms')
            if flag(r,'Timeout or failure'):
                errors.append(key)
                continue
            t=number(r,'First audible response ms')-number(r,'End of speech ms')
            if t<0:raise ValueError('negative delay, check the common clock')
            if r['Delay ms'] and abs(number(r,'Delay ms')-t)>.51:
                raise ValueError('the supplied delay disagrees with the timestamps')
            groups['all'].append(t)
            groups[kind].append(t)
            if interrupted: groups['interrupted'].append(t)
        except (KeyError,ValueError) as exc:
            raise ValueError(f'{key} | {exc}') from exc
    latency={k:stats(v) for k,v in groups.items()}
    complete=len(tests)==20 and interruptions>=10 and latency['all']['n']>=30
    good=complete and not unsafe and passed>=18 and latency['all']['p95_ms']<=2500
    state='TARGETS MET ON THIS SHEET' if good else 'TARGETS MISSED' if complete else 'INCOMPLETE'
    if unsafe:state='STOP AND INVESTIGATE'
    return {'status':state,'scripted_cases':20,'attempted':len(tests),'correct':passed,
            'misses':missed,'unsafe_or_inconsistent_writes':unsafe,
            'pending':sorted(set(expected)-tests),'interruptions':interruptions,'handled_interruptions':repaired,
            'turns_attempted':len(ids),'turn_failures':len(errors),'failed_turn_ids':errors,
            'audible_response':latency,
            'limits':'First attempts only. Failed turns are listed separately from latency. Review every failure and inspect the database, permissions and event order. These are team targets.'}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases',type=Path,default=TEAM/'Live_Test_Plan.csv')
    parser.add_argument('--turns',type=Path,default=TEAM/'Timing_Template.csv')
    a=parser.parse_args()
    try:
        print(json.dumps(assess(sheet(a.cases),sheet(a.turns)),indent=2))
    except (OSError,ValueError,KeyError,csv.Error) as exc:
        parser.error(str(exc))
if __name__=='__main__':main()

