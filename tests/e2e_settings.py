# Settings page (owner, Dec 2026): Super admin sets the default hold amount and the incentive standard rate.
# Also: cheque name "Anjanee Infraspace Limited".
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    def login(un, pw):
        pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
        pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', un); pg.fill('[name=password]', pw); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000); return pg
    a = login('pratik', 'secret123'); q = lambda pg, js: pg.evaluate(E, js)
    q(a, "fetch('/api/users',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({name:'Set Admin',username:'setadmin',role:'Admin',password:'pass1234'})}).then(r=>r.status)")
    ok(q(a, "[...document.querySelectorAll('#nav a')].some(x => x.textContent.trim() === 'Settings')"), 'Super admin has Settings in the menu')
    q(a, "location.hash='#/settings'"); a.wait_for_timeout(300)
    ok(a.input_value('#st_hold') == '1100' and a.input_value('#st_rate') == '5750', 'defaults: hold ₹1,100, incentive rate ₹5,750')
    a.fill('#st_hold', '2100'); a.fill('#st_rate', '6000'); a.click('[data-savesettings]'); a.wait_for_timeout(1200)
    a.reload(); a.wait_for_selector('#nav a'); q(a, "location.hash='#/settings'"); a.wait_for_timeout(300)
    ok(a.input_value('#st_hold') == '2100' and a.input_value('#st_rate') == '6000', 'settings saved (after reload)')
    # hold forms use the new default
    vid = q(a, "D.visits.find(v => !v.client && !['Booked', 'Lapsed'].includes(vStatus(v)[0])).id")
    q(a, f"location.hash='#/visit/{vid}'"); a.wait_for_timeout(300); a.click('[data-flow=hold][data-vid]'); a.wait_for_timeout(300)
    ok(a.input_value('#fh_amt') == '2100', 'Take hold form starts with ₹2,100'); a.click('[data-dlgclose] >> nth=0')
    q(a, "location.hash='#/visits'"); a.wait_for_timeout(300); a.click('[data-addvisit]'); a.wait_for_timeout(200)
    ok(a.input_value('#nv_hamt') == '2100', 'Add visit → hold starts with ₹2,100'); a.click('[data-dlgclose] >> nth=0')
    # incentives: new rows use 6,000, old rows keep theirs
    q(a, "location.hash='#/incentives'"); a.wait_for_timeout(300)
    ok('₹6,000' in a.inner_text('#view'), 'Incentives page shows the new standard rate')
    ok(abs(q(a, "incFinal(D.incentives.find(x => x.id === 'I3'))") - 39568.57) < 0.01, 'an existing incentive row keeps its own rate (Final unchanged)')
    ok(q(a, "incFinal({size: 200, sellAmount: 1200000, slab: 30000, advance: 0})") == 30000, 'a new row is worked out with ₹6,000 (₹6,000/sq yd sold → Final = slab)')
    # edit history + undo
    q(a, "location.hash='#/history'"); a.wait_for_timeout(400); ok('Settings' in a.inner_text('#view'), 'the change is in the Edit history')
    q(a, "location.hash='#/settings'"); a.wait_for_timeout(300); a.fill('#st_hold', '3100'); a.click('[data-savesettings]'); a.wait_for_timeout(1200)
    q(a, "location.hash='#/history'"); a.wait_for_timeout(400)
    q(a, "(r => r.querySelector('[data-undo]').click())([...document.querySelectorAll('#view tbody tr')].find(r => /Default hold amount/.test(r.innerText) && r.querySelector('[data-undo]')))"); a.wait_for_timeout(1200)
    ok(q(a, "SET().holdAmount") == 2100, 'undoing a settings change from the Edit history works (back to ₹2,100)')
    # only a Super admin
    ad = login('setadmin', 'pass1234')
    ok(not q(ad, "[...document.querySelectorAll('#nav a')].some(x => x.textContent.trim() === 'Settings')"), 'Admin: no Settings in the menu')
    q(ad, "location.hash='#/settings'"); ad.wait_for_timeout(300); ok('Not available' in ad.inner_text('#view'), 'Admin: Settings page not available')
    r = q(ad, "sendOps([{op: 'patch', coll: 'meta', id: 'settings', field: 'holdAmount', value: 5}]).then(() => 'saved', e => e.message)")
    ok('Super admin' in r, 'server refuses an Admin changing the settings: %s' % r)
    r = q(a, "sendOps([{op: 'patch', coll: 'meta', id: 'summary', field: 'x', value: 5}]).then(() => 'saved', e => e.message)")
    ok('settings' in r.lower(), 'nobody can change other system records: %s' % r)
    ok(q(ad, "SET().holdAmount") == 2100, 'Admin forms still use the Super admin\'s settings')
    # cheque name
    cid = q(a, "D.clients[0].id"); q(a, f"location.hash='#/client/{cid}'"); a.wait_for_timeout(300); a.click('[data-flow=pay]'); a.wait_for_timeout(300); a.click('#dlg [data-modetile="Cheque"]'); a.wait_for_timeout(150)
    ok('Anjanee Infraspace Limited' in q(a, "[...document.querySelectorAll('[data-chqpick] option')].map(o => o.textContent)"), 'cheque name choice: Anjanee Infraspace Limited')
    ok(not errs, 'no script errors: %s' % errs[:3])
    print('ERRORS', errs[:3])
