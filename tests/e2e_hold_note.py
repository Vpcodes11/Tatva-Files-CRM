# The Note typed in the "Take hold" form (owner, Dec 2026: "that remark isn't being saved at any place"): after a visit
# with FU1 and FU2, taking a hold with a note shows that note on the plot card (Hold note), in the folder's Remarks,
# on the site visit page, in the Clients list and the Site visits list, and it can be changed with the pencil.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1366, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def go(h): q(f"location.hash='{h}'"); a.wait_for_timeout(400)
    go('#/visits'); a.click('[data-addvisit]'); a.fill('#nv_name', 'Hold Note Test'); a.fill('#nv_phone', '9555577701'); a.click('.chips[data-group=agents] .chip >> nth=0'); a.click('[data-dlgok]'); a.wait_for_timeout(1200)
    vid = q("D.visits.find(v => v.phone === '9555577701').id")
    for n, d in [(1, '2026-12-01'), (2, '2026-12-02')]:
        go(f'#/visit/{vid}'); a.click(f"[data-fu='{vid}']"); a.wait_for_timeout(200); a.click(f".chips[data-group=fu] [data-chip='{n}']"); a.fill('#fu_date', d); a.fill('#fu_note', f'call {n}'); a.click('[data-dlgok]'); a.wait_for_timeout(1000)
    go(f'#/visit/{vid}'); a.click(f"[data-flow=hold][data-vid='{vid}']"); a.wait_for_timeout(300)
    a.select_option('#fh_plot', index=1); a.fill('#fh_note', 'Wants corner plot, will pay DP next week'); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    a.reload(); a.wait_for_selector('#nav a'); a.wait_for_timeout(300)
    cid = q(f"IDX.visits['{vid}'].client"); note = 'Wants corner plot, will pay DP next week'
    ok(q(f"D.bookings.find(x => x.cid === '{cid}').remarks") == note, 'the hold note is saved on the hold')
    go(f'#/client/{cid}')
    ok(note in q("document.querySelector('.pcols').innerText") and 'Hold note' in q("document.querySelector('.pcols').innerText"), 'client folder: "Hold note" on the plot card')
    ok(note in q("[...document.querySelectorAll('.tablecard')].find(t => /What the client said/i.test(t.innerText)).innerText"), 'client folder: in the Remarks table')
    ok(q("(() => { const t = [...document.querySelectorAll('.tablecard')]; const r = t.findIndex(x => /What the client said/i.test(x.innerText)), p = t.findIndex(x => /Hold amount/.test(x.innerText)); return r > p && p >= 0; })()"), 'client folder: Remarks table is at the bottom, under Payments')
    go(f'#/visit/{vid}'); ok(note in a.inner_text('#view') and 'remarks in the client folder' in a.inner_text('#view').lower(), 'site visit page: shows the hold note')
    go('#/clients'); ok(note in a.inner_text('#view'), 'Clients list: the hold note is the latest remark')
    go('#/visits'); ok(note in a.inner_text('#view'), 'Site visits list: the hold note is the latest remark')
    go(f'#/client/{cid}'); a.click('.pcols > div:first-child .psub .pen'); a.wait_for_timeout(300)
    lab = "[...document.querySelectorAll('.dlg label')].find(l => l.childNodes[0].textContent.trim() === 'Hold note')"
    ok(q(f"!!{lab}") and q(f"{lab}.closest('.g2').previousElementSibling.textContent.trim()") == 'Hold', 'pencil: "Hold note" under the Hold heading')
    q(f"(() => {{ const i = {lab}.querySelector('textarea, input'); i.value = 'Changed hold note'; i.dispatchEvent(new Event('input', {{bubbles: true}})); }})()")
    a.click('[data-dlgok]'); a.wait_for_timeout(1000); a.reload(); a.wait_for_selector('#nav a'); go(f'#/client/{cid}')
    ok(q(f"D.bookings.find(x => x.cid === '{cid}').remarks") == 'Changed hold note' and 'Changed hold note' in q("document.querySelector('.pcols').innerText"), 'the hold note can be changed with the pencil')
    ok(not errs, 'no page errors (%s)' % errs)
