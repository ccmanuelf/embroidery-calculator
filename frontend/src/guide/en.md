## Who this guide is for

This guide is for the PowerUser and the Admin, the people who set the calculator up for everyone else. Every value a calculation uses can be changed: the lists of thread items, hoops, machines and bobbins, and every setting under Settings and lists. Creator and Reader see the same values, read only, and the cone price stays hidden from them.

The methods follow published embroidery practice and were checked against published studies. Every default is a starting point: change it to match your own machines, threads and shop.

## Will we make the date?

The app opens on Quick answer. Type one logo's stitch count, its colors, the order quantity and the heads you can run, then press when the order is due or pick a date. Every other value comes from Settings and lists, as on the Calculate tab; one head's pace is the first listed machine's, or the sample's 21-head machine's.

The line under the big number says yes or no for your heads: the order's machine hours on them (the Calculate tab's Heads compared row) against the machine hours from today to the date. The big number is the heads, and the people, that would make the date; the tiles give pieces a shift per head and a week on your heads. See how it's figured shows the settings and each step; Open the full planner opens the Calculate tab with this order.

```simple-example
Stitch count per logo: 7340
Colors: 1
Order quantity (pieces): 2100
Heads you can run (1 to 24): 12
Machine (the sample's): Machine 4
When is it due?: In 1 week
=> Heads it takes to make the date: 8 heads of this kind and 2 people
=> Pieces a shift, per head: 48.0
=> Pieces a week, your heads: 3,312.0
=> The order takes, with 12 heads: 29.17 machine hours
=> Machine hours to the due date: 46.00 h
```

## Start from the sample order

On the Calculate tab too, a first visit opens a sample order, based on a published textile study of embroidery on a 21-head machine, with the step-by-step guide on. The note at the top of the answer says where the sample comes from. Change any value, or press Start my own order, and the order is yours: a note at the foot of the answer then says that the system adapts to your own requirements and shop conditions, under the numbers that may not match your shop yet. Load the sample order brings it back, and Undo follows every clear for five seconds.

The guide line above the fields names the next field to fill. Turn it off with the Step-by-step guide switch; the page keeps your choice on this computer.

## Enter a job

The fields follow the order a job reaches the floor. The logo comes first, from the design file: stitches, colors, trims, logos per piece and the thread. Then the order: how many pieces and, if there is one, the due date. Then the floor: the machine (its speed shows beside it, from the machine list), the heads one operator tends, and how the piece is hooped and backed.

Only three fields are needed: the stitch count of one logo, the colors and the order quantity. Every other field is optional. Leave it empty and the calculation uses its default: no trims, one logo per piece, one piece per hoop, one backing layer, and the first hoop, thread item, machine and bobbin on the lists. The result lists every field that took a default under Filled with defaults, with the value it took, so a default is never mistaken for a typed value.

The answer updates while you type, and nothing is saved until you press Save result. A saved result keeps your name, the time and the settings version it used. The tab remembers the last job you saved, so a repeat order starts from it.

To count cones per color, add one row per color with its stitches and thread item. You can paste rows copied from a spreadsheet: put the cursor in a row's first field and paste, and the rows fill from there. Enter in the last row adds a new one. Each color is rounded up to whole cones on its own, and the page warns when the rows do not add up to the stitch count or do not match the number of colors.

## Read a DST file

Read a DST file, in the logo's part of the job, fills the stitch count, colors and trims from a Tajima DST design file. Stitches are what the machine sews; jumps and color stops are not counted. Three or more jumps in a row after a stitch count as one trim (the file reader's default). The design's width and height show beside the file; no formula uses them.

A DST file's records carry no thread colors, only the stops where the machine changes color. Colors counts the blocks of stitches between stops, so a design that returns to a color it used counts that block again: check it against the run sheet.

A filled field says "from file"; change it and it says "typed over the file's 3", with the file's own number, and the result and the exports mark it the same way. The calculation follows what the field holds. The app reads the file in memory and does not keep the file; its name, size and numbers are saved with the result. The X beside the file stops using it and keeps its numbers as typed values.

## Estimate from a picture

