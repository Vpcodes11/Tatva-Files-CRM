# One look for text everywhere (owner, Dec 2026: "every module has a different font"): every page, form and phone card
# uses the same font family, sizes only from one scale and weights 400/500/600/700. Run after tests/e2e.py.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
SIZES = {11, 12, 13, 14, 15, 16, 17, 20, 22, 24, 28, 30}   # 16 = phone form boxes (iPhones don't zoom); 24-30 = big ₹ amount boxes
WEIGHTS = {400, 500, 600, 700}
SCAN = """(() => { const fam = {}, bad = []; document.querySelectorAll('body *').forEach(e => {
  if (!e.getClientRects().length || ['SCRIPT', 'STYLE', 'OPTION', 'svg', 'path', 'BR'].includes(e.tagName) || e.closest('svg')) return;
  if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && !['INPUT', 'SELECT', 'TEXTAREA', 'BUTTON'].includes(e.tagName)) return;
  const c = getComputedStyle(e); fam[c.fontFamily] = (fam[c.fontFamily] || 0) + 1;
  const sz = parseFloat(c.fontSize), wt = +c.fontWeight;
  if (!SZ.includes(sz) || !WT.includes(wt)) bad.length < 5 && bad.push(e.tagName + '.' + e.className + ' ' + sz + 'px/' + wt + ' "' + (e.innerText || e.value || '').trim().slice(0, 25) + '"'); });
  return [Object.keys(fam), bad]; })()"""
def scan(a, where, res):
    fams, bad = a.evaluate(SCAN.replace('SZ', str(sorted(SIZES))).replace('WT', str(sorted(WEIGHTS))))
    res['fams'].update(fams); res['bad'] += [where + ': ' + x for x in bad]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    for w, h, label in [(1440, 900, 'desktop'), (390, 844, 'phone')]:
        a = b.new_context(viewport={'width': w, 'height': h}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
        a.goto(U); a.wait_for_selector('#loginForm'); res = {'fams': set(), 'bad': []}
        scan(a, 'sign-in', res)
        a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
        q = lambda js: a.evaluate(E, js)
        cid = q("D.clients.find(c => clientStatus(c)[0] === 'Booked').id"); vid = q("D.visits[0].id"); mid = q("(D.mou[0] || {}).id")
        pages = ['#/visits', '#/clients', '#/plots', '#/landowners', '#/partner', '#/contractors', '#/expenses', '#/incentives', '#/mous',
                 '#/users', '#/history', '#/check', '#/trash', '#/backups', '#/settings', f'#/client/{cid}', f'#/visit/{vid}', '#/plot/61'] + ([f'#/mou/{mid}'] if mid else [])
        for pg in pages:
            q(f"location.hash='{pg}'"); a.wait_for_timeout(350); scan(a, pg, res)
        for sel, nm in [('[data-flow=pay]', 'Add payment form'), ('[data-note]', 'Add remark form')]:
            q(f"location.hash='#/client/{cid}'"); a.wait_for_timeout(350)
            if a.locator(sel).count():
                a.locator(sel).first.click(); a.wait_for_timeout(350); scan(a, nm, res); a.locator('[data-dlgclose]').first.click(); a.wait_for_timeout(200)
        ok(len(res['fams']) == 1, f'{label}: one font family on every page and form: {sorted(res["fams"])}')
        ok(not res['bad'], f'{label}: every text size and weight is on the one scale: {res["bad"][:6]}')
    ok(not errs, 'no page errors (%s)' % errs[:2])
