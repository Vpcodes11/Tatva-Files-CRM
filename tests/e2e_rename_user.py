# Edit user: the username can be changed (owner, Dec 2026: "S-Admin" → "company"); sign-in then uses the new one.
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
    a.click('[data-uadd]'); a.fill('#u_name', 'Rename Me'); a.fill('#u_user', 'renameme'); a.select_option('#u_role', 'Admin'); a.fill('#u_pass', 'pass1234'); a.click('[data-dlgok]'); a.wait_for_timeout(900)
    uid = q("USERS.find(u => u.username === 'renameme').id")
    a.click(f'[data-uedit="{uid}"]'); a.wait_for_timeout(300)
    ok(a.input_value('#u_user') == 'renameme', 'Edit user shows the username')
    a.fill('#u_name', 'Company'); a.fill('#u_user', 'pratik'); a.click('[data-dlgok]'); a.wait_for_timeout(800)
    ok('taken' in a.inner_text('#dlg_err'), 'a username already in use is refused')
    a.fill('#u_user', 'company'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
    users = q("fetch('/api/users').then(r => r.json()).then(j => j.users.map(u => [u.name, u.username]))")
    ok(['Company', 'company'] in users, 'name and username changed (%s)' % users)
    c = page(); c.goto(U); c.wait_for_selector('#loginForm'); c.fill('[name=username]', 'company'); c.fill('[name=password]', 'pass1234'); c.click('#loginForm button')
    c.wait_for_selector('#nav a', timeout=20000); ok(True, 'signs in with the new username and the same password')
    d = page(); d.goto(U); d.wait_for_selector('#loginForm'); d.fill('[name=username]', 'renameme'); d.fill('[name=password]', 'pass1234'); d.click('#loginForm button'); d.wait_for_timeout(1500)
    ok(d.locator('#nav a').count() == 0, 'the old username no longer works')
    ok(not errs, 'no page errors %s' % errs)
    b.close()
