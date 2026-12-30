# MOU sheet months are paid in order (owner, Dec 2026): money received is put against month 1, then month 2 … —
# ₹1,00,000 against a ₹10,000 EMI = 10 months Paid; ₹9,000 = Part paid; extra beyond the last month = paid ahead.
# Amounts are whole rupees (a typed 9,999.6 is saved as 10,000).
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    box = lambda sel, v: pg.evaluate("([s, v]) => { const i = document.querySelector(s); i.value = v; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); }", [sel, v])
    info = q("(() => { const b = D.bookings.find(b => isConvertedBooking(b) && !mouOfBooking(b.id) && b.mouOpted === 'Opted' && D.clients.some(c => c.bookings.includes(b.id) && plotOwner[b.plot] === c.id)) || D.bookings.find(b => isConvertedBooking(b) && !mouOfBooking(b.id) && D.clients.some(c => c.bookings.includes(b.id) && plotOwner[b.plot] === c.id) && !mouDone(b)); const c = D.clients.find(c => c.bookings.includes(b.id)); return {bid: b.id, cid: c.id, plot: b.plot, opted: b.mouOpted}; })()")
    q(f"(() => {{ const b = bookingById['{info['bid']}'], c = D.clients.find(c => c.bookings.includes(b.id)), v = clientPaid(c, b.plot) + 120000; b.finalAmount = v; return sendOps([{{op: 'patch', coll: 'bookings', id: b.id, field: 'finalAmount', value: v}}]); }})()"); pg.wait_for_timeout(800)  # MOU amount is worked out (final - paid): set the final so it comes to 120000
    q(f"location.hash = '#/client/{info['cid']}'"); pg.wait_for_timeout(300)
    if pg.locator(f'[data-csel="{info["plot"]}"]').count(): pg.click(f'[data-csel="{info["plot"]}"]'); pg.wait_for_timeout(200)
    if info['opted'] != 'Opted': pg.click(f'[data-mouopt="{info["bid"]}"]'); pg.wait_for_timeout(900)
    pg.click(f'[data-moucreate="{info["bid"]}"]'); pg.wait_for_selector('#mc_amt')
    pg.fill('#mc_n', '12'); pg.fill('#mc_m', '9999.6'); box('#mc_due', '2026-01-10'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    mid = q(f"mouOfBooking('{info['bid']}').id")
    ok(q(f"IDX.mou['{mid}'].plan.every(r => Number.isInteger(r.amount)) && IDX.mou['{mid}'].plan[0].amount === 10000"), 'a typed EMI of 9,999.6 is saved as ₹10,000 (whole rupees)')
    def pay(n, amt, d):
        pg.click(f'[data-mourow="{mid}|{n}"]'); pg.wait_for_selector('#mr_amt'); pg.fill('#mr_amt', str(amt)); box('#mr_date', d); pg.click('[data-dlgok]'); pg.wait_for_timeout(1000)
    pay(1, 100000, '2026-01-10')
    k = q(f"(k => [k.paidMonths, k.rows.map(r => r.status), k.next && [k.next.n, k.next.amount]])(mouCalc(IDX.mou['{mid}']))")
    ok(k[0] == 10 and k[1][:10] == ['Paid'] * 10 and k[2] == [11, 10000], '₹1,00,000 entered on month 1 pays months 1–10 (10 Paid), next due month 11 ₹10,000: %s' % k)
    t = pg.inner_text('#view')
    ok("from another month's payment" in t and 'paid for this month' in pg.locator('#view thead').first.inner_text().lower(), "the sheet shows 'Paid for this month' and that months 2-10 were paid from another month's payment")
    pay(11, 9000, '2026-11-10')
    k = q(f"(k => [k.rows[10].status, k.rows[10].short, k.rows[11].status])(mouCalc(IDX.mou['{mid}']))")
    ok(k[0] == 'Part paid' and k[1] == 1000, '₹9,000 for month 11 = Part paid, ₹1,000 short: %s' % k)
    pay(12, 15000, '2026-12-10')
    k = q(f"(k => [k.paidMonths, k.ahead, k.remaining, k.next])(mouCalc(IDX.mou['{mid}']))")
    ok(k[0] == 12 and k[1] == 4000 and k[2] == -4000 and k[3] is None, 'a later ₹15,000 covers month 11\'s ₹1,000 and month 12, ₹4,000 paid ahead; nothing due: %s' % k)
    ok('Paid ahead' in pg.inner_text('#view'), 'the sheet shows "Paid ahead"')
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()
