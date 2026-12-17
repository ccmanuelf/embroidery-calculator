## Calculate a job

The Calculate tab turns one embroidery order into thread, bobbin, backing and machine time. Type the stitch count of one logo, its colors and trims, how many logos go on a piece, how many pieces fit in one hoop and the order quantity. Pick the hoop, the backing layers, the needle thread item, the machine and the bobbin from the lists. Tick Topping when the design needs a topping film.

Calculate and save stores the result with your name, the time and the settings version it used, and the page shows it on the right. The tab remembers the last job you ran, so a repeat order starts from it. If a value is missing or out of range, the page names the field and nothing is saved.

To count cones per color, add one row per color with its stitches and thread item. Each row is rounded up to whole cones on its own. The page warns when the rows do not add up to the stitch count or do not match the number of colors.

## Read a result

A result has two parts. BOM usage gives needle thread as length, pounds and grams, then cones: the exact figure and the whole cones to buy. Bobbin thread comes the same way, in bobbins. Backing and topping give the cut size, then sheets or roll length, both exact and to buy.

Capacity planning gives the cycle of one hoop: sewing time at the machine's speed plus color changes, trims and the hoop change. Machine minutes per piece divide the cycle by the heads and the pieces per hoop. Pieces per week use the machine hours per week setting; when it is empty, the legal weekly maximum for the plan year applies. The Heads compared table under the results shows the same order on 1 head and up: minutes per piece, pieces per hour and per week, and the machine hours and weeks the order takes. It stops at the picked machine's own heads, so its last row is the result above; to see more or fewer rows, type a number from 1 to 24 in Heads compared, up to.

The bobbin cross-check shows how many stitches one bobbin lasts. When the bobbin change event is on, machine time counts one change each time a bobbin runs out, so both numbers are the same. Warnings sit under the tables, each naming its row.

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

The same order on a single-head machine keeps the cycle and needs six times the machine minutes.

```example
Order quantity (pieces): 1500
Stitch count per logo: 10000
Colors: 5
Trims: 6
Logos per piece: 1
Pieces per hoop: 1
Backing layers: 1
Hoop: Hoop 1
Machine: Machine 1
Bobbin: Type L
=> Cycle (Machine 1, 1 head), Per piece: 13.667 min
=> Machine minutes, Per order: 20,500.0 min
=> Pieces per machine hour, Per piece: 4.39 pieces
```

## Saved results

Every calculation is saved, and a saved result is never edited or deleted. The Saved results tab lists them with who ran each one, when, the settings version, the quantity and the stitch count. Pick a row to open it in the Calculate tab.

A result keeps the settings and lists it was run with. Changing a setting later does not change an old result; run the job again to get a new one with today's settings. The Settings used table in each result marks every value that differs from the default, every value still estimated until someone verifies it, and every value changed for that run only.

PowerUser and Admin can change settings for one run, under Settings for this run only. The saved settings stay as they are, and the result says which settings that run changed. Creator and Reader cannot.

## Settings and lists

The Settings and lists tab holds every value a calculation uses: thread per stitch, bobbin waste, backing and topping sizes, machine times and capacity. Each setting shows its default, its source (default, entered, table, measured, mapped, derived or estimated) and whether it is still estimated.

Only PowerUser and Admin change settings and lists. Creator and Reader see the same values, read only. Rates and costs, such as the cone price, are shown only to PowerUser and Admin; everyone else's runs still use them.

Saving writes a new settings version with your name, the time and an optional note. Nothing is overwritten, and the list of versions shows who changed what and when. A value that breaks a rule, such as machine hours per week above the legal maximum for the plan year, is refused with the field named.

The lists hold the embroidery thread items, hoops, machines and bobbins. A machine has 1 to 24 heads. Each thread item carries its own tex, waste and cone length. Embroidery thread has its own list and is never mixed with sewing thread.

## Exports and the hand-off file

Each result exports as CSV, XLSX or PDF, in English or Spanish, in the units the page shows. The export holds the same rows as the page, the settings used and the warnings. Cost rows appear only for PowerUser and Admin.

The hand-off file is a JSON file for another app, such as a planning or costing app. Pick BOM usage or Capacity planning as its purpose. It carries the order, the quantities in fixed units (pounds, cones, bobbins, sheets and machine minutes) and the settings version, and never a rate or a cost. The file format is documented in the repository's README.

## Units and language

The Units switch shows lengths in yards and inches or in meters and centimeters. It changes only how numbers are shown; the calculation is the same either way. The EN and ES switch changes the language of the page, and the export language follows it unless you pick another.

The theme button switches between light and dark.

## Accounts and roles

Solo use needs no sign-in: whoever opens the app is Admin. The app listens only on this computer in solo use.

An Admin can switch to team use in the Accounts tab. Then everyone signs in and has a role. Reader opens results. Creator also runs calculations. PowerUser also changes settings and lists and sees rates and costs. Admin also manages people and the mode.

Switching to team use creates the first Admin account when there is none. Passwords need at least 10 characters. After five wrong passwords, sign-in waits 15 minutes. Changing a person's role or switching them off signs them out. The last active Admin cannot be removed.
