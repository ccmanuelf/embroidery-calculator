# SPEC — Embroidery calculator

**Status:** written from the owner's settled spec v0.7 (all its questions closed 2026-12-14 to 2026-12-16); this file
waits on the owner's recorded approval at test-and-merge.

Provenance: 【M】 the owner said it · 【C】 an agent's inference, removable while a draft. The marks stay when the SPEC
is published.

## Problem

【M】 An embroidery job needs realistic estimates of needle thread, bobbin thread, backing and topping and machine run
time, per piece and per order, for two purposes, and each output names the one it feeds:

- **BOM usage:** material quantities per piece and per order for the bill of materials.
- **Capacity planning (CRP):** the machine hours an order needs, set against the machines and hours available.

【M】 The aim, in the owner's words: *"not intended to be perfect, exact neither the whole truth but a very good
approach for realistic estimates as long as these are flexible to be configurable, starting by good default values."*

## Who it is for (enterprise | personal | didactic)

Enterprise and didactic. 【M】 Engineers, supervisors, leaders and shop floor staff enter a job and read the results;
higher-level staff with the PowerUser or Admin role own rates, costs and shop constants; a student can use it to see
how the numbers are built.

## Scenarios

### S1 — A Creator estimates a job
Given the default settings, when a Creator enters one logo of 10,000 stitches, 5 colors, 6 trims, 1,500 pieces,
hoop 5.5 x 5.5 in, Machine 2 (6 heads) and bobbin L, then the result shows the BOM and capacity rows of the worked
example (Known-answer checks), with no cost column, and the settings it used shown read-only beside it.

### S2 — A PowerUser costs the same job
Given a PowerUser, when the same job runs, then the result also shows thread cost: 0.144 per piece, 216.00 per order,
220.00 on the 22 cones to buy (at the 10.00 placeholder cone price).

### S3 — A PowerUser changes a setting
Given a PowerUser, when a setting is changed and saved, then a new settings version is kept with who, when and an
optional note; earlier results keep the version they used.

### S4 — A one-run change
Given a PowerUser, when a setting is changed for one run only, then the result marks it and the saved settings stay
as they were. A Creator can change only the everyday inputs.

### S5 — Exports and the hand-off file
Given a saved result, when it is exported as CSV, XLSX or PDF, then each is a copy of that saved result; a Creator's or
Reader's export carries no rate or cost. The JSON hand-off file carries quantities and minutes only, for anyone.

### S6 — Errors
- A missing required input (stitch count, colors, quantity, hoop) stops with a message that names it, never a 0.
- A backing cut bigger than the pre-cut sheet stops with a message.
- Waste outside 5 to 30% is warned.
- Stitches per color that do not add up to the stitch count are warned, by row.

## Expectations

- 【M】 It estimates; it does not measure. mm per stitch is an effective average that moves with density, underlay,
  stitch length, fabric and stitch type; calibrate it against real cone usage.
- 【M】 Stabilizer margin, roll and sheet sizes and stabilizer waste ship as placeholders flagged on screen: no
  commercial source was found.
- 【M】 The roll form counts no labor or machine time for cutting backing pieces.
- Caps, sleeves and tubular items use smaller or special backing; the hoop-plus-margin rule may overstate them.
- 【M】 Every rate and cost value is a flat round placeholder. Real rates are set by each user and never enter this
  repository.

## Goals

- Every output in *Outputs* below from the inputs in *Inputs*, every default editable, saved and shown on the result.
- 【M】 Roles: Creator and Reader never see a rate or a cost, in the screen or an export, and see the other settings
  read-only; PowerUser and Admin see and change both.
- Results are saved add-only and are never edited.

### Inputs and defaults

【M】 Two tiers: everyday inputs are entered per job; configurator settings are set once by PowerUser or Admin. Each
setting carries a source tag (default, entered, table, measured, mapped, derived, estimated); placeholders are tagged
estimated and flagged until verified. Lengths show in yards and inches by default, with a metric switch.

