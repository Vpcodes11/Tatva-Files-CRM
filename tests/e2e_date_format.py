# Dates as dd/mm/yyyy everywhere (owner, Dec 2026): lists, client folder, follow-ups, Edit history, Deleted items,
# exports — and date boxes in forms show and take dd/mm/yyyy even on a browser set to US English.
import re, csv, io
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
DMY = re.compile(r'\b\d{2}/\d{2}/\d{4}\b')
MON = re.compile(r'\b\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    ctx = b.new_context(viewport={'width': 1440, 'height': 900}, locale='en-US', accept_downloads=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    ok(q("dmy('2026-12-09')") == '09/12/2026' and q("fd('2026-03-05')").endswith('05/03/2026</span>'), 'a saved date 2026-12-09 is shown as 09/12/2026')
    bad = {}
    cid = q("D.clients.find(c => clientPlots(c).length > 1 && clientStatus(c)[0] === 'Booked').id"); vid = q("D.visits.find(v => /FU\\d \\d\\d\\/\\d\\d\\/\\d\\d/.test(v.remark || '')).id")
    for r in ['#/visits', '#/clients', '#/plots', '#/landowners', '#/expenses', '#/incentives', '#/history', '#/check', '#/backups', '#/client/' + cid, '#/visit/' + vid, '#/contractor/' + q("D.contractors[0].id")]:
        q(f"location.hash = '{r}'"); pg.wait_for_timeout(500)
        t = pg.inner_text('#view'); m = MON.findall(t)
        if m: bad[r] = m[:3]
    ok(not bad, 'no page shows dates like "3 Dec 2026" any more %s' % bad)
    q("location.hash = '#/clients'"); pg.wait_for_timeout(300)
    ok(DMY.search(pg.locator('#view tbody tr').first.inner_text()), 'Clients list dates are dd/mm/yyyy')
    q(f"location.hash = '#/visit/{vid}'"); pg.wait_for_timeout(300)
    ok(DMY.search(pg.inner_text('#view .rmk')) and not re.search(r'FU\d \d\d/\d\d/\d\d\b(?!\d)', pg.inner_text('#view .rmk')), 'follow-up dates in remarks show dd/mm/yyyy (old "26/11/26" shown as 26/11/2026)')
    q("location.hash = '#/history'"); pg.wait_for_timeout(300)
    ok(DMY.search(pg.inner_text('#view')) is not None, 'Edit history times are dd/mm/yyyy, hh:mm')
    # date box: shows dd/mm/yyyy (US-English browser), slashes added while typing, still saves yyyy-mm-dd
    q(f"location.hash = '#/client/{cid}'"); pg.wait_for_timeout(300)
    pg.locator('button:text("+ Add remark")').first.click(); pg.wait_for_timeout(300)
    box = pg.locator('#nt_date')
    shown = lambda: pg.evaluate("Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').get.call(document.querySelector('#nt_date'))")
    saved = lambda: pg.evaluate("document.querySelector('#nt_date').value")  # what the CRM reads and saves
    import datetime; t = datetime.date.today()
    ok(box.get_attribute('type') == 'text' and shown() == t.strftime('%d/%m/%Y') and saved() == t.isoformat(), 'date box shows today as dd/mm/yyyy on a US-English browser (%s)' % shown())
    ok(pg.locator('.dmy-btn').count() >= 1, 'date box has a calendar button')
    box.click(); box.press('Control+A'); box.press('Backspace'); box.type('05032026')
    ok(shown() == '05/03/2026' and saved() == '2026-03-05', 'typing 05032026 shows 05/03/2026 and saves 2026-03-05 (%s)' % shown())
    box.fill('31/02/2026'); pg.locator('#dlg textarea').first.click()
    ok(saved() == '' and 'bad' in (box.get_attribute('class') or ''), 'a date that does not exist (31/02/2026) is marked red and not saved')
    pg.evaluate("(() => { const pk = document.querySelector('#nt_date').parentNode.querySelector('.dmy-pk'); pk.value = '2026-08-15'; pk.dispatchEvent(new Event('change', {bubbles: true})); })()")
    ok(shown() == '15/08/2026' and saved() == '2026-08-15', 'a date picked with the calendar shows as 15/08/2026')
    box.fill('2026-04-07'); pg.locator('#dlg textarea').first.fill('date format test'); pg.locator('#dlg textarea').first.click()
    pg.click('[data-dlgok]'); pg.wait_for_timeout(1200)
    ok(q("D.notes.some(n => n.text === 'date format test' && n.date === '2026-04-07')"), 'the remark is saved with the date as 2026-04-07')
    # CSV export: plain dd/mm/yyyy dates, no web-page code
    q("location.hash = '#/visits'"); pg.wait_for_timeout(300)
    with pg.expect_download() as d: pg.locator('a:text("CSV"), button:text("CSV")').first.click()
    txt = open(d.value.path(), encoding='utf-8-sig').read()
    ok('<span' not in txt and DMY.search(txt) is not None, 'CSV export has plain dd/mm/yyyy dates')
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
