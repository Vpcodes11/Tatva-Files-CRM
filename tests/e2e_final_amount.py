# Final amount — one rule (Dec 2026 audit): the Clients list and the folder ("All plots" and each plot) agree.
# Old-sheet plots bought together (one row with the combined price + empty next rows) share that price; a price of 0
# counts as not filled in (the dastavej price is used); an active hold's typed price counts.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    pf = lambda cid: q(f"(c => clientPlots(c).map(pn => plotFinal(c, pn)))(clientById['{cid}'])")
    ok(pf('C115') == [1100000, 1100000], 'two plots in one old-sheet row share the price (C115: %s)' % pf('C115'))
    ok(sorted(pf('C123')) == [900000, 900000, 1100000, 1100000], 'no dastavej price → split by size (C123: %s)' % pf('C123'))
    ok(sorted(pf('C107')) == [1355602, 1355603], 'dastavej prices used when they add up (C107)')
    ok(pf('C85') == [1000000], 'final amount 0 → dastavej price (C85)')
    ok(q("clientFinal(clientById['C119'])") == 1200000, 'an active hold with a typed price has a final amount (C119)')
    bad = pg.evaluate("""async () => { const out = []; const w = () => new Promise(r => setTimeout(r, 20));
      location.hash = '#/clients'; await w();
      const rows = [...document.querySelectorAll('#view tbody tr')].map(r => ({go: r.dataset.go || (r.querySelector('[data-go]') || {dataset: {}}).dataset.go, fin: r.children[9].innerText.trim(), paid: r.children[10].innerText.trim()}));
      for (const x of rows) { location.hash = x.go; await w(); const all = document.querySelector('[data-csel="all"]'); if (all) { all.click(); await w(); }
        const t = document.querySelector('#view').innerText; const m = t.match(/Paid till now\\s*\\n\\s*(\\S+)/), f = t.match(/Final amount\\s*\\n\\s*(\\S+)/); const n = s => s === '₹0' ? '—' : s;
        if (!m || n(m[1]) !== n(x.paid) || !f || n(f[1]) !== n(x.fin)) out.push(x.go); }
      return out; }""")
    ok(not bad, 'every client: Clients list Final amount and Paid till now = the folder (%s)' % bad[:5])
    menu = pg.evaluate("document.querySelector('#nav a[data-go=\"#/history\"] .ct').textContent.trim()")
    q("location.hash='#/history'"); pg.wait_for_timeout(300)
    rows = pg.evaluate("document.querySelectorAll('#view tbody tr:not(.tot)').length")
    ok(menu == str(rows), 'Edit history menu count = rows on the page (%s / %s)' % (menu, rows))
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
