# MOU block 3 × 4 (owner, Dec 2026) with an MOU sheet: start date, amount, tenure, monthly EMI, received, remaining,
# next due and "Open MOU sheet" come from the sheet. Fix: "Edit plan" keeps paid months and makes the other months add
# up to the MOU amount exactly (before, the months stopped adding up). Create sheet starts from the typed MOU boxes.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1500, 'height': 950}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    cid, bid, pn = q("(() => { for (const c of D.clients) for (const id of c.bookings) { const b = bookingById[id]; if (isConvertedBooking(b) && plotOwner[b.plot] === c.id && !mouOfBooking(b.id) && !D.dastavej[b.plot] && b.mouOpted !== 'Opted') return [c.id, b.id, b.plot]; } return [null, null, null]; })()")
    ok(cid is not None, f'a booked plot without an MOU sheet: {pn}')
    show = lambda: q(f"clientSel['{cid}'] = '{pn}'; render()")
    go(f'#/client/{cid}'); show(); a.wait_for_timeout(300)
    a.click('.moub [data-mouopt]'); a.wait_for_timeout(1200); show(); a.wait_for_timeout(300)
    q(f"(() => {{ const b = bookingById['{bid}'], c = D.clients.find(c => c.bookings.includes(b.id)), v = clientPaid(c, b.plot) + 600000; b.finalAmount = v; return sendOps([{{op: 'patch', coll: 'bookings', id: b.id, field: 'finalAmount', value: v}}]); }})()"); a.wait_for_timeout(800)  # MOU amount is worked out (final - paid): set the final so it comes to 600000
    q(f"sendOps([{{op: 'patch', coll: 'bookings', id: '{bid}', field: 'mouTenure', value: '12 months'}}, {{op: 'patch', coll: 'bookings', id: '{bid}', field: 'mouEmi', value: 50000}}, {{op: 'patch', coll: 'bookings', id: '{bid}', field: 'mouStart', value: '2027-01-10'}}]).then(() => {{ const b = bookingById['{bid}']; Object.assign(b, {{mouAmount: 600000, mouTenure: '12 months', mouEmi: 50000, mouStart: '2027-01-10'}}); render(); }})"); a.wait_for_timeout(800); show(); a.wait_for_timeout(300)
    a.click(f'[data-mouedit="{bid}"]'); a.wait_for_timeout(400)
    ok([q("document.querySelector('#mc_amt').value"), q("document.querySelector('#mc_n').value"), q("document.querySelector('#mc_m').value"), q("document.querySelector('#mc_due').value")] == ['600000', '12', '50000', '2027-01-10'],
       'Create MOU sheet: MOU amount worked out (final - paid), tenure, EMI and start date as typed')
    a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    mid = q(f"mouOfBooking('{bid}').id")
    go(f'#/client/{cid}'); show(); a.wait_for_timeout(300)
    txt = q("document.querySelector('.moub').innerText")
    labels = q("[...document.querySelectorAll('.moub > .kv, .moub > .mou2 > .kv')].map(k => k.querySelector('small').textContent)")
    ok(labels[:11] == ['MOU', 'MOU date', 'MOU plan', 'MOU start date', 'MOU amount', 'MOU tenure', 'Monthly EMI', 'Received till now', 'Remaining', 'Next due', 'MOU sheet'], '3 × 4 grid in the agreed order: %s' % labels[:11])
    ok('10/01/27' in txt and '₹6,00,000' in txt and '12 months' in txt and '₹50,000' in txt and 'Open MOU sheet' in txt, 'with a sheet: start date, amount, tenure, EMI, next due and Open MOU sheet come from the sheet')
    tops = q("['MOU', 'MOU date', 'MOU plan'].map(t => Math.round([...document.querySelectorAll('.moub > .kv')].find(k => k.querySelector('small').textContent === t).getBoundingClientRect().top))")
    ok(len(set(tops)) == 1, 'MOU · MOU date · MOU plan on one line')
    box = lambda t: q("(() => { const r = [...document.querySelectorAll('.moub .kv')].find(k => k.querySelector('small').textContent === '" + t + "').getBoundingClientRect(); return [r.left, r.right, r.top].map(Math.round); })()")
    nd, sh, emi, got, rem = [box(t) for t in ('Next due', 'MOU sheet', 'Monthly EMI', 'Received till now', 'Remaining')]
    ok(nd[2] == sh[2] and nd[:2] == emi[:2] and sh[0] == got[0] and sh[1] == rem[1], 'last row lines up with the 3 columns above: Next due under column 1, MOU sheet from column 2 to the right edge (%s %s)' % (nd, sh))
    ok(not q("[...document.querySelectorAll('.moub > .mou-sep')].some(s => s.getBoundingClientRect().top < [...document.querySelectorAll('.moub > .kv')].find(k => k.querySelector('small').textContent === 'Monthly EMI').getBoundingClientRect().top)"), 'no dividing line under the MOU / MOU date / MOU plan row')
    # month 1 paid with a bigger amount, then Edit plan: the other months must make up the rest exactly
    go(f'#/mou/{mid}'); a.click(f'[data-mourow="{mid}|1"]'); a.wait_for_timeout(400)
    a.fill('#mr_plan', '80000'); a.fill('#mr_amt', '80000'); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    a.click(f'[data-mouedit="{q(f"IDX.mou['{mid}'].bid")}"]'); a.wait_for_timeout(400); a.fill('#mc_m', '45000'); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    k = q(f"(k => [k.planned, k.total, IDX.mou['{mid}'].plan[0].amount])(mouCalc(IDX.mou['{mid}']))")
    ok(k[0] == k[1] == 600000 and k[2] == 80000, 'Edit / create MOU: the paid month keeps ₹80,000 and all months still add up to ₹6,00,000 (%s)' % k)
    ok('add up to' not in a.inner_text('#view'), 'no "months add up to … but the MOU total is …" warning after editing the plan')
    a.click(f'[data-mouedit="{q(f"IDX.mou['{mid}'].bid")}"]'); a.wait_for_timeout(400); a.fill('#mc_m', '90000'); a.click('[data-dlgok]'); a.wait_for_timeout(300)
    ok('more than the' in q("document.querySelector('#dlg_err').textContent") or 'less than' in q("document.querySelector('#dlg_err').textContent"), 'Edit / create MOU refuses an EMI that would leave the last month at ₹0')
    a.click('[data-dlgclose]')
    ok(not errs, 'no page errors (%s)' % errs[:3])
