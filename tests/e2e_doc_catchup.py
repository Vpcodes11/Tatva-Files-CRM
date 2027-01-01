# One-time update of all folders (owner, Jan 2027: "Update all folders now"): on its first start the server moves every
# folder's Document status forward to what its MOU / dastavej details say (same rules as the screen). Run right after
# tests/e2e.py, before other tests change folders. Works on any data: checks that no folder is behind its facts.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    behind = q("D.clients.filter(c => { const st = autoDocStage(c); return st && docRank(c.docStatus) != null && docRank(st) > docRank(c.docStatus); }).map(c => [c.name, c.docStatus, autoDocStage(c)])")
    ok(behind == [], f'no folder is behind its MOU / dastavej details any more: {behind[:5]}')
    rows = q("store.edits.filter(e => /one-time update of all folders/.test(e.label || '')).map(e => [e.id, e.old, e.new])")
    ok(all(q(f"clientById['{r[0]}'] ? docRank(clientById['{r[0]}'].docStatus) >= docRank({repr(r[2])}) : true") for r in rows), f'{len(rows)} folders updated, each with an Edit history row (old → new)')
    ok(all(r[1] is None or q(f"docRank({repr(r[1])})") < q(f"docRank({repr(r[2])})") for r in rows), 'every change moved forward, never back')
    ok(not any(r[1] == 'Without dastavej' for r in rows) and all(q(f"docRank({repr(r[1])}) != null") or r[1] is None for r in rows), '"Without dastavej" folders were left alone')
    ok(all(q(f"(clientById['{r[0]}'].docDates || {{}})[{repr(r[2])}]") for r in rows if q(f"clientById['{r[0]}'] && clientById['{r[0]}'].docStatus === {repr(r[2])}")), 'each new stage has the date it was set')
    if rows:
        bk = q("fetch('/api/backups').then(r => r.json()).then(j => (j.backups || []).map(x => x.note || ''))")
        ok(any('Document status update' in n for n in bk), 'a backup was made before the update')
    if q("!!clientById['C1'] && clientById['C1'].name === 'Test Client 1'"):  # the made-up test data
        ok(q("[clientById.C1.docStatus, clientById.C2.docStatus, clientById.C3.docStatus, clientById.C4.docStatus]") == ['Dastavej Delivered', 'Dastavej Ready at Office (Loan Case)', 'MOU done', 'Without dastavej'],
           'test folders: delivered / ready (loan case) / MOU done / Without dastavej kept: %s' % q("[clientById.C1.docStatus, clientById.C2.docStatus, clientById.C3.docStatus, clientById.C4.docStatus]"))
    ok(not errs, 'no page errors (%s)' % errs[:2])
