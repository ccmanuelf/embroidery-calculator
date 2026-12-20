## Who this guide is for

This guide is for the PowerUser and the Admin, the people who set the calculator up for everyone else. Every value a calculation uses can be changed: the lists of thread items, hoops, machines and bobbins, and every setting under Settings and lists. Creator and Reader see the same values, read only, and the cone price stays hidden from them.

The methods follow published embroidery practice and were checked against published studies. Every default is a starting point: change it to match your own machines, threads and shop.

## Start from the sample order

A first visit opens a sample order, based on a published textile study of embroidery on a 21-head machine, with the step-by-step guide on. The note under the answer says where the sample comes from. Change any value, or press Start my own order, and the order is yours: the note then says that the system adapts to your own requirements and shop conditions. Load the sample order brings it back, and Undo follows every clear for five seconds.

The guide line above the fields names the next field to fill. Turn it off with the Step-by-step guide switch; the page keeps your choice on this computer.

## Enter a job

Only three fields are needed: the stitch count of one logo, the colors and the order quantity. Every other field is optional. Leave it empty and the calculation uses its default: no trims, one logo per piece, one piece per hoop, one backing layer, and the first hoop, thread item, machine and bobbin on the lists. The result lists every field that took a default under Filled with defaults, with the value it took, so a default is never mistaken for a typed value.

The answer updates while you type, and nothing is saved until you press Save result. A saved result keeps your name, the time and the settings version it used. The tab remembers the last job you saved, so a repeat order starts from it.

To count cones per color, add one row per color with its stitches and thread item. You can paste rows copied from a spreadsheet: put the cursor in a row's first field and paste, and the rows fill from there. Enter in the last row adds a new one. Each color is rounded up to whole cones on its own, and the page warns when the rows do not add up to the stitch count or do not match the number of colors.

## Read the answer

The answer leads with pieces per week: how many pieces the picked machine embroiders in one week of machine hours. Under it, the order's weeks and machine hours are the working detail, and the bar fills with the share of one week the order takes. With the operator model on, a line under it gives the people the machine needs and what limits the pace (Operators and people, below). Capacity is stated in pieces; each reduction is one named setting, applied once, never a stack of percentages.

Materials to buy sits beside the answer: cones of needle thread, bobbins, and backing and topping as sheets or rolls. Each shows the whole number to buy first and the exact figure under it. PowerUser and Admin also see the thread cost.

See the math opens the math behind every number. Each result is a named formula with every group in parentheses, then the same formula with this run's numbers in it, so anyone can redo it by hand. Each formula uses the numbers of the line before it as they are shown.

The Heads compared table shows the same order on 1 head and up: minutes per piece, pieces per hour and per week, the machine hours and weeks the order takes, and the operators those heads need. It stops at the picked machine's own heads, so its last row is the result above; type a number from 1 to 24 in Heads compared, up to, to see more or fewer rows.

The bobbin cross-check shows how many stitches one bobbin lasts. When the bobbin change event is on, machine time counts one change each time a bobbin runs out, so both numbers are the same. If you know how long your bobbins last, type it in Stitches one bobbin lasts: machine time then uses your number, and the result marks it as typed. Warnings sit under the math, each naming its row.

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
=> Cycle (Machine 2, 6 heads), Per piece: 13.667 min
=> Machine minutes, Per order: 3,416.7 min
=> Pieces per week, Per piece: 1,211.7 pieces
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
=> Cycle (Machine 1, 1 head), Per piece: 2.733 min
=> Head minutes per piece (limited by the operator), Per piece: 10.000 min
=> Machine minutes, Per order: 10,000.0 min
=> Pieces per operator per week, Per piece: 1,104.0 pieces
```

## Every value you can change

The thread settings are needle thread per stitch, bobbin thread per stitch, the bobbin thread tex and its waste, the unit the bill of materials uses for bobbins, and the cone price. Each thread item on the list carries its own tex, waste and cone length.

The stabilizer settings are the supply form, sheet or roll, with the sheet size or the roll width and length, the cut margin around the hoop, the waste, the basis weight when you want grams, and the two-layer rule with its stitch threshold. Topping has the same settings of its own.

The machine time settings are the seconds for a color change, a trim and a hoop change, and three events you can switch on: a bobbin change each time a bobbin runs out, a thread break every so many stitches, and a cone change. Each machine on the list has its heads, from 1 to 24, and its speed in stitches a minute, up to 2,000.

The operator settings are the operator model, on or off; the handling time per piece; the heads one operator tends, the default for Heads per operator; and where a single head is hooped, on the machine or on spare frames. A multi-head machine is taken as hooped on spare frames while it sews, so it stops only for the hoop change. Another shop sets its own handling time and heads per operator here.

Capacity uses machine hours per week. Left empty, it is the legal weekly maximum for the plan year; a PowerUser can set a lower number, such as 40. The plan year is a setting too.

PowerUser and Admin can also change any setting for one run, under Settings for this run only. The saved settings stay as they are, and the result says which settings that run changed.

## Settings versions and change notes

Saving settings or lists writes a new version with your name, the time and an optional change note. Nothing is overwritten. The list of versions in Settings and lists shows who changed what and when, with each change note; the notes stay in that history and are not shown on the job screen.

A value that breaks a rule, such as machine hours per week above the legal maximum for the plan year, is refused with the field named. Each setting shows its default, its source and whether it is still an estimate.

## Saved results

Every saved result is kept as it was: it is never edited or deleted. The Saved results tab lists them with who ran each one, when, the settings version, the quantity and the stitch count. Pick a row to open it, with its answer, its math and its files.

A result keeps the settings and lists it was run with. Changing a setting later does not change an old result; run the job again to get a new one with today's settings.

## Exports and the hand-off file

Each saved result exports as PDF, XLSX or CSV, in English or Spanish, in the units the page shows. The PDF is a report. Its cover gives the four answers in one line each, Capacity, Cycle time, Materials and Cost, each linking to its section. Each section stands on its own, so it can be printed or sent by itself: the question it answers, the conditions it used (with the defaults and estimates marked), the answer, a chart and the math behind it. The full tables come last. The XLSX has the same sections, one sheet each, with live formulas on named cells; the Inputs sheet holds the values they start from, so changing one there recalculates every section, its sentences and its chart included. Cost rows appear only for PowerUser and Admin.

The hand-off file is a JSON file for another app, such as a planning or costing app. Pick BOM usage or Capacity planning as its purpose. It carries the order, the quantities in fixed units (pounds, cones, bobbins, sheets and machine minutes) and the settings version, and never a rate or a cost. The file format is documented in the repository's README.

## Units, language and display

The units switch shows lengths in yards and inches or in meters and centimeters. It changes only how numbers are shown; the calculation is the same either way. EN and ES change the language of the page, and the export language follows it unless you pick another.

Dark switches between light and dark, and Motion turns the page's small movements off or on.

## Accounts and roles

Solo use needs no sign-in: whoever opens the app is Admin. The app listens only on this computer in solo use.

An Admin can switch to team use in the Accounts tab. Then everyone signs in and has a role. Reader opens results. Creator also runs calculations. PowerUser also changes settings and lists and sees rates and costs. Admin also manages people and the mode.

Switching to team use creates the first Admin account when there is none. Passwords need at least 10 characters. After five wrong passwords, sign-in waits 15 minutes. Changing a person's role or switching them off signs them out. The last active Admin cannot be removed.
