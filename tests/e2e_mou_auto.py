# MOU amount worked out (owner, Dec 30 2026): MOU amount = Final amount − everything paid outside the MOU sheet, never
# typed; only the increase is typed by the admin. The months always add up to the MOU total, the MOU's Remaining equals
# the folder's "Remaining after MOU", the folder shows two remaining balances, the MOU block has a proper Edit button and
# MOU payments are whole rupees. Works on any data: picks a booked plot with MOU on and no sheet.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    def stat(label): return q(f"(() => {{ const s = [...document.querySelectorAll('.stats .stat')].find(x => x.querySelector('small').textContent.trim().toLowerCase() === '{label}'.toLowerCase()); return s ? +[...s.querySelector(':scope > div').childNodes].filter(n => n.nodeType === 3 || !n.matches('span.muted, .docsince')).map(n => n.textContent).join('').replace(/[^0-9]/g, '') : null; }})()")
    cid, pn, bid = q("(() => { for (const c of D.clients) for (const id of c.bookings) { const b = bookingById[id]; if (b && isConvertedBooking(b) && b.mouOpted === 'Opted' && !mouOfBooking(b.id) && plotFinalBase(c, b.plot) > clientPaid(c, b.plot)) return [c.id, b.plot, b.id]; } return [null, null, null]; })()")
    ok(cid is not None, f'a booked plot with MOU on and no sheet: {pn}')
    fin, paid = q(f"[plotFinalBase(clientById['{cid}'], '{pn}'), clientPaid(clientById['{cid}'], '{pn}')]")
    left = round(fin - paid)
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    ok(stat('Remaining on final amount') == left and stat('Remaining after MOU') == left, f'two remaining balances, both {left} before any increase')
    pen = a.locator('.psub .pen.pen-big').first
    ok(pen.count() == 1 and q("getComputedStyle(document.querySelector('.psub .pen.pen-big'), '::after').content") == '"Edit"' and pen.bounding_box()['height'] >= 30 and pen.bounding_box()['width'] >= 60, 'the MOU block has a big "Edit" button')
    pen.click(); a.wait_for_timeout(300); ok(a.evaluate("!!document.querySelector('#dlg .dlg')"), 'it opens the MOU edit form'); a.locator('[data-dlgclose]').first.click(); a.wait_for_timeout(200)
    ok(str(left) == q("(() => { const k = [...document.querySelectorAll('.moub .kv')].find(k => k.querySelector('small').textContent === 'MOU amount'); return k.querySelector(':scope > div').textContent.replace(/[^0-9]/g, ''); })()"), 'MOU amount (no sheet yet) is worked out: final − paid')
    a.click(f'[data-moucreate="{bid}"]'); a.wait_for_timeout(400)
    ok(q("document.querySelector('#mc_amt').readOnly") and q("+document.querySelector('#mc_amt').value") == left, f'Create MOU sheet: the amount is worked out ({left}) and cannot be typed')
    a.fill('#mc_n', '10'); a.wait_for_timeout(100); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    mid = q(f"mouOfBooking('{bid}').id")
    ok(mid and q(f"mouCalc(IDX.mou['{mid}']).base") == left and q(f"mouCalc(IDX.mou['{mid}']).planned") == left, 'sheet made: MOU amount and the months both = the worked-out amount')
    a.click(f'[data-mourow="{mid}|1"]'); a.wait_for_timeout(400)
    a.fill('#mr_amt', '99890.6'); a.locator('#mr_amt').blur(); a.wait_for_timeout(100)
    ok(a.evaluate("document.querySelector('#mr_amt').value") == '99891', 'the payment box rounds to whole rupees when you leave it')
    a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    amt = q(f"D.payments.find(p => p.mouOf === '{mid}').amount")
    ok(amt == 99891, f'MOU payment saved in whole rupees: {amt}')
    k = q(f"mouCalc(IDX.mou['{mid}'])")
    ok(k['base'] == left, 'a payment on the sheet does not change the MOU amount (it counts as paid inside the MOU)')
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    ok(stat('Remaining after MOU') == k['remaining'] == left - 99891, f"MOU Remaining = folder's Remaining after MOU = {k['remaining']}")
    go(f'#/mou/{mid}'); a.click(f'[data-mouinc="{mid}"] >> nth=0'); a.wait_for_timeout(400)
    a.fill('#mi_amt', '50000'); a.fill('#mi_why', 'agreed with the client'); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    k = q(f"mouCalc(IDX.mou['{mid}'])")
    ok(k['total'] == left + 50000 and k['planned'] == k['total'], f"increase by admin: MOU total {k['total']} and the months add up to it")
    ok('months add up to' not in a.inner_text('#view'), 'no "months don\'t match" warning on the sheet')
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    ok(stat('Total after MOU') == fin + 50000 and stat('Remaining after MOU') == k['remaining'] and stat('Remaining on final amount') == left - 99891,
       f"folder: Total after MOU {stat('Total after MOU')}, Remaining after MOU {stat('Remaining after MOU')} (= MOU remaining), Remaining on final {stat('Remaining on final amount')}")
    q(f"bookingById['{bid}'].finalAmount = {fin} + 100000; render()"); a.wait_for_timeout(300)  # final amount changed (not saved)
    k = q(f"mouCalc(IDX.mou['{mid}'])")
    ok(k['base'] == left + 100000 and k['planned'] == k['total'], 'a new final amount changes the MOU amount by itself, and the months still add up')
    q(f"bookingById['{bid}'].finalAmount = {fin}; render()")
    for pg in ['#/visits', '#/clients', '#/plots', '#/mous', f'#/mou/{mid}', f'#/client/{cid}', '#/partner', '#/landowners', '#/check', '#/history']:
        go(pg)
    ok(not errs, 'no page errors (%s)' % errs[:2])
