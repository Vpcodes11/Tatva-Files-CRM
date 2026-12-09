# QA round 2 (Dec 2026): BUG-013 a date that doesn't exist is refused (the saved date stays); BUG-014 a visit's agent
# (and date / name) can't be emptied with the pencil; BUG-015/016 incentive form refuses zero / negative sizes with a
# message about that box; a visit not in a client folder can't be marked Booked by hand (screen and server).
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1366, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    go('#/visits'); a.click('[data-addvisit]'); a.fill('#nv_name', 'QA Round Two'); a.fill('#nv_phone', '9555599901'); a.click('.chips[data-group=agents] .chip >> nth=0'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
    vid = q("D.visits.find(v => v.phone === '9555599901').id"); d0 = q(f"IDX.visits['{vid}'].date"); by0 = q(f"IDX.visits['{vid}'].by")
    lab = lambda t: f"[...document.querySelectorAll('.dlg label')].find(l => l.childNodes[0].textContent.replace('*','').trim() === '{t}')"
    # BUG-013
    go(f'#/visit/{vid}'); a.click('.card h2 .pen'); a.wait_for_timeout(300)
    a.fill(f".dlg label:has-text('Visit date') input", '31/06/2026'); a.click('[data-dlgok]'); a.wait_for_timeout(500)
    ok('is not a real date' in q("document.querySelector('#dlg_err').textContent") and q("!!document.querySelector('.dlg')"), 'a date that does not exist (31/06/2026) is refused with a clear message')
    a.click('[data-dlgclose]'); a.reload(); a.wait_for_selector('#nav a'); ok(q(f"IDX.visits['{vid}'].date") == d0, 'the saved visit date is unchanged')
    # BUG-014
    go(f'#/visit/{vid}'); a.click('.card h2 .pen'); a.wait_for_timeout(300)
    q(f"{lab('Agent')}.querySelectorAll('.chip.on').forEach(c => c.classList.remove('on'))"); a.click('[data-dlgok]'); a.wait_for_timeout(500)
    ok(q("document.querySelector('#dlg_err').textContent") == 'Choose at least one agent.', 'the pencil refuses a visit with no agent')
    a.click('[data-dlgclose]'); a.reload(); a.wait_for_selector('#nav a'); ok(q(f"IDX.visits['{vid}'].by") == by0, 'the agent is kept')
    # Booked by hand
    go(f'#/visit/{vid}'); a.click('.card h2 .pen'); a.wait_for_timeout(300)
    q(f"(s => {{ s.value = 'Booked'; s.dispatchEvent(new Event('change', {{bubbles: true}})); }})({lab('Status')}.querySelector('select'))"); a.click('[data-dlgok]'); a.wait_for_timeout(500)
    ok('becomes Booked only when its plot is booked' in q("document.querySelector('#dlg_err').textContent"), 'a visit not in a folder cannot be set to Booked by hand')
    a.click('[data-dlgclose]')
    r = q(f"fetch('/api/ops', {{method: 'POST', headers: {{'content-type': 'application/json'}}, body: JSON.stringify({{ops: [{{op: 'patch', coll: 'visits', id: '{vid}', field: 'status', value: 'Booked'}}]}})}}).then(r => r.status)")
    ok(r == 403, 'the server refuses it too (%s)' % r)
    # BUG-015 / 016
    go('#/incentives'); a.click('[data-addinc]'); a.wait_for_timeout(300)
    a.select_option('#ni_bk', index=1); a.wait_for_timeout(200)
    msg = lambda: q("document.querySelector('#ni_sum').textContent")
    a.fill('#ni_size', '-200'); a.wait_for_timeout(100); ok(msg() == 'Plot size must be a number greater than zero.', 'size -200: "%s" (no negative rate or incentive)' % msg())
    a.fill('#ni_size', '0'); a.wait_for_timeout(100); ok(msg() == 'Plot size must be a number greater than zero.', 'size 0: says so, not "Choose a booking"')
    a.fill('#ni_size', '200'); a.fill('#ni_slab', '30000'); a.wait_for_timeout(100); ok('Final incentive' in msg(), 'a good size and slab: the final incentive is shown')
    a.fill('#ni_size', '-5'); a.click('[data-dlgok]'); a.wait_for_timeout(300)
    ok(q("document.querySelector('#dlg_err').textContent") == 'Plot size must be a number greater than zero.' and q("!!document.querySelector('.dlg')"), 'saving with a negative size is refused')
    a.click('[data-dlgclose]')
    ok(not errs, 'no page errors (%s)' % errs[:3])