| Input | Tier | Default | Source |
|---|---|---|---|
| Stitch count per logo | Everyday | required | Read from the design file; a DST header carries it |
| Stitches per color | Everyday | not given: one total | Needed only to count cones per color |
| Colors | Everyday | required | Design file |
| Trims | Everyday | 0 | Wilcom runtime settings |
| Logos per piece | Everyday | 1 | Default |
| Pieces per hoop | Everyday | 1 | Default: gang hooping divides machine time |
| Order quantity | Everyday | required | |
| Thread item (from the thread list) | Everyday | first item | |
| Hoop (from the hoop list) | Everyday | required | The user's own hoop list |
| Backing layers | Everyday | 1 (1 to 3) | Madeira backing guide; Brother guidance |
| Topping | Everyday | off | Brother guidance (via EduTech Wiki) |
| Machine (heads, speed from the machine list) | Everyday | first machine | Default machine list (estimate) |
| Bobbin type | Everyday | L | Default |
| Needle thread tex (per thread item) | Configurator | 27 | Madeira Polyneon 40 data sheet |
| Needle thread per stitch | Configurator | 6 mm (5 to 6) | Estimate; Madeira; Sign Warehouse |
| Bobbin thread per stitch | Configurator | 3 mm (2 to 3) | Estimate; Madeira; Sign Warehouse |
| Bobbin thread tex | Configurator | 27, its own field | 【M】 Dec 14 |
| Thread waste | Configurator | 20% (warn outside 5 to 30%) | 【M】 Dec 14 |
| Cone length | Configurator | 5,000 m | Madeira Polyneon 40 data sheet |
| Cone price | Configurator (cost) | 10.00 placeholder | Placeholder |
| Bobbin lengths | Configurator | L 120 m, M 200 m | Estimate; Amann listing cross-check |
| Bobbin thread unit in the BOM | Configurator | pounds or each | Default |
| Rounding | Configurator | exact and rounded up, both shown | Default |
| Cut margin per side | Configurator | 1 in (0.75 to 2) | Hobby sources, unverified |
| Two-layer rule | Configurator | off, threshold 7,000 stitches | Madeira backing guide |
| Supply form | Configurator | pre-cut sheet (or roll) | 【M】 Dec 15 |
| Sheet size | Configurator | 10 x 12 in | Placeholder |
| Roll width x length | Configurator | 20 in x 100 yd | Placeholder |
| Basis weight | Configurator | blank (grams only when given) | 1 oz/yd² = 33.906 g/m² |
| Stabilizer waste | Configurator | 5% (0 to 20%) | Placeholder |
| Speed (per machine) | Configurator | 800 spm; 450 for an older machine | Estimate |
| Color change, trim, hoop change | Configurator | 7 s, 5 s, 12 s | Estimate |
| Bobbin change, thread break, cone change (optional) | Configurator | 60 s every 30,000 st; 90 s every 20,000 st; 105 s | Estimate |
| Machine hours per week (per machine) | Configurator | legal weekly maximum in Mexico for the plan year; a PowerUser can lower it | 【M】 Dec 16, shared with the cutting room and harness calculators |

### Formulas

No rounding inside a chain; only shown values are rounded. Waste is applied once. Lengths are computed in meters and
shown in yards and inches unless the metric switch is on (1 yd = 0.9144 m, 1 in = 25.4 mm, exact).

- Needle (m) = stitches x logos x mm per stitch / 1,000 x (1 + waste); bobbin the same with bobbin mm per stitch.
- Grams = meters x tex / 1,000; pounds = grams / 453.59237.
- Cones per order = order needle meters / cone length, rounded up, exact shown beside it; counted per color when
  stitches per color are given, each color needing at least one cone.
- Bobbins per piece = bobbin meters / bobbin length; per order = per piece x quantity, exact and rounded up.
- Cut size = hoop + 2 x margin each way; backing pieces per garment = layers x logos / pieces per hoop.
- Pre-cut sheets per order = pieces per garment x quantity x (1 + waste); a cut bigger than the sheet stops.
- Roll: across = whole cut widths that fit the roll (both orientations tried, the better kept); roll length per
  piece = cut length / across; per order = that x pieces per garment x quantity x (1 + waste).
- Cycle (min) = stitches / speed + ((colors - 1) x color change + trims x trim + hoop change) / 60, plus optional
  events; machine minutes per piece = cycle x logos / (heads x pieces per hoop).
- Capacity: pieces per machine hour = 60 / machine minutes per piece; pieces per week = that x machine hours per
  week. No blended pool of hours; any reduction would be one named setting, and there is none.

### Outputs

- **BOM usage:** per thread item yards (meters), pounds, grams and cones (exact and rounded up); bobbins as yards,
  pounds and each; backing and topping as pre-cut sheets, or roll length and area in the roll form.
- **Capacity planning:** pieces per machine hour and per week, with machine minutes per piece and machine hours per
  order as the working detail.
- **Cost:** thread cost per piece and per order, PowerUser and Admin only.
- Each result is saved add-only with its inputs, the settings version, one-run changes, who and when.
- **Exports:** CSV, XLSX, PDF and the JSON hand-off file, each a copy of a saved result.

## Approaches considered

- **Calculate in the browser only.** Right when there is nothing to save and no roles; it cannot keep add-only results
  or hide costs from a Creator, so it does not fit here.
