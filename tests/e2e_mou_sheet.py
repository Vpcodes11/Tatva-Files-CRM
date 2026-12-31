# MOU sheets (owner, Dec 2026): like the office's MOU Excel — create the plan once (MOU amount, monthly instalment,
# first due date, months) and the CRM writes one row per month (Months · Outstanding · Amount to be paid as per payment
# plan · Due date · Received date · Received amount · Verified by · A/c credited). Payments for a month are real
# payments (count in Paid till now); increments raise the Outstanding and the Final amount; the client folder shows
# MOU received / remaining / next due / overdue worked out; columns are chosen per client; MOU dues list.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    box = lambda sel, v: pg.evaluate("([s, v]) => { const i = document.querySelector(s); i.value = v; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); }", [sel, v])
    # a booked plot, MOU switched on, no sheet yet
    info = q("(() => { const b = D.bookings.find(b => isConvertedBooking(b) && !mouOfBooking(b.id) && D.clients.some(c => c.bookings.includes(b.id) && plotOwner[b.plot] === c.id) && !mouDone(b)); const c = D.clients.find(c => c.bookings.includes(b.id)); return {bid: b.id, cid: c.id, plot: b.plot, opted: b.mouOpted}; })()")
    q(f"(() => {{ const b = bookingById['{info['bid']}'], c = D.clients.find(c => c.bookings.includes(b.id)), v = clientPaid(c, b.plot) + 600000; b.finalAmount = v; return sendOps([{{op: 'patch', coll: 'bookings', id: b.id, field: 'finalAmount', value: v}}]); }})()"); pg.wait_for_timeout(800)  # MOU amount is worked out (final - paid): set the final so it comes to 600000
    paid0 = q(f"clientPaid(clientById['{info['cid']}'])"); fin0 = q(f"clientFinal(clientById['{info['cid']}'])")
    q(f"location.hash = '#/client/{info['cid']}'"); pg.wait_for_timeout(300)
    sel = pg.locator(f'[data-csel="{info["plot"]}"]')
    if sel.count(): sel.click(); pg.wait_for_timeout(200)
    if info['opted'] != 'Opted': pg.click(f'[data-mouopt="{info["bid"]}"]'); pg.wait_for_timeout(900)
    ok(pg.locator(f'[data-mouedit="{info["bid"]}"]').count() == 1, 'MOU switched on, no sheet yet: the folder shows "+ Create MOU sheet"')
    pg.click(f'[data-mouedit="{info["bid"]}"]'); pg.wait_for_timeout(300)
    pg.fill('#mc_n', '36'); pg.fill('#mc_m', '16667'); box('#mc_due', '2026-08-10'); pg.wait_for_timeout(100)
    ok('35 × ₹16,667' in pg.inner_text('#mc_sum') and '10/08/26' in pg.inner_text('#mc_sum'), 'the form shows the schedule before saving: %s' % pg.inner_text('#mc_sum'))
    pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    mid = q(f"mouOfBooking('{info['bid']}').id")
    ok(pg.evaluate("location.hash") == '#/mou/' + mid, 'saving opens the new MOU sheet')
    rows = q(f"mouCalc(IDX.mou['{mid}']).rows.map(r => [r.n, r.outstanding, r.amount, r.due])")
    ok(len(rows) == 36 and rows[0] == [1, 600000, 16667, '2026-08-10'] and rows[1] == [2, 583333, 16667, '2026-09-10'] and rows[3][1] == 549999 and rows[35][3] == '2029-07-10' and sum(r[2] for r in rows) == 600000,
       'schedule like the Excel: 36 months, Outstanding 6,00,000 → 5,83,333 → … 5,49,999, due on the 10th, adds up to ₹6,00,000 (%s)' % rows[:4])
    head = pg.locator('#view thead').inner_text()
    ok(all(x in head.upper() for x in ['MONTHS', 'OUTSTANDING', 'AMOUNT TO BE PAID AS PER PAYMENT PLAN', 'DUE DATE', 'RECEIVED DATE', 'RECEIVED AMOUNT', 'VERIFIED BY', 'A/C CREDITED']), 'the sheet has the Excel columns: %s' % head.replace('\n', ' | '))
    # four payments, like the screenshot (Rashi, TRPL)
    for n, d in [(1, '2026-08-10'), (2, '2026-09-10'), (3, '2026-10-08'), (4, '2026-11-04')]:
        pg.click(f'[data-mourow="{mid}|{n}"]'); pg.wait_for_selector('#mr_amt')
        pg.fill('#mr_amt', '16667'); box('#mr_date', d); pg.select_option('#mr_ver', label=q("verifierNames()[0]")); pg.select_option('#mr_ac', 'TRPL')
        pg.click('[data-dlgok]'); pg.wait_for_timeout(900)
    k = q(f"(k => [k.got, k.paidMonths, k.next.n, k.next.due, k.remaining])(mouCalc(IDX.mou['{mid}']))")
    ok(k == [66668, 4, 5, '2026-12-10', 600000 - 66668], 'after 4 payments: received ₹66,668, 4 of 36 months paid, next due month 5 on 10/12/26 (%s)' % k)
    ok(q(f"D.payments.filter(p => p.mouOf === '{mid}').every(p => p.acCredited === 'TRPL' && p.verifiedBy && p.clients[0] === '{info['cid']}' && /^MOU instalment/.test(p.text))"), 'each month is saved as a payment of the client, with Verified by and A/c credited')
    ok(q(f"clientPaid(clientById['{info['cid']}'])") == paid0 + 66668, "the client's Paid till now went up by the MOU instalments (₹66,668)")
    # increment: +25,000 from 01/12/26 → outstanding of month 5 on, MOU total, Final amount
    ok(pg.locator('[data-mouinc]').count() == 0 and pg.locator('[data-mouplan]').count() == 0 and pg.locator(f'[data-mouedit="{info["bid"]}"]').count() == 1, 'the sheet has one "Edit / create MOU" button (no separate "+ Increase" / "Edit plan")')
    pg.click(f'[data-mouedit="{info["bid"]}"]'); pg.wait_for_selector('#mc_inf')
    pg.fill('#mc_inf', '25000'); pg.wait_for_timeout(100)
    ok(q("+document.querySelector('#mc_total').value") == 625000, 'typing the price inflation updates the Total MOU amount (₹6,25,000)')
    pg.click('[data-dlgok]'); pg.wait_for_timeout(900)
    k = q(f"(k => [k.total, k.rows[3].outstanding, k.rows[4].outstanding, k.incTotal])(mouCalc(IDX.mou['{mid}']))")
    ok(k == [625000, 549999, 558332, 25000], 'price inflation ₹25,000 (counts from the first unpaid month): MOU total ₹6,25,000; month 4 outstanding unchanged, month 5 outstanding +₹25,000 (%s)' % k)
    ok(q(f"clientFinal(clientById['{info['cid']}'])") == (fin0 or 0) + 25000, "the increment is added to the client's Final amount")
    # owner, Dec 30 2026: the months always add up to the MOU total (the increase goes to the last month), no warning
    ok('The months add up to' not in pg.inner_text('#view') and q(f"(k => k.planned === k.total)(mouCalc(IDX.mou['{mid}']))"), 'after the increase the months still add up to the MOU total (no warning)')
    pg.click(f'[data-mouaddm="{mid}"]'); pg.wait_for_timeout(900)
    k = q(f"(k => [k.months, k.planned, k.total])(mouCalc(IDX.mou['{mid}']))")
    ok(k == [37, 625000, 625000] and 'The months add up to' not in pg.inner_text('#view'), '"+ Add month" adds month 37 for the rest (₹25,000): months add up again (%s)' % k)
    # overdue: a month due in the past and not paid
    q(f"(m => {{ m.plan[4].due = '2026-01-10'; }})(IDX.mou['{mid}'])")
    k = q(f"(k => [k.overdue.n, k.overdue.amount])(mouCalc(IDX.mou['{mid}']))")
    ok(k == [1, 16667], 'a month past its due date and not paid counts as overdue (%s)' % k)
    q(f"(m => {{ m.plan[4].due = '2026-12-10'; }})(IDX.mou['{mid}'])")
    # columns per client + own column
    pg.click(f'[data-moucols="{mid}"]'); pg.wait_for_timeout(250)
    pg.uncheck('[data-mc="verifiedBy"]'); pg.fill('#mc_new', 'Cheque no.'); pg.click('#mc_add'); pg.click('[data-dlgok]'); pg.wait_for_timeout(900)
    head = pg.locator('#view table').first.locator('thead').inner_text().upper()
    ok('VERIFIED BY' not in head and 'CHEQUE NO.' in head, 'Columns: Verified by hidden, own column "Cheque no." added for this client only')
    pg.click(f'[data-mourow="{mid}|5"]'); pg.wait_for_timeout(250)
    ok(pg.locator('[data-mcv]').count() == 1, 'the month form has a box for the own column')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    # the client folder shows it all, worked out
    q(f"location.hash = '#/client/{info['cid']}'"); pg.wait_for_timeout(400)
    if sel.count(): pg.click(f'[data-csel="{info["plot"]}"]'); pg.wait_for_timeout(200)
    t = pg.inner_text('#view')
    ok('₹66,668' in t and '₹5,58,332' in t and 'Next due ₹16,667 on 10/12/26' in t.replace('\n', ' ') and 'Open MOU sheet' in t, 'client folder MOU block: received ₹66,668, remaining ₹5,58,332, next due ₹16,667 on 10/12/26, Open MOU sheet')
    ok(q("[...document.querySelectorAll('#view .tablecard')].some(t => /MOU instalment 4/.test(t.innerText))"), "the MOU instalments are in the folder's Payments")
    # owner, Dec 2026: Final amount (as agreed; Price per sq yd from it) and Total after MOU (+ increments) side by side
    st = q("Object.fromEntries([...document.querySelectorAll('#view .stats .stat')].map(x => [x.querySelector('small').innerText.trim(), x.querySelector('div').innerText.trim()]))")
    base = q(f"plotFinalBase(clientById['{info['cid']}'], '{info['plot']}')"); area = q(f"D.plots['{info['plot']}'].area")
    ok(st.get('Final amount', '').startswith(q(f"inr({base})")) and q(f"inr({base} + 25000)") in st.get('Total after MOU', '') and '+ ₹25,000 increase by admin' in st.get('Total after MOU', ''),
       'folder blocks: Final amount %s (as agreed) and Total after MOU %s' % (st.get('Final amount'), st.get('Total after MOU')))
    ok(st.get('Price per sq yd', '').startswith(q(f"inr(Math.round({base} / {area}))")), 'Price per sq yd comes from the Final amount, not the total after MOU (%s)' % st.get('Price per sq yd'))
    rem = q(f"inr({base} + 25000 - clientPaid(clientById['{info['cid']}'], '{info['plot']}'))")
    ok(st.get('Remaining after MOU', '').startswith(rem), 'Remaining after MOU = Total after MOU − Paid till now (%s)' % st.get('Remaining after MOU'))
    rem0 = q(f"inr({base} - clientPaid(clientById['{info['cid']}'], '{info['plot']}'))")
    ok(st.get('Remaining on final amount', '').startswith(rem0), 'Remaining on final amount = Final amount − Paid till now (%s)' % st.get('Remaining on final amount'))
    pg.click(f'[data-mouopt="{info["bid"]}"]'); pg.wait_for_timeout(600)
    ok(q(f"bookingById['{info['bid']}'].mouOpted") == 'Opted' and 'MOU sheet' in pg.inner_text('#toastBox'), 'the MOU switch cannot be turned off while the plot has an MOU sheet')
    # MOU dues list
    q("location.hash = '#/mous'"); pg.wait_for_timeout(400)
    ok(q(f"!!document.querySelector('#view tr[data-go=\"#/mou/{mid}\"]')"), 'Menu → MOU lists the sheet')
    # agent: view only
    ok(q("AGENT_PAGES.includes('mou') && !AGENT_PAGES.includes('mous')"), 'agents can open a client\'s MOU sheet (view only), not the MOU list')
    pg.reload(); pg.wait_for_selector('#nav a', timeout=20000)
    ok(q(f"(k => [k.got, k.total, k.months])(mouCalc(IDX.mou['{mid}']))") == [66668, 625000, 37], 'everything is saved on the server')
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
