# Embroidery calculator

[English](#english) · [Español](#español)

## English

**Will we make the date?** This calculator answers that first, for the supervisor or line leader looking at an
embroidery order: the heads and people the order takes to be ready by its due date, the pieces one head makes in a
shift, and the hours to spare or short. Behind it sits the full planner, for planners, engineers and costing staff:
needle thread, bobbin thread, backing and topping to buy, and machine run time, per piece and per order. It is written
for any embroidery shop, and every rate, time and allowance under *Settings and lists* can be changed to match your
own floor.

### Try it online

The public demo is live at https://embroidery-calculator.onrender.com.

On a browser's first visit it opens on a sample order, its design taken from a published textile study, so an
answer shows before you type anything; later visits open on that browser's last inputs. Each browser sees its own runs
and no one else's. The free host sleeps after a quiet spell, and the first open after that takes about a minute; its
disk is wiped, so runs are lost at a sleep, a restart or a redeploy. The demo's first line reads **Public demo:
nothing is kept. Run and export as many times as you like.**, and a second line under it reads **What you type goes to
this demo's server; other visitors don't see it.** The demo keeps up to your last 50 runs (and at most 5,000 in all),
takes at most 60 calculations, file or picture reads and exports and 300 live previews a minute from each visitor,
and refuses a picture over 12 million pixels.

![The "Quick answer" screen of the public demo, with its sample order](docs/screenshots/demo-quick-answer-en.png)

### What you get

- **A quick first screen.** Type one logo's stitches and colors, the order quantity, the heads you can run (1 to 24) and
  the due date; the answer gives the heads and people it takes, a yes or no for your heads with the hours to spare or
  short, the pieces a shift per head and the pieces a week on your heads.
- **The full planner, one tap away.** The *Calculate* tab (or *Open the full planner*, under the quick answer's *See how
  it's figured*) gives the rate, the time to finish, the people and heads, the materials to buy and the same order on 1
  head and up, to as many as 24. The stitch count and colors can be read from the logo's Tajima DST file, or estimated
  as a range from a JPEG or PNG picture of it.
- **Exports.** Each saved result downloads as a PDF report, an XLSX workbook with live formulas, a CSV, and a JSON
  hand-off file for a planning or costing app.
- **English and Spanish**, on the page and in the PDF, XLSX and CSV; lengths in yards and inches, or meters and cm.
- **Solo or team.** Solo use on your own computer needs no sign-in, and whoever opens the page is Admin; team use adds
  sign-in and four roles (Reader, Creator, PowerUser, Admin), of which PowerUser and Admin are the ones that see rates
  and costs.

### How it works

- **Every result shows its math.** *See the math* opens each result as a named formula, every group in parentheses, then
  the same formula with this run's numbers in it, so anyone can redo it by hand.
- **Every setting shows its source** (such as default, estimated, table or entered), and a result names the inputs
  that took a default and lists the settings it used.
- **Published methods, checked.** The calculations follow published embroidery practice and were checked against
  published studies and long floor experience. The in-app *Guide* explains each method with a worked example, and each
  worked example also runs as a test.
- **Defaults are a starting point**, not "the right" values: each shop tunes them under *Settings and lists*. Every rate
  and cost in this repository is a flat round placeholder.
- **Fair estimates.** The figures are fair, directionally correct estimates for planning and buying, not measurements.

### For developers

To run it on your computer, see *Install*, *Run* and *Test* below. Each output feeds **BOM usage** (material
quantities) or **capacity planning** (machine hours, pieces per week and the people the machines need). On the
*Calculate* tab only the stitch count, colors and quantity are needed; every other input there has a default. A DST
file is read by [pyembroidery](https://github.com/EmbroidePy/pyembroidery) and a picture by
[Pillow](https://python-pillow.org), both in memory, and neither file is kept; a DST file's records carry no thread
colors, so colors counts the blocks of stitches between its color stops. A head makes a piece no faster than the
machine sews it or the operator serves it, whichever is slower; the handling time and the heads one operator tends
are each shop's settings, and the operator model can be switched off. The formulas and a worked example for each
are in the app's Guide tab and in [SPEC.md](SPEC.md).

#### Install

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

#### Run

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

#### Solo and team modes

The app starts in **solo** mode: no sign-in, and whoever opens the page is Admin. So it listens on 127.0.0.1 only
(*Run*, above), and in solo mode the app itself refuses any request that does not come from this computer by a
loopback name (`127.0.0.1` or `localhost`). An Admin can switch to **team** mode on the *Accounts* tab, which adds
sign-in and the four roles:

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

#### Public demo

With `EMBROIDERY_DEMO=1` the app runs as a public demo: every visitor gets solo use as PowerUser with no sign-in, each
browser is its own anonymous visitor (a random id in an HttpOnly cookie, never shown on screen or in an export) and sees only its own saved
results and last inputs, settings and lists read only (a value can still be changed for one run), and the mode switch,
sign-in and accounts are refused. Every screen says **Public demo: nothing is kept. Run and export as many times as
you like.** and, under it, **What you type goes to this demo's server; other visitors don't see it.** With the
variable unset the app behaves as above. On a host such as Render's free web services, which
sleep after 15 idle minutes and wipe their disk on sleep, restart and redeploy, a visitor's runs are lost at any of
those.

The demo's limits keep one visitor from taking it down for everyone: the demo keeps up to your last 50 runs (and at
most 5,000 runs in all), takes at most 60 calculations, file or picture reads and exports and 300 live previews a
minute from each visitor, runs two file or picture reads and PDF or XLSX exports at a time (the others wait, unread),
and refuses a picture over 12 million pixels. Here as everywhere, a body sent without a length is held to the
same size limit as one that states it.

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

#### Test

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

#### Exports and the hand-off file

Each saved result exports as CSV, XLSX or PDF, each a copy of the saved result, and as a JSON hand-off file for
another app. The hand-off file carries quantities and minutes only, never a rate or a cost, whoever exports it
(`handoff()` in `backend/app/exports.py` writes none). With
the operator model on, it has a second work line, the operators' minutes for the pieces; a result saved before the
operator model says so in a flag ("Not recorded: operator time"), so a missing line reads as not recorded, not as
the model off. A result saved from Jan 1, 2027 adds the setup per order on lines of their own, "Set up", counted once
per order (driver "orders", source "estimated"): one for the machine and, with the operator model on, one for the
operators; a result saved before then recorded no setup and has none. Its fields follow the Calculator conventions note v1.3 (`docs/CONVENTIONS.md`), section 6; an example is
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

#### The shared thread math

`backend/app/threadmath.py` is a marked copy of the thread math (unit conversions, weight from tex, waste applied
once, the cone count rule) that the thread consumption calculator owns. It names the version it came from and runs
against the same known-answer tests (`backend/tests/test_threadmath.py`). Change it only when the owner's version
changes. Embroidery thread has its own list here, separate from sewing thread.

#### Credits

- Fonts: Archivo and Source Sans 3, SIL Open Font License 1.1 (the licence texts are beside the fonts, in
  `backend/app/fonts/`).
- Icons: Tabler Icons, MIT License. Phosphor Icons, MIT License, is installed as the fallback set for an icon Tabler
  lacks. Lucide (`@lucide/vue`), ISC License, draws the menu check marks and arrows and the notice icons that come with
  the page's component kit.

The page's footer reads "Made by Manuel Campos for the manufacturing industry" ("Hecho por Manuel Campos para la
industria manufacturera" in Spanish), and each PDF page's footer gives the same line beside its page number.

### Licence and author

MIT, see [LICENSE](LICENSE). Author: Manuel Campos, built with Claude Code.

## Español

**¿Llegamos a la fecha?** Esta calculadora responde eso primero, para el supervisor o el líder de línea que tiene
enfrente una orden de bordado: las cabezas y personas que toma tener la orden lista para su fecha de entrega, las
piezas que hace una cabeza por turno, y las horas de sobra o las que faltan. Detrás está el planeador completo, para
planeadores, ingenieros y personal de costos: hilo de aguja, hilo de bobina, entretela y cubridor a comprar, y tiempo
de máquina, por pieza y por orden. Está hecha para cualquier taller de bordado, y cada tarifa, tiempo y tolerancia en
*Configuración y listas* se puede cambiar para que coincida con su propio piso.

### Pruébela en línea

La demostración pública está en línea en https://embroidery-calculator.onrender.com.

En la primera visita de un navegador abre con una orden de muestra, con el diseño de un estudio textil publicado,
así que usted verá una respuesta antes de escribir nada; las visitas siguientes abren con los últimos datos de ese
navegador. Cada navegador ve sus propios cálculos y no los de otros. El servidor gratuito se duerme tras un rato sin
uso, y la primera apertura después tarda cerca de un minuto; su disco se borra, así que los cálculos se pierden cuando
se duerme, se reinicia o se vuelve a desplegar. La primera línea de la demostración dice **Demostración pública: no se
guarda nada. Calcule y exporte cuantas veces quiera.**, y una segunda línea debajo dice **Lo que escriba se envía al
servidor de esta demostración; otros visitantes no lo ven.** La demostración guarda hasta sus últimos 50 cálculos (y
como máximo 5,000 en total), acepta como máximo 60 cálculos, lecturas de archivo o imagen y exportaciones y 300 vistas
previas por minuto de cada visitante, y no acepta una imagen de más de 12 millones de píxeles.

![La pantalla "Respuesta rápida" de la demostración pública, con su orden de muestra](docs/screenshots/demo-quick-answer-es.png)

### Qué obtiene

- **Una primera pantalla rápida.** Escriba las puntadas y los colores de un logo, la cantidad de la orden, las cabezas
  que puede correr (1 a 24) y la fecha de entrega; la respuesta da las cabezas y personas que se necesitan, un sí o un
  no para sus cabezas con las horas de sobra o las que faltan, las piezas por turno por cabeza y las piezas por semana
  en sus cabezas.
- **El planeador completo, a un toque.** La pestaña *Calcular* (o *Abrir el planeador completo*, en *Ver cómo se
  calcula* de la respuesta rápida) da el ritmo, el tiempo para terminar, las personas y cabezas, los materiales a
  comprar y la misma orden en 1 cabeza y más, hasta 24 como máximo. Las puntadas y los colores se pueden leer del
  archivo Tajima DST del logo, o estimar como un rango desde una imagen JPEG o PNG del logo.
- **Exportaciones.** Cada resultado guardado se descarga como reporte PDF, libro XLSX con fórmulas vivas, CSV, y un
  archivo de entrega JSON para una aplicación de planeación o de costos.
- **Inglés y español**, en la página y en el PDF, el XLSX y el CSV; largos en yardas y pulgadas, o metros y cm.
- **Uso individual o en equipo.** El uso individual en su propia computadora no pide iniciar sesión, y quien abre la
  página es Administrador; el uso en equipo agrega inicio de sesión y cuatro roles (Lector, Creador, Usuario avanzado,
  Administrador), de los que el Usuario avanzado y el Administrador son los que ven tarifas y costos.

### Cómo funciona

- **Cada resultado muestra su cálculo.** *Ver el cálculo* abre cada resultado como una fórmula con nombre, cada grupo
  entre paréntesis, y luego la misma fórmula con los números de esta corrida, para que cualquiera la rehaga a mano.
- **Cada ajuste muestra su origen** (como inicial, estimado, tabla o capturado), y un resultado nombra los datos
  que tomaron un valor predeterminado y lista los ajustes que usó.
- **Métodos publicados, revisados.** Los cálculos siguen la práctica publicada del bordado y se revisaron contra
  estudios publicados y una larga experiencia en piso. La *Guía* dentro de la aplicación explica cada método con un
  ejemplo resuelto, y cada ejemplo resuelto también corre como prueba.
- **Los valores predeterminados son un punto de partida**, no "los valores correctos": cada taller los ajusta en
  *Configuración y listas*. Toda tarifa y todo costo en este repositorio es un número redondo de muestra.
- **Estimaciones razonables.** Las cifras son razonables y van en la dirección correcta para planear y comprar; no son
  mediciones.

### Para desarrolladores

La instalación, la ejecución y las pruebas, los modos individual y en equipo, las variables y los comandos de la
demostración pública, las exportaciones y el formato del archivo de entrega están en inglés, con sus comandos
exactos, en [For developers](#for-developers). En resumen: se necesitan Python 3.13 y Node 22; la aplicación abre en
http://127.0.0.1:8712 (y la página con recarga en vivo, para trabajar en ella, en el puerto 5712); lo guardado queda en
un solo archivo SQLite que no se sube al repositorio; y el archivo de entrega lleva cantidades y minutos, sin ninguna
tarifa ni ningún costo.

### Licencia y autor

MIT, vea [LICENSE](LICENSE). Autor: Manuel Campos, hecho con Claude Code.
