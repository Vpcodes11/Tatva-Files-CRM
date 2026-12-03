# Main search bar (Dec 2026 fix: it crashed on client folders made in the CRM, which have no "other names").
# Finds clients, plots and site visits by name, phone (however it is typed) or plot number; Enter / arrows / Esc.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); errs = []
    a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    def search(t):
        a.fill('#q', ''); a.type('#q', t); a.wait_for_timeout(250)
        return a.evaluate("[...document.querySelectorAll('#results a')].map(x => x.innerText.replace(/\\s+/g, ' '))"), a.evaluate("!document.querySelector('#results').hidden")
    # a client folder made in the CRM (no otherNames) must not break the search
    q("location.hash='#/visits'"); a.wait_for_timeout(300); a.click('[data-addvisit]'); a.wait_for_timeout(200)
    a.fill('#nv_name', 'Search Test Client'); a.fill('#nv_phone', '9876012345'); a.click('.chips[data-group=agents] .chip >> nth=0'); a.click('[data-chip=Hold]')
    plot = q("freePlots()[0].no"); a.select_option('#nv_plot', plot); a.click('[data-dlgok]'); a.wait_for_timeout(1500)
    ok(q("D.clients.some(c => !c.otherNames)"), 'there is a client folder without other names (made in the CRM)')
    v = q("(v => [v.name, v.phone])(D.visits.find(v => !v.client && v.phone && /^\\d{10}$/.test(v.phone)))")
    r, shown = search(v[1]); ok(shown and any(v[0] in x and 'Site visit' in x for x in r), 'visitor found by phone %s: %s' % (v[1], r[:2]))
    r, _ = search(v[1][:5] + ' ' + v[1][5:]); ok(any(v[0] in x for x in r), 'phone typed with a space')
    r, _ = search('+91 ' + v[1]); ok(any(v[0] in x for x in r), 'phone typed with +91')
    r, _ = search('0' + v[1]); ok(any(v[0] in x for x in r), 'phone typed with 0 in front')
    r, _ = search('Search Test'); ok(any('Search Test Client' in x and 'Client' in x for x in r), 'new CRM client found by name: %s' % r[:2])
    r, _ = search('9876012345'); ok(any('Search Test Client' in x for x in r), 'new CRM client found by phone')
    r, _ = search('test search'); ok(any('Search Test Client' in x for x in r), 'name words in any order')
    r, _ = search(plot); ok(r and r[0].startswith('Plot ' + plot) and any('Search Test Client' in x for x in r), 'plot number finds the plot and its client: %s' % r[:2])
    r, _ = search('plot ' + plot); ok(r and r[0].startswith('Plot ' + plot), '"plot %s" works too' % plot)
    old = q("D.clients.find(c => c.otherNames && c.otherNames.length && c.phone).name")
    r, _ = search(old.split()[0]); ok(any(old in x for x in r), 'old sheet client found by name (%s)' % old)
    # simple, forgiving names (owner: "pooja maam" must find "Pooja Ma'am")
    q("(() => { const v = D.visits.find(v => !v.client); v.name = \"Pooja Ma'am\"; })()")
    for t in ['pooja maam', 'Pooja Maam', 'poojamaam', 'pooja ma am', "pooja ma'am", 'maam pooja']:
        r, _ = search(t)
        if not any("Pooja Ma'am" in x for x in r): ok(False, f'"{t}" finds Pooja Ma\'am: {r[:2]}')
    ok(True, 'apostrophes, spaces and word order do not matter ("pooja maam" finds "Pooja Ma\'am")')
    r, _ = search('pooja madam'); ok(any("Pooja Ma'am" in x for x in r), 'one wrong word still shows the close match')
    r, _ = search('test client search'); ok(r and 'Search Test Client' in r[0], 'the full match comes first: %s' % r[:1])
    r, _ = search('zzzz no such person'); ok(r == [] and 'No client, plot or site visit matches' in a.inner_text('#results'), 'no match says so')
    # keyboard: Enter opens the first result, arrows move, Esc closes
    search(v[1]); a.press('#q', 'Enter'); a.wait_for_timeout(400)
    ok(q("location.hash").startswith('#/visit/') and a.evaluate("document.querySelector('#results').hidden") and a.input_value('#q') == '', 'Enter opens the result and clears the box')
    search('Search Test'); n = a.evaluate("document.querySelectorAll('#results a').length")
    a.press('#q', 'ArrowDown'); ok(n < 2 or a.evaluate("[...document.querySelectorAll('#results a')].findIndex(x => x.classList.contains('sel'))") == 1, 'ArrowDown moves the highlight')
    a.press('#q', 'Escape'); ok(a.evaluate("document.querySelector('#results').hidden"), 'Esc closes the list')
    # results sit on top of the page (not behind the table)
    search(v[1]); box = a.evaluate("(r => { const b = r.getBoundingClientRect(); const el = document.elementFromPoint(b.left + 30, b.top + 15); return !!el && !!el.closest('#results'); })(document.querySelector('#results'))")
    ok(box, 'the results list is on top and clickable')
    a.click('#results a >> nth=0'); a.wait_for_timeout(300); ok(q("location.hash").startswith('#/visit/'), 'clicking a result opens it')
    # phone screen
    a.set_viewport_size({'width': 390, 'height': 844}); a.wait_for_timeout(300)
    r, shown = search(v[1]); ok(shown and r and a.evaluate("(r => r.getBoundingClientRect().right <= innerWidth + 1)(document.querySelector('#results'))"), 'works on a phone and fits the screen')
    ok(not errs, 'no script errors: %s' % errs[:3])
    print('ERRORS', errs[:3])
