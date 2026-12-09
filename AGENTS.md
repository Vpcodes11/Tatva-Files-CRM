# Handover for AI coding agents — Tatva CRM · Files

You are joining a project that is already live and used every day by a real-estate sales team. At least one other
AI agent (Claude, working in its own sessions) keeps working on the same code at the same time, through the same
GitHub repository. Read this whole file, then **read `CLAUDE.md` from top to bottom before you change anything** —
`CLAUDE.md` holds every business rule the owner has agreed to, and it is the source of truth. If this file and
`CLAUDE.md` ever disagree, `CLAUDE.md` wins.

## 1. Who it is for

- **Owner:** Vaibhav Pamnani, Tatva by Tradeprop (plots and weekend villas at Nal Village / Nalsarovar, near
  Ahmedabad; one project, 415 plots). GitHub user **`Vpcodes11`**.
- He is **not a developer**. Always reply in **English** (even if he writes in Hindi or Hinglish), in plain words,
  short. No jargon, no code in replies unless he asks. Say what changed, where to see it, and what (if anything)
  he must do.
- The CRM replaced his Excel sheets: site visits → holds → bookings → payments, plots, sold-plots register, the
  land partner (Anjanee Infraspace Limited), contractors, site expenses, agent incentives, backups.

## 2. Where everything is

| What | Where |
|---|---|
| Code (GitHub, **public** repo) | https://github.com/Vpcodes11/tatva-files-crm — branch `main` |
| Live site | https://tatva-crm.vaistack-cs.workers.dev |
| Hosting | Cloudflare Workers + D1 (free plan), account vaistack.cs@gmail.com, worker `tatva-crm` |
| Deploy | **Every push to `main` deploys by itself** (Cloudflare Workers Builds). There is no other deploy step. |
| Website (frontend) | `public/index.html` — one file, plain JavaScript, no framework, no build step |
| Server (backend) | `src/worker.js` — JSON API under `/api/*`, sign-in, roles, every write, migrations, nightly backup |
| Database tables | created by `ensureSchema()` in the worker; `schema.sql` mirrors them |
| Safety headers / CSP | `public/_headers` |
| Tests | `tests/*.py` (Python + Playwright, 34 files), chained in `package.json` → `npm run test` |
| Rules and decisions | `CLAUDE.md` (keep it up to date — see §6) |
| `README.md` | the original one-time setup guide; its roles table is **out of date** — trust `CLAUDE.md` |

### The client data is NOT on GitHub — on purpose

`data/` (`seed.sql`, `tatva-data.json`, `normalized.json`) holds client names and phone numbers. It is in
`.gitignore` and must **never** be committed, pasted into an issue, a pull request, a gist, a log or any public place —
the repository is public. A fresh clone therefore has no `data/` folder and the tests cannot run. **Ask the owner to
give you the `data` folder privately** (he can also download a full copy from the CRM: Admin → Backups → Download).
The live data lives only in Cloudflare D1; pushing code never touches it.

## 3. How to work (every change)

1. **Start from the latest code.** `git pull --rebase origin main` before you begin — the other agent may have pushed.
2. Make the change locally. Keep it small: one change per commit.
3. **Test locally** (needs Node 22+, Python 3, `pip install playwright`, Google Chrome at `/usr/bin/google-chrome` —
   the tests have that path written in):
   ```bash
   npm install
   rm -rf .wrangler && npm run db:local          # fresh local database from data/seed.sql
   npx wrangler dev --local --port 8787 &        # local server at http://localhost:8787
   npm run test > /tmp/t.log 2>&1
   grep -c '^PASS' /tmp/t.log; grep -B2 '^FAIL\|Traceback' /tmp/t.log
   ```
   - **The test scripts print `PASS` / `FAIL` but do not always stop on a failure, so `npm run test` can end with exit
     code 0 while something failed. Always grep for `FAIL` and `Traceback`.** Everything must be PASS (≈580 checks).
   - Always start from a **fresh** local database: `tests/e2e.py` creates the test Super admin (`pratik` /
     `secret123`, local only) on an empty users table, and later tests rely on that.
   - `__dbg` is a test hook that only works on localhost; tests use it to read the page's data.
   - **Add a test for every new behaviour** (a new `tests/e2e_<topic>.py`, added to the chain in `package.json`).
4. **Push straight to `main`** as soon as everything passes — the owner wants every change live right away. No
   branches, no pull requests. Clear commit message; end it with your own attribution line.
5. About a minute later, check the deploy:
   `gh api repos/Vpcodes11/tatva-files-crm/commits/<sha>/check-runs --jq '.check_runs[] | .name+" "+.status+" "+(.conclusion//"")'`
   must say `Workers Builds: tatva-crm completed success`. (A sandbox shell often cannot open the live site; use
   the GitHub check, or a browser if you have one.)
6. Tell the owner, plainly, what changed and where to see it.

## 4. Working alongside the other agent (important)

