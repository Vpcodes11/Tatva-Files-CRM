# Production-readiness security checks (Dec 2026), against the local server. Every check sends real HTTP requests.
import json
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787'
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    r = p.request.new_context(base_url=U)
    J = {'content-type': 'application/json'}
    # 1) nothing works without signing in
    res = {}
    for m, u, b in [('GET', '/api/data', None), ('GET', '/api/users', None), ('GET', '/api/backups', None), ('GET', '/api/backups/1', None), ('GET', '/api/trash', None), ('GET', '/api/version', None),
                    ('POST', '/api/ops', {'ops': [{'op': 'patch', 'coll': 'payments', 'id': 'x', 'field': 'amount', 'value': 1}]}), ('POST', '/api/users', {'name': 'x', 'username': 'xxx', 'role': 'Super admin', 'password': 'xxxxxx'}),
                    ('PATCH', '/api/users/1', {'role': 'Agent'}), ('POST', '/api/backups', {}), ('POST', '/api/backups/1/restore', {}), ('POST', '/api/restore', {'grp': 'x'}), ('POST', '/api/import', {'records': []}), ('POST', '/api/password', {'current': 'x', 'password': 'yyyyyy'})]:
        res[m + ' ' + u] = r.fetch(U + u, method=m, headers=J, data=json.dumps(b) if b is not None else None).status
    ok(all(v == 401 for v in res.values()), 'without signing in, every data / user / backup endpoint answers 401: %s' % {k: v for k, v in res.items() if v != 401})
    ok(r.post(U + '/api/setup', headers=J, data=json.dumps({'name': 'x', 'username': 'evil1', 'password': 'xxxxxxx'})).status == 403, 'the first-user setup is closed once users exist')
    # 2) sign-in cookie
    lg = r.post(U + '/api/login', headers=J, data=json.dumps({'username': 'pratik', 'password': 'secret123'}))
    ck = lg.headers.get('set-cookie', '')
    ok(lg.status == 200 and all(x in ck for x in ['HttpOnly', 'Secure', 'SameSite=Lax', 'Path=/']) and len(ck.split(';')[0].split('=')[1]) == 64, 'session cookie: HttpOnly, Secure, SameSite=Lax, 256-bit random token (%s…)' % ck[:20])
    ok('Max-Age=43200' in ck, 'a sign-in lasts 12 hours, then the password is asked again (owner, Dec 2026)')
    ok('pass_hash' not in lg.text() and 'salt' not in lg.text(), 'sign-in answer has no password hash or salt')
    ok('pass_hash' not in r.get(U + '/api/users').text(), 'users list has no password hash or salt')
    # 3) requests from another website / non-JSON are refused
    ok(r.post(U + '/api/ops', headers={**J, 'origin': 'https://evil.example'}, data=json.dumps({'ops': [{'op': 'step', 'type': 'add', 'data': {}}]})).status == 403, 'a write sent from another website is refused (403)')
    ok(r.post(U + '/api/ops', headers={'content-type': 'text/plain'}, data='{"ops":[]}').status == 415, 'a write that is not JSON is refused (415)')
    # 4) injection attempts
    ok(r.post(U + '/api/login', headers=J, data=json.dumps({'username': "pratik' OR '1'='1", 'password': "x' OR '1'='1"})).status == 401, "SQL-injection text in sign-in does not sign in")
    ok(r.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'patch', 'coll': 'visits', 'id': "V1' OR 1=1 --", 'field': 'name', 'value': 'x'}]})).status == 404, 'injection text as a record id finds nothing (404), changes nothing')
    ok(r.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'patch', 'coll': 'visits', 'id': 'V1', 'field': "name = 'x'; DROP TABLE records; --", 'value': 'x'}]})).status == 400, 'injection text as a field name is refused (400)')
    ok(r.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'patch', 'coll': 'users', 'id': '1', 'field': 'role', 'value': 'x'}]})).status == 400, 'the users table cannot be reached through record changes (400)')
    ok(r.get(U + '/api/data').status == 200, 'records table still there after the attempts')
    # make test users
    for nm, un, role in [('Sec Agent', 'secagent', 'Agent'), ('Sec Admin', 'secadmin', 'Admin'), ('Sec Off', 'secoff', 'Agent'), ('Lock Me', 'lockme', 'Agent')]:
        r.post(U + '/api/users', headers=J, data=json.dumps({'name': nm, 'username': un, 'role': role, 'password': 'pass1234'}))
    users = {u['username']: u for u in r.get(U + '/api/users').json()['users']}
    D = r.get(U + '/api/data').json()['data']
    def ctx(un, pw='pass1234', ip='10.0.0.1'):
        c = p.request.new_context(base_url=U); s = c.post(U + '/api/login', headers={**J, 'cf-connecting-ip': ip}, data=json.dumps({'username': un, 'password': pw})).status; return c, s
    # 5) sign-out ends the session; a switched-off user is signed out at once
    c, _ = ctx('secadmin'); c.post(U + '/api/logout', headers=J, data='{}')
    ok(c.get(U + '/api/data').status == 401, 'after Sign out the old session no longer works')
    off, _ = ctx('secoff'); ok(off.get(U + '/api/data').status == 200, 'test agent signed in')
    r.patch(U + '/api/users/%d' % users['secoff']['id'], headers=J, data=json.dumps({'active': False}))
    ok(off.get(U + '/api/data').status == 401 and ctx('secoff')[1] == 403, 'a switched-off user is signed out at once and cannot sign in')
    # 6) 8 wrong passwords lock the account for 15 minutes, even with the right password after
    sts = [ctx('lockme', 'wrong-pass', '10.9.9.9')[1] for _ in range(8)]
    ok(sts == [401] * 8 and ctx('lockme', ip='10.9.9.9')[1] == 429, 'after 8 wrong passwords from one network, that network is locked out of the account (right password refused: 429)')
    ok(ctx('lockme', ip='10.1.2.3')[1] == 200, 'the real user on another network can still sign in (a stranger cannot lock them out)')
    sts = [ctx('nobody%d' % i, 'wrong-pass', '10.7.7.7')[1] for i in range(30)]
    ok(sts == [401] * 30 and ctx('secagent', ip='10.7.7.7')[1] == 429 and ctx('secagent', ip='10.1.2.4')[1] == 200, 'after 30 wrong sign-ins from one network (any names) that network is locked out; others are not')
    # 7) Agent: only own data, only visits + a new hold
    ag, _ = ctx('secagent'); A = ag.get(U + '/api/data').json()
    ok(all(len(A['data'][k]) == 0 for k in ['expenses', 'landowners', 'advances', 'contractors']) and A['edits'] == [] and A['steps'] == [], 'Agent receives no expenses, register, partner, contractors, edit history or steps')
    ok(A['data']['incentives'] == [], 'Agent "Sec Agent" receives no other agent\'s incentive rows')
    mo = {'id': 'MOUSEC', 'cid': 'x', 'bid': 'x', 'plot': '1', 'amount': 1, 'plan': []}
    ok(ag.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'put', 'coll': 'mou', 'id': 'MOUSEC', 'data': mo, 'newSr': True}]})).status == 403, 'an Agent cannot create or change an MOU sheet (403)')
    # 8) two people at once (Dec 2026 audit): a whole-record save from an old copy must not wipe someone else's newer change
    ad, _ = ctx('secadmin', ip='10.9.9.9'); A1 = ad.get(U + '/api/data').json(); t0 = A1['loadedAt']
    cc = next(c for c in A1['data']['clients'] if c.get('name'))
    r.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'patch', 'coll': 'clients', 'id': cc['id'], 'field': 'docStatus', 'value': 'MOU done'}]}))
    st = ad.post(U + '/api/ops', headers=J, data=json.dumps({'since': t0, 'ops': [{'op': 'put', 'coll': 'clients', 'id': cc['id'], 'data': {**cc, 'name': cc['name'] + ' (old copy)'}}]}))
    ok(st.status == 409 and 'Nothing was saved' in st.text(), 'saving a whole record from an old copy after someone else changed it is refused (409): %s' % st.text()[:120])
    A2 = ad.get(U + '/api/data').json(); c2 = next(c for c in A2['data']['clients'] if c['id'] == cc['id'])
    ok(c2.get('docStatus') == 'MOU done' and c2['name'] == cc['name'], "the other person's change is kept")
    ok(ad.post(U + '/api/ops', headers=J, data=json.dumps({'since': A2['loadedAt'], 'ops': [{'op': 'put', 'coll': 'clients', 'id': cc['id'], 'data': c2}]})).status == 200
       and ad.post(U + '/api/ops', headers=J, data=json.dumps({'since': A2['loadedAt'], 'ops': [{'op': 'put', 'coll': 'clients', 'id': cc['id'], 'data': c2}]})).status == 200, 'with the latest copy it saves, also twice in a row (own changes never block)')
    for org in ['null', 'not a url']:
        ok(r.post(U + '/api/ops', headers={**J, 'origin': org}, data=json.dumps({'ops': []})).status == 403, 'a broken Origin (%s) is refused (403), not a server error' % org)
    ok(r.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'patch', 'coll': 'clients', 'id': cc['id'], 'field': '__proto__', 'value': {'a': 1}}]})).status == 400, 'the field name __proto__ is refused')
    pz = next(x for x in A2['data']['payments'] if isinstance(x.get('amount'), int) and x['amount'] > 0)
    for bad in [-500, 'abc', None, 1e12]:
        ok(r.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'patch', 'coll': 'payments', 'id': pz['id'], 'field': 'amount', 'value': bad}]})).status == 400
           and r.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'put', 'coll': 'payments', 'id': 'PAYBAD', 'data': {'id': 'PAYBAD', 'amount': bad, 'clients': [], 'plots': []}, 'newSr': True}]})).status == 400,
           'a payment amount of %r is refused by the server (pencil and new payment)' % (bad,))
    big = lambda n: r.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'put', 'coll': 'notes', 'id': 'NBIG%d' % n, 'data': {'id': 'NBIG%d' % n, 'client': cc['id'], 'text': 'x' * n, 'date': '2026-12-23'}, 'newSr': True}]})).status
    ok(big(5000) == 200 and big(150000) == 413 and big(3000000) == 413, 'a normal note saves; a 150,000-letter record or a 3 MB save is refused (413)')
    ok(r.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'patch', 'coll': 'clients', 'id': cc['id'], 'field': 'remarks', 'value': 'y' * 25000}]})).status == 413, 'a 25,000-letter value typed with the pencil is refused (413)')
    pay = next(x for x in D['payments'] if x['clients']); cl = next(c for c in D['clients'] if c['bookings'])
    tries = {
      'change a payment amount': [{'op': 'patch', 'coll': 'payments', 'id': pay['id'], 'field': 'amount', 'value': 1}],
      'replace a payment': [{'op': 'put', 'coll': 'payments', 'id': pay['id'], 'data': {**pay, 'amount': 1}}],
      'change a client': [{'op': 'patch', 'coll': 'clients', 'id': cl['id'], 'field': 'name', 'value': 'x'}],
      'delete a visit': [{'op': 'del', 'coll': 'visits', 'id': D['visits'][0]['id'], 'grp': 'abcdefgh'}],
      'change settings': [{'op': 'put', 'coll': 'meta', 'id': 'settings', 'data': {'holdAmount': 1}}],
      'log a booking step': [{'op': 'step', 'type': 'book', 'data': {}}],
    }
    res = {k: ag.post(U + '/api/ops', headers=J, data=json.dumps({'ops': v})).status for k, v in tries.items()}
    ok(all(v == 403 for v in res.values()), 'Agent is refused: ' + ', '.join(res) + ' %s' % {k: v for k, v in res.items() if v != 403})
    res = {u: ag.get(U + u).status for u in ['/api/users', '/api/backups', '/api/trash']}
    ok(all(v == 403 for v in res.values()), 'Agent cannot open users, backups or deleted items: %s' % res)
    # an extra payment added to an EXISTING client's folder (not part of a new hold) must be refused
    sneak = {'id': 'PSEC1', 'row': 0, 'added': True, 'date': '2026-12-08', 'text': 'extra', 'amount': 500000, 'mode': 'Cash', 'plots': cl['plots'][:1], 'status': 'Received', 'clients': [cl['id']]}
    st = ag.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'put', 'coll': 'payments', 'id': 'PSEC1', 'data': sneak, 'newSr': True}]})).status
    ok(st == 403, 'Agent cannot add a payment to an existing client folder outside a new hold (got %s)' % st)
    # 8) Admin limits
    ad, _ = ctx('secadmin')
    ok(ad.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'del', 'coll': 'visits', 'id': D['visits'][0]['id'], 'grp': 'abcdefgh'}]})).status == 403, 'Admin cannot delete')
    ok(ad.get(U + '/api/trash').status == 403 and ad.post(U + '/api/restore', headers=J, data=json.dumps({'grp': 'x'})).status == 403, 'Admin cannot see or restore deleted items')
    ok(ad.patch(U + '/api/users/%d' % users['secadmin']['id'], headers=J, data=json.dumps({'role': 'Super admin'})).status in (400, 403), 'Admin cannot make themselves Super admin')
    ok(ad.patch(U + '/api/users/%d' % users['pratik']['id'], headers=J, data=json.dumps({'password': 'hacked1'})).status == 403, "Admin cannot change a Super admin's password")
    ok(ad.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'put', 'coll': 'meta', 'id': 'settings', 'data': {'holdAmount': 1}}]})).status == 403, 'Admin cannot change Settings')
    ok(r.get(U + '/api/data').status == 200 and next(x for x in r.get(U + '/api/data').json()['data']['payments'] if x['id'] == pay['id'])['amount'] == pay['amount'], 'the payment amount is unchanged after all the refused attempts')
    # 9) the real Agent flow still works: take a hold from a site visit through the screen
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U + '/'); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'secagent'); pg.fill('[name=password]', 'pass1234'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    vid = pg.evaluate("s => __dbg(s)", "D.visits.find(v => !v.client && !['Booked', 'Lapsed'].includes(vStatus(v)[0]) && !(v.phone && D.clients.some(c => c.phone === v.phone))).id")
    pg.evaluate(f"location.hash = '#/visit/{vid}'"); pg.wait_for_timeout(300)
    pg.click('[data-flow=hold][data-vid]'); pg.wait_for_timeout(300)
    if not pg.input_value('#fh_name'): pg.fill('#fh_name', 'Security Hold Test')
    pg.fill('#fh_phone', '9000012345')
    plot = pg.evaluate("document.querySelectorAll('#fh_plot option')[1].value"); pg.select_option('#fh_plot', plot)
    before = len([x for x in r.get(U + '/api/data').json()['data']['payments'] if x.get('text') == 'Hold amount · plot ' + plot])
    pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    S = r.get(U + '/api/data').json()['data']
    hold = [x for x in S['payments'] if x.get('text') == 'Hold amount · plot ' + plot]
    ok(S['plots'][plot]['status'] == 'HOLD' and len(hold) == before + 1 and any(v['id'] == vid and v.get('client') for v in S['visits']), 'Agent can still take a hold from a site visit: plot %s on Hold, hold payment and client folder saved' % plot)
    # a "hold" request that also slips a hold-looking payment into an existing folder is refused as a whole
    cid_new = next(v['client'] for v in S['visits'] if v['id'] == vid)
    fake = {'id': 'PSEC2', 'row': 0, 'added': True, 'date': '2026-12-08', 'text': 'Hold amount · plot 1', 'amount': 900000, 'mode': 'Cash', 'plots': ['1'], 'status': 'Received', 'clients': [cl['id']]}
    st = ag.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'put', 'coll': 'payments', 'id': 'PSEC2', 'data': fake, 'newSr': True}, {'op': 'step', 'type': 'hold', 'data': {}}]})).status
    ok(st == 403, 'a hold-looking payment for an existing client folder is refused, even with a hold step (got %s)' % st)
    ok(not any(x['id'] in ('PSEC1', 'PSEC2') for x in r.get(U + '/api/data').json()['data']['payments']), 'none of the sneaked-in payments exist')
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
    # 10) a hold for a client who already has a folder (same phone) goes into that folder — and only grows it
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U + '/'); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'secagent'); pg.fill('[name=password]', 'pass1234'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    E = "s => __dbg(s)"
    info = pg.evaluate(E, "(() => { const c = D.clients.find(c => c.phone && /^\\d{10}$/.test(c.phone) && clientStatus(c)[0] === 'Booked'); const v = D.visits.find(v => !v.client && !['Booked', 'Lapsed'].includes(vStatus(v)[0])); return {cid: c.id, phone: c.phone, vid: v.id, c: JSON.stringify(c)}; })()")
    before = next(c for c in r.get(U + '/api/data').json()['data']['clients'] if c['id'] == info['cid'])
    pg.evaluate(f"location.hash = '#/visit/{info['vid']}'"); pg.wait_for_timeout(300); pg.click('[data-flow=hold][data-vid]'); pg.wait_for_timeout(300)
    pg.fill('#fh_phone', info['phone']); pg.wait_for_timeout(200)
    plot = pg.evaluate("document.querySelectorAll('#fh_plot option')[1].value"); pg.select_option('#fh_plot', plot)
    pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    S = r.get(U + '/api/data').json()['data']; after = next(c for c in S['clients'] if c['id'] == info['cid'])
    ok(len(after['bookings']) == len(before['bookings']) + 1 and plot in after['plots'] and after['name'] == before['name'] and after['phone'] == before['phone'] and S['plots'][plot]['status'] == 'HOLD',
       'Agent hold for a returning client goes into their existing folder (plot %s on Hold, folder otherwise unchanged)' % plot)
    # but an Agent cannot use a hold to change anything else in an existing folder
    cur = after
    for what, change in [('rename an existing folder', {'name': 'Hacked'}), ('drop a booking from an existing folder', {'bookings': cur['bookings'][1:] + ['BSEC9']})]:
        bk = {'id': 'BSEC9', 'cid': cur['id'], 'plot': '1', 'outcome': 'Plot On Hold'}
        st = ag.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'put', 'coll': 'clients', 'id': cur['id'], 'data': {**cur, 'bookings': cur['bookings'] + ['BSEC9'], **change}},
              {'op': 'put', 'coll': 'bookings', 'id': 'BSEC9', 'data': bk, 'newSr': True}, {'op': 'step', 'type': 'hold', 'data': {}}]})).status
        ok(st == 403, 'Agent cannot use a hold to %s (got %s)' % (what, st))
    big = {'id': 'PSEC3', 'row': 0, 'text': 'Hold amount · plot 2', 'amount': 900000, 'mode': 'Cash', 'plots': ['2'], 'status': 'Received', 'clients': [cur['id']]}
    st = ag.post(U + '/api/ops', headers=J, data=json.dumps({'ops': [{'op': 'put', 'coll': 'clients', 'id': cur['id'], 'data': {**cur, 'bookings': cur['bookings'] + ['BSEC8']}},
          {'op': 'put', 'coll': 'bookings', 'id': 'BSEC8', 'data': {'id': 'BSEC8', 'cid': cur['id'], 'plot': '1', 'outcome': 'Plot On Hold'}, 'newSr': True},
          {'op': 'put', 'coll': 'payments', 'id': 'PSEC3', 'data': big, 'newSr': True}, {'op': 'step', 'type': 'hold', 'data': {}}]})).status
    ok(st == 403, 'a hold payment must be for the plot of the new hold (got %s)' % st)
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
