"""Offline integrity checks for the published research PDF. Use plain Python without -O."""
import json
import re
from pathlib import Path

import pymupdf as fitz
import pypdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / 'output/pdf/Twilio_Voice_AI_Research.pdf'
LEDGER = ROOT / 'evidence/public_sources.json'
LOCAL = dict(A01=15, A02=24, A03=25, A04=39, A05=37, A06=38, A07=14, A08=39)
EXTRA = {'https://forms.gle/ovVrkQKSnznaJCSC8',
         'https://discord.com/channels/620675927365517314/1572216817529659513',
         'https://luma.com/0ggin59h'}
CONTENTS = [1, 2, 4, 7, 8, 12, 13, 14, 17, 21, 22, 23, 24, 26, 35, 38, 40, 41, 45]


def verify():
    sources = {v['id']: v['url'] for v in json.loads(LEDGER.read_text(encoding='utf8'))}
    assert len(sources) == len(set(sources.values())) == 184
    d = fitz.open(PDF)
    r = pypdf.PdfReader(PDF, strict=True)
    assert not (r.is_encrypted or d.is_repaired)
    assert len(d) == len(r.pages) == 45
    assert [v[2] for v in d.get_toc()] == list(range(1, 46))
    assert [r.get_destination_page_number(v) + 1 for v in r.outline] == list(range(1, 46))
    assert [v['page'] + 1 for v in d[2].get_links()] == [3, 41] + CONTENTS
    assert len(d.embfile_names()) == len(r.attachments) == 16
    for name in d.embfile_names():
        path = ROOT / 'evidence' / name
        if not path.exists():
            path = ROOT / 'team' / name
        assert path.read_bytes() == d.embfile_get(name) == r.attachments[name][0], name
    every = [v for page in d for v in page.get_links()]
    assert len(every) == sum(len(pg.get('/Annots', [])) for pg in r.pages)
    urls = [v['uri'] for v in every if v['kind'] == fitz.LINK_URI]
    assert set(urls) == set(sources.values()) | EXTRA
    for v in every:
        assert v['kind'] == fitz.LINK_URI or (v['kind'] == fitz.LINK_GOTO and 0 <= v['page'] < len(d))
    hits = 0
    for n, page in enumerate(d, 1):
        links = page.get_links()
        assert not any(k in page.get_text() for k in ('\ufffd', '\x00', 'TODO', '[object Object]', 'placeholder')), n
        for w in page.get_text('words'):
            x, y, a, b, word = w[:5]
            assert min(x, y) >= 0 and a <= page.rect.width and b <= page.rect.height, (n, word)
            key = word.strip(',.()')
            if not re.fullmatch('[HOJWCUTLA][0-9]{2}', key):
                continue
            hits += 1
            pos = fitz.Point((x + a) / 2, (y + b) / 2)
            assert any((key in sources and v.get('uri') == sources[key]) or
                       (key in LOCAL and v.get('page', -2) + 1 == LOCAL[key])
                       for v in links if pos in v['from']), (n, key)
    print(f'Passed both readers. {len(d)} pages, {len(r.outline)} bookmarks, {len(every)} links, '
          f'{hits} reference labels, {len(sources)} source URLs and {len(r.attachments)} attachments.')
    d.close()
    r.close()


if __name__ == '__main__':
    verify()
