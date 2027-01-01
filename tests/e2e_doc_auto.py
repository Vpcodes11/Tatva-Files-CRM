# Document status moves forward by itself (owner, Jan 2027: "not changing automatically, we have to do it manually"):
# MOU sheet / MOU date → MOU done · Date of dastavej or Actual Dastavej Date → Dastavej Ready at Office (Loan Case with a
# loan) · delivery date → Dastavej Delivered. Never backwards, never over a stage chosen by hand, each with its date.
# Works on any data: picks booked plots with no MOU and no dastavej record.
from playwright.sync_api import sync_playwright
from datetime import date
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    def box(sel, v): a.evaluate(f"document.querySelector('{sel}').value = '{v}'")
    st = lambda cid: q(f"clientById['{cid}'].docStatus")
    picks = q("(() => { const out = []; for (const c of D.clients) { const bs = c.bookings.map(id => bookingById[id]).filter(b => b && isConvertedBooking(b) && plotOwner[b.plot] === c.id); if (bs.length === 1 && !D.dastavej[bs[0].plot] && !mouOfBooking(bs[0].id) && /^mou not done$/i.test(c.docStatus || '') && plotFinalBase(c, bs[0].plot) > clientPaid(c, bs[0].plot)) out.push([c.id, bs[0].plot, bs[0].id]); } return out.slice(0, 3); })()")
    ok(len(picks) >= 2, f'booked folders with status "MOU not done", no MOU sheet, no dastavej: {picks}')
    (cid, pn, bid), (cid2, pn2, bid2) = picks[0], picks[1]
    today = date.today().isoformat()
    # 1. MOU made with the new form WITHOUT an MOU date → MOU done (the sheet is the MOU)
    go(f'#/client/{cid}')
    if q(f"bookingById['{bid}'].mouOpted") != 'Opted': a.click(f'[data-mouopt="{bid}"]'); a.wait_for_timeout(1500)
    ok(st(cid) == 'MOU not done', 'MOU switched on but nothing filled in yet: still "MOU not done"')
    a.click(f'[data-mouedit="{bid}"] >> nth=0'); a.wait_for_timeout(400)
    box('#mc_date', ''); box('#mc_due', '2027-02-10'); a.fill('#mc_n', '12'); a.wait_for_timeout(100)
    if not a.evaluate("document.querySelector('#mc_m').value"): a.fill('#mc_m', '50000')
    a.click('[data-dlgok]'); a.wait_for_timeout(2500)
    ok(q(f"!!mouOfBooking('{bid}')") and st(cid) == 'MOU done', f'MOU sheet made (no MOU date typed): Document status becomes "MOU done" by itself ({st(cid)})')
    ok(q(f"(clientById['{cid}'].docDates || {{}})['MOU done']") == today, 'the date it changed is saved with it')
    # 2. dastavej details with an Actual Dastavej Date → Dastavej Ready at Office
    go(f'#/client/{cid}'); a.click(f'[data-mkrec="dastavej|{pn}|{cid}"]'); a.wait_for_timeout(400)
    box('#mk_actualDate', '2027-01-15'); a.click('[data-dlgok]'); a.wait_for_timeout(2500)
    ok(st(cid) == 'Dastavej Ready at Office', f'Actual Dastavej Date filled in: "Dastavej Ready at Office" ({st(cid)})')
    # 3. delivery date with the pencil's save path (server first, then the screen) → Dastavej Delivered
    q(f"sendOps([{{op: 'patch', coll: 'dastavej', id: '{pn}', field: 'deliveryDate', value: '2027-01-20', label: 'test'}}]).then(() => setF('dastavej', D.dastavej['{pn}'], 'deliveryDate', '2027-01-20'))"); a.wait_for_timeout(2500)
    ok(st(cid) == 'Dastavej Delivered', f'delivery date filled in: "Dastavej Delivered" ({st(cid)})')
    a.reload(); a.wait_for_selector('#nav a', timeout=20000)
    ok(st(cid) == 'Dastavej Delivered' and q(f"clientById['{cid}'].docDates['Dastavej Delivered']") == today, 'saved on the server (after reload) with its date')
    go('#/history'); ok('set by the CRM' in a.inner_text('#view'), 'Edit history shows the changes as "set by the CRM"')
    # 4. a stage chosen by hand is kept: back to "Dastavej Draft" by hand, then another change in the folder
    q(f"sendOps([{{op: 'patch', coll: 'clients', id: '{cid}', field: 'docStatus', value: 'Dastavej Draft', label: 'test'}}]).then(() => setF('clients', clientById['{cid}'], 'docStatus', 'Dastavej Draft'))"); a.wait_for_timeout(1500)
    ok(st(cid) == 'Dastavej Draft', 'choosing a status by hand is not undone by the CRM')
    # 5. never backwards: a later stage typed by hand stays when an earlier fact changes
    q(f"sendOps([{{op: 'patch', coll: 'clients', id: '{cid2}', field: 'docStatus', value: 'Dastavej Draft at Naroda Office', label: 'test'}}]).then(() => setF('clients', clientById['{cid2}'], 'docStatus', 'Dastavej Draft at Naroda Office'))"); a.wait_for_timeout(1200)
    q(f"sendOps([{{op: 'patch', coll: 'bookings', id: '{bid2}', field: 'mouOpted', value: 'Opted', label: 'test'}}, {{op: 'patch', coll: 'bookings', id: '{bid2}', field: 'mouDate', value: '2027-01-02', label: 'test'}}]).then(() => {{ setF('bookings', bookingById['{bid2}'], 'mouOpted', 'Opted'); setF('bookings', bookingById['{bid2}'], 'mouDate', '2027-01-02'); }})"); a.wait_for_timeout(2000)
    ok(st(cid2) == 'Dastavej Draft at Naroda Office', f'never goes backwards: "Draft at Naroda Office" stays when the MOU date is filled in ({st(cid2)})')
    # 6. loan case
    q(f"sendOps([{{op: 'patch', coll: 'bookings', id: '{bid2}', field: 'loan', value: 'Loan Availed', label: 'test'}}]).then(() => setF('bookings', bookingById['{bid2}'], 'loan', 'Loan Availed'))"); a.wait_for_timeout(1500)
    go(f'#/client/{cid2}'); a.click(f'[data-mkrec="dastavej|{pn2}|{cid2}"]'); a.wait_for_timeout(400)
    box('#mk_date', '2027-01-18'); a.click('[data-dlgok]'); a.wait_for_timeout(2500)
    ok(st(cid2) == 'Dastavej Ready at Office (Loan Case)', f'Date of dastavej with a loan availed: "Dastavej Ready at Office (Loan Case)" ({st(cid2)})')
    # 7. "Without dastavej" is never touched
    if len(picks) > 2:
        cid3, pn3, bid3 = picks[2]
        q(f"sendOps([{{op: 'patch', coll: 'clients', id: '{cid3}', field: 'docStatus', value: 'Without dastavej', label: 'test'}}]).then(() => setF('clients', clientById['{cid3}'], 'docStatus', 'Without dastavej'))"); a.wait_for_timeout(1200)
        q(f"sendOps([{{op: 'patch', coll: 'bookings', id: '{bid3}', field: 'mouOpted', value: 'Opted', label: 'test'}}, {{op: 'patch', coll: 'bookings', id: '{bid3}', field: 'mouDate', value: '2027-01-02', label: 'test'}}]).then(() => {{ setF('bookings', bookingById['{bid3}'], 'mouOpted', 'Opted'); setF('bookings', bookingById['{bid3}'], 'mouDate', '2027-01-02'); }})"); a.wait_for_timeout(2000)
        ok(st(cid3) == 'Without dastavej', '"Without dastavej" is left as it is')
    n = q(f"store.edits.filter(e => e.coll === 'clients' && ['{cid}', '{cid2}'].includes(e.id) && e.field === 'docStatus' && /set by the CRM/.test(e.label || '')).length")
    ok(n == 4, f'one Edit history row per automatic change, no doubles ({n})')
    ok(not errs, 'no page errors (%s)' % errs[:2])
