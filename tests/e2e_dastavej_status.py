# Dastavej stages (owner, Dec 2026): Document status offers Dastavej Draft · Draft at Naroda Office · Ready at Office ·
# Ready at Office (Loan Case) · Delivered; "Delivered" counts as dastavej done (no lapse). The dastavej details have an
# "Actual Dastavej Date" (folder, add form, plot page). Run after tests/e2e.py.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
NEW = ['Dastavej Draft', 'Dastavej Draft at Naroda Office', 'Dastavej Ready at Office', 'Dastavej Ready at Office (Loan Case)', 'Dastavej Delivered']
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    ok(all(x in q("OPTS.docStatus") for x in NEW), 'Document status offers the five dastavej stages: %s' % q("OPTS.docStatus"))
    cid, pn, bid = q("(() => { for (const c of D.clients) for (const id of c.bookings) { const b = bookingById[id]; if (isConvertedBooking(b) && b.plot && plotOwner[b.plot] === c.id && !D.dastavej[b.plot] && canLapse(c, b)) return [c.id, b.plot, b.id]; } return [null, null, null]; })()")
    ok(cid is not None, f'a booked plot without dastavej details: {pn}')
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    a.click('.stats .stat:has-text("Document status") .pen'); a.wait_for_timeout(300)
    opts = q("[...document.querySelector('.dlg select').options].map(o => o.value)")
    ok(all(x in opts for x in NEW), 'the Document status pencil lists the five stages')
    a.select_option('.dlg select', 'Dastavej Ready at Office (Loan Case)'); a.click('[data-dlgok]'); a.wait_for_timeout(1000)
    a.reload(); a.wait_for_selector('#nav a'); go(f'#/client/{cid}')
    ok(q(f"clientById['{cid}'].docStatus") == 'Dastavej Ready at Office (Loan Case)', 'saved: Dastavej Ready at Office (Loan Case)')
    import datetime; td = datetime.date.today()
    ok(q(f"clientById['{cid}'].docDates['Dastavej Ready at Office (Loan Case)']") == td.isoformat(), 'the date the stage was set is saved with it (%s)' % td.isoformat())
    ok(('since ' + td.strftime('%d/%m/%y')) in q("document.querySelector('.stats').innerText"), 'Document status block says "since %s"' % td.strftime('%d/%m/%y'))
    ok(q("!!document.querySelector('details.dochist-d') && !document.querySelector('details.dochist-d').open") and not a.is_visible('.dochist'), 'the Document status history is not on the main screen: a closed line at the bottom of the folder')
    q("document.querySelector('details.dochist-d').open = true"); a.wait_for_timeout(100)
    ok('Dastavej Ready at Office (Loan Case)' in q("document.querySelector('.dochist').innerText") and td.strftime('%d/%m/%y') in q("document.querySelector('.dochist').innerText"), 'opening it shows every stage with its date')
    a.click('.stats .stat:has-text("Document status") .pen'); a.wait_for_timeout(300); a.select_option('.dlg select', 'Dastavej Delivered'); a.click('[data-dlgok]'); a.wait_for_timeout(1000)
    a.reload(); a.wait_for_selector('#nav a'); go(f'#/client/{cid}')
    ok(q(f"Object.keys(clientById['{cid}'].docDates)").count('Dastavej Delivered') == 1 and 'Dastavej Ready at Office (Loan Case)' in q(f"Object.keys(clientById['{cid}'].docDates)"), 'each stage keeps its own date (Ready at Office (Loan Case) and Delivered)')
    ok(q(f"docLock(clientById['{cid}'], bookingById['{bid}'])") == 'the dastavej is done', 'Dastavej Delivered counts as the dastavej done (the plot can no longer be lapsed)')
    r = q(f"fetch('/api/ops', {{method: 'POST', headers: {{'content-type': 'application/json'}}, body: JSON.stringify({{ops: [{{op: 'patch', coll: 'bookings', id: '{bid}', field: 'outcome', value: 'Lapsed'}}]}})}}).then(r => r.json())")
    ok('dastavej is done' in str(r.get('error', '')), 'the server refuses to lapse it too: %s' % r.get('error'))
    # Actual Dastavej Date
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    ok('actual dastavej date' in q("document.querySelector('.pcols').innerText").lower(), 'the folder shows "Actual Dastavej Date"')
    a.click(f'[data-mkrec="dastavej|{pn}|{cid}"]'); a.wait_for_timeout(300)
    ok(q("!!document.querySelector('#mk_actualDate')"), 'Add dastavej details has an Actual Dastavej Date box')
    q("document.querySelector('#mk_actualDate').value = '2026-12-14'"); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    a.reload(); a.wait_for_selector('#nav a'); go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    ok(q(f"D.dastavej['{pn}'].actualDate") == '2026-12-14' and '14/12/26' in q("document.querySelector('.pcols').innerText"), 'saved and shown as 14/12/26')
    go(f'#/plot/{pn}'); ok('Actual Dastavej Date' in a.inner_text('#view') and '14/12/26' in a.inner_text('#view'), 'the plot page shows it too')
    ok(not errs, 'no page errors (%s)' % errs[:3])
