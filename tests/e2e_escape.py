# Audit (Dec 2026): text typed by the team (names, remarks, notes, payment entries, agent names) is always shown as
# text, never run as code, on every page.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
X = '<img src=x onerror="window.__xss=(window.__xss||0)+1">'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    pg.evaluate("x => window.__X = x", X)
    # only in this browser tab (nothing is saved): put the code-like text into every kind of typed field
    q("""(() => { const X = window.__X; const c = D.clients.find(c => clientPlots(c).length);
      D.visits[0].name = X; D.visits[0].remark = X + ' · FU1 01/12/26: ' + X; D.visits[0].by = X;
      c.name = X; c.phone = X; const b = bookingById[c.bookings[0]]; if (b) { b.remarks = X; b.by = X; b.client = X; b.lapseReason = X; }
      const pay = D.payments.find(p => p.clients.includes(c.id)) || D.payments[0]; pay.text = X; pay.note = X; pay.payName = X;
      D.expenses[0].particulars = X; D.expenses[0].remarks = X; D.contractors[0].name = X;
      D.notes.push({id: 'NX', client: c.id, date: '2026-12-01', kind: X, text: X, by: X}); reindex();
      window.__cid = c.id; return 1; })()""")
    routes = pg.evaluate("[...document.querySelectorAll('#nav a[data-go]')].map(a => a.dataset.go)")
    routes += q("['#/client/' + window.__cid, '#/visit/' + D.visits[0].id, '#/contractor/' + D.contractors[0].id, '#/plot/' + clientPlots(clientById[window.__cid])[0]]")
    for r in routes:
        pg.evaluate(f"location.hash = '{r}'"); pg.wait_for_timeout(150)
    pg.fill('#q', 'img'); pg.wait_for_timeout(300)
    ok(not pg.evaluate("window.__xss"), 'typed text never runs as code on %d pages and in search (%s)' % (len(routes), pg.evaluate("window.__xss")))
    pg.evaluate(f"location.hash = '#/client/' + window.__cid"); pg.wait_for_timeout(200)
    ok(X in pg.inner_text('#view'), 'the text is shown as typed')
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