- **Never force-push, never rewrite or squash history on `main`, never delete branches or tags you did not make.**
- If your push is refused (someone pushed first): `git fetch`, `git rebase origin/main`, **run the full test suite
  again**, then push. Read the other agent's new commits first (`git log HEAD..origin/main`, `git show <sha>`) so you
  don't undo their work.
- **Do not revert or rewrite another agent's change** unless the owner asks. If you think it is wrong, tell the owner.
- Each change is one commit with a message a human can follow; that commit log *is* the shared work diary.
- When you add or change a business rule, **write it into `CLAUDE.md`** in the same commit (the right bullet under
  "Business rules"), so the other agent learns it on its next session. Don't create competing rule files.
- `index.html` is one big file that both agents edit. Keep edits local to the feature, don't reformat or reorder code
  you are not changing, and don't rename shared functions (`clientPaid`, `plotFinal`, `tbl`, `openDlg`, `sendOps`,
  `agentRefusal` …) — other code and tests depend on them.

## 5. Rules you must never break

**Data and money**
- Never delete production records, never change real payment amounts, never edit live data by hand.
- A fix to live data = a **one-time migration in `src/worker.js`, guarded by a `meta` flag** (pattern:
  `migrateVisitRemarks`). Tell the owner what it will change before you push it.
- Never restore a backup on the live site without the owner's explicit go-ahead (it overwrites everything).
- Never send test writes to the live site (fake payments, restores, imports, setup). Test on localhost only.
- "Paid till now" has **one** rule (`clientPaid`), "Final amount" has **one** rule (`plotFinal` / `clientFinal`).
  Never add up money another way. Lists, menu counts and pages must always agree — the owner checks this closely.

**Security**
- The server enforces roles, not only the screen. Agents: only site visits + a new hold (`agentRefusal`); Admins:
  everything except delete/restore; Super admin: everything. Keep every server check; add tests when you touch them
  (`tests/e2e_roles.py`, `tests/e2e_security.py`).
- Never type, guess, store or ask for the owner's or anyone's passwords; never put credentials, API keys or Cloudflare
  tokens in code or commits; don't create new Cloudflare accounts or tokens. If something needs a sign-in, ask the
  owner to sign in himself.
- The page must keep loading **nothing from other websites** (the live Content-Security-Policy blocks it;
  `tests/e2e_csp.py` checks). Every piece of typed text must be shown through `esc()` (`tests/e2e_escape.py`).
- Export (Excel/CSV) is Admin/Super admin only — the files contain client phone numbers.

**The owner's design decisions (he has repeated some of these many times)**
- **No side column / right-hand box on any page.** Every page uses the full width.
- The word is **"Booked"**, never "Converted", anywhere a person can see it.
- No pencils in the main lists whose rows open a page; editing happens inside the page.
- Every page must fit from a 280px phone to a 1920px desktop (`tests/e2e_layout.py`); phones show one card per row.
- Use the CSS variables in `:root` for colours and shadows; don't add new hex colours.
- Not doing (owner's decision): file uploads, discount approval, Meta / 99acres / newsletters.
  Later, only when the owner asks: a Cheques module. (MOU sheets exist since Dec 2026 — see "MOU sheets" in CLAUDE.md; this chat owns that module.)

## 6. Current state (9 Dec 2026)

Latest work, newest first (see `git log` for details): hold note shown on plot card / visit page; Data check
"Link to client" with a suggested client for unlinked bank lines; per-network sign-in lock + live
Content-Security-Policy + agent hold for a returning client; agents can no longer add payments to existing folders;
UI audit (Settings form, safer pop-up forms, keyboard access, shared colour tokens).

**Open items** (pick up only what the owner confirms):
1. **Live read-only checks — waiting for the owner to sign in** to the live CRM: (a) whether any agent ever used the
   old hole that let an agent add a payment to an existing folder (fixed 8 Dec; look for payments created by Agent
   accounts that are not "Hold amount" lines of a new hold); (b) the nightly 02:30 IST backups are being made
   (Admin → Backups); (c) record counts vs 6 Dec (visits 730, clients 137, bookings 196, payments 264,
   expenses 212). Read only — change nothing.
2. **Test client "sample qaz"** (holds plots 414 and 411, ₹2,200, agent "abc") — the owner agreed it can go. Delete
   it with **Delete folder** in a Super admin session (it goes to Deleted items and can be restored). Not done yet:
   needs the owner signed in.
3. **Unlinked bank payments (31 on 6 Dec):** 5 have a suggested client in Data check for a person to confirm with
   "Link to client"; the other 26 (cash deposits, staff UPI, company cheques) need someone who knows the payments.
   Never link them automatically.
4. **What agents can see:** agents still receive every client's phone number and payments (they can view client
   folders). The owner has not decided whether to limit this (e.g. only their own clients). Don't change it without
   his decision.

## 7. Talking to the owner — a good reply looks like

> Done — the Clients list now shows the latest remark in the last column. Open **Clients** to see it. Nothing for you
> to do. (Tested: all checks pass; it's live.)

Say plainly if you could only test locally and not on the live site. Never claim something was tested if it wasn't.
