"""Small executable checks for three proposed designs. Pure standard library, no live calls.
Run at the research folder root with python source/bench.py. All inputs are invented.
These are post-extraction, single-process checks. They do not implement a voice agent.
"""
from __future__ import annotations
from dataclasses import dataclass,replace,asdict
from itertools import permutations, product
from collections import Counter
from pathlib import Path
import csv, json, sqlite3

OUT=Path(__file__).resolve().parents[1]/'evidence'
@dataclass(frozen=True)
class Count:
    total: int|None=10
    mine: int|None=6
    other: int|None=4
    units:str='box'
    labelled:bool=True
    scope:str='whole_load'
    source:str='attempted'
    run:str='R7'
    plan_version:int=1

def classify(c):
    """Fail closed. This example accepts one exact manifest and protected lot only."""
    if c.run!='R7' or c.plan_version!=1: return 'stale'
    if c.source=='not_attempted': return 'not_attempted'
    if c.source!='attempted' or c.units!='box' or c.scope!='whole_load': return 'clarify'
    if not all(type(q) is int and q>=0 for q in (c.total,c.mine,c.other)): return 'clarify'
    if c.total==c.mine==c.other==0: return 'review_empty'
    if c.labelled is not True or c.total!=c.mine+c.other: return 'clarify'
    if c.other!=4 or c.mine>8: return 'review'
    return 'as_planned' if c.mine==8 else 'short'

class Example:
    """one synthetic rescue, one isolated session, one revision at a time"""
    def __init__(self,connection=None,initialize=True):
        self.db=connection if connection is not None else sqlite3.connect(':memory:')
        if initialize:self.db.executescript("""
        CREATE TABLE plan(run TEXT PRIMARY KEY, v INTEGER, mine INTEGER, other INTEGER);
        INSERT INTO plan VALUES('R7',1,8,4);
        CREATE TABLE report(run TEXT PRIMARY KEY, v INTEGER, rev INTEGER,
            mine INTEGER, other INTEGER CHECK(other=4), total INTEGER CHECK(total=mine+other));
        CREATE TABLE events(run TEXT PRIMARY KEY, event TEXT);
        """)
        self.epoch=0
        self.pending=None
        self.played=False
    def interrupt(self):
        self.epoch+=1
        self.pending=None
        self.played=False
        return self.epoch
    def extract(self,rev,c):
        if rev!=self.epoch or self.pending is not None: return 'obsolete'
        status=classify(c)
        if status=='short':self.pending=c
        return status
    def readback_finished(self,rev):
        if self.pending is not None and rev==self.epoch: self.played=True
    def confirm(self,rev,key='1',fault=False):
        if key!='1':
            self.interrupt()
            return 'cleared'
        if rev!=self.epoch or not self.played or self.pending is None: return 'rejected'
        c=self.pending
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            previous=self.db.execute('SELECT v,mine,other,total FROM report WHERE run=?',(c.run,)).fetchone()
            if previous:
                self.interrupt()
                return 'exists' if previous==(c.plan_version,c.mine,c.other,c.total) else 'conflict'
            if self.db.execute('SELECT v,mine,other FROM plan WHERE run=?',(c.run,)).fetchone()!=(c.plan_version,8,4):
                self.interrupt()
                return 'stale'
            if classify(c)!='short': return 'rejected'
            self.db.execute('INSERT INTO report VALUES(?,?,?,?,?,?)',(c.run,c.plan_version,rev,c.mine,c.other,c.total))
            if fault:raise RuntimeError('synthetic failure before event')
            self.db.execute('INSERT INTO events VALUES(?,?)',(c.run,'dispatcher_report'))
        self.interrupt()
        return 'filed'
    def state(self):
        return tuple(self.db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ['report','events'])

def ride(target,policy_ok,confirmed,version_ok,duplicate=False):
    """Two independent legs today and two tomorrow, as if policy lookup had already run."""
    rows={'out9':'booked','back16':'booked','tomorrow9':'booked','tomorrow16':'booked'}
    if target=='out9' and policy_ok and confirmed and version_ok:
        rows['out9']='cancelled'
        if duplicate: rows['out9']='cancelled' # effect of a repeated status set
    return rows

def solve(clues):
    sounds=('bell','train','rain')
    return [' / '.join(p) for p in permutations(sounds) if all(f(p.index) for f in clues)]

