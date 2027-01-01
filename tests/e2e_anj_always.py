# The land owner card "Paid out of the DP · Anjanee Infraspace & vakil" is shown for EVERY booked or on-hold plot in
# every client folder (owner, Jan 2027: "it shows sometimes and doesn't sometimes, make it constant"), also with no
# Sold plots register record and no DP payment yet; never for a lapsed plot; not for agents.
from playwright.sync_api import sync_playwright
U = 'http://localhost:8787/'; E = "s => __dbg(s)"
def ok(c, m): print(('PASS ' if c else 'FAIL ') + m)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs = []
    a = b.new_context(viewport={'width': 1440, 'height': 900}).new_page(); a.on('pageerror', lambda x: errs.append(str(x)))
    a.goto(U); a.wait_for_selector('#loginForm'); a.fill('[name=username]', 'pratik'); a.fill('[name=password]', 'secret123'); a.click('#loginForm button'); a.wait_for_selector('#nav a', timeout=20000)
    q = lambda js: a.evaluate(E, js)
    # every folder, all plots shown: one card per booked / on-hold plot card
    res = q("""(() => { const bad = [], none = []; let n = 0;
      for (const c of D.clients) { clientSel[c.id] = 'all'; location.hash = '#/client/' + c.id; render();
        const want = c.bookings.map(id => bookingById[id]).filter(b => b && isActiveBooking(b) && b.plot && clientPlots(c).includes(b.plot)).length;
        const got = document.querySelectorAll('#view .anjcard').length; n += want;
        if (got < want) bad.push([c.name, want, got]);
        if (c.bookings.map(id => bookingById[id]).some(b => b && isActiveBooking(b) && !landReg(b.plot) && !D.payments.some(p => p.dpOf === b.id))) none.push(c.name); }
      return {bad, n, none: none.length}; })()""")
    ok(res['bad'] == [], f"every booked / on-hold plot in every folder shows the Anjanee card ({res['n']} plots; missing: {res['bad'][:5]})")
    # a booked plot with no register record and only a DP typed on the booking (old sheet), made on screen only (nothing saved)
    r = q("""(() => { const b = D.bookings.find(b => isConvertedBooking(b) && b.plot && plotOwner[b.plot]); if (!b) return null;
      const c = D.clients.find(c => c.bookings.includes(b.id)), keepDp = D.payments.filter(p => p.dpOf === b.id), keepL = D.landowners.slice(), dp0 = b.dpAmount;
      keepDp.forEach(p => p.dpOf = null); D.landowners = D.landowners.filter(l => String(l.plot) !== String(b.plot)); b.dpAmount = 300000;
      clientSel[c.id] = b.plot; location.hash = '#/client/' + c.id; render();
      const card = document.querySelector('#view .anjcard'), out = card ? card.innerText : null;
      keepDp.forEach(p => p.dpOf = b.id); D.landowners = keepL; b.dpAmount = dp0; render(); return out; })()""")
    ok(r is not None and 'Anjanee' in r and 'typed on the booking' in r, f"no register record and no DP payment (DP typed on the booking): the card still shows ({(r or '')[-110:]!r})")
    lapsed = q("(() => { for (const c of D.clients) { const bs = c.bookings.map(id => bookingById[id]).filter(Boolean); if (bs.length && bs.every(b => isLapsedBooking(b))) return c.id; } return null; })()")
    if lapsed:
        q(f"location.hash = '#/client/{lapsed}'; render()"); a.wait_for_timeout(300)
        ok(a.locator('#view .anjcard').count() == 0, 'a folder whose plots are all lapsed shows no Anjanee card')
    ok(not errs, 'no page errors (%s)' % errs[:2])
