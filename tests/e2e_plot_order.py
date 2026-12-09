# A client with several plots (owner, Dec 2026): the plot put on hold most recently comes first and the oldest hold last
# — in the folder's plot tabs, the header "Plots", the "All plots" cards and the Clients list.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1366, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    go('#/visits'); a.click('[data-addvisit]'); a.fill('#nv_name', 'Order Test'); a.fill('#nv_phone', '9555588801'); a.click('.chips[data-group=agents] .chip >> nth=0'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
    vid = q("D.visits.find(v => v.phone === '9555588801').id"); held = []
    for d in ['2026-12-05', '2026-11-20', '2026-12-08']:  # held out of date order on purpose
        go(f'#/visit/{vid}'); a.click(f"[data-flow=hold][data-vid='{vid}']"); a.wait_for_timeout(300)
        pl = q("document.querySelector('#fh_plot').options[1].value"); a.select_option('#fh_plot', pl)
        q(f"document.querySelector('#fh_date').value = '{d}'"); a.click('[data-dlgok]'); a.wait_for_timeout(1300); held.append((d, pl))
    a.reload(); a.wait_for_selector('#nav a'); cid = q(f"IDX.visits['{vid}'].client")
    want = [pl for d, pl in sorted(held, reverse=True)]
    ok(q(f"clientPlots(clientById['{cid}'])") == want, 'newest hold first: %s (holds %s)' % (q(f"clientPlots(clientById['{cid}'])"), held))
    go(f'#/client/{cid}')
    tabs = q("[...document.querySelectorAll('[data-csel]')].map(t => t.dataset.csel)")
    ok(tabs == ['all'] + want, 'folder tabs: All plots, then newest hold to oldest: %s' % tabs)
    ok(q("document.querySelector('[data-csel].on').dataset.csel") == want[0], 'the folder opens on the newest hold')
    a.click("[data-csel='all']"); a.wait_for_timeout(300)
    cards = q("[...document.querySelectorAll('.pcols')].map(x => x.closest('.card').querySelector('h2').innerText.match(/Plot (\\S+)/)[1])")
    ok(cards == want, 'All plots: cards in the same order: %s' % cards)
    go('#/clients'); ok(q(f"TABLES.clients.cols.find(c => c.k === 'plots').get(clientById['{cid}'])") == ', '.join(want), 'Clients list: plots in the same order')
    ok(not errs, 'no page errors (%s)' % errs)
