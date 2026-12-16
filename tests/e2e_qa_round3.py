# QA round 3 (Dec 2026): BUG-001 phone must be 10 digits on edit; BUG-004 filling in the MOU sets Document status to
# "MOU done" (they never disagree); BUG-005 price per sq yd only over plots with a final amount; BUG-006 Company in the
# incentive agent list; BUG-010 a space between the DP amount and "N payments"; BUG-017 a negative final incentive
# (advance bigger than earned) is explained, never shown as "₹-…". Run after tests/e2e.py.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1366, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    def reload(h): a.reload(); a.wait_for_selector('#nav a'); go(h)
    lab = lambda t: f"[...document.querySelectorAll('.dlg label')].find(l => l.childNodes[0].textContent.replace('*','').trim() === '{t}')"
    go('#/visits'); a.click('[data-addvisit]'); a.fill('#nv_name', 'QA Round Three'); a.fill('#nv_phone', '9555566601'); a.click('.chips[data-group=agents] .chip >> nth=0'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
    vid = q("D.visits.find(v => v.phone === '9555566601').id")
    # BUG-001
    go(f'#/visit/{vid}'); a.click('.card h2 .pen'); a.wait_for_timeout(300)
    a.fill(".dlg label:has-text('Phone') input", 'INVALID'); a.click('[data-dlgok]'); a.wait_for_timeout(400)
    ok('10 digits' in q("document.querySelector('#dlg_err').textContent"), 'visit phone "INVALID" is refused')
    a.fill(".dlg label:has-text('Phone') input", '+91 98240-12345'); a.click('[data-dlgok]'); a.wait_for_timeout(1000); reload(f'#/visit/{vid}')
    ok(q(f"IDX.visits['{vid}'].phone") == '9824012345', '"+91 98240-12345" is saved as 9824012345')
    r = q(f"fetch('/api/ops', {{method: 'POST', headers: {{'content-type': 'application/json'}}, body: JSON.stringify({{ops: [{{op: 'patch', coll: 'visits', id: '{vid}', field: 'phone', value: 'INVALID'}}]}})}}).then(r => r.status)")
    ok(r == 400, 'the server refuses a phone that is not 10 digits (%s)' % r)
    # a client: plot A booked with a final amount, plot B only on hold (no price)
    held = []
    for _ in range(2):
        go(f'#/visit/{vid}'); a.click(f"[data-flow=hold][data-vid='{vid}']"); a.wait_for_timeout(300)
        pl = q("document.querySelector('#fh_plot').options[1].value"); a.select_option('#fh_plot', pl); a.click('[data-dlgok]'); a.wait_for_timeout(1300); held.append(pl)
    cid = q(f"IDX.visits['{vid}'].client"); A, B = held; h = f'#/client/{cid}'; reload(h)
    q(f"clientSel['{cid}'] = '{A}'; render()"); a.wait_for_timeout(300)
    a.click('.acts [data-flow=book]'); a.fill('#fb_final', '1000000'); a.fill('#fb_amt', '100000'); a.click('[data-dlgok]'); a.wait_for_timeout(1500); reload(h)
    bid = q(f"clientById['{cid}'].bookings.map(i => bookingById[i]).find(b => b.plot === '{A}').id")
    # BUG-005
    q(f"clientSel['{cid}'] = 'all'; render()"); a.wait_for_timeout(300)
    stat = lambda l: q(f"[...document.querySelectorAll('.stats .stat')].find(s => s.querySelector('small').textContent.startsWith('{l}')).querySelector('div').innerText")
    want = q(f"inr(Math.round(1000000 / D.plots['{A}'].area))")
    ok(stat('Price per sq yd').startswith(want) and f'plots {A} only' in stat('Price per sq yd'), 'All plots: price per sq yd = final ÷ the booked plot only (%s), not diluted by the held plot' % stat('Price per sq yd').replace('\n', ' '))
    # BUG-010
    q(f"clientSel['{cid}'] = '{A}'; render()"); a.wait_for_timeout(300)
    a.click(f"[data-flow=dp]"); a.fill('#fd_amt', '50000'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
    q(f"clientSel['{cid}'] = '{A}'; render()"); a.wait_for_timeout(300)
    ok(q("document.querySelector('.dpw').innerText").split('\n')[0].strip() == '₹50,000 1 payment', 'DP amount and payment count are spaced: "%s"' % q("document.querySelector('.dpw').innerText").split('\n')[0])
    # BUG-004
    ok(q(f"clientById['{cid}'].docStatus") == 'MOU not done', 'after booking: Document status MOU not done')
    a.click('.moub [data-mouopt]'); a.wait_for_timeout(1200)
    a.click('.moub >> xpath=preceding-sibling::div[contains(@class,"psub")][1] >> .pen'); a.wait_for_timeout(300)
    q(f"(i => {{ i.value = '2026-12-04'; i.dispatchEvent(new Event('input', {{bubbles: true}})); }})({lab('MOU date')}.querySelector('input'))"); a.click('[data-dlgok]'); a.wait_for_timeout(1200); reload(h)
    ok(q(f"clientById['{cid}'].docStatus") == 'MOU done' and stat('Document status').strip().split('\n')[0] == 'MOU done', 'filling in the MOU date sets Document status to MOU done')
    q(f"clientSel['{cid}'] = '{A}'; render()"); a.wait_for_timeout(300)
    ok("can no longer be lapsed: the mou is done" in a.inner_text('#view').lower(), 'and the folder says the plot can no longer be lapsed — the two agree')
    go('#/history'); ok('MOU done' in a.inner_text('#view'), 'the Document status change is in Edit history')
    go(h); q(f"clientSel['{cid}'] = '{A}'; render()"); a.wait_for_timeout(300); a.click('.moub [data-mouopt]'); a.wait_for_timeout(1200); reload(h)
    ok(q(f"clientById['{cid}'].docStatus") == 'MOU not done' and q(f"canLapse(clientById['{cid}'], bookingById['{bid}'])"), 'switching the MOU off puts Document status back to MOU not done, and the plot can be lapsed again')
    # BUG-006 / BUG-017
    ok('Company' in q("OPTS.incAgents") and not any('ratik' in x for x in q("OPTS.incAgents")), 'Company is in the incentive agent list (Pratik still not)')
    go('#/incentives'); a.click('[data-addinc]'); a.wait_for_timeout(300); a.select_option('#ni_bk', index=1); a.wait_for_timeout(200)
    a.fill('#ni_size', '200'); a.fill('#ni_sell', '1150000'); a.fill('#ni_slab', '30000'); a.fill('#ni_adv', '90000'); a.wait_for_timeout(200)
    s = q("document.querySelector('#ni_sum').innerText")
    ok('Final −₹' in s and 'more than the incentive earned' in s and 'to be recovered' in s and '₹-' not in s, 'advance bigger than earned: explained, no "₹-": %s' % s)
    a.click('[data-dlgclose]')
    ok(not errs, 'no page errors (%s)' % errs[:3])
