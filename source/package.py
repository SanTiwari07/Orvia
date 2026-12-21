"""Package only the research deliverables. Verify every archived member."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'/'Twilio_Voice_AI_Research_Pack.zip'
def selected():
    for c in ['README.md','START_HERE.html','.gitignore','.gitattributes','output/pdf/Twilio_Voice_AI_Research.pdf']:
        yield ROOT/c
    for sub in ('evidence','source','strategy','team'):
        for f in sorted((ROOT/sub).iterdir()):
            if f.is_symlink() or not f.is_file() or f.name.startswith(('.','Cases_','Turns_')):continue
            if f.suffix in ('.csv','.md','.html','.json','.py','.txt'):yield f
def package():
    files=list(selected())
    prefix='Twilio_Voice_AI_Research/'
    archive={prefix+p.relative_to(ROOT).as_posix():p for p in files}
    OUT.parent.mkdir(exist_ok=True)
    with ZipFile(OUT,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for n,p in archive.items():z.write(p,n)
    with ZipFile(OUT,'r') as z:
        assert z.testzip() is None
        assert set(z.namelist())==set(archive)
        assert all(z.read(n)==p.read_bytes() for n,p in archive.items())
    print(f'{len(files)} files. All CRCs and byte checks passed. {OUT.stat().st_size:,} bytes.')
    print('SHA256',hashlib.sha256(OUT.read_bytes()).hexdigest())
if __name__=='__main__':package()

