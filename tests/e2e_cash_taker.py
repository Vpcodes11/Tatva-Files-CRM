# Cash payments (owner, Dec 2026): "Received by" is a drop-down of every agent, in the forms and in the pencil form.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); errs = []
    a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    vid = q("D.visits.find(v => !v.client && !['Booked', 'Lapsed'].includes(vStatus(v)[0])).id")
    q(f"location.hash='#/visit/{vid}'"); a.wait_for_timeout(400); a.click('[data-flow=hold][data-vid]'); a.wait_for_timeout(400)
    sel = q("(s => s && s.id)(document.querySelector('#dlg select[data-mode]'))")
    ok(q(f"document.querySelector('#{sel}').value") == 'Cash', 'hold form starts on Cash')
    rb = f'#{sel}_payName'
    ok(q(f"document.querySelector('{rb}').tagName") == 'SELECT', 'Cash: "Received by" is a drop-down')
    opts = q(f"[...document.querySelectorAll('{rb} option')].map(o => o.value).filter(Boolean)")
    ok(opts == q("OPTS.agents") and len(opts) > 3, 'it lists every agent (%d)' % len(opts))
    a.click('#dlg [data-modetile="UPI / Online"]'); a.wait_for_timeout(150)
    ok(q(f"document.querySelector('#{sel}_payName').tagName") == 'INPUT', 'UPI: back to a text box (UPI ID)')
    a.click('#dlg [data-modetile="Cash"]'); a.wait_for_timeout(150)
    agent = opts[1]; a.select_option(rb, agent)
    plot = q("freePlots()[0].no"); a.select_option('#fh_plot', plot)
    a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    pay = q(f"(p => p && [p.mode, p.payName, p.id])([...D.payments].reverse().find(p => p.mode === 'Cash' && p.payName === {agent!r}))")
    ok(pay and pay[1] == agent, 'the hold payment saves who took the cash: %s' % pay)
    # pencil on that cash payment: drop-down with the saved agent chosen
    cid = q(f"D.clients.find(c => clientPayments(c.id).some(p => p.id === {pay[2]!r})).id"); q(f"location.hash='#/client/{cid}'"); a.wait_for_timeout(500)
    q(f"(() => {{ const els = [...document.querySelectorAll('.ed[data-e^=\"payments|{pay[2]}|\"]')]; const pen = [...document.querySelectorAll('tr .pen')].find(b => b._scope && els.some(el => b._scope.contains(el))); pen.click(); }})()"); a.wait_for_timeout(400)
    rbp = q("(l => l && l.querySelector('select, input').tagName + '|' + l.querySelector('select, input').value)([...document.querySelectorAll('.dlg label')].find(l => l.style.display !== 'none' && l.childNodes[0].textContent.trim() === 'Received by'))")
    ok(rbp == 'SELECT|' + agent, 'pencil form: "Received by" is the agent drop-down with the saved agent (%s)' % rbp)
    ok(not errs, 'no script errors: %s' % errs[:3])
    print('ERRORS', errs[:3])