With no design file, Estimate from a picture reads a JPEG or PNG picture of the logo. Type its width or height on the garment; the other side follows the logo's proportions. The background (transparent, or the color along the edge) is left out, and so is any margin around the logo: the size you type is the logo's, not the picture's. The rest is sorted into at most 12 color regions; a sliver of color too thin to sew, like the blended edge a drawing program leaves around a shape, joins the region it touches most. The app reads the picture on this computer and keeps its name and numbers, not the picture.

Each region's average stroke width is 2 × area ÷ outline: up to 1 mm a running line, up to 10 mm a satin column, wider a fill. Near each of those two limits the count blends from one type to the next, over a band of 50% of the limit on each side (0.5 to 1.5 mm, then 5 to 15 mm), so a small change of size never jumps a region from one count to the other. A fill is counted by its area, a satin column or line by its length (half its outline), each at a low and a high density, so the answer is a range (a satin's high is raised past the published figures for the underlay a picture does not show). Its middle fills the stitch count and the regions fill the colors, marked "from the picture". Change a region's type in the table, or type over either number. It is an estimate: an outline traced in pixels reads up to a quarter long on curves.

```picture-example
Logo width (mm): 70
Logo width in the picture (pixels): 140
Region 1: 6,000 pixels, 320 edges
Region 2: 800 pixels, 180 edges
Region 3: 180 pixels, 184 edges
=> Region 1: fill, 1,650 to 4,650
=> Region 2: satin, 198 to 405
=> Region 3: running line to satin, 48% satin, 121 to 237
=> Whole logo: 1,969 to 5,292, middle 3,631
```

## Read the answer

The answer reads the way a supervisor plans a job: the rate, then the time, then the people.

The rate leads: pieces an hour for one head, the big number, then a shift. The table under it gives the same two for one operator's heads together and for the whole job, every head of the machine. A shift is 8 hours unless a PowerUser changes Shift length. A result saved before Shift length existed says "not recorded" for its shift and every per-shift figure.

Time to finish gives the order's machine hours, its shifts and its weeks. With a due date, a line says whether the order fits, with the hours to spare or short, and the next line gives the heads and people that would finish it by then (Due date, below). The bar measures the order against the machine hours to the due date, and turns amber only for the hours short of it; with no due date it measures against one week, as a yardstick only. The words under the bar say which.

People and heads gives the people the machine needs, whole people, beside its heads, then what limits the pace and how long a head waits for its operator (Operators and people, below). Capacity is stated in pieces; each reduction is one named setting, applied once, never a stack of percentages.

Materials to buy sits beside the answer: cones of needle thread, bobbins, and backing and topping as sheets or rolls. Each shows the whole number to buy first and the exact figure under it. PowerUser and Admin also see the thread cost.

See the math opens the math behind every number. Each result is a named formula with every group in parentheses, then the same formula with this run's numbers in it, so anyone can redo it by hand. Each result shows at the decimals the answer uses, rounded half up, so the math ends on the answer's own number; a numbers line writes its values with as many more decimals as redoing it by hand needs.

