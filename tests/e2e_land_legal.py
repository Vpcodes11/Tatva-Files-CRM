# Land & legal payments (owner, Dec 2026; was "Land partner"): Anjanee Infraspace (land owner) gets a share per plot —
# usually ₹2,40,000 from the client's down payment (Settings), variable per payment. Saving a DP can pay Anjanee from it;
# that payment is stored per plot in Land & legal payments and linked to the DP (shown in the client folder too).
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    ok('Land & legal' in pg.inner_text('#nav') and 'Land partner' not in pg.inner_text('#nav'), 'menu says "Land & legal" (no "Land partner")')
    # Settings: default amount from each DP
    q("location.hash = '#/settings'"); pg.wait_for_timeout(300)
    ok(pg.input_value('#st_anj') == '240000', 'Settings has "Anjanee amount from each down payment" = ₹2,40,000')
    # a booked plot with nothing paid to Anjanee yet
    info = q("(() => { const b = D.bookings.find(b => isConvertedBooking(b) && plotOwner[b.plot] && !landReg(b.plot) && D.clients.some(c => c.bookings.includes(b.id) && plotOwner[b.plot] === c.id)); const c = D.clients.find(c => c.bookings.includes(b.id)); return {bid: b.id, cid: c.id, plot: b.plot, name: c.name}; })()")
    paid0 = q(f"clientPaid(clientById['{info['cid']}'])")
    q(f"location.hash = '#/client/{info['cid']}'"); pg.wait_for_timeout(300)
    if pg.locator(f'[data-csel="{info["plot"]}"]').count(): pg.click(f'[data-csel="{info["plot"]}"]'); pg.wait_for_timeout(200)
    pg.click(f'[data-flow="dp"][data-bid="{info["bid"]}"]'); pg.wait_for_selector('#fd_amt')
    ok(pg.is_checked('#fd_anj_on') and pg.input_value('#fd_anj_amt') == '240000', 'Add DP: "Pay Anjanee Infraspace from this DP" is ticked with ₹2,40,000')
    pg.fill('#fd_amt', '200000'); pg.wait_for_timeout(100)
    ok(pg.input_value('#fd_anj_amt') == '200000', 'a DP smaller than ₹2,40,000 fills in the DP amount for Anjanee (never more than the DP)')
    pg.fill('#fd_anj_amt', '250000'); pg.click('[data-dlgok]'); pg.wait_for_timeout(300)
    ok('more than the DP' in pg.inner_text('#dlg_err'), 'refused: Anjanee amount more than the DP (%s)' % pg.inner_text('#dlg_err'))
    pg.fill('#fd_amt', '500000'); pg.fill('#fd_anj_amt', '230000'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    l = q(f"(l => l && {{paid: l.anjaneePaid, n: (l.anjaneePays || []).length, e: l.anjaneePays[0]}})(landReg('{info['plot']}'))")
    dp = q(f"D.payments.filter(p => p.dpOf === '{info['bid']}').pop()")
    ok(l and l['paid'] == 230000 and l['n'] == 1 and l['e']['fromPay'] == dp['id'] and l['e']['kind'] == 'land' and l['e']['cid'] == info['cid'] and l['e']['amount'] == 230000, 'DP saved and ₹2,30,000 to Anjanee stored for the plot, linked to that DP: %s' % l)
    ok(q(f"clientPaid(clientById['{info['cid']}'])") == paid0 + 500000, "the client's Paid till now counts the whole DP (paying Anjanee doesn't change it)")
    t = pg.inner_text('#view')
    ok('₹2,30,000 from this DP' in t, 'client folder shows "Paid to Anjanee Infraspace Limited: ₹2,30,000 from this DP"')
    # the land page
    q("location.hash = '#/partner'"); pg.wait_for_timeout(400)
    t = pg.inner_text('#view')
    ok('Land & legal payments' in t and info['plot'] in t, 'Land & legal payments lists the plot')
    pg.click('[data-landtab="pays"]'); pg.wait_for_timeout(300)
    row = q(f"[...document.querySelectorAll('#view tbody tr')].map(r => r.innerText).find(x => x.includes('{info['name']}')) || ''")
    ok('2,30,000' in row and 'Anjanee Infraspace Limited' in row and 'DP ₹5,00,000' in row, 'All payments: the payment, paid to Anjanee, from the client DP: %s' % row.replace('\t', ' | ')[:200])
    # more later + a legal payment
    pg.click('[data-anjpay]'); pg.wait_for_selector('#na_plot'); pg.select_option('#na_plot', info['plot']); pg.select_option('#na_dp', ''); pg.fill('#na_amt', '50000'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1200)
    pg.click('[data-anjpay]'); pg.wait_for_selector('#na_plot'); pg.select_option('#na_kind', 'legal'); pg.select_option('#na_plot', info['plot']); pg.fill('#na_amt', '15000'); pg.click('[data-dlgok]'); pg.wait_for_timeout(300)
    ok('who the legal payment' in pg.inner_text('#dlg_err'), 'legal payment needs "Paid to"')
    pg.fill('#na_to', 'Advocate Shah'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1200)
    l = q(f"(l => [l.anjaneePaid, anjSum(anjLegalPays(l)), l.anjaneePays.length])(landReg('{info['plot']}'))")
    ok(l == [280000, 15000, 3], 'a later ₹50,000 to Anjanee adds to the plot (₹2,80,000); legal ₹15,000 kept apart: %s' % l)
    # total due + remaining
    q(f"(l => {{ l.anjaneeTotal = 366200; }})(landReg('{info['plot']}'))")
    ok(q(f"anjRemaining(landReg('{info['plot']}'))") == 86200, 'with Total due to Anjanee ₹3,66,200 the remaining is ₹86,200')
    old = q("(l => l && [l.plot, anjTotalDue(l), anjRemaining(l)])(D.landowners.find(l => l.plot === '138'))")
    ok(old and old[1] == 366200, 'old sheet plot 138: total due = paid + remaining from the sheet (%s)' % old)
    # edit + remove
    pg.click('[data-landtab="pays"]'); pg.wait_for_timeout(300)
    eid = q(f"landReg('{info['plot']}').anjaneePays[1].id"); rid = q(f"landReg('{info['plot']}').id")
    pg.click(f'[data-anjedit="{rid}|{eid}"]'); pg.wait_for_selector('#ae_amt'); pg.fill('#ae_amt', '60000'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1200)
    ok(q(f"landReg('{info['plot']}').anjaneePaid") == 290000, 'editing the ₹50,000 payment to ₹60,000 updates the plot total (₹2,90,000)')
    pg.click(f'[data-anjedit="{rid}|{eid}"]'); pg.wait_for_selector('#ae_amt'); pg.check('#ae_del'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1200)
    ok(q(f"[landReg('{info['plot']}').anjaneePaid, landReg('{info['plot']}').anjaneePays.length]") == [230000, 2], 'removing it takes it off the plot total')
    # a DP saved earlier without paying Anjanee → "+ Pay Anjanee from DP"
    info2 = q("(() => { const b = D.bookings.find(b => isConvertedBooking(b) && plotOwner[b.plot] && !landReg(b.plot) && D.clients.some(c => c.bookings.includes(b.id) && plotOwner[b.plot] === c.id)); const c = D.clients.find(c => c.bookings.includes(b.id)); return {bid: b.id, cid: c.id, plot: b.plot}; })()")
    q(f"location.hash = '#/client/{info2['cid']}'"); pg.wait_for_timeout(300)
    if pg.locator(f'[data-csel="{info2["plot"]}"]').count(): pg.click(f'[data-csel="{info2["plot"]}"]'); pg.wait_for_timeout(200)
    pg.click(f'[data-flow="dp"][data-bid="{info2["bid"]}"]'); pg.wait_for_selector('#fd_amt'); pg.fill('#fd_amt', '300000'); pg.uncheck('#fd_anj_on'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    ok(not q(f"landReg('{info2['plot']}')"), 'unticked: the DP is saved and nothing goes to Anjanee')
    ok(pg.locator(f'[data-anjdp="{info2["bid"]}"]').count() == 1, 'the folder offers "+ Pay Anjanee from DP"')
    pg.click(f'[data-anjdp="{info2["bid"]}"]'); pg.wait_for_selector('#na_dp'); pg.wait_for_timeout(200)
    ok(pg.input_value('#na_amt') == '240000' and pg.input_value('#na_dp') != '', 'it opens the payment form with the DP picked and ₹2,40,000 filled in')
    pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    ok(q(f"(l => l && l.anjaneePaid === 240000 && !!l.anjaneePays[0].fromPay)(landReg('{info2['plot']}'))"), 'saved, linked to the DP')
    # Settings change → new default
    q("location.hash = '#/settings'"); pg.wait_for_timeout(300); pg.fill('#st_anj', '250000'); pg.click('[data-savesettings]'); pg.wait_for_timeout(1200)
    ok(q("anjDpDefault()") == 250000 and q(f"landReg('{info2['plot']}').anjaneePaid") == 240000, 'changing the Settings amount to ₹2,50,000 is used for new payments; old ones keep their amount')
    q("location.hash = '#/settings'"); pg.wait_for_timeout(300); pg.fill('#st_anj', '240000'); pg.click('[data-savesettings]'); pg.wait_for_timeout(1000)
    pg.reload(); pg.wait_for_selector('#nav a', timeout=20000)
    ok(q(f"(l => l.anjaneePaid)(landReg('{info['plot']}'))") == 230000 and q(f"landReg('{info['plot']}').anjaneePays.length") == 2, 'everything is saved on the server')
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
