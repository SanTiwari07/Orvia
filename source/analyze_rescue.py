"""Estimate within-category comment concentration in RescueLens (U02), PDF p. 8 Fig. 7.
No underlying person-level data is collected. The snapshot is numeric chart geometry only.
Run with --refresh to check the public PDF. The saved measurements stay unchanged.
"""
from pathlib import Path
from csv import DictReader,DictWriter
import sys
OUT=Path(__file__).resolve().parents[1]/'evidence'/'rescue_fig7.csv'
cats=['Update contact','Inadequate food','Earlier pickup','Donor problem']
url='https://ojs.aaai.org/index.php/AAAI/article/download/41444/45405#page=3'
def live():
    import pymupdf,requests
    resp=requests.get(url,timeout=25,headers={'Accept-Language':'en-US,en;q=0.9','User-Agent':'Research citation checker (public metadata; no authentication)'})
    resp.raise_for_status()
    assert resp.content[:4]==b'%PDF'
    rows=[]
    with pymupdf.open(stream=resp.content,filetype='pdf') as doc:
        page=doc[7]
        assert 'Figure 7:' in page.get_text()
        shapes=[x for x in page.get_drawings() if x['rect'].y1<167]
        axes=sorted([r['rect'] for r in shapes if r['fill']==(1.,1.,1.) and 90<r['rect'].width<100 and 80<r['rect'].height<82],key=lambda p:p.x0)
        assert len(axes)==len(cats)
        for typ,ax in zip(cats,axes):
            bars=sorted([x['rect'] for x in shapes if x['fill'] and 11<x['rect'].width<12 and x['rect'].height>5 and ax.x0<x['rect'].x0<ax.x1 and abs(x['rect'].y1-ax.y1)<.01],key=lambda p:p.x0)
            assert len(bars)==5
            for j,bar in enumerate(bars):
                rows.append(dict(category=typ,rank=j+1,bar_height_pt=round(bar.height,5),axis_height_pt=round(ax.height,5),axis_scale_percent=20))
    return rows
def saved():
    with OUT.open(encoding='utf-8-sig') as fh:
        return [dict(category=r['category'],rank=int(r['rank']),bar_height_pt=float(r['bar_height_pt']),axis_height_pt=float(r['axis_height_pt']),axis_scale_percent=int(r['axis_scale_percent'])) for r in DictReader(fh)]
def analyze(rows):
    totals={}
    for c in cats:
        r=[t for t in rows if t['category']==c]
        assert len(r)==5 and len({j['rank'] for j in r})==5
        values=[z['bar_height_pt']/z['axis_height_pt']*z['axis_scale_percent'] for z in r]
        assert sorted(values,reverse=True)==values and 0<sum(values)<100
        totals[c]=sum(values)
    return totals
if __name__=='__main__':
    if '--refresh' in sys.argv or not OUT.is_file():
        results=live()
        if not OUT.exists():
            with OUT.open('w',encoding='utf-8-sig',newline='') as fh:
                w=DictWriter(fh,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
        else:
            print('Live image geometry match:',results==saved())
    for c,t in analyze(saved()).items():print(c,'top-five share ~',f'{t:.1f}%')
    print('Donors are ranked separately within each category. This is not the frequency of incidents among all rescues.')

