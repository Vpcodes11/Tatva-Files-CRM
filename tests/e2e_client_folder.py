# Client folder layout (25 Nov 2026): 7 top blocks, Booked / Lapsed buttons, Hold and booking in rows of 3
# (hold · refund · booking · DP), refund switch for a lapsed hold, and several DP payments with a hover list.
# Run against `npm run dev` after tests/e2e.py has created pratik / secret123.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1600, 'height': 1000}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    def reload(h): a.reload(); a.wait_for_selector('#nav a'); go(h)
    def hold_from_visit(name, phone):
        go('#/visits'); a.click('[data-addvisit]'); a.fill('#nv_name', name); a.fill('#nv_phone', phone); a.click('.chips[data-group=agents] .chip >> nth=0'); a.click('[data-chip=Hold]')
        pl = q("freePlots()[0].no"); a.select_option('#nv_plot', pl); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
        return pl, q(f"D.clients.find(c => c.phone === '{phone}').id")
    labels = lambda sel: q(f"[...document.querySelectorAll('{sel}')].map(x => x.textContent.trim())")
    stat = lambda lab: q(f"[...document.querySelectorAll('.stats .stat')].find(s => s.querySelector('small').textContent === '{lab}').querySelector('div').innerText.replace(/\\s+/g, ' ').trim()")

    pl, cid = hold_from_visit('Folder Test', '9333344444'); h = f'#/client/{cid}'; reload(h)
    ok(labels('.stats .stat small') == ['Plot no.', 'Plot size', 'Price per sq yd', 'Final amount', 'Paid till now', 'Remaining balance', 'Document status'], 'top blocks in the agreed order: %s' % labels('.stats .stat small'))
    ok(labels('.acts button') == ['Booked', 'Lapsed'], 'hold buttons are now "Booked" and "Lapsed"')
    grids = q("[...document.querySelectorAll('.pcols > div:first-child .grid2.g3')].map(g => [...g.querySelectorAll('.kv small')].map(s => s.textContent))")
    ok(len(grids) == 1 and grids[0] == ['Hold date', 'Hold amount', 'Hold mode', 'Hold note', 'Booking date', 'Booking amount', 'Booking mode', 'DP date', 'DP amount', 'DP mode'], 'left side rows: hold · booking · DP; no cheque row while there is no cheque booking (%s)' % grids)
    right = q("[...document.querySelectorAll('.pcols > div:last-child .psub')].map(x => x.textContent.trim())")
    rgrid = q("[...[...document.querySelectorAll('.pcols > div:last-child .grid2.g3')].pop().querySelectorAll('.kv small')].map(s => s.textContent)")
    ok(right == ['MOU and dastavej', 'Refund', 'Loan'] and rgrid == ['Loan', 'Loan amount', 'EMI'], 'right side: MOU and dastavej, then Refund, then Loan — separate sections (%s / %s)' % (right, rgrid))
    ok(q("document.querySelector('.pcols').closest('.card').querySelector(':scope > h2 .pen')") is None, 'no stray pencil next to the plot title')
    ok(q("getComputedStyle(document.querySelector('.grid2.g3')).gridTemplateColumns.split(' ').length") == 3, 'rows are 3 columns wide')
    ok(q("!!document.querySelector('.pcols > div:last-child .psub') && document.querySelector('.pcols > div:last-child .psub').textContent.includes('MOU')"), 'MOU and dastavej sit on the right side')
    ok(not q("!!document.querySelector('[data-refund]')") and 'No refund while the plot is on hold' in q("document.querySelector('.pcols').innerText") and q("!!document.querySelector('.rfnote [data-flow=lapse]')") and 'locked' not in q("document.querySelector('.pcols').innerText"), 'on hold: Refund says no refund yet and offers "Lapse & refund"')
    txt = q("document.querySelector('#view').innerText")
    ok('Final amount and loan' not in txt and 'Payment status' not in txt, 'the "Final amount and loan" group and Payment status are gone')

    # book it: booking amount goes into Booking date / amount / mode, not DP
    a.click('.acts [data-flow=book]'); a.fill('#fb_final', '1100000'); a.fill('#fb_amt', '100000'); a.select_option('#fb_mode', 'UPI / Online'); a.click('[data-dlgok]'); a.wait_for_timeout(1500); reload(h)
    bk = q(f"(() => {{ const b = D.bookings.find(x => x.cid === '{cid}'); return [b.bookingAmount, b.bookingMode, !!b.bookingDate, b.dpAmount]; }})()")
    ok(bk == [100000, 'UPI / Online', True, None], 'Booked: booking amount saved as Booking amount / mode / date, DP left empty: %s' % bk)
    area = q(f"D.plots['{pl}'].area")
    ok(stat('Final amount') == '₹11,00,000' and stat('Price per sq yd') == q(f"inr(Math.round(1100000 / {area}))"), 'Price per sq yd = final amount ÷ plot size (%s for %s sq yd)' % (stat('Price per sq yd'), area))
    ok(stat('Paid till now') == '₹1,01,100' and stat('Remaining balance') == '₹9,98,900', 'Paid till now (hold + booking) and Remaining balance: %s / %s' % (stat('Paid till now'), stat('Remaining balance')))

    # cheque details: only for a cheque booking (this one was paid by UPI)
    ok('Cheque name' not in q("document.querySelector('.pcols').innerText"), 'UPI booking: no cheque row in the folder')
    a.click('.pcols > div:first-child .psub .pen'); a.wait_for_timeout(200)
    sec = q("[...document.querySelectorAll('.dlg .sec2')].map(x => x.textContent)")
    groups = q("[...document.querySelectorAll('.dlg .sec2')].map(h => [...h.nextElementSibling.querySelectorAll(':scope > label')].filter(l => l.offsetParent !== null).map(l => l.childNodes[0].textContent.trim()))")
    ok(sec[:2] == ['Hold', 'Booking'] and groups[0] == ['Hold date', 'Hold amount', 'Hold mode', 'Hold note'] and groups[1][:3] == ['Booking date', 'Booking amount', 'Booking mode'], 'pencil form is split under HOLD and BOOKING headings: %s' % list(zip(sec, groups)))
    ok(q("getComputedStyle(document.querySelector('.dlg .sec2')).color") == 'rgb(138, 90, 43)', 'form headings are brown')
    chq_vis = lambda: q("[...document.querySelectorAll('.dlg label')].filter(l => /^(Cheque name|Cheque number|Bank name)/.test(l.textContent.trim()) && l.offsetParent !== null).length")
    ok(chq_vis() == 0, 'pencil: cheque boxes hidden while Booking mode is UPI')
    a.select_option(".dlg label:has-text('Booking mode') select", 'Cheque'); a.wait_for_timeout(100)
    ok(chq_vis() == 3, 'they appear when Booking mode is changed to Cheque')
    a.select_option(".dlg label:has-text('Cheque name') select[data-chqpick]", '__other'); a.wait_for_timeout(100) # Other → type the name
    for lab, val in [('Cheque name', 'Folder Test'), ('Cheque number', '004512'), ('Bank name', 'HDFC')]:
        a.fill(f"xpath=//div[@class='dlg' or contains(@class,'dlg ')]//label[starts-with(normalize-space(.), '{lab}')]//input", val)
    a.click('[data-dlgok]'); a.wait_for_timeout(1000); reload(h)
    ok(q(f"(() => {{ const b = D.bookings.find(x => x.cid === '{cid}'); return [b.bookingMode, b.payName, b.payRef, b.payBank]; }})()") == ['Cheque', 'Folder Test', '004512', 'HDFC'], 'cheque name, number and bank are saved')
    ok(all(x in q("document.querySelector('.pcols').innerText") for x in ['Cheque name', '004512', 'HDFC']), 'cheque booking: the cheque row shows in the folder')
    # Final amount is edited with the pencil on its top block; price per sq yd and balance follow
    a.click('.stats .stat small .pen >> nth=0'); a.wait_for_timeout(200)
    ok(q("document.querySelector('.dlg label').textContent").startswith('Final amount'), 'pencil on the Final amount block opens Final amount')
    a.fill('.dlg input', '1200000'); a.click('[data-dlgok]'); a.wait_for_timeout(1000); reload(h)
    ok(stat('Final amount') == '₹12,00,000' and stat('Price per sq yd') == q(f"inr(Math.round(1200000 / {area}))") and stat('Remaining balance') == '₹10,98,900', 'Final amount changed → price per sq yd and balance updated (%s, %s)' % (stat('Price per sq yd'), stat('Remaining balance')))
    a.click('.stats .stat small .pen >> nth=0'); a.fill('.dlg input', '1100000'); a.click('[data-dlgok]'); a.wait_for_timeout(1000); reload(h)
    ok(q(f"D.bookings.find(x => x.cid === '{cid}').loan") == 'Not Availed', 'Booked without a loan saves "Not Availed"')
    # two DP payments: total shown, hover lists them, they count as payments
    for amt, mode, note in [('200000', 'Cheque', '1st instalment'), ('150000', 'Cash', '2nd instalment')]:
        a.click('[data-flow=dp]'); a.fill('#fd_amt', amt); a.select_option('#fd_mode', mode); a.fill('#fd_note', note); a.click('[data-dlgok]'); a.wait_for_timeout(1300)
    reload(h)
    dp = q("[...document.querySelectorAll('.pcols .grid2.g3')[0].querySelectorAll('.kv > div')].map(d => d.childNodes[0].textContent.trim())")
    ok(q("document.querySelector('.dpw').innerText.split('\\n')[0].replace(/\\s+/g, ' ')").startswith('₹3,50,000') and '2 payments' in q("document.querySelector('.dpn').textContent"), 'DP amount shows the total ₹3,50,000 of 2 payments')
    ok(q("[...document.querySelectorAll('.pcols .grid2.g3')[0].querySelectorAll('.kv')].find(k => k.querySelector('small').textContent === 'DP mode').innerText").endswith('Cheque, Cash'), 'DP mode lists the modes used')
    ok(not a.is_visible('.dpop'), 'payment history is hidden until you hover')
    a.hover('.dpw'); a.wait_for_timeout(200)
    rows = q("[...document.querySelectorAll('.dpop tbody tr')].map(r => r.innerText.replace(/\\s+/g, ' ').trim())")
    ok(a.is_visible('.dpop') and len(rows) == 2 and '1st instalment' in rows[0] and '₹1,50,000' in rows[1] and '₹3,50,000' in q("document.querySelector('.dpop tfoot').innerText"), 'hover shows each DP payment and the total: %s' % rows)
    ok(stat('Paid till now') == '₹4,51,100' and stat('Remaining balance') == '₹6,48,900', 'DP payments count in Paid till now / Remaining balance')
    ok(q(f"clientPayments('{cid}').filter(p => p.dpOf).length") == 2 and q("[...document.querySelectorAll('tbody tr')].filter(r => r.innerText.includes('Down payment (DP)')).length") == 2, 'both DPs are in the Payments list')

    # a lapsed hold: refund switch opens the refund form; the refund is money going out
    pl2, cid2 = hold_from_visit('Refund Test', '9333355555'); h2 = f'#/client/{cid2}'; reload(h2)
    a.click('.acts [data-flow=lapse]'); a.click('[data-dlgok]'); a.wait_for_timeout(1500); reload(h2)
    rs = lambda: q("[...document.querySelectorAll('.rfsum b')].map(x => x.textContent)")
    ok(q("document.querySelector('.rfhead .badge').textContent") == 'Not refunded' and rs() == ['₹1,100', '₹0', '₹1,100'] and q("document.querySelector('[data-refund]').textContent") == '+ Add refund', 'lapsed without refund: Paid ₹1,100 · Refunded ₹0 · Kept ₹1,100, "+ Add refund"')
    ok(stat('Final amount') == '—' and stat('Remaining balance') == '—', 'a lapsed hold shows no final amount or balance')
    a.click('[data-refund]'); a.wait_for_timeout(200)
    ok(q("document.querySelector('.dlg h3').textContent").startswith('Refund') and q("document.querySelector('#fl_ramt').value") == '1100', '"+ Add refund" opens the refund form with what was paid (₹1,100)')
    a.select_option('#fl_rmode', 'Cash'); a.click('[data-dlgok]'); a.wait_for_timeout(1300); reload(h2)
    r = q(f"(() => {{ const b = D.bookings.find(x => x.cid === '{cid2}'); return [b.refunded, b.refundAmount, b.refundMode, refundPays(b).length]; }})()")
    ok(r == ['Refunded', 1100, 'Cash', 1], 'refund saved: Refunded, ₹1,100, Cash, and a Refund payment: %s' % r)
    ok(stat('Paid till now') == '₹0' and '−₹1,100' in q("[...document.querySelectorAll('tbody')].pop().innerText") and rs() == ['₹1,100', '₹1,100', '₹0'] and q("document.querySelector('.rfhead .badge').textContent") == 'Fully refunded', 'refund counts as money going out: Paid till now ₹0, Payments shows −₹1,100, Refund says Fully refunded')
    ok('−₹1,100' in q("document.querySelector('.rflist').innerText") and 'Cash' in q("document.querySelector('.rflist').innerText") and not q("!!document.querySelector('[data-refund]')"), 'the refund is listed with its date, mode and amount; nothing left to refund')
    # "+ Add payment" sits next to the Payments heading, not at the top of the folder
    go(h)
    ok(q("[...document.querySelectorAll('[data-flow=pay]')].length") == 1 and q("document.querySelector('[data-flow=pay]').parentElement.querySelector('h2').textContent.startsWith('Payments')"), '"+ Add payment" is next to the Payments heading')
    ok(not q("[...document.querySelectorAll('#view > .row button')].some(x => x.textContent.includes('Add payment'))") and q("[...document.querySelectorAll('#view > .row button')].some(x => x.textContent.includes('Hold another plot'))"), 'top of the folder keeps "+ Hold another plot" only')
    n0 = q(f"clientPayments('{cid}').length"); a.click('[data-flow=pay]'); a.fill('#fp_amt', '5000'); a.click('[data-dlgok]'); a.wait_for_timeout(1300)
    ok(q(f"clientPayments('{cid}').length") == n0 + 1, 'it still adds a payment')
    # "How this folder was put together": no longer a card on the side, a closed line at the bottom
    go(h)
    ok(not q("[...document.querySelectorAll('.card h2')].some(x => x.textContent.includes('How this folder'))"), '"How this folder was put together" is no longer a card')
    ok(q("(() => { const d = document.querySelector('details.srcinfo'); return !!d && !d.open && [...d.parentNode.children].slice([...d.parentNode.children].indexOf(d) + 1).every(x => x.matches('details.srcinfo')); })()"), 'it is a closed line at the bottom of the folder, under Payments (only other closed lines after it)')
    a.click('details.srcinfo summary'); a.wait_for_timeout(150)
    ok(a.is_visible('details.srcinfo > div') and 'Added in CRM' in q("document.querySelector('details.srcinfo').innerText"), 'click opens it and shows where the folder came from')
    # no side column anywhere (owner: it had nothing useful); the folder's site visit is in the header line and the Remarks table
    wv = q("(D.clients.find(c => D.visits.some(v => v.client === c.id && v.remark)) || {}).id")
    go(f'#/client/{wv}')
    ok(not q("!!document.querySelector('#view .split')") and not q("[...document.querySelectorAll('#view .card h2')].some(x => x.textContent.trim() === 'Site visits')"), 'no side column and no Site visits side card in a folder')
    ok('Site visit' in q("document.querySelector('#view .sub').innerText"), 'the site visit date is in the folder header line')
    ok(q("[...document.querySelectorAll('#view table')].some(t => [...t.querySelectorAll('tbody tr')].some(r => r.querySelector('a[data-go^=\"#/visit/\"]')))"), 'the site visit remark (note / follow-ups, linking to the visit) is in the Remarks table')
    for hh in ['#/visits', f'#/visit/{q("D.visits[0].id")}', '#/plot/138', '#/landowners', '#/partner', '#/contractor/Khod%20Bhai', '#/expenses']:
        go(hh); ok(not q("!!document.querySelector('#view .split')") and q("Math.max(...[...document.querySelectorAll('#view .card, #view .tscroll')].map(e => e.getBoundingClientRect().right)) >= document.querySelector('#view').getBoundingClientRect().right - 30"), 'full width, no side column: ' + hh)
    for hh in ['#/clients', '#/history', '#/check']: go(hh)
    print('ERRORS', errs)
