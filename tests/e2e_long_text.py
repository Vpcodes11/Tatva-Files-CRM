# Very long text with no spaces (a pasted link or bank line, a long name) must wrap, never push the page sideways
# (Dec 2026 audit): Clients, Site visits, a client folder, a visit page, Data check and Edit history, laptop and phone.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; L = 'A' * 120
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    for w in [1366, 390]:
        pg = b.new_context(viewport={'width': w, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
        pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
        q = lambda js: pg.evaluate("s => __dbg(s)", js)
        # only on this page's copy (nothing is saved)
        cid = q(f"(() => {{ const c = D.clients.find(c => c.bookings.length); c.name = '{L}'; c.remarks = '{L} {L}'; D.notes.push({{id: 'NLONG', client: c.id, date: '2026-12-23', kind: 'Call', text: '{L}', by: 'x'}}); const v = D.visits[0]; v.name = '{L}'; v.remark = 'FU1 01/12/26: {L}'; const pay = D.payments.find(p => (p.clients || []).includes(c.id)); if (pay) pay.text = '{L}'; reindex(); return c.id; }})()")
        vid = q("D.visits[0].id"); bad = []
        for r in ['clients', 'visits', 'client/' + cid, 'visit/' + vid, 'check', 'history']:
            q(f"location.hash = '#/{r}'"); pg.wait_for_timeout(200)
            ov = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            if ov > 2: bad.append((r, ov))
        ok(not bad, '%dpx: no page is pushed sideways by a 120-letter word %s' % (w, bad))
        pg.context.close()
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()
