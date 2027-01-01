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

### S0 — A first visit
Given no saved inputs, when the page opens, then it shows a sample order already answered: 7,340 stitches, 1 color,
2,100 pieces on a 21-head machine, the design from a published textile study of embroidery on a 21-head machine,
with a made-up quantity and a made-up product. A note says so while the sample is untouched; after any change it says "The system is
configurable to be adapted to your custom requirements and shop conditions". The page names no study, author or
institution.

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
Reader's export carries no rate or cost. The JSON hand-off file carries quantities and minutes only, for anyone. Its
work lines are the machine's minutes for the pieces, the operators' minutes for the pieces (operator model on), and
from Jan 1 the setup per order on "Set up" lines of their own, counted once per order (driver "orders", source
"estimated"), for the machine and for the operators; a line's minutes are its count times its minutes per unit.

### S6 — Errors
- A missing required input (stitch count, colors, quantity) stops with a message that names it, never a 0.
- A backing cut bigger than the pre-cut sheet stops with a message.
- Thread waste outside 5 to 30% is warned, for each thread item and for the bobbin.
- Stitches per color that do not add up to the stitch count are warned, by row.

### S7 — The operator sets the pace (【M】 Dec 20)
Given the default settings, when a small logo (2,000 stitches, 3 colors) runs on a single head hooped on the
machine, then each head waits for its operator: 2.5 min of handling x 4 heads per operator = 10 min a piece, 48 a
head and 192 an operator in an 8 h shift, with 0.25 operators and 1 person needed, limited by the operator. Slowing the
head to 450 or 650 spm gives the same output; 6 heads per operator give 32 a head and the same 192 an operator.

### S8 — The floor's own face (【M】 Dec 20)
Given a job, when the answer shows, then it reads the way a supervisor plans a job: the rate first, as pieces an
hour then a shift, per head, per operator, then the whole job; then the time to finish (machine hours, shifts,
weeks); then the people and heads needed. The inputs follow the order a job arrives: the logo (stitches, colors),
the order (quantity, due date), the floor (machine, its speed, heads per operator). The PDF and the XLSX open in the
same order, with the logo and order details after the people and the math at the end. For the S7 small logo: 6 an
hour and 48 a shift per head, 24 and 192 per operator; the head waits 3.93 min a piece for its operator.

The app carries its own mark (【M】 Dec 22, "Everywhere"), one of a family of four, one per calculator, each in its own
color: an embroidery hoop seen at an angle with two cross-stitches and a needle, on a violet tile
(`frontend/public/logo.svg`, AC19). It shows beside the app's name in the app bar, above the sign-in fields and as the
browser tab's icon. The app's name always shows beside or near it, so screen readers skip the mark.

### S9 — A due date (【M】 Dec 20, "One and two")
Given the S7 small logo of 1,000 pieces due in 14 days, then the answer says it is 74.92 h short (92 machine hours
against 166.92, the 15 min setup included) and that 2 heads of this kind and 1 person would finish it by then. A due date of today or earlier
stops with a message that names it.

### S10 — A logo read from its DST file (【M】 Dec 20)
Given a Tajima DST file of a logo, when a Creator reads it on the job form, then the stitch count, the colors and the
trims fill from the file and each says "from file"; the file's name and size (width x height) show beside it. A number
typed over one of them says "typed over the file's N", with the file's own number, and the result follows the field.
The result, the PDF, the XLSX, the CSV and the hand-off file name the file, the inputs still read from it and the
ones typed over it, each with the file's own number (【M】 Dec 21: "Fix all three", the PDF mark among them). *Stop using* the file (with Undo) keeps
its numbers as typed values. A file that is not a DST design, is cut short, has no stitches, is over the size limit
or past the design limits stops with a message that says which, and leaves the fields as they were.

### S11 — Stitches estimated from a picture (【M】 Dec 20 and 21)
Given no design file, when a Creator reads a JPEG or PNG picture of a logo and types its width on the garment, then
the stitch count fills with the middle of an estimated range and the colors with the picture's color regions, each
marked "from the picture"; the range shows beside them, and a table lists each region with the type its stroke width
gave it, which the person can change (fill, satin, running line or left out). A number typed over either field is
marked "typed over the estimate's N". For the made-up three-shape picture of the known answers, 70 mm wide: 1,969
to 5,292 stitches, middle 3,631, 3 colors. The result, the PDF, the XLSX, the CSV and the hand-off file carry the
picture's name, size, range and marks. A file that is not a JPEG or PNG picture, is cut short, is too large or shows
nothing apart from its background stops with a message that says which, and leaves the fields as they were. 【C】 Dec
21, proposals: the region table shows each region's color, area, average stroke width and low to high stitches beside
its type; reading a picture stops using a design file read before it, and reading a design file stops using the
picture, each with Undo; the X beside the picture stops using it, with Undo, and keeps its numbers as typed values, as
with a design file. 【M】 Dec 21, after the first check on the owner's own logos: the size typed is the logo's, so a
margin around the artwork is trimmed and the trimmed size shows; a small change of size never more than doubles the
count; slivers of blended color along an edge are not counted as colors of their own.

### S12 — The quick answer (【M】 Dec 23)
Given any role, when the app opens, then it opens on the quick answer, before the Calculate tab: one floor question,
"Will we make the date?" ("¿Llegamos a la fecha?"), with the stitch count of one logo, its colors, the order quantity,
the heads the line leader can run ("Heads you can run (1 to 24)", "Cabezas que puede correr (1 a 24)") and the due
date (buttons for tomorrow, 3 days, 1, 2 and 4 weeks from today, or a date; a date field left blank or without a whole
day goes back to the pressed button's date, or one week). 【M】 Dec 23: the quick answer is open and generic, so it
picks nothing from a list (no product, fabric, thread or machine) and asks only what a line leader reads from the
order or already knows; to the agent's question whether the leader types the heads they can run so the screen can say
yes or no to the date, the owner said "Yes". The heads go to the backend as the Calculate tab's "Heads compared, up to"
(1 to 24, settled 13), so the heads table's last row is the run on exactly those heads; blank heads wait like the other
numbers, and zero, part heads or more than 24 are refused in the Calculate tab's words, naming this screen's field.
Every other input takes the Calculate tab's default from Settings and lists; the sample keeps its 21-head machine (one
head's pace) and made-up product, as on the Calculate tab, and its heads are that machine's own 21. No machine is named
in the answer; the machine the run takes is listed under "See how it's figured" with the other defaults. A new visitor
meets the sample due in one week, with the sample note: yes, with 21 heads the order is ready with 25.03 h to spare,
20.97 machine hours (the 15 min setup included, at the 75% average running speed, Jan 1) against the 46.00 to the
date, if it starts today at 46.0 machine hours a week; 10 heads of this kind and 3 people make the date; 38.6 pieces a
shift per head and 4,661.7 a week on the 21 heads. Due tomorrow, the answer says the 21 heads are 14.40 h short and
that 69 heads and 18 people, starting the order today at 46.0 machine
hours a week, would make it, or a later date. "See how it's figured" (closed at first) lists the settings used and the
Calculate tab's own steps for one head's pace, the heads compared, the rate per head and the due date, with this
order's numbers (the formulas of the listed machine's own heads left out), and ends with "Open the full planner", which
opens the Calculate tab with this order filled in, its heads in "Heads compared, up to" (with Undo when it replaces an
order of the person's own that was not saved, or, before the Calculate tab has opened, the person's last inputs, unless
they are the sample). A Reader sees the Calculate tab's reader note. The answer's figures are the Calculate tab's for
the same order: the screen sends the backend the same request the Calculate tab sends, and shows each figure as that
tab shows it. Two are plain arithmetic on the response, as the Calculate tab does not show them for the heads typed:
the hours to spare (or short) are the hours to the due date less the heads table's last-row hours, and the order makes
the date when they are not below zero, the backend's own test for the machine's own heads.

## Expectations

- 【M】 It estimates; it does not measure. mm per stitch is an effective average that moves with density, underlay,
  stitch length, fabric and stitch type; calibrate it against real cone usage.
