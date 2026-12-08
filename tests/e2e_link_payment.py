# Data check → "Link to client" (Dec 2026): bank lines without a client get a suggested client (name or plot in the
# line); linking makes the payment count in that client's Paid till now, is in Edit history and can be undone.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    pid = q("D.payments.find(p => !p.clients.length && /siddhapura/i.test(p.text || '')).id")
    kid = q("D.payments.find(p => !p.clients.length && /bhattkushang/i.test(p.text || '')).id")
    ok(q(f"paySuggest(D.payments.find(p => p.id === '{pid}')).map(x => x.c.name)") == ['Alpesh Siddhapura'], 'line "Alpesh Siddhapura 286" → suggests Alpesh Siddhapura')
    ok(q(f"paySuggest(D.payments.find(p => p.id === '{kid}')).map(x => x.c.name)") == ['Kushang Bhatt'], 'line "312 313 plot … bhattkushang" → suggests Kushang Bhatt')
    ok(q("D.payments.filter(p => !p.clients.length && /SENDHWA|C ASH DEP|sahilmakwana 465/.test(p.text || '')).every(p => !paySuggest(p).length)"), 'plain cash deposit / staff UPI lines suggest nobody')
    ok(q("paySuggest(D.payments.find(p => /NITAT GHELANI/.test(p.text || ''))).map(x => x.c.name)") == ['Tejas'], 'cheque "NITAT GHELANI" → Tejas (folder also named Ghelani Nitaben Tejashkumar)')
    ok(q("D.payments.filter(p => !p.clients.length && paySuggest(p).length).map(p => paySuggest(p)[0].c.name).sort()") == ['Alpesh Siddhapura', 'Atul Patel', 'Kushang Bhatt', 'Satani Beinda Pritesh', 'Tejas'], 'only lines that really name a client get a suggestion (%s)' % q("D.payments.filter(p => !p.clients.length && paySuggest(p).length).map(p => p.sr + ' ' + paySuggest(p)[0].c.name)"))
    cid = q("D.clients.find(c => c.name === 'Kushang Bhatt').id")
    paid0 = q(f"clientPaid(clientById['{cid}'])"); un0 = q("D.payments.filter(p => !p.clients.length).length"); e0 = q("store.edits.filter(e => /linked to Kushang Bhatt/.test(e.label)).length")
    q("location.hash = '#/check'"); pg.wait_for_timeout(400)
    ok('Kushang Bhatt' in pg.inner_text('#view') and pg.locator(f'[data-linkpay="{kid}"]').count() == 1, 'Data check shows the suggestion and a Link to client button')
    pg.click(f'[data-linkpay="{kid}"]'); pg.wait_for_timeout(300)
    ok(pg.input_value('#lp_c') == cid and pg.input_value('#lp_p') == '312', 'the form starts on the suggested client and the plot named in the line (312)')
    pg.click('[data-dlgok]'); pg.wait_for_timeout(1200)
    amt = q(f"D.payments.find(p => p.id === '{kid}').amount")
    ok(q(f"clientPaid(clientById['{cid}'])") == paid0 + amt and q("D.payments.filter(p => !p.clients.length).length") == un0 - 1, "linked: Kushang Bhatt's Paid till now went up by ₹%s, one less unlinked payment" % amt)
    pg.reload(); pg.wait_for_selector('#nav a', timeout=20000)
    ok(q(f"D.payments.find(p => p.id === '{kid}').clients[0]") == cid and q(f"D.payments.find(p => p.id === '{kid}').amount") == amt, 'saved on the server; the amount is unchanged')
    ok(q("store.edits.filter(e => /linked to Kushang Bhatt/.test(e.label)).length") == e0 + 2, 'the link is in Edit history')
    q("location.hash = '#/history'"); pg.wait_for_timeout(400)
    for _ in range(2):
        pg.locator('tr:has-text("linked to Kushang Bhatt") [data-undo]').first.click(); pg.wait_for_timeout(300)
        if pg.locator('[data-dlgok]').count(): pg.click('[data-dlgok]')
        pg.wait_for_timeout(900)
    pg.reload(); pg.wait_for_selector('#nav a', timeout=20000)
    ok(q(f"D.payments.find(p => p.id === '{kid}').clients.length") == 0 and q(f"clientPaid(clientById['{cid}'])") == paid0, 'Undo in Edit history unlinks it again')
    # Alpesh Siddhapura: his ₹1,100 is already inside the DP typed on his booking, so linking it must not count it twice
    aid = q("D.clients.find(c => c.name === 'Alpesh Siddhapura').id"); a0 = q(f"clientPaid(clientById['{aid}'])")
    q(f"(p => {{ p.clients = ['{aid}']; p.plots = ['286']; reindex(); }})(D.payments.find(p => p.id === '{pid}'))")
    ok(q(f"clientPaid(clientById['{aid}'])") == a0, 'a bank line already covered by the DP typed on the booking is not counted twice (Paid stays ₹%s)' % a0)
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
