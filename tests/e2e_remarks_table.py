# Client folder Remarks (owner, Dec 2026): one row per thing said (visit note, each FU with its own date, hold note,
# remarks), newest first; the top row is marked Latest and is the same remark the Clients list shows; a note repeated
# on two visits shows once; "+ Add follow-up" is next to "+ Add remark".
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    cid = q("D.clients.find(c => D.visits.some(v => v.client === c.id && /FU2/.test(v.remark || '')) && c.bookings.some(id => (bookingById[id] || {}).remarks)).id")
    q(f"location.hash = '#/client/{cid}'"); pg.wait_for_timeout(500)
    t = "[...document.querySelectorAll('.tablecard')].find(x => /What the client said/i.test(x.innerText))"
    rows = q(f"[...{t}.querySelectorAll('tbody tr')].map(r => [...r.children].map(td => td.innerText.trim()))")
    iso = [(lambda p: ('20' + p[2] if len(p[2]) == 2 else p[2]) + '-' + p[1] + '-' + p[0])(d.split('/')) for d in [r[0] for r in rows]]
    ok(iso == sorted(iso, reverse=True), 'remarks newest first: %s' % [r[0] for r in rows])
    ok(sum(1 for r in rows if 'FU' in r[1]) >= 2, 'each follow-up has its own row with its own date')
    ok(rows[0][1].startswith('Latest') and sum(1 for r in rows if r[1].startswith('Latest')) == 1, 'only the top row is marked Latest')
    ok(q(f"clientRemark(clientById['{cid}']).text") == rows[0][2], 'the Latest row is the remark the Clients list shows (%s)' % rows[0][2])
    keys = [(r[0], r[1].replace('Latest', '').strip(), r[2]) for r in rows]
    ok(len(keys) == len(set(keys)), 'no note is listed twice')
    ok(pg.locator('button:text("+ Add follow-up")').count() == 1 and pg.locator('.tablecard button:text("+ FU")').count() == 0, '"+ Add follow-up" sits next to "+ Add remark", not inside the text')
    pg.click('button:text("+ Add follow-up")'); pg.wait_for_timeout(300)
    ok(pg.locator('#dlg .chips[data-group=fu]').count() == 1, '"+ Add follow-up" opens the follow-up form')
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
