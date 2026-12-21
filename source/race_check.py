"""Local contention test for the report transaction in bench.py.
Two independent sessions sharing one synthetic rescue run on two SQLite connections.
No audio, WebSockets, external database or Twilio. Does not guarantee distributed correctness.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from bench import Example,Count,OUT
import sqlite3,csv
def check(path,kind,pool):
    shared=sqlite3.connect(path,timeout=4)
    try:
        Example(connection=shared)
        together=Barrier(2,timeout=6)
        def worker(mine):
            db=sqlite3.connect(path,timeout=4)
            try:
                agent=Example(connection=db,initialize=False)
                rev=agent.interrupt()
                if agent.extract(rev,Count(mine+4,mine,4))!='short':
                    raise AssertionError('proposal rejected')
                agent.readback_finished(rev)
                together.wait()
                return mine,agent.confirm(rev)
            finally:
                db.close()
        futures=[pool.submit(worker,m) for m in (6,6 if kind=='same' else 5)]
        result=[job.result(timeout=10) for job in futures]
        observed=sorted([v for _,v in result])
        assert observed==sorted(['filed','exists' if kind=='same' else 'conflict']),observed
        winner=next(m for m,v in result if v=='filed')
        assert shared.execute('SELECT mine,other,total FROM report').fetchall()==[(winner,4,winner+4)]
        assert shared.execute('SELECT * FROM events').fetchall()==[('R7','dispatcher_report')]
        assert shared.execute('SELECT * FROM plan').fetchall()==[('R7',1,8,4)]
        assert shared.execute('PRAGMA integrity_check').fetchone()==('ok',)
        return [kind,result[0][1],result[1][1],winner,4,1,1,'pass']
    finally:
        shared.close()
def run():
    results=[]
    with TemporaryDirectory(prefix='pickup-transaction-') as tmp,ThreadPoolExecutor(max_workers=2) as pool:
        for number in range(1,101):
            results.append([number]+check(str(Path(tmp)/f'case-{number}.sqlite'),'same' if number<=50 else 'different',pool))
    with (OUT/'concurrent_writes.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['run','proposals','session1','session2','persisted_mine','persisted_other','report_rows','event_rows','result'])
        w.writerows(results)
    print('Passed',len(results),'two-writer trials. 50 matching pairs, 50 conflicts. First committed report wins, never overwritten.')
if __name__=='__main__':run()