Under the answer, the math, the full Results table, the heads compared and the Settings used start folded, so the answer comes first. The tables follow one order, the same in the PDF, the XLSX and the CSV: the Results rows (rate, time to finish, people, the logo's cycle, then the materials and cost), the heads compared, the settings used, then the warnings. The math opens with Show how this was calculated, or See the math; the others open with Show, and each closes with Hide. Settings used opens by itself when a setting was changed for this run only, and its heading says how many settings are estimated until verified, so that shows while it is folded. The inputs that took a default, the logo's file or picture, and every warning always show.

The Heads compared table shows the same order on 1 head and up: minutes per piece, pieces per hour and per week, the machine hours and weeks the order takes, and the operators those heads need. It stops at the picked machine's own heads, so its last row is the result above; type a number from 1 to 24 in Heads compared, up to, to see more or fewer rows.

The bobbin cross-check shows how many stitches one bobbin lasts. When the bobbin change event is on, machine time counts one change each time a bobbin runs out, so both numbers are the same. If you know how long your bobbins last, type it in Stitches one bobbin lasts: machine time then uses your number, and the result marks it as typed. Warnings come last, each naming the field it is about.

```example
Order quantity (pieces): 1500
Stitch count per logo: 10000
Colors: 5
Trims: 6
Logos per piece: 1
Pieces per hoop: 1
Backing layers: 1
Hoop: Hoop 1
Machine: Machine 2
Bobbin: Type L
=> Needle thread: Thread item 1 (Color 1, tex 27), length, Per piece: 78.74 yd
=> Cones to buy, Per order: 22 cones
=> Bobbin thread (Type L), bobbins to buy, Per order: 450 each
=> Backing, sheets to buy, Per order: 1575 pieces
=> Cycle (Machine 2, 6 heads), Per period: 13.67 min
=> Machine minutes, Per order: 3,416.7 min
=> Pieces per week, Per period: 1,211.7 pieces
```

## Operators and people

A head makes a piece no faster than the machine sews it or the operator serves it, whichever is slower. The operator spends the handling time on every piece: hooping, loading, unloading, trimming, checking and folding. One operator tends a number of heads, so each head gets a new piece every handling time × heads per operator; that is the operator side. The machine side is the cycle, plus the handling on a single head hooped on the machine, which stands still while it is handled. The slower side sets the pace, and the result says which one, beside the people the machine needs (whole people, with the exact share of one operator's time) and the pieces one operator makes a week.

Heads per operator is set for each job under Heads per operator; left empty it takes the setting. The handling time ships as an estimate: time it on your own floor and set it under Settings and lists, or switch the operator model off to see the machine alone. A head slowed down for the operator costs no output while the operator sets the pace. Every row of Heads compared keeps the picked machine's hooping.

A small logo on a single-head machine, with the default 2.5 minutes of handling and 4 heads per operator: the head sews in 2.7 minutes, but the operator serves it every 10.

```example
Order quantity (pieces): 1000
Stitch count per logo: 2000
Colors: 3
Machine: Machine 1
=> Cycle (Machine 1, 1 head), Per period: 2.73 min
=> Head minutes per piece (limited by the operator), Per piece: 10.000 min
=> Machine minutes, Per order: 10,000.0 min
=> Pieces per shift, per head, Per period: 48.0 pieces
=> Pieces per shift, per operator, Per period: 192.0 pieces
=> Head waiting per piece, Per piece: 4.77 min
=> Pieces per operator per week, Per period: 1,104.0 pieces
```

Here the head sews for 5.23 minutes, handling included, then waits 4.77 for its operator. With fewer heads on the machine than one operator tends, the operator is taken to tend the rest on other machines: one head at 4 heads per operator gets a quarter of an operator, and the result still shows one whole person.

## Time your own handling

The 2.5 minutes of handling are an estimate; your floor has its own number. Time it on a normal job, with the operators who usually run it. Start the watch when the operator picks up a garment and stop it when that garment is folded and off the machine: hooping, loading, unloading, trimming, checking and folding all count. Sewing time does not, and neither do breaks or waiting for work. Time enough pieces, across operators and shifts, that the average stops moving; drop a piece that went wrong and average the rest. Time each kind of garment on its own, since a cap handles differently from a shirt, and set the average under Settings and lists.

## Choose heads per operator

Start from how many heads one person tends on your floor today. Then read the answer. If each head waits for its operator, the operator sets the pace: fewer heads per operator cut the wait and raise each head's output, at the cost of more people. If heads do not wait, the machine sets the pace and the operator has time to spare: more heads per operator use that time. The operator's own output per shift stays the same while the operator is the limit, so the choice is people against heads.

## Due date

Type a due date and the app counts the days from today to it. At the machine hours per week capacity already uses, those days give the machine hours left: days ÷ 7 × hours per week. The order fits when its machine hours are no more than those; the answer gives the hours to spare, or how many are short. It also gives the heads of this machine's kind that would finish by then, head minutes per piece × quantity ÷ (hours left × 60), rounded up, and the people they need at your heads per operator. Those heads may sit on more than one machine.

The small logo again, due in 14 days: 92 machine hours against the 166.67 it takes.

```example
Order quantity (pieces): 1000
Stitch count per logo: 2000
Colors: 3
Machine: Machine 1
Due date (optional): in 14 days
=> Hours to spare (short when below 0), Per order: -74.67 h
=> Heads to finish by the due date, Per order: 2 heads
=> People to finish by the due date, Per order: 1 person
```

## Every value you can change

The thread settings are needle thread per stitch, bobbin thread per stitch, the bobbin thread tex and its waste, the unit the bill of materials uses for bobbins, and the cone price. Each thread item on the list carries its own tex, waste and cone length.

The stabilizer settings are the supply form, sheet or roll, with the sheet size or the roll width and length, the cut margin around the hoop, the waste, the basis weight when you want grams, and the two-layer rule with its stitch threshold. Topping has the same settings of its own.

The machine time settings are the seconds for a color change, a trim and a hoop change, and three events you can switch on: a bobbin change each time a bobbin runs out, a thread break every so many stitches, and a cone change. Each machine on the list has its heads, from 1 to 24, and its speed in stitches a minute, up to 2,000.

The operator settings are the operator model, on or off; the handling time per piece; the heads one operator tends, the default for Heads per operator; and where a single head is hooped, on the machine or on spare frames. A multi-head machine is taken as hooped on spare frames while it sews, so it stops only for the hoop change. Another shop sets its own handling time and heads per operator here.

Capacity uses machine hours per week. Left empty, it is the legal weekly maximum for the plan year; a PowerUser can set a lower number, such as 40. The plan year is a setting too, and so is the shift length the rate per shift and the shifts for the order use; capacity stays per week.

The picture settings are the low and high densities of a fill (stitches per cm²), a satin column and a running line (stitches per cm), the widest running line and satin column, and the blend around each width limit (0 for a hard step). A result lists them only when its logo came from a picture.

PowerUser and Admin can also change any setting for one run, under Settings for this run only. The saved settings stay as they are, and the result says which settings that run changed.

## Settings versions and change notes

Saving settings or lists writes a new version with your name, the time and an optional change note. Nothing is overwritten. The list of versions in Settings and lists shows who changed what and when, with each change note; the notes stay in that history and are not shown on the job screen.

A value that breaks a rule, such as machine hours per week above the legal maximum for the plan year, is refused with the field named. Each setting shows its source and whether it is still an estimate.

## Saved results

Every saved result is kept as it was: it is never edited or deleted. The Saved results tab lists them with who ran each one, when, the settings version, the quantity and the stitch count. Pick a row to open it, with its answer, its math and its files.

A result keeps the settings and lists it was run with. Changing a setting later does not change an old result; run the job again to get a new one with today's settings.

## Exports and the hand-off file

Each saved result exports as PDF, XLSX or CSV, in English or Spanish, in the units the page shows. The PDF is a report, in the same order as the answer on the screen. Its cover names the product the numbers are for: the **Product or style** and **Description** typed under The order, both optional. Left blank, the cover says the order names no product, and so do the answer, the CSV and the XLSX summary; a named product also follows the result's name in each section's footer and atop its sheet. The cover then gives one line for each answer, Rate, Time to finish, People and heads, Logo and order, Materials and Cost, each linking to its section. Each section stands on its own, so it can be printed or sent by itself: the question it answers, the conditions it used (with the defaults and estimates marked), the answer and a chart. The math behind every number follows the sections, and the full tables come last. The XLSX has the same sections, one sheet each, then a Math sheet with every formula live on named cells; the Inputs sheet holds the values they start from, so changing one there recalculates every section, its sentences and its chart included. Each formula also keeps its calculated value, so a quick-look preview that does not calculate still shows the numbers. Cost rows appear only for PowerUser and Admin.

The hand-off file is a JSON file for another app, such as a planning or costing app. Pick BOM usage or Capacity planning as its purpose. It carries the order, the quantities in fixed units (pounds, cones, bobbins, sheets and machine minutes) and the settings version, and never a rate or a cost. The file format is documented in the repository's README.

## Units, language and display

The units switch shows lengths in yards and inches or in meters and centimeters. It changes only how numbers are shown; the calculation is the same either way. EN and ES change the language of the page, and the export language follows it unless you pick another.

Dark switches between light and dark, and Motion turns the page's small movements off or on.

## Accounts and roles

Solo use needs no sign-in: whoever opens the app is Admin. The app listens only on this computer in solo use.

An Admin can switch to team use in the Accounts tab. Then everyone signs in and has a role. Reader opens results. Creator also runs calculations. PowerUser also changes settings and lists and sees rates and costs. Admin also manages people and the mode.

Switching to team use creates the first Admin account when there is none. Passwords need at least 10 characters. After five wrong passwords, sign-in waits 15 minutes. Changing a person's role or switching them off signs them out. The last active Admin cannot be removed.
