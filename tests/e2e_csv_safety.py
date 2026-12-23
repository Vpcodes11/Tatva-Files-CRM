# Excel/CSV export safety (Dec 2026 audit): text that starts with = + - @ would run as a formula when the CSV is opened
# in Excel, so it gets a leading ' ; numbers (also negative) and dates are written as they are.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context().new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    out = pg.evaluate("""async () => (await __dbg('makeCsv')({head: ['A', 'B', 'C', 'D', 'E', 'F', 'G'], rows: [['=HYPERLINK("http://x","y")', '+91 98765', '-15000', '@SUM(A1)', 'plain', {n: -250}, {d: '2026-12-09'}]]}).text())""")
    line = out.splitlines()[1]
    ok(line.startswith('"' + "'" + '=HYPERLINK'), "a formula-looking text is written as text ('=…): %s" % line[:40])
    ok("'+91 98765" in line and "'@SUM(A1)" in line, 'text starting with + or @ gets the leading quote')
    ok(',-15000,' in line and ',-250,' in line and line.endswith('09/12/26'), 'numbers (also negative, also typed as text) and dates are unchanged: %s' % line)
    ok(',plain,' in line, 'ordinary text is unchanged')
    ok(not errs, 'no page errors %s' % errs[:2])
    b.close()
