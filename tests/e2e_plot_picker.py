# Hold forms (owner, Dec 2026): the plot box is a picker — available plots as tiles, plots already on hold as dark cards
# with the holder, agent and hold date (not choosable), with a search. Fits laptop and phone; no page errors.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    for name, o in [('laptop', {'viewport': {'width': 1366, 'height': 900}}), ('phone', dict(p.devices['iPhone 14']))]:
        a = b.new_context(**o).new_page(); a.on('pageerror', lambda x: errs.append(str(x))); a.on('console', lambda m: m.type == 'error' and 'Failed to load resource' not in m.text and errs.append(m.text))
        a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', state='attached', timeout=20000)
        q = lambda js: a.evaluate(E, js)
        vid = q("D.visits.find(v => !v.client && !/lapsed|booked/i.test(vStatus(v)[0])).id")
        q(f"location.hash='#/visit/{vid}'"); a.wait_for_timeout(400); a.click(f"[data-flow=hold][data-vid='{vid}']"); a.wait_for_timeout(400)
        held = q("Object.values(D.plots).filter(p => plotClass(p)[1] === 'Hold' && plotBk[p.no] && plotBk[p.no].hold).map(p => p.no)")
        cards = q("[...document.querySelectorAll('.phc .phn b')].map(x => x.textContent)")
        ok(cards == sorted(held, key=lambda n: q(f"D.plots['{n}'].sr")) and len(cards) > 0, f'{name}: every plot on hold is a dark card ({len(cards)})')
        c0 = held[0]; hb = q(f"plotBk['{c0}'].hold")
        txt = q(f"[...document.querySelectorAll('.phc')].find(c => c.querySelector('.phn b').textContent === '{c0}').innerText")
        ok(hb['client'] in txt and 'On hold'.upper() in txt.upper() and (not hb.get('by') or hb['by'] in txt), f'{name}: the card names the holder and the agent')
        bg = q("getComputedStyle(document.querySelector('.phc')).backgroundImage")
        ok('gradient' in bg, f'{name}: on-hold cards are dark')
        ok(q("[...document.querySelectorAll('[data-pptile]')].map(t => t.dataset.pptile)") == q("[...document.querySelector('#fh_plot').options].filter(o => o.value).map(o => o.value)") and not set(held) & set(q("[...document.querySelectorAll('[data-pptile]')].map(t => t.dataset.pptile)")), f'{name}: tiles = available plots only; held plots cannot be picked')
        a.click('[data-pptile] >> nth=2'); a.wait_for_timeout(150); pick = q("document.querySelectorAll('[data-pptile]')[2].dataset.pptile")
        ok(q("document.querySelector('#fh_plot').value") == pick and q("document.querySelector('.ppt.on').dataset.pptile") == pick, f'{name}: tapping a tile chooses plot {pick}')
        a.fill('.pp-q', c0); a.wait_for_timeout(150)
        ok(q(f"[...document.querySelectorAll('.phc')].filter(c => !c.hidden).some(c => c.querySelector('.phn b').textContent === '{c0}')"), f'{name}: search finds plot {c0} among the holds')
        a.fill('.pp-q', hb['client'][:5]); a.wait_for_timeout(150); ok(q("[...document.querySelectorAll('.phc')].some(c => !c.hidden)"), f'{name}: search by holder name works')
        a.fill('.pp-q', 'zzzz'); a.wait_for_timeout(150); ok(q("!document.querySelector('.pp-none').hidden"), f'{name}: "No plot matches" when nothing fits')
        ok(q("(() => { const r = document.querySelector('.dlg').getBoundingClientRect(); return [...document.querySelectorAll('.ppick *')].every(e => !e.offsetParent || e.getBoundingClientRect().right <= r.right + 1); })()") and not q("document.documentElement.scrollWidth > innerWidth"), f'{name}: everything fits inside the form')
        a.fill('.pp-q', ''); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
        ok(q(f"plotClass(D.plots['{pick}'])[1]") == 'Hold', f'{name}: saving puts plot {pick} on hold')
        a.context.close()
    ok(not errs, 'no page or console errors (%s)' % errs[:3])
