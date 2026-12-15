# Site visit Status has "Hold" again (owner, Dec 2026): choosing it in the visit's pencil form opens the "Take hold" form
# (a hold needs a plot); saving that puts the plot on hold and the visit shows Hold. Also offered in Add visit.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1366, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    ok('Hold' in q("OPTS.visitStatus"), 'Status choices include Hold: %s' % q("OPTS.visitStatus"))
    go('#/visits'); a.click('[data-addvisit]'); a.wait_for_timeout(300)
    ok('Hold' in q("[...document.querySelectorAll('.chips[data-group=deal] .chip')].map(c => c.dataset.chip)"), 'Add visit: Hold is in the Status row'); a.click('[data-dlgclose]')
    go('#/visits'); a.click('[data-addvisit]'); a.fill('#nv_name', 'Hold Status Test'); a.fill('#nv_phone', '9555544401'); a.click('.chips[data-group=agents] .chip >> nth=0'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
    vid = q("D.visits.find(v => v.phone === '9555544401').id")
    go(f'#/visit/{vid}'); a.click('.card h2 .pen'); a.wait_for_timeout(300)
    sel = "[...document.querySelectorAll('.dlg label')].find(l => l.childNodes[0].textContent.trim() === 'Status').querySelector('select')"
    ok('Hold' in q(f"[...{sel}.options].map(o => o.value)"), 'visit pencil: Hold is in the Status drop-down')
    q(f"(s => {{ s.value = 'Hold'; s.dispatchEvent(new Event('change', {{bubbles: true}})); }})({sel})"); a.click('[data-dlgok]'); a.wait_for_timeout(500)
    ok(q("document.querySelector('.dlg h3').textContent") == 'Take hold on a plot' and q("!!document.querySelector('.ppick')"), 'choosing Hold opens the Take hold form with the plot picker')
    a.click('[data-pptile] >> nth=0'); pl = q("document.querySelector('#fh_plot').value"); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    a.reload(); a.wait_for_selector('#nav a')
    ok(q(f"vStatus(IDX.visits['{vid}'])[0]") == 'Hold' and q(f"plotClass(D.plots['{pl}'])[1]") == 'Hold', f'saved: the visit shows Hold and plot {pl} is on hold')
    # the Site visits Status filter always offers Hold (and every other status), even when none is on hold right now
    go('#/visits'); q("listView.visitsLapsed = false; render()"); a.wait_for_timeout(300)
    a.click("#view thead th:has-text('Status') .fbtn"); a.wait_for_timeout(300)
    vals = q("[...document.querySelectorAll('.plist input')].map(i => i.value)")
    ok(all(x in vals for x in ['Follow up 1', 'Follow up 2', 'Follow up 3', 'Follow up 4', 'Hold', 'Booked']), 'Status filter lists every status, Hold included: %s' % vals)
    a.mouse.click(5, 500); a.wait_for_timeout(200)
    ok(not errs, 'no page errors (%s)' % errs[:3])
