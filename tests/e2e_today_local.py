# Dates filled in as "today" use the device's own date (India), not the London date (Dec 2026 audit: before 5:30 am IST
# the forms used to fill in yesterday). The browser's clock is set to 23/12/26 01:00 IST = 22/12/26 19:30 UTC.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    ctx = b.new_context(timezone_id='Asia/Kolkata'); pg = ctx.new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.clock.install(time='2026-12-22T19:30:00Z')
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate("s => __dbg(s)", js)
    ok(q("today()") == '2026-12-23' and q("todayISO()") == '2026-12-23', "at 1 am India time, today is 23/12/26 (not the London date 22/12/26): %s" % q("today()"))
    q("location.hash = '#/visits'"); pg.wait_for_timeout(300)
    pg.locator('[data-addvisit]').first.click(); pg.wait_for_timeout(300)
    v = pg.evaluate("(() => { const i = document.querySelector('#dlg input[id$=\"date\"]'); return i ? i.value : null; })()")
    ok(v == '2026-12-23', 'Register a site visit fills in 23/12/26 as the visit date (%s)' % v)
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()
