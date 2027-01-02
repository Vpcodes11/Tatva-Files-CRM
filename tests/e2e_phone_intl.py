# Phone numbers from any country (owner, Jan 2027: "we get all type of clients"): Add visit has a country code picker
# (India +91 first; codes of 1, 2 or 3 digits; "Other…" to type one). India = 10 digits saved as before; others are
# saved "+<code> <number>". The pencil, the Take hold form and the server follow the same rule.
from playwright.sync_api import sync_playwright
import json
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    def add_visit(name, cc, num, other=None):
        go('#/visits'); a.click('[data-addvisit]'); a.wait_for_timeout(300); a.fill('#nv_name', name)
        a.select_option('#nv_phone_cc', cc); a.wait_for_timeout(100)
        if other is not None: a.fill('#nv_phone_ccx', other)
        a.fill('#nv_phone', num); a.click('.chips[data-group=agents] .chip >> nth=0'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
        return q("(document.querySelector('#dlg_err') || {}).textContent || ''")
    ok(q("document.querySelector('[data-addvisit]') !== null"), 'Site visits has Add visit')
    go('#/visits'); a.click('[data-addvisit]'); a.wait_for_timeout(300)
    opts = q("[...document.querySelectorAll('#nv_phone_cc option')].map(o => o.value)")
    ok(opts[0] == '91' and q("document.querySelector('#nv_phone_cc').value") == '91' and {'1', '44', '971', '880'} <= set(opts) and opts[-1] == 'other', 'phone box: country code picker, India +91 first and chosen; 1-, 2- and 3-digit codes; "Other…"')
    a.locator('[data-dlgclose]').first.click(); a.wait_for_timeout(200)
    # UAE
    add_visit('Intl UAE Test', '971', '50 123 4567')
    ok(q("(D.visits.find(v => v.name === 'Intl UAE Test') || {}).phone") == '+971 501234567', 'UAE number saved as "+971 501234567"')
    # other code typed by hand (Curaçao +599)
    add_visit('Intl Other Test', 'other', '9512 3456', other='599')
    ok(q("(D.visits.find(v => v.name === 'Intl Other Test') || {}).phone") == '+599 95123456', '"Other…" 599 → "+599 95123456"')
    # Indian still plain 10 digits
    add_visit('Intl India Test', '91', '98250 11122')
    ok(q("(D.visits.find(v => v.name === 'Intl India Test') || {}).phone") == '9825011122', 'Indian number still saved as 10 digits')
    # wrong lengths refused
    e1 = add_visit('Intl Bad US', '1', '555123456'); ok('10 digits' in e1 and not q("D.visits.some(v => v.name === 'Intl Bad US')"), f'+1 with 9 digits refused: {e1!r}')
    a.locator('[data-dlgclose]').first.click(); a.wait_for_timeout(200)
    e2 = add_visit('Intl Bad IN', '91', '98250111'); ok('10 digits' in e2, f'India with 8 digits refused: {e2!r}')
    a.locator('[data-dlgclose]').first.click(); a.wait_for_timeout(200)
    # duplicate hint works with a foreign number
    go('#/visits'); a.click('[data-addvisit]'); a.wait_for_timeout(300); a.select_option('#nv_phone_cc', '971'); a.fill('#nv_phone', '501234567'); a.wait_for_timeout(300)
    ok('already has 1 visit' in a.inner_text('#nv_dup'), 'the same UAE number shows "already has 1 visit"')
    a.locator('[data-dlgclose]').first.click(); a.wait_for_timeout(200)
    # pencil: foreign numbers typed as one piece of text
    vid = q("D.visits.find(v => v.name === 'Intl India Test').id")
    def pencil(val):
        go(f'#/visit/{vid}'); a.click('.card h2 .pen >> nth=0'); a.wait_for_timeout(300)
        box = q("(() => { const l = [...document.querySelectorAll('#dlg label')].find(l => /^Phone/.test(l.textContent.trim())); return l ? l.querySelector('input').id : null; })()")
        a.fill('#' + box, val); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
        return q(f"IDX.visits['{vid}'].phone"), q("(document.querySelector('#dlg_err') || {}).textContent || ''")
    r = pencil('+44 7911 123456'); ok(r[0] == '+44 7911123456', f'pencil "+44 7911 123456" → {r[0]}')
    r = pencil('00971501234567'); ok(r[0] == '+971 501234567', f'pencil "00971501234567" (no space) → {r[0]}')
    r = pencil('+1 555 12'); ok(r[0] == '+971 501234567' and '10 digits' in r[1], f'pencil "+1 555 12" refused: {r[1]!r}')
    a.locator('[data-dlgclose]').first.click(); a.wait_for_timeout(200)
    # the server follows the same rule
    def srv(v):
        return q(f"fetch('/api/ops', {{method: 'POST', headers: {{'content-type': 'application/json'}}, body: JSON.stringify({{ops: [{{op: 'patch', coll: 'visits', id: '{vid}', field: 'phone', value: {json.dumps(v)}}}]}})}}).then(r => r.status)")
    ok(srv('+971501234567') == 400 and srv('+1 55512') == 400 and srv('12345') == 400, 'server refuses "+971501234567" (no space), "+1 55512" and "12345"')
    ok(srv('+65 81234567') == 200, 'server accepts "+65 81234567"')
    # Take hold from the UAE visit: the code comes along
    uid = q("D.visits.find(v => v.name === 'Intl UAE Test').id")
    go(f'#/visit/{uid}'); a.click('[data-flow="hold"] >> nth=0'); a.wait_for_timeout(400)
    ok(q("document.querySelector('#fh_phone_cc').value") == '971' and q("document.querySelector('#fh_phone').value") == '501234567', 'Take hold form: +971 chosen and the number filled in')
    ok(not errs, 'no page errors (%s)' % errs[:2])