- 【M】 Stabilizer margin, roll and sheet sizes and stabilizer waste ship as placeholders flagged on screen: no
  commercial source was found.
- 【M】 The roll form counts no labor or machine time for cutting backing pieces.
- Caps, sleeves and tubular items use smaller or special backing; the hoop-plus-margin rule may overstate them.
- The DST records carry no thread colors, only color-change stops (【C】 Dec 21, from the format; the thread lines some
  tools add to the header are not read): colors counts the blocks of stitches between stops, so a design that
  returns to a color counts that block again. The page and the guide say so.
- 【M】 Every rate and cost value is a flat round placeholder. Real rates are set by each user and never enter this
  repository.
- 【M】 A picture gives an estimate, not a digitized design: a range from published densities, editable and marked as an
  estimate (Dec 20). 【C】 Dec 21: the published fill densities differ almost three times (110 to 310 stitches per
  cm²), so the range is wide; an outline traced along pixel edges reads up to about 27% long on curves and slants
  (4 / π), which leans satin and line counts high; a JPEG is smoothed with a 3 x 3 median before it is measured, so
  a stroke under two pixels may be lost; the picture is taken as the logo's artwork, not a photo of a sewn garment.
  【C】 Dec 21, after the owner's private check of two real designs drawn as pictures: a picture shows no underlay, the
  stitches a digitizer lays under a satin column, so the published satin densities read low; the satin's high is
  raised to 90 a cm, an estimate, so both designs fell inside the range. Two designs are not a calibration: the range
  stays wide, and a narrow satin can still read high.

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
| Product or style | Everyday, optional | none: the result says the order names no product | What the numbers are for, up to 120 characters; never calculated with (【M】 Dec 22) |
| Product description | Everyday, optional | none | Up to 240 characters; never calculated with (【M】 Dec 22) |
| Stitch count per logo | Everyday | required | Read from the design file: the stitch records of a DST file are counted (*Reading a DST file*) |
| Design file (DST) | Everyday, optional | none | Fills stitch count, colors and trims, which stay editable (【M】 Dec 20); read in memory by the backend, the file itself not kept, its name, size and numbers saved with the result (【C】 Dec 21, *Reading a DST file*) |
| Logo picture (JPEG or PNG) | Everyday, optional | none | Fills stitch count (the middle of the range) and colors (the regions counted), which stay editable (【M】 Dec 20 and 21); read in memory by the backend, the picture itself not kept, its name, measurements, typed size and region types saved with the result (*Estimating from a picture*) |
| Logo width or height on the garment | Everyday, with a picture | none: the estimate waits for it | One side typed, the other from the picture's proportions (【M】 Dec 21) |
| Type of each picture region | Everyday, with a picture | by its stroke width | Fill, satin, running line or left out (【M】 Dec 21) |
| Stitches per color | Everyday | not given: one total | Needed only to count cones per color |
| Colors | Everyday | required | Design file |
| Trims | Everyday | 0 | Wilcom runtime settings |
| Logos per piece | Everyday | 1 | Default |
| Pieces per hoop | Everyday | 1 | Default. Gang hooping shares the hoop change and the color changes among the pieces in the hoop; every piece is still sewn and trimmed in full (audit Jan 1, 【M】 "Act"; color changes once per hoop 【C】 Jan 1) |
| Order quantity | Everyday | required | |
| Thread item (from the thread list) | Everyday | first item | |
| Hoop (from the hoop list) | Everyday | first hoop | The user's own hoop list |
| Backing layers | Everyday | 1 (1 to 3) | Madeira backing guide; Brother guidance |
| Topping | Everyday | off | Brother guidance (via EduTech Wiki) |
| Machine (heads, speed from the machine list) | Everyday | first machine | Default machine list (estimate), now with a 21-head Machine 4 for the sample; 1 to 24 heads per machine 【M】 Dec 17 |
| Heads compared, up to | Everyday, optional | the picked machine's heads | 1 to 24; only changes how far the heads table goes 【M】 Dec 17 |
| Bobbin type | Everyday | L | Default |
| Stitches one bobbin lasts | Everyday, optional | calculated from the bobbin length, its thread per stitch and waste | A typed value replaces the calculated one for bobbin change time and is marked as typed (settled list 12) |
| Needle thread tex (per thread item) | Configurator | 27 | Madeira Polyneon 40 data sheet |
| Needle thread waste (per thread item) | Configurator | 20% (warn outside 5 to 30%) | 【M】 Dec 14; per item 【M】 Dec 17 |
| Cone length (per thread item) | Configurator | 5,000 m | Madeira Polyneon 40 data sheet; per item 【M】 Dec 17 |
| Needle thread per stitch | Configurator | 6 mm (5 to 6) | Estimate; Madeira; Sign Warehouse |
| Bobbin thread per stitch | Configurator | 3 mm (2 to 3) | Estimate; Madeira; Sign Warehouse |
| Bobbin thread tex | Configurator | 27, its own field | 【M】 Dec 14 |
| Bobbin thread waste | Configurator | 20% (warn outside 5 to 30%) | 【M】 Dec 14 |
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
| Speed (per machine) | Configurator | 800 spm; 450 for an older machine; at most 2,000 | Estimate; the ceiling refuses a mistyped speed by name (【C】 Dec 20) |
| Average running speed | Configurator | 75% of the machine's set speed, estimated (1 to 100) | 【M】 Jan 1. A machine averages less than its set speed (starts, slow stitches, short stops); the one named reduction, applied once to the sewing. ASI's 7,500-stitch, 6-color job takes about 13 min at 800, speed variation, trims and color changes included (https://members.asicentral.com/news/how-to/may-2017/is-it-time-to-buy-a-multi-head-machine/, retrieved 2027-01-01); 75% meets it with the app's own 5 color changes, 6 trims assumed and one hoop change (13.78 min) |
| Setup per order | Configurator | 15 min, estimated | 【M】 Jan 1. Design load, threading, first sew-out, once per order; ASI, same article: the operator spends 15 minutes on setup |
| Color change, trim, hoop change | Configurator | 7 s, 5 s, 12 s | Estimate |
| Bobbin change, thread break, cone change (optional) | Configurator | 60 s each time a bobbin runs out; 90 s every 20,000 st; 105 s; all off | Estimate; bobbin interval 【M】 Dec 17. Counted on every head of the machine when on, and off by default since the running speed covers ordinary stops 【M】 Jan 1 |
| Heads per operator | Everyday, optional | the setting below (4) | How many heads one operator tends on this job; a staffing choice the planner changes per job 【M】 Dec 20 |
| Operator model | Configurator | on | The model 【M】 Dec 20; on by default 【C】 Dec 20, a proposal; off shows the machine alone |
| Operator handling per piece | Configurator | 2.5 min, estimated | Hooping, loading, unloading, trimming, checking, folding; an estimate each shop times on its own floor 【M】 Dec 20 |
| Heads per operator (the everyday default) | Configurator | 4 | 【M】 Dec 20 |
| Single heads hooped on | Configurator | machine (or frames) | 【C】 Dec 20, a proposal: a single head is hooped on the machine unless the shop uses spare frames; a multi-head machine is taken as hooped on spare frames |
| Machine hours per week (per machine) | Configurator | legal weekly maximum in Mexico for the plan year; a PowerUser can lower it | 【M】 Dec 16, shared with the cutting room and harness calculators |
| Due date | Everyday, optional | none | A date after today, up to 3,660 days ahead; left empty, no due-date answer 【M】 Dec 20 |
| Fill density, low and high | Configurator | 110 and 310 stitches per cm² (low at most high) | Holderby (promotional fill, 110); Blank Style (2,000 per in² = 310 per cm²); estimated |
| Satin density, low and high | Configurator | 44 and 90 stitches per cm of column | Low: Holderby (narrow satin, promotional). High: Holderby's premium wide satin is 60; raised to 90 (【C】 Dec 21, an estimate) for the underlay a digitizer adds under a satin, which a picture does not show: two real designs the owner checked privately held more than 60 a cm in their satin columns |
| Running line density, low and high | Configurator | 10 and 16 stitches per cm | Holderby (normal and fine running stitch); estimated |
| Widest running line | Configurator | 1 mm (narrower than the widest satin) | Estimate, no free source (【C】 Dec 21) |
| Widest satin column | Configurator | 10 mm | Wilcom, satin and tatami stitch types |
| Blend around each width limit | Configurator | 50% (0 to 80; the two bands may not overlap, which 80 meets with the default widths) | Estimate, no free source (【C】 Dec 21) |
| Shift length | Configurator | 8 h (0.5 to 24) | The rate per shift and the shifts for the order 【M】 Dec 20; the 8 h default is 【C】 Dec 20, from S7's 8 h shift |

### Formulas

No rounding inside a chain; only shown values are rounded. Waste is applied once. Lengths are computed in meters and
shown in yards and inches unless the metric switch is on (1 yd = 0.9144 m, 1 in = 25.4 mm, exact).

- Needle (m) = stitches x logos x mm per stitch / 1,000 x (1 + the thread item's waste); bobbin the same with bobbin
  mm per stitch and the bobbin thread waste.
- Grams = meters x tex / 1,000; pounds = grams / 453.59237.
- Cones per order = order needle meters / the thread item's cone length, rounded up, exact shown beside it; counted per color when
  stitches per color are given, each color needing at least one cone. With no stitches per color, the cones to buy (the
  tile, the cost on cones to buy, the hand-off file) are the larger of the rounded-up cones and the colors, labelled
  "at least one per color" 【M】 Jan 1.
- Bobbins per piece = bobbin meters / bobbin length; per order = per piece x quantity, exact and rounded up.
- Cut size = hoop + 2 x margin each way; backing pieces per garment = layers x logos / pieces per hoop.
- Pre-cut sheets per order = pieces per garment x quantity x (1 + waste); a cut bigger than the sheet stops.
- Roll: across = whole cut widths that fit the roll (both orientations tried, the better kept); roll length per
  piece = cut length / across; per order = that x pieces per garment x quantity x (1 + waste).
- One cycle is one hoop on every head. Stitches per cycle = stitches x pieces per hoop; average running speed = set
  speed x running speed % / 100. Cycle (min) = stitches per cycle / average running speed + ((colors - 1) x color
  change + trims x pieces per hoop x trim + hoop change) / 60, plus optional events; machine minutes per piece =
  cycle x logos / (heads x pieces per hoop). Optional events per cycle, when on, count every head: bobbin changes =
  stitches per cycle / stitches a bobbin lasts x heads; thread breaks = stitches per cycle x heads / stitches between
  breaks; cone changes = cones per logo x pieces per hoop x heads.
- Machine minutes per order = machine minutes per piece x quantity + setup per order.
- Operator model (【M】 Dec 20; on by default, 【C】 a proposal). With it on, the hoop change leaves the cycle of a single head hooped
  on the machine, because its hooping is in the handling time (no double counting); a machine hooped on spare frames
  keeps the hoop change as its frame change (【C】 a proposal). Then, per head:
  machine side = cycle x logos / pieces per hoop, plus the handling when the head is hooped on the machine (it stands
  still while it is handled; written as hooped on the machine = (larger of 0 and 2 − heads) x the setting's 1 or 0, so
  the XLSX follows it when Heads changes); operator side = handling x heads per operator; head minutes per piece = the larger of
  the two, and the result names which one limits; machine minutes per piece = head minutes per piece / heads.
  Operators on the machine = heads / heads per operator; people needed = that rounded up; pieces per operator hour =
  60 / head minutes per piece x heads per operator; operator hours per order = machine hours per order x operators.
- Capacity: pieces per machine hour = 60 / machine minutes per piece; pieces per week = that x machine hours per
  week. No blended pool of hours; the one reduction is a named setting on speed, the average running speed.
- Rate (【M】 Dec 20): pieces an hour per head = 60 / head minutes per piece (with the operator model off, cycle x
  logos / pieces per hoop); per operator = pieces per operator hour; whole job = pieces per machine hour. Each per
  shift = per hour x shift length. Shifts for the order = machine hours per order / shift length.
- Head waiting per piece = head minutes per piece − machine side (0 when the machine sets the pace).
- Due date (【M】 Dec 20): machine hours to the due date = days from today x machine hours per week / 7; hours to
  spare = those − machine hours per order (short when below 0). Heads to finish by then = head minutes per piece x
  quantity / (hours to the due date x 60 − setup per order), rounded up (a setup that does not fit before the date
  stops the run with a message, 【C】 Jan 1, the agent's), of the picked machine's kind, on as many machines as it takes
  (【C】 Dec 20); people = those heads / heads per operator, rounded up, with the operator model on.
- Heads compared: for 1 head up to the heads the person picks (1 to 24; left empty, the picked machine's own heads),
  machine minutes per piece = cycle x logos / (heads x pieces per hoop), with
  pieces per machine hour, pieces per week, machine hours for the order (setup included) and weeks for the order, using the picked
  machine's speed. With the operator model on, every row keeps the head minutes per piece (minutes per piece = head
  minutes / heads) and adds the operators those heads need (heads / heads per operator). Every row keeps the picked
  machine's hooping (on the machine or on frames), since the table compares heads of that machine's kind.

Only stitch count, colors and quantity are needed. Every other everyday input falls back to its default, and each
result names the inputs that used one (*Filled with defaults*), on screen and in every export.

### Reading a DST file

【M】 Dec 20: the logo's numbers come from its DST file instead of being typed, read with pyembroidery (MIT, pinned).
The rules below are 【C】 Dec 21, proposals for the owner's approval.

A Tajima DST file is a 512-byte header and 3-byte records. The backend checks the header (it opens with the `LA:`
label field), that an end record is there and that the file is at most 1,000,000 bytes (the request limit), then
reads it in memory; the read writes no file and no database row (`test_the_page_reads_a_file_and_nothing_is_kept`
counts both).

- Stitches = the stitch records (jumps and color stops not counted).
- Colors = the blocks of stitches between color stops; a stop with no stitches after it adds none.
- Trims = runs of three or more jumps after a stitch (pyembroidery's default). Trims count in machine time (trims x
  trim seconds), as typed trims do.
- Width and height = the extent of the stitches, in mm (the file's unit is 0.1 mm); shown and saved, read by no formula.
- A design of more than 1,000 color blocks or more than 10,000 mm across is refused, at the read and at the run.
- An input is "from file" while it holds the file's number (compared as a number); typed over, it is "typed over the
  file's N", N the file's own number; left empty, a default. The run compares the file's numbers with the inputs and computes from the inputs, so the same
  numbers typed give the same result (`test_a_run_says_which_logo_inputs_came_from_the_file`).

The file's stitches per color block show beside it and on the result, but do not fill the stitches per color rows:
a design that returns to a color would count a cone for each block (【C】 Dec 21, a proposal).

### Estimating from a picture

【M】 Dec 20: JPEG and PNG only; the result is a range, an estimate, editable and marked. 【M】 Dec 21: color regions the
person can correct (option 1 of the plan); the middle of the range fills the stitch count; one side of the size typed,
the other from the picture's proportions. 【M】 Dec 21, after the first check on the owner's logos: trim the margin,
no doubling from a small size change, no colors from blended edges. The reading rules below are 【C】 Dec 21,
proposals for the owner's approval.

The backend opens the bytes as JPEG or PNG only (Pillow, pinned), at most 8 MB and 40 million pixels, in memory; the
read writes no file and no database row (`test_the_page_reads_a_picture_and_nothing_is_kept`).

- The picture is measured at no more than 1,200 pixels on its longer side (shrunk by averaging). A JPEG is smoothed
  with a 3 x 3 median, which takes out the ring of off colors its compression leaves along edges.
- Background: a PNG's pixels at least half transparent; otherwise the most common color along the picture's edge.
- Regions: the picture is reduced to 32 colors; a color under 1% of the logo's pixels, or closer than 48 (RGB
  distance) to a larger kept color, joins its nearest kept color, or the background where that is nearer; past 12
  regions the smallest join their nearest neighbour.
- Slivers: a region under 1.5 pixels wide on average (2 x pixels / edges) is the blended edge a drawing program leaves
  between colors, not a color of its own. Smallest first, it joins the region it touches most (within one pixel), or
  is left out with the background when it touches no other region. A logo drawn only in such thin lines keeps them: a
  thin region touching no other region is left out only while a wider region remains.
- Artwork: the picture is trimmed to the bounding box of the regions left, so a margin is not part of the logo's size;
  the page shows the trimmed size in the picture's own pixels beside the picture's.
- Each region: its pixels, and its pixel edges (the sides a region pixel shares with any other pixel, the artwork's
  border included).

For the size typed, with every step rounded as the math view shows it:

- Millimetres per pixel = typed side (mm) / that side of the artwork, in pixels (6 decimals).
- Area (mm², 2 decimals) = pixels x (mm per pixel) x (mm per pixel); outline (mm, 2 decimals) = edges x mm per
  pixel; average stroke width (mm, 2 decimals) = (2 x area) / outline.
- Type: a stroke width up to the widest running line is a running line, up to the widest satin column a satin
  column, wider a fill; the person can pick another type, or leave the region out, and a type picked is counted
  whole.
- Blends: around each limit, a band from limit x (1 − blend / 100) to limit x (1 + blend / 100) (3 decimals; 0.5 to
  1.5 mm and 5 to 15 mm by default). A stroke inside a band is counted as both types: share of the wider type =
  (stroke − band start) / (band end − band start) (4 decimals); low = ((1 − share) x the narrower type's low) +
  (share x the wider type's low), each count worked out as below, and the high the same. With a blend of 0 the band
  is the limit itself and a region takes one type or the other. Without the band, a stroke just past 1 mm counts
  about five times its count just under it (`test_a_small_change_of_size_never_jumps_a_region_from_one_count_to_another`).
- A fill: low = (area / 100) x fill density low; high the same with the high density (stitches per cm²).
- A satin column or a running line, by its length, half its outline: low = ((outline / 2) / 10) x its density low;
  high the same with its high density (stitches per cm). Each region's low and high are rounded to whole stitches.
- Whole logo: low and high are the sums over the regions counted; middle = (low + high) / 2, rounded to a whole
  stitch; colors = the regions counted.
- An input is "from the picture" while it holds the estimate's number (stitches the middle, colors the regions
  counted); typed over, it is "typed over the estimate's N". The run works the estimate out again with its own
  settings and compares, and computes from the inputs, as with a design file. A job has one logo source: a design
  file and a picture together stop with a message.

### Outputs

- **The answer leads, in the floor's order (【M】 Dec 20):** the rate (pieces an hour, then a shift; per head, per
  operator, then the whole job), then the time to finish (machine hours, shifts, weeks, and the due date when there
  is one), then the people and heads needed, what limits the pace and how long a head waits; the materials to buy
  sit beside it. The slim bar a scrolled page keeps at the top holds the rate and the people needed. The time bar
  measures the order against the machine hours to the due date, and turns amber only for hours short of it; with no
  due date it measures against one week as a yardstick, with no warning color, and the words under it say which.
- **The working detail folds (【M】 Dec 21):** under the answer, the math, the heads compared, the full results table
  and the settings used start folded, each behind its own Show button, so the answer comes first; See the math opens
  the math. The inputs that took a default, the logo's file or picture and every warning always show. The exports are
  unchanged. 【C】 Settings used opens by itself when a setting was changed for this run only, so that flag is in view; a fold lasts while its result is shown, and each saved result opens folded.
- **Tables:** each row gives its value per piece, per order, or per period (an hour, a shift, a week or a cycle), in
  that column, with its unit.
- **XLSX:** every formula also stores its calculated value, so a previewer that does not calculate shows the numbers
  and sentences; a spreadsheet program recalculates on open.
- **The math:** every result is a named formula in plain words, every group in parentheses, followed by the same
  formula with this run's numbers. Each result is the calculation's own figure, shown at the decimals the answer and the
  tables use (D-sweep, below), so the math ends on the answer's number; a numbers line writes its values with as many
  more decimals as redoing it by hand needs. The backend builds it once (`backend/app/mathview.py`) for the screen, the
  PDF and the XLSX; `backend/tests/test_mathview.py` checks that every formula evaluates to the calculation's figure
  and that its numbers line, worked by hand, lands on the number shown.

- **BOM usage:** per thread item yards (meters), pounds, grams and cones (exact and rounded up); bobbins as yards,
  pounds and each; backing and topping as pre-cut sheets, or roll length and area in the roll form.
- **Capacity planning:** pieces per machine hour and per week, with machine minutes per piece and machine hours per
  order as the working detail, and a table comparing 1 head up to the picked number of heads for the same order
  (hours and weeks); the number is saved with the result, so the screen and every export show the same rows.
- **Cost:** thread cost per piece and per order, PowerUser and Admin only.
- Each result is saved add-only with its inputs, the settings version, one-run changes, who and when.
- **Exports:** CSV, XLSX, PDF and the JSON hand-off file, each a copy of a saved result. The PDF is a report in the
  screen's order (【M】 Dec 20): the cover with one line per answer (rate, time to finish, people and heads, logo and
  order, materials, cost for PowerUser and Admin), each linking to its section; each section stands alone with the
  question it answers, the conditions it used (defaults and estimates marked), the answer and a chart; the math
  behind every number follows the sections, and the full tables close it. The XLSX has the same sections, a sheet
  each, then a Math sheet with live formulas on named cells (code-style names such as `pieces_week`) that start from
  an Inputs sheet, then the result tables.
- **A result saved unnamed (【M】 Dec 22):** it is named "Order" and its number, and reads "Orden" and its number
  on the Spanish screen and in the Spanish exports, whichever language saved it; a typed name stays as typed, except
  one typed in exactly that form ("Order 5"), which reads as the default does.
- **What the numbers are for (【M】 Dec 22):** the answer, the PDF's cover under the result's name, the CSV header and
  the XLSX summary name the order's product or style and description; left blank, each says the order names no
  product. On the cover the line takes at most two lines, the second ending in an ellipsis; the result's name above it
  wraps the same way rather than running off the page (【M】 Dec 22), and the cover's gaps give up what the two add,
  so the fullest cover stays one page; the other places carry both whole. A named product also follows the result's name in each PDF section's footer (cut with an ellipsis to its
  half of the line) and atop each XLSX section sheet. The hand-off file is left as it is: its fields are versioned
  with the other calculators (`docs/CONVENTIONS.md`).

## Approaches considered

- **Calculate in the browser only.** Right when there is nothing to save and no roles; it cannot keep add-only results
  or hide costs from a Creator, so it does not fit here.
- **A local backend with one SQLite file (chosen).** 【M】 The calculators are the Local kind (conventions note v1.3,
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
| AC12 | Every formula in the math view evaluates to the number shown, and the XLSX formulas recalculate to it and store that value | `backend/tests/test_mathview.py`, `backend/tests/test_report.py` |
| AC13 | Capacity is the slower of machine and operator; the people needed, the operators per heads row and the operators' minutes come from the same calculation on the screen, the exports and the hand-off file | `backend/tests/test_operator.py`, `test_api.py::test_heads_per_operator_is_an_everyday_input_named_when_it_takes_its_default`, `test_report.py`, e2e `calculator.spec.ts` |
| AC14 | The answer, the PDF and the XLSX follow the floor's order (rate, time, people; per head, per operator, whole job; an hour, then a shift), and the inputs the order a job arrives | `backend/tests/test_report.py`, `frontend/tests/unit/answer-people.test.ts`, e2e `calculator.spec.ts` |
| AC15 | A due date says whether the order fits, with the hours to spare or short, and the heads and people that would finish it by then; a date of today or earlier stops with its name | `backend/tests/test_face.py`, `test_api.py::test_a_due_date_reaches_the_answer_the_tables_and_the_report`, the guide's third worked example |
| AC16 | A DST file fills stitches, colors and trims, marked "from file" on the form, the result, the PDF, the XLSX, the CSV and the hand-off file; a number typed over one is marked "typed over the file's N" in the same places; a bad, cut-short, empty or oversized file stops with its reason and changes no field; the read writes no file or database row; the file's size reads the same on the screen and in the exports (one rounding rule, tested on both sides) | `backend/tests/test_designfile.py`, `frontend/tests/unit/design-file.test.ts`, e2e `calculator.spec.ts` |
| AC17 | A JPEG or PNG picture and one side of the size give a stitch range whose middle fills the stitch count and whose regions fill the colors, marked "from the picture" on the form, the result, the PDF, the XLSX, the CSV and the hand-off file, and "typed over the estimate's N" when typed over; a region's type can be changed; a margin around the logo is not part of its size, a sliver of blended color is not a color, and no 1% change of size moves the count by 10% or more at the default blend; every step of the estimate is in the math view and lands on the shown number; a file that is not such a picture, is cut short, too large or blank stops with its reason; the read writes no file or database row | `backend/tests/test_picture.py`, `frontend/tests/unit/picture.test.ts`, e2e `calculator.spec.ts` |
| AC18 | The math, the heads compared, the results table and the settings used start folded on the job screen and on a saved result; each opens and closes with its own button, by mouse or keyboard, which says what it does, reports its state (`aria-expanded`) and names its section; the defaults taken and every warning stay in view, and Settings used opens by itself when a setting was changed for this run only and its heading counts the settings estimated until verified, in view while folded; See the math opens the math; no number and no export changes | `frontend/tests/unit/folds.test.ts`, e2e `calculator.spec.ts` |
| AC19 | 【M】 (Dec 22) The app shows its own mark, an embroidery hoop seen at an angle with two cross-stitches and a needle on a violet tile (`frontend/public/logo.svg`, with PNG copies for browsers and home screens that take no SVG icon): beside the app's name in the app bar, above the sign-in fields and as the browser tab's icon, served by the backend; no number and no export changes | e2e `shell.spec.ts` |
| AC20 | 【M】 (Dec 22) The answer, the PDF's cover, the CSV and the XLSX summary name the product the numbers are for (the optional product or style and description, trimmed, or a line saying the order names none), the cover's line and the result's name each at most two lines, and the fullest cover (six answers, every default, a due date, the name and the product at their limits) on one page, in English and Spanish; a named product also follows the result's name in each PDF section's footer, cut to its half of the line, and atop each XLSX section sheet; a line break in either stops the run with its name; a result saved unnamed reads "Order N", or "Orden N" in Spanish, on the screen, the saved results list and every export but the hand-off file; a product past its length stops the run with its name; the sample carries a made-up product; no number and no hand-off field changes | `backend/tests/test_report.py`, `frontend/tests/unit/embroidery.test.ts`, e2e `calculator.spec.ts` |
| AC21 | 【M】 (Dec 23, the sweep of Dec 22) A database an older version made (Dec 16, 17, 20 and 21 shapes) opens: its settings, every saved result on screen and every export, in both languages and units, with no crash; a value an older result did not record reads "not recorded" ("no registrado") or its part is left out with that line, and no figure is worked out again: 【M】 (Dec 23, D6) a result saved without a shift length (before Dec 20) shows "not recorded" ("no registrado") for its shift length and every per-shift figure on the page, in the math, the CSV, the XLSX and the PDF, its per-hour rates from its own stored numbers, and no line assumes a shift; a value it recorded under an older name (the Dec 16 shared thread waste and cone length) reads in today's place; a setting description key the store lacks is read from the seed file, never a value; lists a person edits are never added to; the app's own settings versions and an unnamed result store codes the page and reports read in their language; a warning names its field in words; the shipped list names read in Spanish on the Spanish page and reports, a typed name as typed, the hand-off file as stored; every time carries its UTC offset and the reports print it with its zone; every shown number rounds half up on the value read to 15 significant digits, and shows at the answer's decimals wherever it appears (a column named exact excepted), the math ending on the answer's number; the full tables follow one order (the result's rows by the report's sections, the heads compared, the settings used, the warnings); 【M】 (Dec 23, the owner's sweep and his "Please address all findings and fix as needed") the cycle's sewing time reads the same in the math view, the PDF split and the XLSX line, a part shown on its own keeping its own rounding while the other part takes the hundredth the split needs to add up to the cycle (35.77 + 2.46 = 38.23 min); a year shows without a thousands separator (2027) on the page and in every export; the Spanish page, guide and exports name the roles Lector, Creador, Usuario avanzado and Administrador; Spanish PDF, XLSX and CSV downloads are named `resultado-N`, the hand-off file keeps `result-N-handoff.json`; the Settings lists show each row's name and no row code, and a fault in a row's code names the row by its name; 【M】 (Dec 23, D5) no screen, response or export tags a setting as differing from today's default, and the Settings screen shows no default line under a setting (his "Yes", Dec 23); a store whose satin high density is still the 60 the app put there, untouched (every settings version holding it has the Dec 21 seed's entry: 60, estimated, "published high"), takes today's seed entry (90), and a blend ceiling of 90 becomes 80 unless the blend's value is above 80, once, in one settings version the app saves, and a value a person typed stays; 【M】 (Dec 23, the owner's footer feedback) the page's footer reads "Made by Manuel Campos for the manufacturing industry" ("Hecho por Manuel Campos para la industria manufacturera"), and each PDF page's footer gives the same line beside its page number, the font and icon credits kept in the README; (Dec 23, the Mac recheck) the result's tables, built while their sections are folded, show each column that sizes to its content whole once its section opens (the plan year reads 2027 at 1280 and 1500 px); no other calculated figure changes | `backend/tests/test_old_store.py`, `backend/tests/test_words.py`, `backend/tests/test_mathview.py`, `test_face.py::test_a_result_saved_before_the_rate_existed_gets_it_from_its_own_numbers`, `test_api.py::test_no_response_or_export_tags_a_setting_as_differing_from_the_default`, `test_api.py::test_a_person_named_like_the_app_with_a_note_typed_as_a_code_is_a_person_and_their_note_stays_private`, `frontend/tests/unit/embroidery.test.ts`, `frontend/tests/unit/formula.test.ts`, `frontend/tests/unit/words.test.ts`, `frontend/tests/unit/answer-people.test.ts`, `frontend/tests/unit/picture.test.ts`, `test_report.py::test_sewing_reads_the_same_in_the_split_and_in_the_math_and_the_parts_add_up`, `test_report.py::test_the_xlsx_split_recalculates_to_the_typed_report`, `test_words.py::test_a_part_shown_on_its_own_elsewhere_keeps_its_rounding_and_the_other_part_takes_the_gap`, `test_report.py::test_a_year_takes_no_thousands_separator_on_the_page_or_in_any_export`, `test_words.py::test_a_year_setting_is_written_without_a_thousands_separator`, `test_words.py::test_every_spanish_word_table_the_app_writes_from_names_the_roles_in_spanish`, `frontend/tests/unit/locales.test.ts` (name every role in Spanish), `test_report.py::test_downloads_are_named_in_the_exports_language_and_the_hand_off_keeps_its_name`, `test_api.py::test_a_fault_in_a_rows_code_names_the_row_by_its_name_not_the_code_column`, `frontend/tests/unit/field-names.test.ts` (a fault in a row's code), e2e `calculator.spec.ts` (the lists name each row and show no row code), `test_report.py::test_every_page_footer_carries_the_short_author_line_and_its_page_in_its_half`, `frontend/tests/unit/locales.test.ts` (the footer line), e2e `shell.spec.ts` (the language switch), e2e `calculator.spec.ts` (the result's tables show each sized column whole), `test_api.py::test_settings_carry_no_default_line_for_the_screen`, e2e `calculator.spec.ts` (the settings show no default line under a setting, in either language) |
| AC22 | 【M】 (Dec 23) The app opens on the quick answer for every role, the Calculate tab one press away; for any order (300 generated, small, large and at the edges, heads from 1 to 24 and refused ones, both languages, with and without one-run rights) the quick answer sends the request body the Calculate tab sends for the same order, the heads typed as its "Heads compared, up to", and "Open the full planner" fills the Calculate tab so that it sends that body too; the simple answer equals the planner's for the same order (the heads and people to make the date, the pieces a shift per head, the pieces a week and machine hours for the order on the heads typed, read from the planner's heads-table row for them, and the machine hours to the date), read from the response with the page's one rounding rule, and says yes exactly when that row's hours fit in the hours to the date (on the machine's own heads, the backend's own yes or no and hours to spare); no machine or other list is picked on the quick answer and none is named in its answer; blank heads wait, and zero, part heads and more than 24 are refused in the Calculate tab's words; the guide's quick answer example runs through the API and reads the same on the screen; at 360 px nothing is cut off or wider than the screen, every tap target is at least 44 px and no text is under 14 px, in English and Spanish; a Reader sees the reader note; no figure and no export changes | `frontend/tests/unit/simple.test.ts`, `backend/tests/test_guide.py::test_the_quick_answer_example_matches_the_calculator`, `test_the_heads_typed_on_the_quick_answer_are_the_heads_tables_last_row`, e2e `simple.spec.ts` |
| AC23 | 【M】 (Dec 23) With `EMBROIDERY_DEMO=1` the app is a public demo: it answers the names in `EMBROIDERY_ALLOWED_HOSTS` and the loopback names, and solo use from any address; each browser is its own anonymous PowerUser (a random id in an HttpOnly, SameSite=Lax cookie, always Secure on the demo, never on screen or in an export) whose saved results, exports and last inputs no other visitor lists or opens (another visitor's result answers 404) and whose first visit opens on the sample, the id never shown on screen or in an export (CSV, XLSX, PDF and JSON) and the cookie kept for the browser session; the mode switch, sign-in, sign-out and accounts answer 403 and the page shows no Accounts tab, and the demo is solo even when the store says team; saving settings or lists answers 403 and the Settings screen reads only, with no save and the line "On the public demo these settings read only: change any value for your own run, under Settings for this run only on the Calculate tab." ("En la demostración pública esta configuración es solo para leer: cambie cualquier valor para su propio cálculo, en Configuración solo para este cálculo de la pestaña Calcular."), while a one-run change works, stays marked and gives the figures the same run gives with the demo off; every screen shows "Public demo: nothing is kept. Run and export as many times as you like." ("Demostración pública: no se guarda nada. Calcule y exporte cuantas veces quiera.") and under it "What you type goes to this demo's server; other visitors don't see it." ("Lo que escriba se envía al servidor de esta demostración; otros visitantes no lo ven."), told by `/api/me`'s `demo`; the bar beside the tabs reads "Public demo visitor: you are PowerUser" ("Visitante de la demostración: usted es Usuario avanzado") in place of "Solo use: you are Admin"; the Saved results tab reads "On the public demo your saved results are kept for this visit only, until the demo's server sleeps or restarts; the demo keeps up to your last 50 runs, and nothing here edits one. Run again to make a new one." ("En la demostración pública sus resultados guardados duran solo esta visita, hasta que el servidor de la demostración se duerme o se reinicia; la demostración guarda hasta sus últimos 50 cálculos, y nada aquí edita uno. Vuelva a calcular para hacer uno nuevo.") and its Run by column "the public demo" ("la demostración pública"); a run a visitor made reads "Run on the public demo on …" ("Calculado en la demostración pública el …") under its name, and its CSV, XLSX and PDF read "the public demo" where they say "this computer", read with the demo on or off; 【M】 (Dec 25, "Audit first") the demo's limits: each visitor keeps up to their last 50 saved runs and the demo at most 5,000 runs and 5,000 visitors' last inputs, the oldest deleted first; a client makes at most 60 calculations, file or picture reads and exports a minute, and on a budget of its own 300 live previews a minute, past either 429 "Too many requests: the public demo takes 60 a minute from each visitor. Wait a minute and try again." ("Demasiadas solicitudes: la demostración pública acepta 60 por minuto de cada visitante. Espere un minuto y vuelva a intentarlo."), with 300 for a preview, counted by the last address in `X-Forwarded-For`; a new client while the table of clients is full gets 429 "The demo is busy; please try again in a minute." ("La demostración está ocupada; por favor, vuelva a intentarlo en un minuto."); a picture over 12 million pixels is refused (422, never shrunk), and two picture or design-file reads and PDF or XLSX exports run at a time, a third waiting for its place with its body not yet read and no worker thread held; every answer sends `Strict-Transport-Security`; with the variable unset the app behaves as on `main` and the tests that predate it pass unchanged | `backend/tests/test_demo.py`, `frontend/tests/unit/demo.test.ts`, `frontend/tests/unit/backend-address.test.ts` (the demo's own backend), e2e `demo.spec.ts`, `backend/tests/test_demo_limits.py` (the demo's limits) |
| AC11 | Outside the public demo (AC23), solo mode binds to 127.0.0.1 only, and answers only this computer; a request that came through a proxy (any `X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Host` or `Forwarded` header) is never this computer's (403); the demo's start command binds 0.0.0.0 behind the host's HTTPS proxy (README › *Public demo*) | README, `frontend/scripts/backend.js`, `backend/app/auth.py`, `test_solo_mode_answers_only_this_computer`, `test_a_request_through_a_proxy_is_never_this_computer_for_solo_mode` |

## Known-answer checks

Inputs: one logo of 10,000 stitches, 5 colors, 6 trims, 1,500 pieces, 1 piece per hoop, all thread defaults, hoop
5.5 x 5.5 in, 1 in margin, 1 layer on 10 x 12 in sheets, 5% stabilizer waste, 800 spm set at the 75% average running
speed (600), 15 min setup per order, 6 heads, no optional events (Jan 1: the figures at set speed with no setup are kept
in the rows marked so).

| Input | Expected | Tolerance | Source |
|---|---|---|---|
| Needle thread per piece | 72 m = 78.74 yd; 1.944 g; 0.004286 lb | exact to the shown digits | Spec v0.7 section 4, by hand |
| Needle thread per order | 108,000 m = 118,110.24 yd; 2,916 g; 6.4287 lb | exact to the shown digits | same |
| Cones | 0.0144 per piece; 21.6 exact, 22 by length; 5 colors with no per-color rows: at least 5, so 22 to buy | exact | same |
| Cones to buy, no per-color rows: 5,000 stitches, 5 colors, 10 pieces | 360 m = 0.072 cones by length, 1; 5 colors: 5 to buy, 50.00 on cones to buy | exact | by hand (audit Jan 1, `test_with_no_per_color_rows_the_cones_to_buy_and_their_cost_are_at_least_one_per_color`) |
| Thread cost (placeholder 10.00) | 0.144 per piece; 216.00 per order; 220.00 on 22 cones | exact | same |
| Bobbin thread per piece | 36 m = 39.37 yd; 0.972 g; 0.002143 lb | exact to the shown digits | same |
| Bobbins | L 0.30 per piece, 450 per order; M 0.18, 270 | exact | same |
| Cut size | 7.5 x 7.5 in = 56.25 in² (0.0363 m²) | exact to the shown digits | same |
| Pre-cut sheets | 1,575 | exact | same |
| Roll form | 2 across; 3.75 in per piece; 156.25 yd, 164.06 yd with waste; 1.64 rolls, 2 to buy | exact to the shown digits | same |
| Machine time | cycle 10,000 / 600 + 70 / 60 = 17.833 min; 2.972 min per piece; 250 x 17.833 = 4,458.3 min + 15 = 4,473.3 min = 74.56 h per order | exact to the shown digits | by hand from the defaults |
| Machine time at set speed, no setup | cycle 13.667 min; 2.278 min per piece; 3,417 min = 56.9 h per order | exact to the shown digits | Spec v0.7 section 4, by hand |
| Capacity | 20.2 pieces per machine hour (6 heads) | exact to the shown digits | by hand from the defaults |
| Bobbin cross-check | an L bobbin lasts 33,333 stitches | exact | same |
| Legal weekly hours by plan year | 2026 48, 2027 46, 2028 44, 2029 42, 2030 on 40 | exact | LFT reform, https://www.diputados.gob.mx/LeyesBiblio/ref/lft/LFT_ref52_01may26.pdf, retrieved 2026-12-16 |
| Pieces per week, plan year 2027 | 20.19 x 46 = 928.6 | exact to the shown digits | the two rows above |
| People, worked example (operator model on) | 6 heads / 4 per operator = 1.5 operators, 2 people; operator side 2.5 x 4 = 10 min against the machine's 17.833, so the machine limits and the rows above hold | exact | by hand from the defaults |
| Gang hooping, worked example at 2 pieces per hoop (operator model off) | 20,000 / 600 + (4 x 7 + 12 x 5 + 12) / 60 = 35 min a cycle; 35 / 12 = 2.917 min a piece; thread 72 m a piece | exact | by hand (audit Jan 1) |
| Optional events on, worked example | bobbins 10,000 / 33,333.3 x 6 = 1.8 changes x 60 s; breaks 10,000 x 6 / 20,000 = 3 x 90 s; 378 s a cycle | exact | by hand (【M】 Jan 1, every head) |
| Small logo on one head (operator model on): 2,000 stitches, 3 colors, 1,000 pieces, Machine 1 | cycle 3.333 + 14 / 60 = 3.567 min (no hoop change); machine side 3.567 + 2.5 = 6.067 min; operator side 2.5 x 4 = 10 min, the limit; 48 pieces a head and 192 an operator in 8 h; 10,000 + 15 = 10,015 machine minutes; 1,104 pieces per operator a week at 46 h | exact to the shown digits | by hand from the defaults |
| Same, set at 450 or 650 spm (337.5 or 487.5 average) | machine side 8.659 or 6.836 min, still under 10: the same 48 and 192 | exact to the shown digits | by hand |
| Same, 6 heads per operator | 2.5 x 6 = 15 min a head: 32 a head, 192 an operator in 8 h | exact | by hand |
| Same, rate (4 heads per operator) | 6 an hour and 48 a shift per head; 24 and 192 per operator; 20.86 shifts of 8 h for 1,000 pieces with the setup; the head waits 10 − 6.067 = 3.93 min a piece | exact to the shown digits | by hand |
| A DST file built by hand: 30 stitches 0.1 mm right, three jumps, a color stop, 20 stitches 0.1 mm down, the end | 50 stitches; 2 colors (blocks of 30 and 20); 1 trim; 3.2 x 2.0 mm = 0.13 x 0.08 in | exact | the DST record layout, by hand (`test_the_known_answer_built_by_hand_from_the_record_layout`) |
| A made-up picture of 200 x 100 pixels: a 100 x 60 block, a 10 x 80 bar, a 2 x 90 line, with a 10-pixel margin left and above; 70 mm wide | Artwork 140 x 90 pixels: 0.5 mm per pixel, 70 x 45 mm. Bands 0.5 to 1.5 mm and 5 to 15 mm. Block 6,000 pixels, 320 edges: 1,500 mm², 160 mm, stroke 18.75 mm, a fill, 15 cm² x 110 = 1,650 to x 310 = 4,650. Bar 800, 180: 200 mm², 90 mm, 4.44 mm, a satin, 4.5 cm x 44 = 198 to x 90 = 405. Line 180, 184: 45 mm², 92 mm, 0.98 mm, share of satin (0.98 − 0.5) / 1 = 0.48: 0.52 x 46 + 0.48 x 202.4 = 121.072, shown 121, to 0.52 x 73.6 + 0.48 x 414 = 236.992, shown 237. Whole logo 1,969 to 5,292, middle 3,630.5, shown 3,631; 3 colors | exact | by hand from the defaults (`test_the_known_answer_worked_by_hand_from_the_three_shapes`) |
| Same, the block counted as satin and the bar left out | block 8 cm x 44 = 352 to x 90 = 720; whole logo 473 to 957, middle 715; 2 colors | exact | by hand |
| Same, blend 0 | the line a running line, 4.6 cm x 10 = 46 to x 16 = 73.6, shown 74; whole logo 1,894 to 5,129, middle 3,511.5, shown 3,512 | exact | by hand |
| Same, due in 14 days | 14 / 7 x 46 = 92 machine hours; 92 − 166.92 = 74.92 h short; 10 x 1,000 / (92 x 60 − 15) = 1.82, so 2 heads; 2 / 4 = 0.5, so 1 person | exact to the shown digits | by hand |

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

### Sources for the picture estimate (retrieved 2026-12-21)

- Holderby, Estimating Stitches (fill per cm², satin and running stitch per cm, lettering): https://www.chholderby.com/tips-tricks-and-help/estimating-stitches/
  The page writes "/cm" for each density; its method counts square centimetres for each type, read here as cm² for a
  fill and cm of length for a satin column and a running stitch, which its satin lettering averages agree with.
- Blank Style, embroidery stitch estimator (2,000 stitches per solid square inch): https://www.blankstyle.com/embroidery-stitch-estimator.pdf
- Wilcom, satin and tatami stitch types (satin within 10 mm; tatami spacing 0.38 mm, length 4 mm): https://wilcom.com/resources/blog/mastering-basic-stitch-types-satin-stitch-and-tatami-stitch
- Wilcom, stitch count and scaling (stitch count is not exactly proportional to area): https://help.wilcom.com/portal/en/kb/wilcom-international/embroidery-web-api/faqs/articles/stitch-count-scaling

Retrieved 2027-01-01, for the average running speed and the setup per order:

- ASI, Is it time to buy a multi-head machine? (a 7,500-stitch, 6-color job at 800 spm, about 13 min sewing; 15 min setup): https://members.asicentral.com/news/how-to/may-2017/is-it-time-to-buy-a-multi-head-machine/

## Where data goes

Outside the public demo (below), nothing leaves the machine, as far as the backend's code paths (`backend/app/`) and the page's network calls
(`frontend/src/api.ts`, all to its own `/api`) show. Exports are files the user downloads. A DST file goes to the
app's own backend (`POST /api/design-file`, the one call the page makes with it), which reads it in memory; the file
itself is not kept, and a saved result keeps its name, size and numbers. A logo picture goes the same way to
`POST /api/picture`; its estimate is asked of `POST /api/picture/estimate`, whose call in `frontend/src/api.ts`
(`estimatePicture`) sends the numbers read, not the picture;
the picture itself is not kept, and a saved result keeps its name, measurements, typed size and region types.
The quick answer keeps its last order (three numbers, the due-date choice and the sample's product words) in this
browser's own storage on this computer, as the page keeps its language and units.
【M】 (Dec 23) On the public demo (`EMBROIDERY_DEMO=1`), what a visitor types and runs goes to the demo's server,
is kept only until that server sleeps or restarts, and is not shown to other visitors.

## Out of scope

- 【M】 Pricing and quoting beyond thread cost; labor cost (the operator model counts people and minutes, never a
  rate, 【M】 Dec 20) and the single-head vs multi-head suggestion;
  reading EMB files; personalized names.
- Any core-app connection beyond the JSON hand-off file.

## Stack and deployment

Follows Calculator conventions note v1.3. Its public copy is `docs/CONVENTIONS.md` (D4).

Delivery rung: 1 user space, no admin (Python and Node run as the user).
Licence: MIT (the owner's choice, 2026-12-17); see LICENSE.
Interface language: English and Spanish.
Platforms: Linux with Python 3.13 and Node 22, as run for this pull request; macOS not yet tried.
Web interface: the web starter from the owner's foundation repository (Vue 3, Vite, Tailwind, AG Grid Community),
with its visual standard.

Backend: FastAPI and one SQLite file through SQLAlchemy, with no SQLite-only features. Ports 8712 (backend) and 5712
(page). Solo mode (no sign-in, the one person is Admin) and team mode (sign-in, four roles). Defaults ship as a seed
file of placeholders, loaded into the settings store on first run; the store is never committed.

【M】 Shared thread math: the thread consumption calculator owns it; `backend/app/threadmath.py` is a marked copy,
written from that calculator's spec, run against the same known-answer tests. It is a copy, never an import.

【M】 Private check: the real rates and their known answers sit outside every repository, and are never copied here.

【M】 (Dec 23) Public demo: one free hosted web service per calculator, `EMBROIDERY_DEMO=1`, nothing kept past a sleep
or restart (*Where data goes*; AC23;
README › *Public demo* gives its variables and its build and start commands). With the variable unset the app runs on
the user's machine as above.

## Open questions

- [x] D1 — Thread catalog structure. 【M】 Dec 17: "Per thread item". Waste and cone length are fields of each
  thread item, as in the thread calculator; the bobbin keeps its own waste setting. The worked example is unchanged.
- [x] D2 — "Heads: 1 (1 to 12 compared)". 【M】 Dec 17: "Add the comparison". The result has a table of heads
  for the order: minutes per piece, pieces per hour and per week, machine hours and weeks for the order.
  【M】 Dec 17, on how far it goes: "if the user only want to see the comparison from 1 to 4, then just truncate to 4"
  and, for the default, "machine's own head count". Any role that runs a job picks it (1 to 24), because it only
  changes what is shown; left empty, the table stops at the picked machine's heads.
- [x] D3 — Bobbin cross-check threshold. 【M】 Dec 17: "Still no warning but make those two numbers to match". The
  bobbin change interval is no longer a setting: machine time counts a change each time a bobbin runs out (bobbin
  length / bobbin thread per stitch with waste), and the result shows that number for both. No warning.
- [x] D4 — The conventions note's copy in this public repository. 【M】 Dec 17: "Clean copy". `docs/CONVENTIONS.md`
  is the note word for word, except that the private check's place reads "a private place outside every repository"
  and the review the word list came from is not named; its byline matches the README's author line.

- [x] D5 — An older store keeps the seed values it was made with (a Dec 21 store: satin high density 60, today's
  seed 90; blend's ceiling 90, today's 80). Its settings now say "differs from today's default"; nothing changes the
  stored value. Whether to offer a "reset to today's default" button per setting is the owner's call. Nothing waits on
  it. 【M】 Dec 23: no reset button; the "differs from today's default" tag goes everywhere (a changed setting is just
  the user's setting, and tagging it implies the defaults are the right values), and a one-time upgrade moves a Dec 21
  store's satin high density of exactly 60 to today's seed entry and its blend ceiling of 90 to 80 (unless the
  blend's value is above 80), the one change to stored values he approved, for these two settings only.
  【M】 Dec 23, later, his "Yes": the Settings screen drops the "Default N" line under each setting too, for the
  same reason. Since Dec 23 this app departs from the line in `docs/CONVENTIONS.md` (the owner's conventions note) that each
  result lists every value that differs from the default, pending the owner's update of the master note.
- [x] D6 — A result saved before the shift length existed (before Dec 20) shows its per-shift figures at the seed
  file's 8 h, as `main` did, with a line on the page, the CSV, the XLSX and the PDF saying they assume an 8 h shift
  because the result did not record one (AC21). Whether to show "not recorded" in place of those per-shift figures
  instead is the owner's call. Nothing waits on it. 【M】 Dec 23: such a result shows "not recorded" for its shift
  length and every per-shift figure (rate per head, per operator and per job per shift, shifts for the order) on the
  page, in the math, the CSV, the XLSX and the PDF, in English and Spanish, and the "assume an 8 h shift" line goes.

## Approval

Waits on the owner's recorded approval. Changes after approval: 【M】 Dec 20, the operator model (handling time per
piece, heads per operator, capacity the slower of machine and operator, people needed); its multi-head and frames
rule is 【C】, a proposal. 【M】 Dec 20, the floor's own face (S8, AC14) and the due date (S9, AC15); the 8 h shift
default and the due-date heads spanning machines are 【C】, proposals. 【M】 Dec 20, reading the logo from its DST file
(S10, AC16); the reading rules and leaving the stitches per color rows unfilled are 【C】, proposals. 【M】 Dec 20 and
21, the stitch range estimated from a picture (S11, AC17); its reading rules, the widest running line and the 50%
blend are 【C】, proposals. 【M】 Dec 21, after the first check on the owner's logos: trim the margin, no doubling from a
small size change, no colors from blended edges (S11). 【M】 Dec 22, the app's own mark, shown "Everywhere", its drawing and
color approved by the owner (S8, AC19). 【M】 Dec 22, page 1 names the product the numbers are for (AC20), as the
thread calculator's reports do; its field limits and the sample's made-up product are 【C】, proposals. 【M】 Dec 23,
"Fix all, then sweep": the older-database and Spanish fixes (AC21), with the choices the harness calculator made in its
own fix (one rounding rule, one table order, codes for stored words, older databases read without a made-up figure).
【M】 Dec 23, the owner's sweep and his "Please address all findings and fix as needed": the sweep's fixes in AC21
(sewing time read one way, years without a separator, Spanish role words and download names, rows named by their
name), all inside that approval; the kept-part rule was settled by the agent under his rounding rule. 【M】 Dec 23, D5 and D6 (*Open questions*, AC21): "not recorded" for an older result's per-shift figures, the
"differs from today's default" tag removed, and the one-time picture seed upgrade; its once-only and first-value
guards are 【C】, the agent's.
【M】 Dec 23, the quick answer (S12, AC22), the pattern approved for all four calculators on the cutting room's mock:
"Looks perfect!!!"; its opening question: "Yes, go with these."; the first screen "Yes, for every role"; and "If it is
worth doing, let's do it right." Its inputs, the due-date buttons in days (the backend counts a due date in days from
today), the heads to make the date as the big number, the wording, the settings it lists, the order kept on this
computer and the Undo after "Open the full planner" are 【C】, the agent's proposals. 【M】 Dec 23, the heads the leader
can run: the owner's rule that the calculators are open and generic, with no list or pick of products, fabrics,
threads or machines on the quick screen, and his "Yes" to the leader typing the heads they can run so the screen can
say yes or no to the date (S12, AC22); the field's words, sending the heads as "Heads compared, up to", the sample's
21 heads, the pieces a week on the heads typed and the formulas left out of the steps are 【C】, the agent's.
【M】 Dec 23, the public demo (AC23; the owner's decisions of Dec 23, which carry no D number): four free demo
services, nothing kept, visitors run and export at will; settings for their own run only, no shared save; his demo
line; every visitor PowerUser; the quick answer first. The Spanish line in the app's usted form (he gave the Spanish
as an example), the bar's words, the Settings and Saved results lines, "the public demo" as the Run by name, the
visitor cookie lasting the browser session, its random id and the 403 refusals are 【C】, the agent's. 【M】 Dec 25,
the demo's second line (AC23), his "Add a short second line" to the plan that it say what a visitor types goes to the
demo's server; its words in English and in the app's usted Spanish are 【C】, the agent's. 【M】 Dec 25, the
security audit before the demo's deploy, his "Audit first" (2026-12-25): the demo's limits (AC23), so one visitor cannot
fill its disk, use up its memory or hold its CPU; a request through a proxy never counts as this computer's for
solo mode, everywhere; a body sent without a length is counted to the same limit, everywhere; each stitches-per-color
row holds its stitches and thread item only, and the last inputs keep what the run read, everywhere. The numbers (50
runs a visitor, 5,000 runs and 5,000 last inputs in all, 60 a minute, 300 previews a minute, 12 million pixels, two
reads or PDF/XLSX exports at a time) and the refusals' words are 【C】, the audit's and its review's.
