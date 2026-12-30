# Site visit page (owner, Dec 30 2026): a "Lapse" button lapses the visit from its own page (date + reason); the
# "Delete visit" button is no longer on the page — deleting is inside the visit's pencil (Edit) form.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1366, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    go('#/visits'); a.click('[data-addvisit]'); a.fill('#nv_name', 'Lapse Button Test'); a.fill('#nv_phone', '9555544477'); a.click('.chips[data-group=agents] .chip >> nth=0'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
    vid = q("D.visits.find(v => v.phone === '9555544477').id")
    go(f'#/visit/{vid}')
    ok(a.locator('#view [data-del^="visits|"]').count() == 0 and 'Delete visit' not in a.inner_text('#view'), 'no "Delete visit" button on the visit page')
    ok(a.locator(f'#view [data-vlapse="{vid}"]').count() == 1, 'a Lapse button is on the visit page')
    a.click(f'[data-vlapse="{vid}"]'); a.wait_for_selector('#vl_why')
    a.click('[data-dlgok]'); a.wait_for_timeout(300)
    ok('why' in a.inner_text('#dlg_err').lower() and q(f"IDX.visits['{vid}'].status") != 'Lapsed', 'Lapse needs a reason (nothing saved without it)')
    a.fill('#vl_why', 'Bought elsewhere'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
    ok(q(f"vStatus(IDX.visits['{vid}'])[0]") == 'Lapsed' and q(f"IDX.visits['{vid}'].lapseReason") == 'Bought elsewhere' and q(f"IDX.visits['{vid}'].lapsedOn") == q("today()"), 'the visit is Lapsed with its date and reason')
    t = a.inner_text('#view')
    ok('Bought elsewhere' in t and 'Lapsed on' in t and a.locator('[data-vlapse]').count() == 0, 'the page shows when / why it lapsed and the Lapse button is gone')
    ok(q(f"isLapsedVisit(IDX.visits['{vid}'])") and q("store.edits.some(e => e.coll === 'visits' && e.field === 'status' && e.new === 'Lapsed')") is not None, 'the visit is now in the Lapsed tab')
    a.reload(); a.wait_for_selector('#nav a', timeout=20000); q(f"location.hash='#/visit/{vid}'"); a.wait_for_timeout(500)
    ok(q(f"IDX.visits['{vid}'].lapseReason") == 'Bought elsewhere' and q(f"vStatus(IDX.visits['{vid}'])[0]") == 'Lapsed', 'still lapsed after a reload (saved on the server)')
    # a visit in a client folder on hold / booked: no Lapse button (its status follows the folder)
    fv = q("(D.visits.find(v => v.client && clientById[v.client] && !clientLapsed(clientById[v.client])) || {}).id")
    if fv: go(f'#/visit/{fv}'); ok(a.locator('[data-vlapse]').count() == 0, 'no Lapse button on a visit whose client folder is on hold / booked')
    # delete is in the pencil (Edit) form
    go(f'#/visit/{vid}'); a.click('.card h2 .pen'); a.wait_for_timeout(300)
    ok(a.locator('.dlg [data-dlgdel]').count() == 1 and 'Delete this visit' in a.inner_text('.dlg'), 'the Edit form has "Delete this visit"')
    a.click('.dlg [data-dlgdel]'); a.wait_for_selector('#delete_remark'); a.fill('#delete_remark', 'Test visit'); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    ok(q(f"!IDX.visits['{vid}']") and q("location.hash") == '#/visits', 'deleting from the Edit form removes the visit and goes back to Site visits')
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()
