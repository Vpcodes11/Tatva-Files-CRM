# Variable payment MOU (owner, Jan 2027): paid in batches, not month by month — no monthly plan, no "amount to be paid",
# no due dates, no outstanding per month; only the payments and ONE remaining amount. Works on any data: picks a booked
# plot with MOU off and no sheet.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    def box(sel, v): a.evaluate(f"document.querySelector('{sel}').value = '{v}'")
    info = q("(() => { for (const c of D.clients) for (const id of c.bookings) { const b = bookingById[id]; if (b && isConvertedBooking(b) && plotOwner[b.plot] === c.id && !mouOfBooking(b.id) && plotFinalBase(c, b.plot) > clientPaid(c, b.plot) + 200000) return [c.id, b.id, b.plot]; } return null; })()")
    ok(info is not None, f'a booked plot with no MOU sheet: {info}')
    cid, bid, pn = info
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    if q(f"bookingById['{bid}'].mouOpted") != 'Opted': a.click(f'[data-mouopt="{bid}"]'); a.wait_for_timeout(1500); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    a.click(f'[data-mouedit="{bid}"] >> nth=0'); a.wait_for_timeout(400)
    a.select_option('#mc_plan', 'Variable payment'); a.wait_for_timeout(200)
    hidden = q("[...document.querySelectorAll('#dlg [data-fixed]')].map(l => l.offsetParent === null)")
    ok(hidden and all(hidden), 'Variable payment: First due date, MOU tenure and EMI boxes are hidden')
    ok('in batches' in a.inner_text('#mc_sum'), 'the form says it is paid in batches, no monthly plan')
    box('#mc_date', '2027-01-02'); a.click('[data-dlgok]'); a.wait_for_timeout(2000)
    mid = q(f"(mouOfBooking('{bid}') || {{}}).id")
    ok(mid and q(f"IDX.mou['{mid}'].plan.length") == 0 and q(f"mouCalc(IDX.mou['{mid}']).variable"), 'sheet made with no months (no monthly plan)')
    total = q(f"mouCalc(IDX.mou['{mid}']).total")
    go(f'#/mou/{mid}'); t = a.inner_text('#view')
    ok('Variable payment' in t and not any(w in t for w in ['Due date', 'Amount to be paid', 'Outstanding', 'Months paid', 'Next due', '+ Add month']), 'sheet page: no due date, amount to be paid, outstanding, months or "+ Add month"')
    def pay(amount, pid=''):
        a.click(f'[data-moubatch="{mid}|{pid}"] >> nth=0'); a.wait_for_timeout(400); a.fill('#mb_amt', str(amount)); a.locator('#mb_amt').blur(); box('#mb_date', '2027-01-05'); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    pay('100000.4'); pay(50000)
    k = q(f"mouCalc(IDX.mou['{mid}'])")
    ok(k['got'] == 150000 and k['remaining'] == total - 150000, f"two batch payments (₹1,00,000 rounded from 1,00,000.4 and ₹50,000): received {k['got']}, one remaining amount {k['remaining']}")
    ok([x['after'] for x in k['batches']] == [total - 100000, total - 150000], 'each payment shows what is remaining after it')
    go(f'#/mou/{mid}'); st = q("Object.fromEntries([...document.querySelectorAll('#view .stats .stat')].map(x => [x.querySelector('small').innerText.trim(), x.querySelector('div').innerText.trim()]))")
    ok(q(f"inr({total - 150000})") in st.get('Remaining', ''), f"sheet shows one Remaining: {st.get('Remaining')}")
    # edit a payment
    pid = q(f"mouCalc(IDX.mou['{mid}']).batches[1].pay.id"); pay(60000, pid)
    ok(q(f"mouCalc(IDX.mou['{mid}']).remaining") == total - 160000, 'editing a payment updates the remaining amount')
    # folder: MOU block with the amount, received and remaining — nothing monthly; same remaining as the folder block
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    labels = q("[...document.querySelectorAll('.moub .kv > small')].map(s => s.textContent)")
    ok('Remaining' in labels and 'Received till now' in labels and not any(x in labels for x in ['Next due', 'Monthly EMI', 'MOU tenure', 'MOU start date']), f'folder MOU block: amount, received, remaining only ({labels})')
    rem_block = q("(() => { const s = [...document.querySelectorAll('.stats .stat')].find(x => /Remaining/.test(x.querySelector('small').textContent)); return s ? +s.querySelector(':scope > div').textContent.replace(/[^0-9]/g, '') : null; })()")
    ok(rem_block == total - 160000, f"folder's Remaining after MOU = the MOU's remaining ({rem_block})")
    # MOU list: never Overdue / Due
    go('#/mous'); row = q(f"(() => {{ const tr = document.querySelector('#view tr[data-go=\"#/mou/{mid}\"]'); return tr ? tr.innerText : ''; }})()")
    ok('Remaining' in row and 'Overdue' not in row and 'Variable' in row, f'MOU list: status "Remaining", no overdue ({row[:80]!r})')
    # switch back to Fixed payment: months are made, the payments still count
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    a.click(f'[data-mouedit="{bid}"] >> nth=0'); a.wait_for_timeout(400); a.select_option('#mc_plan', 'Fixed payment'); a.wait_for_timeout(200)
    box('#mc_due', '2027-02-10'); a.fill('#mc_n', '10'); a.wait_for_timeout(100); a.click('[data-dlgok]'); a.wait_for_timeout(2000)
    k = q(f"mouCalc(IDX.mou['{mid}'])")
    ok(not k.get('variable') and k['months'] == 10 and k['got'] == 160000, f"back to Fixed payment: 10 months and the ₹1,60,000 already received still counts ({k['months']}, {k['got']})")
    ok(not errs, 'no page errors (%s)' % errs[:2])
