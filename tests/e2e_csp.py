# The live site's Content-Security-Policy (public/_headers) must not break anything: every page, search, a form,
# Excel/CSV export — with no policy violation reported by the browser.
import re
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
hdr = open('public/_headers').read()
csp = re.search(r'https://tatva-crm\.vaistack-cs\.workers\.dev/\*\s*\n\s*Content-Security-Policy:\s*(.+)', hdr).group(1).strip()
own = re.search(r'https://crm\.tradeprop\.in/\*\s*\n\s*Content-Security-Policy:\s*(.+)', hdr)
ok(own and own.group(1).strip() == csp, 'crm.tradeprop.in gets the same policy as the workers.dev address')
ok(hdr.count('Strict-Transport-Security: max-age=31536000') == 2, 'both live addresses tell browsers to always use https (HSTS)')
ok("'unsafe-eval'" not in csp and "object-src 'none'" in csp and "frame-ancestors 'none'" in csp and "connect-src 'self'" in csp, 'policy blocks eval, plugins, framing and sending data to other sites')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    ctx = b.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
    def add_csp(route):
        r = route.fetch(); h = {**r.headers}
        if 'text/html' in h.get('content-type', ''): h['content-security-policy'] = csp; added.append(route.request.url)
        route.fulfill(response=r, headers=h)
    added = []
    ctx.route('**/*', add_csp)
    pg = ctx.new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.add_init_script("window.__csp = []; document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI + ' ' + (e.sample || '')))")
    pg.goto(U); pg.wait_for_selector('#loginForm')
    pg.evaluate("(() => { const i = new Image(); i.src = 'https://example.com/beacon.png'; document.body.appendChild(i); })()"); pg.wait_for_timeout(500)
    probe = pg.evaluate("window.__csp.splice(0)")
    ok(added and any('img-src' in x and 'example.com' in x for x in probe), 'the policy is active in the test browser (an image from another site is blocked: %s)' % probe[:1])
    pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    routes = pg.evaluate("[...document.querySelectorAll('#nav a[data-go]')].map(a => a.dataset.go)")
    for r in routes:
        pg.evaluate(f"location.hash = '{r}'"); pg.wait_for_timeout(200)
    pg.evaluate("location.hash = '#/clients'"); pg.wait_for_timeout(300)
    pg.locator('#view tbody tr[data-go]').first.click(); pg.wait_for_timeout(300)
    pg.locator('button:text("+ Add payment")').first.click(); pg.wait_for_timeout(300); pg.keyboard.press('Escape')
    pg.fill('#q', 'pat'); pg.wait_for_timeout(300); pg.fill('#q', '')
    pg.evaluate("location.hash = '#/visits'"); pg.wait_for_timeout(300)
    with pg.expect_download() as d: pg.locator('[data-xlsx], a:text("Excel"), button:text("Excel")').first.click()
    ok(d.value.suggested_filename.endswith('.xlsx'), 'Excel export still downloads (%s)' % d.value.suggested_filename)
    v = pg.evaluate("window.__csp")
    ok(not v, 'no Content-Security-Policy violations on %d pages, a form, search and export (%s)' % (len(routes), v[:3]))
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
