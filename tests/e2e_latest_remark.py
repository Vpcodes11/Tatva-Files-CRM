# Latest remark everywhere (owner, Dec 2026): the newest remark anybody wrote — visit note / FU follow-up, the note
# written when taking a hold, or a "+ Add remark" — shows in the Site visits list AND the Clients list.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); errs = []
    a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    vrow = lambda vid: q(f"(b => b && b.closest('tr').innerText.replace(/\\s+/g, ' '))(document.querySelector('[data-fu=\"{vid}\"]'))") or ''
    crow = lambda cid: q(f"(b => b && b.closest('tr').innerText.replace(/\\s+/g, ' '))(document.querySelector('[data-note=\"{cid}\"]'))") or ''
    # a visit with an old follow-up, then a hold with a note
    vid = q("D.visits.find(v => !v.client && /FU\\d/.test(v.remark || '') && !['Booked', 'Lapsed'].includes(vStatus(v)[0])).id")
    go(f'#/visit/{vid}'); a.click('[data-flow=hold][data-vid]'); a.wait_for_timeout(300)
    a.select_option('#fh_plot', q("freePlots()[0].no")); a.fill('#fh_note', 'Holding for his brother'); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    cid = q(f"IDX.visits['{vid}'].client")
    go('#/visits'); r = vrow(vid)
    ok('Holding for his brother' in r and 'Hold' in r, 'Site visits list shows the hold note: %r' % r[-90:])
    go('#/clients'); ok('Holding for his brother' in crow(cid), 'Clients list shows the hold note')
    # a call remark added later wins in both lists
    go(f'#/client/{cid}'); a.click('button[data-note]'); a.wait_for_timeout(300); a.fill('#nt_text', 'Will pay DP on Monday'); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    go('#/visits'); ok('Will pay DP on Monday' in vrow(vid), 'Site visits list shows the newest call remark')
    go('#/clients'); ok('Will pay DP on Monday' in crow(cid), 'Clients list shows the newest call remark')
    # a newer follow-up on the visit wins in both lists
    go('#/visits'); q(f"document.querySelector('[data-fu=\"{vid}\"]').click()"); a.wait_for_timeout(300)
    a.fill('#fu_date', '2099-01-05'); a.fill('#fu_note', 'Coming with family next week'); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    a.reload(); a.wait_for_selector('#nav a'); go('#/visits')
    ok('Coming with family next week' in vrow(vid), 'Site visits list shows the newest follow-up')
    go('#/clients'); r = crow(cid); ok('Coming with family next week' in r and 'FU' in r, 'Clients list shows the newest follow-up too: %r' % r[-80:])
    # a visit not in any folder still shows its own latest follow-up as before
    other = q("D.visits.find(v => !v.client && /FU\\d/.test(v.remark || '') && !['Booked', 'Lapsed'].includes(vStatus(v)[0])).id")
    go('#/visits'); ok('FU' in vrow(other), 'a visit with no folder still shows its own latest FU')
    ok(not errs, 'no script errors: %s' % errs[:3])
    print('ERRORS', errs[:3])