def run():
    cases=[]
    def check(group,case,expected,actual):
        if actual!=expected: raise AssertionError((group,case,expected,actual))
        cases.append((group,case,str(expected),str(actual),'pass'))
    outcomes=Counter()
    for m,o in product(range(13),repeat=2):
        c=Count(total=m+o,mine=m,other=o)
        status=classify(c)
        expected='review_empty' if (m,o)==(0,0) else 'review' if o!=4 or m>8 else 'as_planned' if m==8 else 'short'
        check('pickup_grid',f'mine={m} other={o}',expected,status)
        outcomes[status]+=1
    for k,v in [('mine',None),('mine',False),('total',10.0),('other',-1),('labelled',False),('scope','ten_more'),('units','kg'),('source','unknown'),('other',3),('total',12),('mine','six')]:
        check('pickup_edges',f'{k}={v}','clarify',classify(replace(Count(),**{k:v})))
    for k,v,s in [('source','not_attempted','not_attempted'),('run','R8','stale'),('plan_version',0,'stale')]:
        check('pickup_edges',f'{k}={v}',s,classify(replace(Count(),**{k:v})))
    x=Example()
    r=x.interrupt()
    check('pickup_session','first statement reads plan','as_planned',x.extract(r,Count(12,8,4)))
    r2=x.interrupt()
    check('pickup_session','late first result','obsolete',x.extract(r,Count(11,7,4)))
    check('pickup_session','new draft','short',x.extract(r2,Count()))
    check('pickup_session','early keypad','rejected',x.confirm(r2))
    x.readback_finished(r)
    check('pickup_session','old playback event','rejected',x.confirm(r2))
    x.readback_finished(r2)
    check('pickup_session','invalid digit clears draft','cleared',x.confirm(r2,'2'))
    check('pickup_session','key after clearing','rejected',x.confirm(r2))
    r3=x.interrupt()
    x.extract(r3,Count())
    x.readback_finished(r3)
    try: x.confirm(r3,fault=True)
    except RuntimeError as err:
        if str(err)!='synthetic failure before event':raise
    else: raise AssertionError('fault was never reached')
    check('pickup_session','transaction rollback',(0,0),x.state())
    check('pickup_session','retry confirmed draft','filed',x.confirm(r3))
    check('pickup_session','repeat digit','rejected',x.confirm(r3))
    r4=x.interrupt()
    x.extract(r4,Count(9,5,4))
    x.readback_finished(r4)
    check('pickup_session','conflicting new count on same rescue','conflict',x.confirm(r4))
    check('pickup_session','report and event counts',(1,1),x.state())
    check('pickup_session','stored values',(6,4,10),x.db.execute('SELECT mine,other,total FROM report').fetchone())
    check('pickup_session','manifest unchanged',(8,4),x.db.execute('SELECT mine,other FROM plan').fetchone())
    x.db.close()
    x=Example()
    r=x.interrupt()
    x.extract(r,Count())
    x.readback_finished(r)
    x.db.execute('UPDATE plan SET v=2')
    x.db.commit()
    check('pickup_session','changed plan','stale',x.confirm(r))
    check('pickup_session','no write after stale manifest',(0,0),x.state())
    x.db.close()
    for target,policy_ok,ok,version,twice in product(('out9','both','unclear','back16'),*[ (False,True) ]*4):
        state=ride(target,policy_ok,ok,version,twice)
        expected=['out9'] if target=='out9' and (policy_ok,ok,version)==(True,True,True) else []
        check('return_fixture',f'{target} policy={policy_ok} confirmed={ok} version={version} repeat={twice}',expected,[k for k,v in state.items() if v!='booked'])
    a=lambda pos:pos('train')!=0
    b=lambda pos:pos('rain')==pos('train')+1
    check('puzzle','no clues',6,len(solve([])))
    check('puzzle','A alone',4,len(solve([a])))
    check('puzzle','B alone',2,len(solve([b])))
    check('puzzle','A and B',['bell / train / rain'],solve([a,b]))
    check('puzzle','clue order independent',solve([a,b]),solve([b,a]))
    summary=dict(checks=len(cases),counts=dict(Counter(x[0] for x in cases)),grid_counts=dict(outcomes),solutions={'A':solve([a]),'B':solve([b]),'both':solve([a,b])},scope='Synthetic post-extraction examples. No audio, recognition, Twilio service, live transport, product integration, concurrency or user study.')
    (OUT/'offline_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    with (OUT/'offline_cases.csv').open('w',encoding='utf-8-sig',newline='') as fh:
        writer=csv.writer(fh)
        writer.writerow(['suite','case','expected','observed','result'])
        writer.writerows(cases)
    print(json.dumps(summary,indent=2))
if __name__=='__main__':run()

