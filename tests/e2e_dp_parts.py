# DP paid in parts (owner, Dec 31 2026): in "+ Add DP" the land share cheque (in Anjanee's name), the maintenance cheque
# and a UPI / online transfer can each be ticked and filled in separately, with their own amount, date and details;
# nothing is filled in from the DP. Each part is its own DP payment (counts in Paid till now). "Paid out of this DP"
# (Anjanee / vakil) is also typed by hand.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    box = lambda sel, v: pg.evaluate("([s, v]) => { const i = document.querySelector(s); i.value = v; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); }", [sel, v])
    info = q("(() => { const b = D.bookings.find(b => isConvertedBooking(b) && plotOwner[b.plot] && D.clients.some(c => c.bookings.includes(b.id) && plotOwner[b.plot] === c.id)); const c = D.clients.find(c => c.bookings.includes(b.id)); return {bid: b.id, cid: c.id, plot: b.plot}; })()")
    paid0 = q(f"clientPaid(clientById['{info['cid']}'])"); n0 = q("D.payments.length"); l0 = q(f"(landReg('{info['plot']}') || {{}}).anjaneePaid || 0")
    q(f"location.hash = '#/client/{info['cid']}'"); pg.wait_for_timeout(300)
    if pg.locator(f'[data-csel="{info["plot"]}"]').count(): pg.click(f'[data-csel="{info["plot"]}"]'); pg.wait_for_timeout(200)
    pg.click(f'[data-flow="dp"][data-bid="{info["bid"]}"]'); pg.wait_for_selector('#fd_pt_box')
    t = pg.inner_text('#dlg')
    ok(all(x in t for x in ['Land share cheque', 'Maintenance cheque', 'UPI / Online received']), 'Add DP has separate parts: land share cheque, maintenance cheque, UPI / online')
    ok(not any(pg.is_checked(f'#fd_pt_{k}on') for k in 'lmu') and all(pg.input_value(f'#fd_pt_{k}amt') == '' for k in 'lmu'), 'no part is ticked or filled in by itself')
    pg.fill('#fd_amt', '300000'); pg.wait_for_timeout(100)
    ok(all(pg.input_value(f'#fd_pt_{k}amt') == '' for k in 'lmu') and not pg.is_checked('#fd_anj_on'), 'typing the DP amount fills in nothing else')
    pg.fill('#fd_amt', '')
    pg.check('#fd_pt_lon'); pg.click('[data-dlgok]'); pg.wait_for_timeout(300)
    ok('land share cheque' in pg.inner_text('#dlg_err').lower(), 'a ticked part needs its own amount (%s)' % pg.inner_text('#dlg_err'))
    pg.fill('#fd_pt_lamt', '240000'); pg.fill('#fd_pt_lchq', '112233'); pg.fill('#fd_pt_lbank', 'SBI')
    pg.check('#fd_pt_mon'); pg.fill('#fd_pt_mamt', '8000'); pg.fill('#fd_pt_mchq', '112234'); pg.fill('#fd_pt_mbank', 'SBI'); box('#fd_pt_mdate', '2026-12-20')
    pg.check('#fd_pt_uon'); pg.fill('#fd_pt_uamt', '52000'); pg.fill('#fd_pt_uref', 'UTR998877'); pg.fill('#fd_pt_uname', 'client@okhdfc')
    pg.fill('#fd_amt', '100000'); pg.wait_for_timeout(100)
    ok('₹4,00,000' in pg.inner_text('#fd_pt_tot'), 'the DP total adds the main amount and the parts: %s' % pg.inner_text('#fd_pt_tot'))
    pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    ps = q(f"D.payments.slice({n0})")
    parts = {x.get('dpPart'): x for x in ps}
    ok(len(ps) == 4 and all(x.get('dpOf') == info['bid'] for x in ps), 'saved as 4 DP payments (main + 3 parts) of this booking: %s' % [(x.get('dpPart'), x['amount']) for x in ps])
    lc = parts.get('Land share cheque') or {}; mc = parts.get('Maintenance cheque') or {}; up = parts.get('UPI / Online') or {}
    ok(lc.get('amount') == 240000 and lc.get('mode') == 'Cheque' and lc.get('payRef') == '112233' and lc.get('payBank') == 'SBI' and lc.get('payName') == 'Anjanee Infraspace Limited', 'land share cheque: ₹2,40,000, cheque 112233 (SBI), in Anjanee\'s name')
    ok(mc.get('amount') == 8000 and mc.get('payRef') == '112234' and mc.get('date') == '2026-12-20', 'maintenance cheque: ₹8,000, cheque 112234, its own date')
    ok(up.get('amount') == 52000 and up.get('mode') == 'UPI / Online' and up.get('payRef') == 'UTR998877' and up.get('payName') == 'client@okhdfc', 'UPI part: ₹52,000 with its UTR and UPI ID')
    ok(q(f"clientPaid(clientById['{info['cid']}'])") == paid0 + 400000, 'Paid till now goes up by the whole DP (₹4,00,000)')
    ok(q(f"(landReg('{info['plot']}') || {{}}).anjaneePaid || 0") == l0, 'nothing was paid to Anjanee by itself (Paid out of this DP is typed by hand)')
    t = pg.inner_text('#view')
    ok('Land share cheque' in t and 'UTR998877' in t, 'the folder Payments list shows each part with its details')
    pg.reload(); pg.wait_for_selector('#nav a', timeout=20000)
    ok(q(f"D.payments.filter(p => p.dpOf === '{info['bid']}' && p.dpPart).length") >= 3, 'still there after a reload (saved on the server)')
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()