- **A local backend with one SQLite file (chosen).** 【M】 The calculators are the Local kind (conventions note v1.1,
  section 4): the backend computes, saves and exports, so the screen and every export come from one calculation.
- **One shared backend for all four calculators.** Right once the calculators connect to a core app; 【M】 held until
  each app is defined (conventions note, section 1).

## Acceptance criteria

| ID | Criterion (observable) | Verified by |
|---|---|---|
| AC1 | The worked example is reproduced to the shown digits | `backend/tests/test_calc.py`, Known-answer checks |
| AC2 | The shared thread math gives the thread calculator's known answers | `backend/tests/test_threadmath.py` |
| AC3 | A missing required input stops with its name, never a 0 | `test_calc.py`, `test_api.py`, e2e `calculator.spec.ts` |
| AC4 | Creator and Reader see no rate or cost in the screen, the API or any export, and cannot change a setting | `test_api.py` role tests |
| AC5 | PowerUser and Admin see and change settings; each save is a new version with who and when | `test_api.py`, e2e settings test |
| AC6 | A saved result is never edited; a rerun is a new result | `test_api.py` |
| AC7 | The page tables, CSV, XLSX and PDF show the same rows as the saved result (one calculation) | `test_api.py::test_every_export_is_a_copy_of_the_saved_result`, e2e export test |
| AC8 | The hand-off file carries no rate or cost, whoever exports it | `test_api.py`, `examples/handoff-example.json` |
| AC9 | Every page call reaches a backend route, and every route has a caller | `backend/tests/test_no_orphans.py` |
| AC10 | The User Guide's worked examples run through the API and match | `backend/tests/test_guide.py` |
| AC11 | Solo mode binds to 127.0.0.1 only, and answers only this computer | README, `frontend/scripts/backend.js`, `backend/app/auth.py`, `test_solo_mode_answers_only_this_computer` |

## Known-answer checks

Inputs: one logo of 10,000 stitches, 5 colors, 6 trims, 1,500 pieces, 1 piece per hoop, all thread defaults, hoop
5.5 x 5.5 in, 1 in margin, 1 layer on 10 x 12 in sheets, 5% stabilizer waste, 800 spm, 6 heads, no optional events.

| Input | Expected | Tolerance | Source |
|---|---|---|---|
| Needle thread per piece | 72 m = 78.74 yd; 1.944 g; 0.004286 lb | exact to the shown digits | Spec v0.7 section 4, by hand |
| Needle thread per order | 108,000 m = 118,110.24 yd; 2,916 g; 6.4287 lb | exact to the shown digits | same |
| Cones | 0.0144 per piece; 21.6 exact, 22 to buy | exact | same |
| Thread cost (placeholder 10.00) | 0.144 per piece; 216.00 per order; 220.00 on 22 cones | exact | same |
| Bobbin thread per piece | 36 m = 39.37 yd; 0.972 g; 0.002143 lb | exact to the shown digits | same |
| Bobbins | L 0.30 per piece, 450 per order; M 0.18, 270 | exact | same |
| Cut size | 7.5 x 7.5 in = 56.25 in² (0.0363 m²) | exact to the shown digits | same |
| Pre-cut sheets | 1,575 | exact | same |
| Roll form | 2 across; 3.75 in per piece; 156.25 yd, 164.06 yd with waste; 1.64 rolls, 2 to buy | exact to the shown digits | same |
| Machine time | cycle 13.667 min; 2.278 min per piece; 3,417 min = 56.9 h per order | exact to the shown digits | same |
| Capacity | 26.3 pieces per machine hour (6 heads) | exact to the shown digits | same |
| Bobbin cross-check | an L bobbin lasts 33,333 stitches | exact | same |
| Legal weekly hours by plan year | 2026 48, 2027 46, 2028 44, 2029 42, 2030 on 40 | exact | LFT reform, https://www.diputados.gob.mx/LeyesBiblio/ref/lft/LFT_ref52_01may26.pdf, retrieved 2026-12-16 |
| Pieces per week, plan year 2027 | 26.34 x 46 = 1,211.7 | exact to the shown digits | the two rows above |

## Sources (retrieved 2026-12-14)

The source column above names these. "Estimate" marks a starting value chosen by the author for realistic
estimates; every default can be changed in the settings.

