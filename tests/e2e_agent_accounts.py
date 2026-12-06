# "Create agent accounts" (owner, Dec 2026): one Agent account per agent name, username = name without spaces in small
# letters, starting password = username@123; by default the agent must set their own password at the first sign-in.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    def page():
        pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x))); return pg
    a = page(); a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    q("location.hash='#/users'"); a.wait_for_timeout(1200)
    a.click('[data-agentaccts]'); a.wait_for_timeout(300)
    rows = a.evaluate("[...document.querySelectorAll('#dlg tbody tr')].map(r => [...r.querySelectorAll('td')].slice(1).map(td => td.innerText.trim()))")
    hiren = next((r for r in rows if r[0] == 'Hiren Bhai'), None)
    ok(hiren == ['Hiren Bhai', 'hirenbhai', 'hirenbhai@123'], 'Hiren Bhai → username hirenbhai, password hirenbhai@123 (%s)' % hiren)
    ok(not any(r[0] == 'Company' for r in rows), '"Company" is not offered as an agent')
    ok(a.evaluate("document.querySelector('#acct_must').checked"), '"set their own password at first sign-in" is ticked by default')
    # untick everyone except Hiren Bhai and Poonam
    a.evaluate("[...document.querySelectorAll('#dlg tbody tr')].forEach(r => { const n = r.children[1].innerText.trim(); r.querySelector('input').checked = ['Hiren Bhai', 'Poonam'].includes(n); })")
    a.click('[data-dlgok]'); a.wait_for_timeout(2500)
    users = q("fetch('/api/users').then(r => r.json()).then(j => j.users.map(u => [u.name, u.username, u.role, u.mustChange]))")
    ok(['Hiren Bhai', 'hirenbhai', 'Agent', True] in users and ['Poonam', 'poonam', 'Agent', True] in users, 'two Agent accounts created, both must set a password')
    ok(not any(u[1] == 'divyanshu' for u in users), 'unticked agents were not created')
    a.click('[data-agentaccts]'); a.wait_for_timeout(300)
    ok(not a.evaluate("[...document.querySelectorAll('#dlg tbody tr')].some(r => /Hiren Bhai|Poonam/.test(r.innerText))"), 'agents who already have an account are not offered again')
    a.click('[data-dlgclose] >> nth=0')
    # first sign-in as Hiren Bhai
    h = page(); h.goto(U); h.wait_for_selector('#loginForm'); h.fill('[name=username]', 'hirenbhai'); h.fill('[name=password]', 'hirenbhai@123'); h.click('#loginForm button')
    h.wait_for_selector('#pwForm', timeout=20000)
    ok('Welcome, Hiren Bhai' in h.inner_text('#login'), 'first sign-in shows "set your own password"')
    st = h.evaluate("fetch('/api/data').then(r => r.status)"); ok(st == 403, 'the server refuses data until the password is changed (%s)' % st)
    h.fill('[name=current]', 'hirenbhai@123'); h.fill('[name=password]', 'hirenbhai@123'); h.fill('[name=again]', 'hirenbhai@123'); h.click('#pwForm button[type=submit]'); h.wait_for_timeout(800)
    ok('different' in h.inner_text('#pwErr'), 'the starting password cannot be kept')
    h.fill('[name=password]', 'Hiren#2026'); h.fill('[name=again]', 'Hiren#2027'); h.click('#pwForm button[type=submit]'); h.wait_for_timeout(300)
    ok('not the same' in h.inner_text('#pwErr'), 'the two new passwords must match')
    h.fill('[name=again]', 'Hiren#2026'); h.click('#pwForm button[type=submit]'); h.wait_for_selector('#nav a', timeout=20000)
    nav = h.evaluate("[...document.querySelectorAll('#nav a')].map(a => a.textContent.replace(/\\d+/g, '').trim())")
    ok(nav == ['Site visits', 'Clients', 'Plots', 'My incentives'], 'then the agent CRM opens (%s)' % nav)
    # next sign-in uses the new password, no prompt
    h2 = page(); h2.goto(U); h2.wait_for_selector('#loginForm'); h2.fill('[name=username]', 'hirenbhai'); h2.fill('[name=password]', 'Hiren#2026'); h2.click('#loginForm button'); h2.wait_for_selector('#nav a', timeout=20000)
    ok(True, 'the new password works and goes straight in')
    ok(not errs, 'no script errors: %s' % errs[:3])
    print('ERRORS', errs[:3])
