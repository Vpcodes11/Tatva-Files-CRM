# Lapse remarks (owner, Jan 2027: "in the site visit lapse thing, lapse remarks aren't showing"): the reason typed when a
# visit is lapsed (visit page Lapse button) or a client's plot is lapsed (folder Lapse form) is a remark — shown as the
# latest remark in the Site visits list (Lapsed tab), the Clients list and the folder's Remarks table ("Lapsed" row).
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    # 1. a site visit lapsed with the visit page's Lapse button
    vid = q("(D.visits.find(v => !v.client && canLapseVisit(v)) || {}).id")
    ok(bool(vid), f'a visit that can be lapsed: {vid}')
    go(f'#/visit/{vid}'); a.click('[data-vlapse]'); a.wait_for_timeout(400)
    a.evaluate("document.querySelector('#vl_date').value = '2027-01-01'")
    why = 'Budget too high, bought elsewhere'
    a.fill('#vl_why', why)
    a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    ok(q(f"D.visits.find(v => v.id === '{vid}').lapseReason") == why, 'visit lapsed with its reason')
    go('#/visits'); q("listView.visitsLapsed = true; render()"); a.wait_for_timeout(400)
    row = q(f"(() => {{ const tr = [...document.querySelectorAll('#view tr[data-go=\"#/visit/{vid}\"]')][0]; return tr ? tr.innerText : null; }})()")
    ok(row and why in row and 'Lapsed' in row and '01/01/27' in row, f'Site visits → Lapsed tab: the Remark shows "Lapsed 01/01/27 {why}" ({(row or "")[-90:]!r})')
    go('#/visits'); q("listView.visitsLapsed = false; render()")
    # 2. a client's plot lapsed in the folder (Lapse form reason)
    info = q("(() => { for (const c of D.clients) for (const id of c.bookings) { const b = bookingById[id]; if (b && isActiveBooking(b) && canLapse(c, b)) return [c.id, b.id, b.plot]; } return null; })()")
    ok(info is not None, f'a plot that can be lapsed: {info}')
    cid, bid, pn = info
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = '{pn}'; render()"); a.wait_for_timeout(300)
    a.click(f'[data-flow="lapse"][data-bid="{bid}"] >> nth=0'); a.wait_for_timeout(400)
    why2 = 'Client moved abroad'
    q("document.querySelector('#fl_date') && (document.querySelector('#fl_date').value = '2027-01-01')")
    a.fill('#fl_reason', why2); a.click('[data-dlgok]'); a.wait_for_timeout(1800)
    ok(q(f"bookingById['{bid}'].lapseReason") == why2, 'plot lapsed with its reason')
    go(f'#/client/{cid}'); q(f"clientSel['{cid}'] = 'all'; render()"); a.wait_for_timeout(300)
    rows = q("[...document.querySelectorAll('#view table')].filter(t => /What the client said/i.test(t.innerText)).flatMap(t => [...t.querySelectorAll('tbody tr')].map(r => r.innerText.replace(/\\s+/g, ' ')))")
    ok(any(why2 in r and 'Lapsed' in r for r in rows), f'folder Remarks table has a "Lapsed" row with the reason ({[r for r in rows if "Lapsed" in r][:1]})')
    ok(q(f"(clientRemark(clientById['{cid}']) || {{}}).text") == why2, 'it is the client\'s latest remark')
    go('#/clients'); row = q(f"(() => {{ const tr = document.querySelector('#view tr[data-go=\"#/client/{cid}\"]'); return tr ? tr.innerText : null; }})()")
    ok(row is None or why2 in row, 'Clients list Remark shows the lapse reason (when the client is in the shown list)')
    ok(not errs, 'no page errors (%s)' % errs[:2])