- Madeira, Bobbins and underthreads: https://www.madeira.co.uk/bobbins-underthreads/
- Madeira, Polyneon 40 data sheet: https://www.madeira.com/fileadmin/user_upload/Downloads/Data_Sheets/Data_Sheet_POLYNEON_40__EN.pdf
- Madeira USA, bobbins guide: https://www.madeirausa.com/machineembroideryguide/bobbins/default.aspx
- Madeira backing guide (hosted copy): https://makerspaces.northeastern.edu/wp-content/uploads/2024/01/Backing-Guide-1.pdf
- Sign Warehouse, thread per design: https://signwarehouse.com/blogs/content/how-much-thread-does-an-embroidery-design-use
- Sign Warehouse, Amann L bobbin: https://signwarehouse.com/products/amann-bobbins-surestitch-magnetic-l-135-yds
- Sign Warehouse, Amann M bobbin: https://signwarehouse.com/products/amann-bobbins-sure-stitch-ultra-m-220-yds
- Wilcom, thread usage estimates: https://docs.wilcom.com/embroiderystudio/28/en/OnlineHelp/Basics/threads/threads-5.htm
- Wilcom, machine runtime settings: https://docs.wilcom.com/embroiderystudio/e4/en/MainHelp/Setup/hardware/Configure_machine_runtime_settings.htm
- EduTech Wiki (Brother guidance), hooping and stabilizing: https://edutechwiki.unige.ch/en/Hooping_and_stabilizing_in_computerized_embroidery
- SWPEA, stabilizer to cut for a hoop: https://swpea.com/blogs/machine-embroidery-blogs/how-much-stabiliser-do-i-need-to-cut-for-my-hoop
- Anita Goodesign, hooping fabric: https://anitagoodesign.com/blogs/knowledge/hooping-fabric-for-machine-embroidery

## Where data goes

Nothing leaves the machine, as far as the backend's code paths (`backend/app/`) and the page's network calls
(`frontend/src/api.ts`, all to its own `/api`) show. Exports are files the user downloads.

## Out of scope

- 【M】 Pricing and quoting beyond thread cost; labor models and the single-head vs multi-head suggestion;
  reading EMB files; personalized names; stitch-count estimation from an image.
- Any core-app connection beyond the JSON hand-off file.

## Stack and deployment

Follows Calculator conventions note v1.1. Its word-for-word copy, `docs/CONVENTIONS.md`, waits on D4.

Delivery rung: 1 user space, no admin (Python and Node run as the user).
Licence: AGPL-3.0 or MIT by what the app is; the owner's call before the first release.
Interface language: English and Spanish.
Platforms: Linux with Python 3.13 and Node 22, as run for this pull request; macOS not yet tried.
Web interface: the personal-project web starter (Vue 3, Vite, Tailwind, AG Grid Community), with its visual standard.

Backend: FastAPI and one SQLite file through SQLAlchemy, with no SQLite-only features. Ports 8712 (backend) and 5712
(page). Solo mode (no sign-in, the one person is Admin) and team mode (sign-in, four roles). Defaults ship as a seed
file of placeholders, loaded into the settings store on first run; the store is never committed.

【M】 Shared thread math: the thread consumption calculator owns it; `backend/app/threadmath.py` is a marked copy,
written from that calculator's spec, run against the same known-answer tests. It is a copy, never an import.

【M】 Private check: the real rates and their known answers sit outside every repository, and are never copied here.

## Open questions

- [ ] D1 — Thread catalog structure. Spec v0.7 keeps waste and cone length as global settings and tex per thread item;
  the conventions note says both catalogs share one structure, and the thread calculator keeps waste per item. ·
  options: A) keep this SPEC's structure (as built) B) move waste and cone length to each thread item, as the thread
  calculator does · recommended: B, so one structure serves both catalogs · waits on it: the catalog fields, not the
  worked example (it uses one item).
- [ ] D2 — "Heads: 1 (1 to 12 compared)". Heads come from the picked machine; there is no side-by-side view of 1 to
  12 heads. · options: A) as built, heads by machine B) add a table of capacity for 1 to 12 heads · recommended: A,
  since the single-head vs multi-head suggestion is out of scope · waits on it: nothing else.
- [ ] D3 — Bobbin cross-check threshold. The result shows how long a bobbin lasts beside the bobbin change setting,
  with no verdict, because the SPEC names no threshold for "far apart". · options: A) show both, no verdict (as built)
  B) warn when they differ by more than a set percentage, as a setting · recommended: B with the owner's percentage ·
  waits on it: the warning only.
- [ ] D4 — The conventions note's copy in this public repository. The note names where the private check is kept
  (the service and the account) and an unpublished review the word list came from. · options: A) change the master
  to "a private place outside every repository" and drop the review's name, then add the copy B) publish the copy as
  it stands C) keep no copy and name the note only · recommended: A · waits on it: `docs/CONVENTIONS.md` only.

## Approval

Waits on the owner's recorded approval. Changes after approval: —
