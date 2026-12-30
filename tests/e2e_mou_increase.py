# MOU increase is never automatic (owner, Dec 2026): only the office adds it ("+ Increase", with a reason) and can
# remove one typed by mistake. The MOU page lists every sheet with MOU amount · Increase (admin) · MOU total · Status,
# and the booked plots whose MOU is on but have no sheet yet.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    box = lambda sel, v: pg.evaluate("([s, v]) => { const i = document.querySelector(s); i.value = v; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); }", [sel, v])
    info = q("(() => { const b = D.bookings.find(b => isConvertedBooking(b) && !mouOfBooking(b.id) && D.clients.some(c => c.bookings.includes(b.id) && plotOwner[b.plot] === c.id) && !mouDone(b)); const c = D.clients.find(c => c.bookings.includes(b.id)); return {bid: b.id, cid: c.id, plot: b.plot, opted: b.mouOpted}; })()")
    q(f"(() => {{ const b = bookingById['{info['bid']}'], c = D.clients.find(c => c.bookings.includes(b.id)), v = clientPaid(c, b.plot) + 240000; b.finalAmount = v; return sendOps([{{op: 'patch', coll: 'bookings', id: b.id, field: 'finalAmount', value: v}}]); }})()"); pg.wait_for_timeout(800)  # MOU amount is worked out (final - paid): set the final so it comes to 240000
    q(f"location.hash = '#/client/{info['cid']}'"); pg.wait_for_timeout(300)
    if pg.locator(f'[data-csel="{info["plot"]}"]').count(): pg.click(f'[data-csel="{info["plot"]}"]'); pg.wait_for_timeout(200)
    if info['opted'] != 'Opted': pg.click(f'[data-mouopt="{info["bid"]}"]'); pg.wait_for_timeout(900)
    q("location.hash = '#/mous'"); pg.wait_for_timeout(300)
    ok(pg.locator(f'#view [data-moucreate="{info["bid"]}"]').count() == 1, 'the MOU page lists a plot whose MOU is on but has no sheet yet, with "+ Create MOU sheet"')
    pg.click(f'#view [data-moucreate="{info["bid"]}"]'); pg.wait_for_selector('#mc_amt')
    pg.fill('#mc_n', '24'); pg.fill('#mc_m', '10000'); box('#mc_due', '2026-01-10'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    mid = q(f"mouOfBooking('{info['bid']}').id")
    pg.click(f'[data-mourow="{mid}|1"]'); pg.wait_for_selector('#mr_amt'); pg.fill('#mr_amt', '50000'); box('#mr_date', '2026-02-01'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1000)
    ok(q(f"(IDX.mou['{mid}'].incs || []).length") == 0 and q(f"mouCalc(IDX.mou['{mid}']).total") == 240000, 'creating the sheet and entering payments (even late ones) adds no increase by itself')
    ok('never adds one by itself' in pg.inner_text('#view'), 'the sheet says the increase is entered by the office, never automatic')
    pg.click(f'[data-mouinc="{mid}"] >> nth=0'); pg.wait_for_selector('#mi_amt')
    ok('never adds an increase by itself' in pg.inner_text('#dlg'), 'the "+ Increase" form explains it is only for an increase agreed offline')
    pg.fill('#mi_amt', '12000'); box('#mi_date', '2026-06-01'); pg.click('[data-dlgok]'); pg.wait_for_timeout(300)
    ok('reason' in pg.inner_text('#dlg_err').lower(), 'an increase needs a reason')
    pg.fill('#mi_why', '6-month extension agreed with the client'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1000)
    ok(q(f"mouCalc(IDX.mou['{mid}']).total") == 252000 and q(f"IDX.mou['{mid}'].incs[0].by") == q("ME.name"), 'the increase is added (₹12,000) and records who entered it')
    q("location.hash = '#/mous'"); pg.wait_for_timeout(300)
    row = q(f"(() => {{ const r = document.querySelector('#view tr[data-go=\"#/mou/{mid}\"]'); return r ? r.innerText.replace(/\\s+/g, ' ') : ''; }})()")
    ok('₹2,40,000' in row and '₹12,000' in row and '₹2,52,000' in row and 'Overdue' in row, 'MOU page row: MOU amount ₹2,40,000 · Increase ₹12,000 · MOU total ₹2,52,000 · status: %s' % row)
    ok(pg.locator(f'#view [data-moucreate="{info["bid"]}"]').count() == 0, 'once the sheet exists the plot leaves the "no sheet yet" list')
    q(f"location.hash = '#/mou/{mid}'"); pg.wait_for_timeout(300)
    iid = q(f"IDX.mou['{mid}'].incs[0].id")
    pg.click(f'[data-mouincdel="{mid}|{iid}"]'); pg.wait_for_selector('[data-dlgok]'); pg.click('[data-dlgok]'); pg.wait_for_timeout(1000)
    ok(q(f"mouCalc(IDX.mou['{mid}']).total") == 240000, 'an increase typed by mistake can be removed (total back to ₹2,40,000)')
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()
