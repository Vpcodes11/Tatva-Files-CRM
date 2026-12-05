# Audit fixes (Dec 2026): undo rights by role, "Paid extra" instead of a minus remaining balance, duplicate payments
# listed in Data check.
from playwright.sync_api import sync_playwright
import json
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    def login(un, pw):
        pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
        pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', un); pg.fill('[name=password]', pw); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000); return pg
    sa = login('pratik', 'secret123'); q = lambda pg, js: pg.evaluate(E, js)
    for nm, un, role in [('Undo Agent', 'undoagent', 'Agent'), ('Undo Admin', 'undoadmin', 'Admin')]:
        q(sa, f"fetch('/api/users',{{method:'POST',headers:{{'content-type':'application/json'}},body:JSON.stringify({{name:'{nm}',username:'{un}',role:'{role}',password:'pass1234'}})}}).then(r=>r.status)")
    ag, ad = login('undoagent', 'pass1234'), login('undoadmin', 'pass1234')
    vids = q(sa, "D.visits.filter(v => !v.client && !['Booked', 'Lapsed'].includes(vStatus(v)[0])).slice(0, 3).map(v => v.id)")
    patch = lambda pg, vid, val: q(pg, f"sendOps([{{op: 'patch', coll: 'visits', id: '{vid}', field: 'remark', value: {json.dumps(val)}, label: 'audit'}}]).then(r => 'ok', e => e.message)")
    ok(patch(sa, vids[0], 'by super admin') == 'ok' and patch(ag, vids[1], 'by agent') == 'ok' and patch(ad, vids[2], 'by admin') == 'ok', 'three edits made (Super admin, Agent, Admin)')
    eid = lambda val: q(sa, f"fetch('/api/data').then(r => r.json()).then(j => j.edits.filter(e => JSON.stringify(e.new) === {json.dumps(json.dumps(val))}).pop().id)")
    e_sa, e_ag, e_ad = eid('by super admin'), eid('by agent'), eid('by admin')
    undo = lambda pg, vid, e: q(pg, f"sendOps([{{op: 'patch', coll: 'visits', id: '{vid}', field: 'remark', value: 'x', label: 'u', undoOf: {e}}}]).then(r => 'ok', e => e.message)")
    r = undo(ad, vids[0], e_sa); ok('undo Agents' in r, 'Admin cannot undo a Super admin\'s change: %s' % r)
    ok(undo(ad, vids[1], e_ag) == 'ok', 'Admin can undo an Agent\'s change')
    ok(undo(ad, vids[2], e_ad) == 'ok', 'Admin can undo their own change')
    r = undo(ag, vids[2], e_ad); ok('own' in r or 'Agents can' in r, 'Agent cannot undo someone else\'s change: %s' % r)
    ok(undo(sa, vids[0], e_sa) == 'ok', 'Super admin can undo anyone\'s change')
    # Edit history: Admin sees no Undo button on a Super admin's change
    patch(sa, vids[0], 'by super admin again')
    ad.reload(); ad.wait_for_selector('#nav a'); q(ad, "location.hash='#/history'"); ad.wait_for_timeout(500)
    rows = q(ad, "[...document.querySelectorAll('#view tbody tr')].map(r => r.innerText.replace(/\\s+/g, ' '))")
    sa_row = next((x for x in rows if 'by super admin again' in x), '')
    ok(sa_row and 'Undo' not in sa_row, 'Edit history (Admin): no Undo button on a Super admin\'s change')
    # Paid extra instead of a minus remaining balance
    cid = q(sa, "(c => c && c.id)(D.clients.find(c => { location.hash = '#/client/' + c.id; render(); return /Paid extra/.test(document.querySelector('#view').innerText); }))")
    ok(cid is not None, 'a client who paid more than the price shows "Paid extra"')
    q(sa, f"location.hash='#/client/{cid}'"); sa.wait_for_timeout(300)
    ok('₹-' not in sa.inner_text('#view') and '-₹' not in sa.inner_text('#view').replace('−₹', ''), 'no minus amounts in the top boxes')
    # Data check: duplicate payments
    q(sa, "location.hash='#/check'"); sa.wait_for_timeout(400); t = sa.inner_text('#view')
    ok('Possible duplicate payments' in t and 'Mahendra Chhansiya' in t, 'Data check lists possible duplicate payments (e.g. Mahendra Chhansiya)')
    ok(not errs, 'no script errors: %s' % errs[:3])
    print('ERRORS', errs[:3])
