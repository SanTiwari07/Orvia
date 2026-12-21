"""Local, read-only UI checks. Run with Playwright and its Chromium runtime installed."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(browser):
    pg = browser.new_page(offline=True, viewport={'width': 1280, 'height': 850}, reduced_motion='reduce')
    pg.set_default_timeout(3500)
    errors, overflow = [], []
    pg.on('pageerror', lambda exc: errors.append(str(exc)))
    pg.on('request', lambda req: errors.append(req.url) if req.url.startswith(('http:', 'https:')) else None)
    loc = pg.locator
    def text(q):
        return loc(q).text_content().strip()
    def widths(label):
        for w in [320, 390, 768, 1280]:
            pg.set_viewport_size({'width':w, 'height':850})
            excess = pg.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
            if excess > 1:
                overflow.append((label,w,excess))
    def load(rel):
        pg.goto((ROOT / rel).as_uri())
        widths(rel)
    def press(*commands):
        for command in commands:
            loc(command if command.startswith('#') else f'[data-command="{command}"]').click()
    def range_value(name, value):
        loc(name).evaluate("(e,v)=>{e.value=v; e.dispatchEvent(new Event('input',{bubbles:true}))}",value)

    load('team/Call_Rehearsal.html')
    press('cut', 'verify')
    assert text('#reports') == '0' and text('#status') == 'Verifying'
    widths('Call form')
    press('#six','verify','early')
    assert text('#reports') == '0' and 'Early key rejected' in text('#feedback')
    press('finish','confirm')
    assert text('#reports') == '1' and text('#shortage') == '2'
    receipt = text('#receipt')
    press('retry')
    assert text('#reports') == '1' and text('#receipt') == receipt
    widths('Saved receipt')
    for scenario in ['none','extra','stale','correct']:
        loc('#scenario').select_option(scenario)
        press('cut')
        if scenario in ('none','extra'):
            assert text('#status') == 'Check needed'
        else:
            press('#six','verify','finish')
            if scenario == 'correct':
                press('correct')
                assert all(loc('#'+item).input_value()=='' for item in ('total','mine','other'))
                for item, value in [('total','9'),('mine','5'),('other','4')]:
                    loc('#'+item).fill(value)
                press('verify','finish','change')
            press('confirm')
            assert text('#status') == 'Expired'
        assert text('#reports') == '0'
    print('Rehearsal passed')

    load('strategy/Decision_Lab.html')
    assert [text('#total0'),text('#total1')] == ['85.5','81.5']
    assert '$36.06' in text('#costs') and '$7.07' in text('#costs')
    range_value('#p3',25)
    assert '$17.22' in text('#costs')
    press('#weak')
    assert text('#total0') == '76.5' and 'Keep My Return' in text('#ranking .leader')
    press('#rubric')
    assert [text('#total0'),text('#total2')] == ['88.0','84.0']
    assert loc('#weights input:disabled').count()==5
    press('#short','#base')
    assert text('#total0') == '85.5'
    loc('#m0_0').fill('11')
    loc('#m0_0').press('Tab')
    assert loc('#m0_0').input_value()=='10'
    for i in range(8):
        range_value('#w'+str(i),0)
    assert 'Add weight' in text('#ranking')
    print('Scoring and cost calculator passed')

    load('strategy/Field_Guide.html')
    press('#more')
    assert loc('details[open]').count()==32
    widths('All comparisons')
    press('#less')
    assert loc('details[open]').count()==0

    load('strategy/Judge_Brief.html')
    assert loc('article').count()==12
    loc('details summary').click()
    assert [table.locator('tbody tr').count() for table in loc('table').all()]==[9,6,7]
    widths('Forum replies')

    load('evidence/Source_Register.html')
    assert loc('article').count()==184
    loc('#term').fill('Okenwa')
    assert 0 < loc('article:visible').count() < 184
    loc('#term').fill('zzzzzznonexistent')
    assert loc('article:visible').count()==0
    press('#reset')
    loc('#cat').select_option('Judge or public evaluator work')
    assert loc('article:visible').count()==38
    press('#reset')
    assert loc('article:visible').count()==184
    print('Concept guide, judge brief and source filter passed')
    pg.close()
    assert not errors, errors
    assert not overflow, overflow
    print('No script errors, remote requests or document overflow at 320, 390, 768 and 1280 px.')


if __name__=='__main__':
    with sync_playwright() as p, p.chromium.launch(headless=True) as browser:
        check(browser)
