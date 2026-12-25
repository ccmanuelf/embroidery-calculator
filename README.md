# embroidery-calculator

A browser calculator that turns an embroidery job into estimates of needle thread, bobbin thread, backing and topping
and machine run time, per piece and per order. Each output feeds one of two purposes: **BOM usage** (material
quantities) or **capacity planning** (machine hours, pieces per week and the people the machines need). The formulas and a worked example for each
are in the app's own Guide tab and in [SPEC.md](SPEC.md).

The inputs come in the order a job arrives: the logo (stitch count and colors), then the order (quantity and an
optional due date), then the floor (machine, heads per operator and the rest). The answer reads in the order an
embroidery supervisor asks: the rate first (pieces an hour and a shift, for one head, one operator's heads and the
whole job), then the time to finish the order (and, with a due date, whether it fits), then the people and heads it
needs. *See the math* opens every result as a named formula with this run's numbers, so it can be checked by hand.
Only the stitch count, colors and quantity are needed; every other input has a default, and the result names the
ones it used. *Read a DST file* fills the stitch count, colors and trims from the logo's Tajima DST file (read by
[pyembroidery](https://github.com/EmbroidePy/pyembroidery) in memory; the file itself is not kept). A DST file's
records carry no thread colors, so colors counts the blocks of stitches between its color stops. With no design file,
*Estimate from a picture* reads a JPEG or PNG picture of the logo (with [Pillow](https://python-pillow.org), in
memory; the picture itself is not kept) and, for the width or height typed, gives a range of stitches from published
densities (a satin's high raised for the underlay a picture does not show): its middle fills the stitch count and its
color regions the colors, each marked as an estimate and editable. A first visit opens a sample order taken from a
published textile study.

Capacity counts the operator as well as the machine: each head makes a piece no faster than the machine sews it or
the operator serves it, whichever is slower, and the answer says how many people the machine needs. The handling time
per piece and the heads one operator tends are settings each shop sets for its own floor (the Guide's *Operators and
people*); the operator model can be switched off to see the machine alone.

Every rate and cost in this repository is a flat round placeholder. Set your own under *Settings and lists*.

Author: Manuel Campos, built with Claude Code. Licence: MIT, see [LICENSE](LICENSE).

## Install

Needs Python 3.13 and Node 22 (the versions this was run on, on Linux).

```sh
git clone https://github.com/ccmanuelf/embroidery-calculator.git
cd embroidery-calculator
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements-dev.txt
cd frontend
npm ci
```

`backend/requirements.txt` holds what the app needs to run; `requirements-dev.txt` adds the test tools.

## Run

```sh
cd frontend
npm run build
npm run backend
```

Open http://127.0.0.1:8712. The backend serves the built page and listens on 127.0.0.1 only (the public demo's start
command binds 0.0.0.0 behind the host's HTTPS proxy: *Public demo* below).

To work on the page with live reload, run `npm run backend` in one terminal and `npm run dev` in another, then open
http://127.0.0.1:5712; the page sends its `/api` calls to the backend.

The ports are 8712 (backend) and 5712 (page), so the four calculators can run side by side. To change them, copy
`.env.example` to `.env` and edit it.

The saved data is one SQLite file, `backend/data/embroidery.sqlite`, made on first run from the placeholder defaults in
`backend/app/seed/settings.json`. Set `EMBROIDERY_DB` to keep it somewhere else. It is not committed.

### Solo and team modes

The app starts in **solo** mode: no sign-in, and whoever opens the page is Admin. So it listens on 127.0.0.1 only
(the public demo's start command binds 0.0.0.0 behind the host's HTTPS proxy: *Public demo* below), and in solo mode
the app itself refuses any request that does not come from this computer by a loopback name (`127.0.0.1` or
`localhost`). An Admin can switch to **team** mode on the *Accounts* tab, which adds sign-in and the
four roles:

| Role | Can |
|---|---|
| Reader | View results and the settings, read-only. |
| Creator | Enter a job and run it. |
| PowerUser | Change settings, lists, rates and costs; see costs; change a setting for one run. |
| Admin | All of that, plus accounts and the mode. |

Only PowerUser and Admin see a pay rate or a cost, on screen or in an export; the pieces-an-hour rate is for everyone.

To serve a team from another address (for example behind a reverse proxy), set two variables before starting the
backend:

| Variable | What it does |
|---|---|
| `EMBROIDERY_ALLOWED_HOSTS` | Host names the app answers to, comma-separated, besides the loopback ones. Any other name is refused. |
| `EMBROIDERY_COOKIE_SECURE` | `1` when the page is served over HTTPS: the sign-in cookie is marked Secure and the browser is told to keep using HTTPS. |

### Public demo

With `EMBROIDERY_DEMO=1` the app runs as a public demo: every visitor gets solo use as PowerUser with no sign-in, each
browser is its own anonymous visitor (a random id in an HttpOnly cookie, never shown on screen or in an export) and sees only its own saved
results and last inputs, settings and lists read only (a value can still be changed for one run), and the mode switch,
sign-in and accounts are refused. Every screen says **Public demo: nothing is kept. Run and export as many times as
you like.** With the variable unset the app behaves as above. On a host such as Render's free web services, which
sleep after 15 idle minutes and lose their disk on sleep, restart and redeploy, nothing a visitor types is kept past
that.

| Variable | Value |
|---|---|
| `EMBROIDERY_DEMO` | `1` |
| `EMBROIDERY_ALLOWED_HOSTS` | the demo's host name, for example `embroidery-calculator.onrender.com` |
| `EMBROIDERY_COOKIE_SECURE` | `1` (the host serves HTTPS) |
| `EMBROIDERY_DB` | optional; the database file's path |
| `PYTHON_VERSION`, `NODE_VERSION` | `3.13.17`, and a Node version in `frontend/package.json`'s `engines` range |

Build command:

```sh
cd frontend && npm ci && npm run build && cd ../backend && pip install -r requirements.txt
```

Start command (the host gives `$PORT` and serves HTTPS in front, sending `X-Forwarded-Proto`):

```sh
cd backend && python -m uvicorn --factory app.main:create_app --host 0.0.0.0 --port $PORT --forwarded-allow-ips '*'
```

## Test

```sh
backend/.venv/bin/python -m pytest backend
cd frontend
npm run typecheck
npm test
npm run test:browser-install
npm run test:e2e
```

`test:browser-install` downloads Playwright's Chromium into `frontend/node_modules`, so `npm ci` removes it;
`npm run test:e2e` puts it back by itself before the tests start (a quick check when it is already there), so after
`npm ci` no separate install step is needed. The browser tests start the backend on a throwaway database of their own.

## Exports and the hand-off file

Each saved result exports as CSV, XLSX or PDF, each a copy of the saved result, and as a JSON hand-off file for
another app. The hand-off file carries quantities and minutes only, never a rate or a cost, whoever exports it
(`handoff()` in `backend/app/exports.py` writes none). With
the operator model on, it has a second work line, the operators' minutes for the order; a result saved before the
operator model says so in a flag ("Not recorded: operator time"), so a missing line reads as not recorded, not as
the model off. Its fields follow the Calculator conventions note v1.3 (`docs/CONVENTIONS.md`), section 6; an example is
`examples/handoff-example.json`.

The PDF is a report in the same order as the answer on the screen. Its cover names the product the numbers are for (the order's
optional product or style and description, or a line saying it names none; the answer, the CSV and the XLSX summary
say the same), then gives one line for each answer (rate, time to finish,
people and heads, logo and order, materials and, for PowerUser and Admin, cost), each linking to its section; each
section stands alone with its question, conditions, answer and a chart; the math behind every number follows the
sections, and the full tables come last, in one order on the page and in every export: the result's rows by the
report's sections, the heads compared, the settings used, then the warnings (`docs/SETTLED.md`). Every number shows
by one rule, half up, at the answer's decimals wherever it appears; times print in this computer's zone with its UTC
offset. A database an older version made opens as it is: a value an older result did not record reads "not recorded";
a result saved before the shift length existed (Dec 20) shows "not recorded" for the shift length and every per-shift
figure on the page, in the math and in the CSV, the XLSX and the PDF (the hand-off file carries no per-shift figure).
One change to stored values is made at start, in one settings version the app saves, never again once saved: on a
store made from the Dec 21 seed before the satin's high density was raised, the satin takes today's entry (60 becomes
90) only if it is untouched, meaning every settings version holds the seed's own entry (60, estimated, "published
high") and no one ever changed its value, source or note, even to change it back; and the blend's maximum moves
(90 becomes 80) unless the blend's value is above 80. A value a person set stays, and no other stored value changes. The XLSX has the same sections, one sheet each, then a *Math* sheet, with live formulas on named cells that start from an *Inputs* sheet, so changing an input there recalculates every
section: the numbers, the conditions, the answer sentences and the chart data. The PDF's layout lives in
`backend/app/report_kit.py`, which knows nothing about embroidery, so another calculator can reuse it.

## The shared thread math

`backend/app/threadmath.py` is a marked copy of the thread math (unit conversions, weight from tex, waste applied
once, the cone count rule) that the thread consumption calculator owns. It names the version it came from and runs
against the same known-answer tests (`backend/tests/test_threadmath.py`). Change it only when the owner's version
changes. Embroidery thread has its own list here, separate from sewing thread.

## Credits

- Fonts: Archivo and Source Sans 3, SIL Open Font License 1.1 (the licence texts are beside the fonts, in
  `backend/app/fonts/`).
- Icons: Tabler Icons, MIT License. Phosphor Icons, MIT License, is installed as the fallback set for an icon Tabler
  lacks.

The page's footer reads "Made by Manuel Campos for the manufacturing industry" ("Hecho por Manuel Campos para la
industria manufacturera" in Spanish), and each PDF page's footer gives the same line beside its page number.
