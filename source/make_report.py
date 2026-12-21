"""Typeset the report, add research attachments, retain all URL and internal destinations."""
import os,sys,json,importlib
from book import *
files=[('briefing',['front','event']),('landscape',['panel_pages','precedents','problems']),('choices',['portfolio_pages','strategy']),('finalists',['dossier_pages']),('delivery',['technical','roadmap']),('backmatter',['source_pages','checklist'])]
def compile_book():
    import pymupdf as fitz
    b=Book()
    for module,funcs in files:
        if not Path(__file__).with_name(module+'.py').is_file():
            if '--draft' in sys.argv:break
            raise FileNotFoundError(module+'.py')
        imp=importlib.import_module(module)
        for fn in funcs:
            getattr(imp,fn)(b)
    draft='--draft' in sys.argv
    if draft:
        for n in range(b.n+1,46): b.page(n,'Draft','Draft')
    assert b.n==45
    b.save()
    if draft:return
    assert len(sources)==len(b.cited)==184
    assert not b.issues, 'Resolve layout findings before release'
    with fitz.open(RAW) as doc:
        for f,desc in [('Source_Register.csv','Source register with URLs, dates, claims and limitations'),('Analysis_Register.csv','Local analyses A01 through A08'),('concurrent_writes.csv','100 local two-writer database trials'),('rescue_fig7.csv','RescueLens Figure 7 concentration measurements'),('nyct_monthly.csv','Transit monthly aggregates'),('score_reasons.csv','64 reasons behind the participant model'),('competitor_matrix.csv','49 comparative records across eight ideas'),('stress_tests.csv','14 questions per idea'),('perspectives.csv','12 analytical perspectives per idea'),('offline_cases.csv','All synthetic offline checks'),('weight_shifts.csv','Directed variation of ranking weights'),('judge_alignment.csv','12 public judge profiles and rehearsal prompts'),('public_conversations.csv','Nine X items, six LinkedIn posts and seven Devpost replies with interpretations'),('scores.csv','All project marks and planning totals'),('Work_Plan.csv','Four work blocks for the two-person team'),('Live_Test_Plan.csv','Twenty future call scenarios. All are unrun.')]:
            folder=ROOT/'team' if f in ('Work_Plan.csv','Live_Test_Plan.csv') else E
            doc.embfile_add(f,(folder/f).read_bytes(),filename=f,ufilename=f,desc=desc)
        m=doc.metadata
        m.update(creationDate='D:20261221000000Z',modDate='D:20261221000000Z',creator='Team research | ReportLab')
        doc.set_metadata(m)
        doc.save(OUTPUT,garbage=3,deflate=True,deflate_fonts=True)
    print('Saved',OUTPUT.name,OUTPUT.stat().st_size)
if __name__=='__main__':compile_book()

