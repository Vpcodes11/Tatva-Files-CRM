# Site visits in visit-date order (owner, Dec 2026): newest date at the top; a visit added later with an older date
# goes into its place by date; the Sr. numbers follow the dates (1 = oldest); oddly typed old dates sort by their date.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda x: errs.append(str(x)))
    pg.goto(U); pg.wait_for_selector('#loginForm'); pg.fill('[name=username]', 'pratik'); pg.fill('[name=password]', 'secret123'); pg.click('#loginForm button'); pg.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: pg.evaluate(E, js)
    def pick_agent(): pg.locator('#dlg .chip:not([data-newag])').first.click(); pg.wait_for_timeout(100)
    shown = lambda: q("TABLES.visits.shown.map(v => visitDateKey(v.date))")
    q("location.hash = '#/visits'"); pg.wait_for_timeout(400)
    d = shown(); real = [x for x in d if x]
    ok(real == sorted(real, reverse=True), 'Site visits list: newest visit date at the top, going down by date')
    ok(q("visitDateKey('31/06/2026')") == '2026-06-31' and q("visitDateKey('02-09/05/2026')") == '2026-05-09' and q("visitDateKey('2026-12-01')") == '2026-12-01', 'oddly typed old dates are read by day/month/year')
    # add a visit with a past date: it must land between the visits around that date, not at the top
    mid = sorted(set(real))[len(set(real)) // 2]
    pg.click('[data-addvisit]'); pg.wait_for_timeout(300)
    pg.fill('#nv_name', 'Order Test Past'); pg.fill('#nv_phone', '9000099901'); pg.fill('#nv_date', mid); pick_agent()
    pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    q("location.hash = '#/clients'"); pg.wait_for_timeout(200); q("location.hash = '#/visits'"); pg.wait_for_timeout(400)
    rows = q("TABLES.visits.shown.map(v => [v.name, visitDateKey(v.date)])")
    i = [r[0] for r in rows].index('Order Test Past')
    ok(i > 0 and rows[i - 1][1] >= mid and (i + 1 == len(rows) or rows[i + 1][1] <= mid), 'a visit added with a past date (%s) goes into its place by date (row %d), not to the top' % (mid, i + 1))
    ok(pg.locator('#view tbody tr').first.inner_text().find('Order Test Past') < 0, 'the newest-dated visit stays at the top')
    # a visit dated today goes to the top
    import datetime; today = datetime.date.today().isoformat()
    pg.click('[data-addvisit]'); pg.wait_for_timeout(300)
    pg.fill('#nv_name', 'Order Test Today'); pg.fill('#nv_phone', '9000099902'); pg.fill('#nv_date', today); pick_agent()
    pg.click('[data-dlgok]'); pg.wait_for_timeout(1500)
    q("location.hash = '#/clients'"); pg.wait_for_timeout(200); q("location.hash = '#/visits'"); pg.wait_for_timeout(400)
    ok('Order Test Today' in pg.locator('#view tbody tr').first.inner_text() or q("TABLES.visits.shown[0].name") == 'Order Test Today' or q("visitDateKey(TABLES.visits.shown[0].date)") >= today, 'a visit dated today goes to the top')
    # Sr. follows the dates: oldest = 1, numbers go down the list
    srs = q("(() => { const m = visitSrs(); return TABLES.visits.shown.map(v => m.get(v.id)); })()")
    ok(srs == sorted(srs, reverse=True) and min(srs) == 1, 'Sr. numbers follow the visit dates (top = highest, oldest = 1)')
    ok(not errs, 'no page errors %s' % errs[:3])
    b.close()
