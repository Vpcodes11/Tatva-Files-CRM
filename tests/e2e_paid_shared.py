# QA round 2 (Dec 2026). BUG-011: a DP typed on the first row of plots bought together (old sheet) is for the whole group,
# so it must be compared with the bank lines of every plot of the group (Mahendra Chhansiya 270 + 271 was counted twice).
# BUG-012: when one plot is shown, the Payments table shows the full payment AND this plot's share and totals the share,
# so its total = Paid till now — checked for EVERY client folder and EVERY plot. Run after tests/e2e.py.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1500, 'height': 1000}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    m = "clientById['C123']"
    ok(q(f"clientPaid({m})") == 3100000 and q(f"clientPaid({m}, '270')") == 1100000 and q(f"clientPaid({m}, '271')") == 1100000, 'Mahendra Chhansiya: paid = the bank lines (₹31,00,000; ₹11,00,000 each for 270 and 271), not ₹46,50,000')
    ok(q(f"typedDpRows({m}).length") == 0, 'no made-up "DP typed on the booking" row when the bank lines already hold the DP')
    for cid, want in [('C93', 1100000), ('C107', 1355500), ('C108', 704400), ('C115', 980000)]:
        ok(q(f"clientPaid(clientById['{cid}'])") == want == q(f"Math.round(paidOf(clientPayments('{cid}').filter(received)))"), f'{cid}: paid = its bank lines ({want})')
    # every folder, every plot: table total = Paid till now
    bad = q("""(() => { const out = []; const tot = () => { const f = [...document.querySelectorAll('#view tfoot')].filter(t => !t.closest('.dpop')).pop(); return f ? Number(f.innerText.replace(/[^\\d−-]/g, '').replace('−', '-')) : 0; };
      for (const c of D.clients) { for (const sel of ['all', ...clientPlots(c)]) { clientSel[c.id] = sel; location.hash = '#/client/' + c.id; render();
        const want = sel === 'all' ? clientPaid(c) : clientPaid(c, sel); const got = document.querySelector('#view tfoot') ? tot() : 0;
        if (Math.abs(got - Math.round(want)) > 1) out.push(c.name + ' ' + sel + ': table ' + got + ' / paid ' + Math.round(want)); } } return out; })()""")
    ok(not bad, 'all %d folders, every plot: Payments total = Paid till now %s' % (q("D.clients.length"), bad[:8]))
    q(f"clientSel['C123'] = '270'; location.hash = '#/client/C123'; render()"); a.wait_for_timeout(300)
    heads = q("[...[...document.querySelectorAll('#view .tablecard')].pop().querySelectorAll('thead th')].map(t => t.innerText.trim().toUpperCase())")
    ok('FULL PAYMENT' in heads and 'FOR PLOT 270' in heads and 'shared by plots 270, 271' in a.inner_text('#view'), 'one plot shown: "Full payment" and "For plot 270" columns, shared rows say so: %s' % heads)
    q(f"clientSel['C123'] = 'all'; render()"); a.wait_for_timeout(300)
    ok('FULL PAYMENT' not in a.inner_text('#view').upper(), 'All plots: just the Amount column')
    ok(not errs, 'no page errors (%s)' % errs[:3])
