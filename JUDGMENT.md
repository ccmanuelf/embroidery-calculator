# Judgment log

What reviews changed. One entry per change a review made, in the same commit as the change.

- **2026-12-21 — The picture estimate's middle rounds a half up, as the XLSX does** (pull request for the picture estimate)
  - Produced: the middle of the stitch range, and every shown number of the math view, rounded with Python's round,
    which takes a half to the even number (3,312.5 became 3,312).
  - Wrong: the XLSX's ROUND takes a half away from zero, so a recalculated sheet and a reader redoing the math by hand
    got 3,313; a picture's low plus high is odd about half the time.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the math view and the estimate now round a half away from zero, as the XLSX does,
    with a test on a middle that falls on a half.
- **2026-12-21 — A logo size too small to measure stops with a message** (pull request for the picture estimate)
  - Produced: a typed size so small that a region's outline rounded to 0 was accepted.
  - Wrong: the math view divided by that 0, so a run answered a server error, and a saved result could no longer be
    opened or exported.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the estimate refuses such a size by name before anything is saved, with a test
    that nothing is saved.
- **2026-12-21 — The result's range line no longer says the middle fills the stitch count** (pull request for the
  picture estimate)
  - Produced: the result and the form said "the middle fills the stitch count" even when a number was typed over it.
  - Wrong: a label the code did not make true.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the result shows the range and its middle without that claim, and the form says it
    only while the stitch count holds the middle.
- **2026-12-21 — A margin around the logo is no longer part of its size** (pull request for the picture estimate)
  - Produced: the typed width or height was spread over the whole picture, its transparent margin included.
  - Wrong: on a logo whose artwork filled about four fifths of its picture's height, 3 in high gave a logo about a
    fifth narrower than its artwork, and every area and length with it.
  - Caught by: the owner, testing two logos on their own computer before merge.
  - Decision: settled by the owner: the picture is trimmed to its artwork before it is sized, and the page shows the
    trimmed size beside the picture's.
- **2026-12-21 — A small change of size no longer jumps a region from a running line to a satin** (pull request for the
  picture estimate)
  - Produced: a region counted as a running line up to 1 mm of stroke and as a satin column past it, at about four
    times the stitches.
  - Wrong: two strokes just under 1 mm crossed it when the size was corrected, and the logo's middle went up about
    two and a half times.
  - Caught by: the owner, testing two logos on their own computer before merge.
  - Decision: settled by the owner (smooth the step); the agent chose how: a band of 50% of each width limit on each
    side, where a region counts as both types by its share, a setting that 0 turns off, with a test that no 1% change
    of size moves the count by 10% or more.
- **2026-12-21 — Blended edge colors are no longer counted as colors** (pull request for the picture estimate)
  - Produced: four regions under a pixel wide on average, the blended colors a drawing program leaves along edges,
    each counted as a color.
  - Wrong: the logo had four colors, and the estimate said eight.
  - Caught by: the owner, testing two logos on their own computer before merge.
  - Decision: settled by the owner (fold them in); the agent chose how: a region under 1.5 pixels wide joins the region
    it touches most, or the background when it touches none, with a test on a made-up rim and sliver.
- **2026-12-21 — The satin's high density is raised for the underlay a picture does not show** (pull request for the
  picture estimate)
  - Produced: satin columns counted at the published 44 to 60 stitches a cm.
  - Wrong: two real designs, drawn as pictures and checked against their own design files, held more stitches than the
    estimate's high, one by about a third; the underlay a digitizer lays under a satin is not in a picture.
  - Caught by: the owner's private check against real design files, before merge.
  - Decision: settled by the agent: the satin's high is 90 a cm, marked an estimate, so both fell inside the range; the
    low stays at the published 44, and the range stays wide rather than fitted to two designs.
- **2026-12-21 — The blend's stated maximum is one the settings accept** (pull request for the picture estimate)
  - Produced: the blend setting said up to 90%, and the settings refused anything over about 81% with the default
    widths.
  - Wrong: a limit shown that the app did not keep.
  - Caught by: the owner's private check, before merge.
  - Decision: settled by the agent: the maximum is 80%, which the default widths accept; other widths still refuse a
    blend whose bands overlap, by name.
- **2026-12-21 — A logo drawn only in thin lines is no longer refused as blank** (pull request for the picture
  estimate)
  - Produced: a picture whose every region was under 1.5 pixels wide folded all of them into the background and was
    refused as showing no logo.
  - Wrong: the lines were the logo, and the message named the wrong cause.
  - Caught by: the owner's private check, before merge.
  - Decision: settled by the agent: a thin region touching no other region is left out only while a wider region
    remains, with a test on a made-up line drawing.
- **2026-12-22 — The pre-push scan finds a listed figure after a comma or a full stop** (pull request 13)
  - Produced: a scan that skipped a listed figure written right after a comma or a full stop ("x,8712", "a.8712"),
    since it treated any comma or full stop before a figure as part of a longer number.
  - Wrong: a private figure written that way would have left the machine with a clean scan.
  - Caught by: the reviewer agent, reviewing the same scan's copy in the thread consumption calculator.
  - Decision: settled by the agent: a figure is skipped only when a digit, or a digit and a decimal point or comma,
    comes right before it; tests show it found after commas, full stops and other punctuation and at line start and
    end, and still not found inside a longer number.
- **2026-12-22 — Four screen texts read whole in both languages and on a phone** (pull request 14)
  - Produced: a defaults chip that named the topping by its key; a heads-per-operator hint too long for its field;
    Spanish text that mixed tú with usted and called the sample order two names; and, on a phone in Spanish, a
    machine dropdown too narrow for its text and "(8 h)" split over two lines.
  - Wrong: each showed the reader something cut off, untranslated or inconsistent.
  - Caught by: the owner's check on a Mac, with screenshots in both languages and at phone width.
  - Decision: "Fix all four" (the owner). The dropdown now shows the machine's name and heads, with the speed on the
    line under it; the hint reads "Default: 4" like the rest of its row.
- **2026-12-22 — The setting picker reads whole on a phone, and the scan reads a comma as a field boundary** (pull
  request 15)
  - Produced: on a phone in Spanish, the one-run setting picker beside its Add button was too narrow for its longest
    names; and the pre-push scan skipped a listed figure right after a digit and a comma, as in a CSV row ("3,8712").
  - Wrong: a setting's name was cut off, and a private figure in a CSV row would have left the machine with a clean
    scan.
  - Caught by: the owner's check on a Mac, and the separate review of pull request 13.
  - Decision: "Fix both" (the owner). On a narrow screen the picker takes the whole row, Add goes under it, and a line
    under it names the picked setting whole. The scan now reads a comma as the end of a field, at the cost of
    possible false alarms after a thousands comma or a decimal comma.
- **2026-12-22 — A setting with no unit is labelled with no empty brackets** (pull request 16)
  - Produced: a setting added for one run was labelled with its unit in brackets always, so one with no unit read
    "... ()", and a unit with a word in Spanish was shown untranslated.
  - Wrong: a label the code did not need to show, in both languages.
  - Caught by: the owner's check on a Mac.
  - Decision: "Fix it" (the owner). The label now names the unit as Settings and lists does, and leaves the brackets
    out when there is no unit.
- **2026-12-22 — A one-run choice setting shows its choices by name** (pull request 17)
  - Produced: a choice setting added for one run listed its choices by their codes ("lb", "each") in both languages.
  - Wrong: Settings and lists names the same choices ("pounds", "libras", "piezas"); the page showed codes.
  - Caught by: the agent, while fixing the empty brackets beside the same field.
  - Decision: "Fix it too" (the owner). The choices now go through the same names Settings and lists uses.

- **2026-12-22 — The tab icon has a fallback, and the logo has its acceptance criterion** (the logo pull request)
  - Produced: the app's mark as one SVG tab icon, recorded only as prose under a scenario.
  - Wrong: a browser or home screen that takes no SVG icon would show no mark, and the mark had no acceptance
    criterion naming its test.
  - Caught by: the separate review.
  - Decision: settled by the agent: PNG copies of the mark at 32 and 180 px, declared before the SVG, and AC19 with
    the browser tests that check every file the page names is served.
- **2026-12-22 — The sample's product follows a language switch** (pull request #19)
  - Produced: the sample's made-up product and description, copied into the job once, in the page's language at load.
  - Wrong: after a switch from English to Spanish, a Spanish answer and its exports still named the English sample
    product.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: while the sample is untouched and not saved, its product follows the page's
    language, also on coming back from another tab; a browser test switches both ways.
- **2026-12-22 — A line break inside the product stops the run** (pull request #19)
  - Produced: the product and description were trimmed and length-checked only.
  - Wrong: a line break sent straight to the API reached the PDF footer and the sheet headings, which take one line.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: a line break or other control character inside either field stops the run with
    its name, with a test; one at either end is trimmed.
- **2026-12-22 — A result name with line breaks keeps to two lines on the cover** (pull request #19)
  - Produced: the cover's name, wrapped to at most two lines by the lines the PDF library drew.
  - Wrong: a name sent straight to the API with line breaks inside drew every line, and the cover ran over several
    pages; a soft hyphen could also repeat the name from its start on the second line.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the cover reads line breaks, tabs and soft hyphens in the name and the product
    line as one space or nothing before it wraps them, with a test; the test also checks that the cover's closing
    note sits above page 1's footer.
- **2026-12-22 — The hint keeps naming a saved result after a language switch** (pull request #19)
  - Produced: the guide hint named the saved result from the answer on screen.
  - Wrong: a language switch or a return to the tab asks the answer again as a preview, which carries no name, so the
    hint read "Saved as ." after an unnamed save.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the page keeps the saved result's name and the hint reads it in the page's
    language; a browser test saves unnamed, switches to Spanish and checks the hint, the saved results list and the
    saved result's heading.
- **2026-12-23 — An older result's per-shift figures say they assume 8 h** (pull request #20)
  - Produced: the PR, the SPEC (AC21) and the README said an older result never had a figure worked out again.
  - Wrong: a result saved before the shift length existed gets its rate per shift and shifts for the order from its
    own stored rates at the seed file's 8 h, as `main` already showed them, with nothing saying the 8 h was assumed.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the figures stay as `main` shows them; the page, the CSV, the XLSX and the PDF say
    in both languages that they assume an 8 h shift because the result did not record one, with tests on three
    older databases; AC21 and the README name this one figure. Showing "not recorded" instead is left to the owner
    (SPEC › Open questions, D6).
- **2026-12-23 — Only a version the app saved reads as the app's** (pull request #20)
  - Produced: a version's saved-by and note read as the app's codes by their words alone.
  - Wrong: a person named "upgrade" or "seed file" read as the app, and a note typed as "code:..." read as an app note,
    which a Reader then saw although a person's notes are kept to the roles that see costs.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the app marks its own versions (`by_app`, a column a database made before Dec 23
    gets at start, false on every row, no stored value changed); an older unmarked version reads as the app's only
    when its saved-by and note are exactly a pair the app shipped, with tests for both.
- **2026-12-23 — A Dec 16 waste warning names no one thread** (pull request #20)
  - Produced: a warning raised on the Dec 16 shared thread waste read as the bobbin thread's.
  - Wrong: before Dec 17 that one waste served every thread item and the bobbin.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: it reads "Thread waste of X% …", the wording that version shipped, with a test.
- **2026-12-23 — Two display paths follow the one rounding rule** (pull request #20)
  - Produced: the page's blend share rounded the binary value, and the XLSX's stored values nudged a number just under
    a half up.
  - Wrong: 0.145% showed 0.14 on the page and 0.15 in the exports; a stored value could differ from a recalculated
    sheet.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: both read the value to 15 significant digits and round half up, with tests.
- **2026-12-23 — Sewing time reads the same in the split and in the math** (pull request #21)
  - Produced: the cycle's split took the missing hundredth from sewing, so the PDF read 35.76 min of sewing.
  - Wrong: the math view shows sewing on its own line as 35.77; one figure read two ways whenever the hundredth would
    go to sewing.
  - Caught by: the owner's browser sweep of the four calculators.
  - Decision: settled by the agent under the owner's rounding rule: sewing keeps its own rounding and stops take the
    gap, in the PDF and in the XLSX's live line, with tests; no figure changes.
- **2026-12-23 — A fault in a row's code names the row by its name** (pull request #21)
  - Produced: with the lists' id column gone, a repeated or missing row code was still reported as "Hoops 3, Id",
    naming a column the page no longer shows.
  - Wrong: the message pointed at something the reader cannot see or fix.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the fault names the list, the row's number and its name (a shipped name in the
    page's language), with tests on the API and the page's message.
- **2026-12-23 — A cleared due date goes back to the date in use** (pull request #24)
  - Produced: the quick answer's date field ignored a blank or partial date, so it could sit blank while the old date
    stayed in use.
  - Wrong: the screen showed no date while the answer was figured for one.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: once the field is left, a blank or partial date goes back to the pressed button's
    date, or the sample's one week, and the field shows it again, with tests.
- **2026-12-23 — Undo covers the last inputs the planner had not opened yet** (pull request #24)
  - Produced: "Open the full planner" offered Undo only for an order the Calculate tab already held this visit.
  - Wrong: a person who had not opened the Calculate tab yet lost the last inputs it would have opened on, with no
    Undo.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: before the tab has opened, the person's last inputs (unless they are the sample)
    are read first and the same Undo puts them back, with tests; the Calculate tab loads them through the same
    function.
- **2026-12-23 — The quick answer takes the heads the leader can run, and names no machine** (pull request #24)
  - Produced: the quick answer answered for the listed machine the run took by default (the first on the list, or the
    sample's), and named it and its heads in the answer and its tiles.
  - Wrong: the quick screen is for a line leader, who knows the heads they can run, not which listed machine a default
    picked; a machine on that screen is a pick the owner's open-and-generic rule leaves out.
  - Caught by: the owner.
  - Decision: "Yes", to the leader typing the heads they can run so the screen can say yes or no to the date. They go
    as the Calculate tab's "Heads compared, up to", the answer reads that row of the heads table, and the machine is
    listed only under "See how it's figured", with the other defaults.
- **2026-12-24 — Every tab, not only the quick answer, fits a 360 px phone** (pull request #25)
  - Produced: the 360 px checks covered the quick answer's own controls only; on the other tabs and in the shared
    header, the tabs were 26 px tall, the header buttons 36 to 42 px, the full planner had 13 px text and the app's
    name was cut short.
  - Wrong: on a phone those controls were too small to tap, some words too small to read, and the name did not show
    whole.
  - Caught by: the owner's final check on a Mac, measured at 360 px in both languages.
  - Decision: "Yes, send the fixes". On a phone (700 px wide or less) every button, field, dropdown and tab is 44 px
    tall, outside the grids' cells, which keep their 32 px rows (visual standard rule 4); icon-only buttons are 44 px
    wide, no text is under 14 px, and the name wraps instead of being cut short; wider screens keep their sizes.
    A browser test opens every tab at 360 x 800 in English and Spanish and measures each.
- **2026-12-24 — On a phone a grid's rows and header are 48 px, so a cell's editor is a 44 px tap** (pull request for
  phone grid rows)
  - Produced: after pull request #25, every grid kept the 32 px rows of visual standard rule 4 on a phone too, so an
    editor opened in a Settings list's cell was about 29 px tall, and the phone check did not open one.
  - Wrong: on a phone that editor was the one field under the 44 px tap size every other control now meets.
  - Caught by: the follow-ups left from pull request #25.
  - Decision: the owner's "Fix all three" (Dec 23), a change to rule 4 he approved: rows are 32 px with a 36 px
    header, and on a phone (a container 700 px wide or less) rows and header are 48 px. Settled by the agent: 48 px,
    not 44 px, since an editor fills its cell less the row's line and its own border (3 px), so a 44 px row would give
    a 41 px editor; the header grows with the rows, since a tap on it sorts. The heights come from the grid theme's own
    row and header settings, which AG Grid measures and lays its rows out again by, so no CSS moves a row. A browser
    test opens a name and a number cell's editor in a Settings list at 360 x 800 in English and Spanish (44 px or more,
    text 14 px or more, every row 48 px and placed under the one before), and one at 1280 px checks 32 px rows and a
    36 px header, also after the window is narrowed to a phone and widened again.
- **2026-12-24 — The result's folded tables are measured for rule 4 once opened** (pull request for phone grid rows)
  - Produced: with the heights now in the grid theme alone, the browser tests measured rows only in the Settings
    lists, and the unit test looked for the phone variables only in `grid-theme.css`.
  - Wrong: the result's three tables (its rows, the heads compared, the settings used) are built while their sections
    are folded, where AG Grid cannot measure its theme and falls back to its own 42 px rows, so nothing showed they
    reach 32 px, or 48 px on a phone, once opened; and a phone variable set in another design-system file would have
    passed.
  - Caught by: the separate review of this pull request.
  - Decision: settled by the agent. Once each section opens, each table's header and rows are checked at 1280 and
    1500 px (32 px and 36 px) and at 360 px in English and Spanish (48 px), with the row and grid measures shared by
    both browser test files; the unit test fails a phone variable set anywhere under `src/design-system` outside
    `grid-theme.css`'s phone block (shown failing on a temporary edit to each of its three files).
- **2026-12-24 — On a phone, Accounts' role dropdowns and the planner's grey hints show whole** (pull request #27)
  - Produced: at 360 px, team mode's users table squeezed each user's role dropdown to about 20 px wide in Spanish and
    27 px in English; and a planner field in the phone's two columns left 121 px for its grey hint, so "Predeterminado:
    1" (126 px) lost part of its last digit, as did "Calculated: 33,333" (122 px) in English.
  - Wrong: the role could not be read, and a default or a calculated figure showed cut, so a reader could take a
    15 for a 1.
  - Caught by: the owner's recheck on a Mac at 360 px in both languages.
  - Decision: the owner's "Fix all five" (Dec 23). Settled by the agent: on a phone (700 px wide or less) each role
    dropdown is as wide as its longest role (the table already scrolls in its own box), and a planner field that shows a
    hint takes the whole row; fields with no hint keep two columns, and wider screens are unchanged. The phone browser
    test now measures every empty field's hint against its box, and in team mode's Accounts each dropdown's picked
    words with room for its arrow; both checks were pushed alone first and failed in CI on main's code.
- **2026-12-24 — Grey hints on the full planner show whole above a phone, for a two-digit default, and a long user
  name keeps clear of its role on a phone** (pull request #28)
  - Produced: pull request #27 gave a hinted field the whole row on a phone only. Wider, a number field's column could
    still shrink to 9.5rem (152 px), 130 px between its paddings, so "Predeterminado: 21" (the heads to compare, 134
    px in CI's browser test) lost the end of its last digit at 742, 906 and 1210 px, and "Calculated from the bobbin"
    (184 px), shown before an order has a result, was cut at every width checked. In team mode's Accounts on a phone,
    a user's name had no space after it, so a long name ran up against its role dropdown.
  - Wrong: a default could read as another number, and a long name could not be told from its role.
  - Caught by: the owner's last recheck on a Mac, in both languages.
  - Decision: the owner's "Fix all three" (Dec 24). Settled by the agent: a number field is at least 10rem (160 px),
    138 px between its paddings, enough for a two-digit default in Spanish; the full-row rule was not taken wider,
    since it would put every optional field on its own row on a desktop. 10rem keeps four columns at 1280 px, as
    before; a row holds one field less only at about 742–773, 906–945 and 1209–1261 px (906 px goes from five to
    four), and at 1800 px and wider, where it goes from four to three. The bobbin field, whose hint is longer than any
    column, takes two columns. On a phone, a user's name cell keeps 8 px of padding on its right and wraps a long name
    anywhere in it (overflow-wrap: anywhere, since break-word does not let a table cell shrink, so a name with no
    hyphen would not wrap); wider screens are unchanged. A browser test measures every hint on the full planner at
    742, 906, 1210, 1280 and 1920 px in English and Spanish, on the sample and on an empty order, and the team mode
    Accounts test adds two long made-up names, one with hyphens and one with none, and checks each name ends 8 px or
    more before its role with no overlap and no sideways page scroll; the first tests were pushed alone first and
    failed in CI on main's code.
- **2026-12-24 — The guide covers every part of the app, and says the DST file and the picture are on Calculate**
  (pull request for guide coverage)
  - Produced: the guide explained the math well but missed many of the screens' controls (Saved results' columns,
    Accounts' actions, sign-in and sign-out, the app bar's API chip, Clear the order and its question, the Undo notes,
    the result name, the settings' Source and list editing), the limits and refusals of a DST file and a picture, the
    picture's region table, and one logo source at a time. The Quick answer had no word that reading a DST file or a
    picture is on the Calculate tab. Four lines were wrong: the picture "read on this computer" (also the screen's
    hint), "Undo follows every clear", topping having "the same settings" as backing, and "the last active Admin cannot
    be removed" (also the screen's message). The two bold names already in the guide showed their asterisks.
  - Wrong: a reader looking for a control on the guide could not find it, and a few lines said what the app does not do.
  - Caught by: the owner's ask (Dec 24): the user guide must "properly reflect each and every portion of the app",
    "triple-check", after a friend found no DST or file upload in the embroidery guide.
  - Decision: settled by the agent: both guides rewritten section by section from the code, English and Spanish saying
    the same, with every on-screen name in bold as the page writes it; no figure and no worked example changed. The
    picture's hint and the last-Admin message now say what the app does, in both languages. A guide paragraph's
    **bold** names now show in bold. A unit test checks that every tab of the app has its guide sections in both
    languages, that the guide names each listed control in bold as the page writes it, and that the Quick answer's
    section points to Read a DST file and Estimate from a picture on the Calculate tab.
- **2026-12-24 — The phone test's broken-word rule counts a word broken across lines, not a short word on one line**
  (pull request for guide coverage)
  - Produced: the phone check flagged the guide's bold "fill" (19 px wide at 16 px) as a word broken one letter per
    line, since it measured only a text's width: before bold names, a guide paragraph was one long text.
  - Wrong: "fill" was drawn whole on one line; a narrow short word is not a broken one.
  - Caught by: CI's browser tests on this pull request.
  - Decision: settled by the agent: a text is broken when it is that narrow and drawn on more than one line; every
    other check of the phone test is unchanged.
- **2026-12-24 — The guide fixes what the separate review found, and its test checks every setting and name exactly**
  (pull request for guide coverage)
  - Produced: a guide that said the export language follows the page "unless you pick the other", left 11 settings and
    the answer's own headings and folds unnamed in bold, and left out Escape on the Undo note and the clear question,
    both empty answers, the wrong sign-in message, the 30 tries per computer, a setting's own note, the message that
    replaces the tabs when the app cannot start, the reading status and two character limits; Clear the order read as
    if the sample showed it, and the Quick answer's second route to Calculate as if it were always there. Its test
    matched a name by its first words, so "Show how this was calculated" passed for "Show", and it listed no setting.
  - Wrong: the export line said what the app does not do (a pick resets on every language switch), and a reader could
    not find the rest by name.
  - Caught by: the separate review of this pull request.
  - Decision: settled by the agent: each fixed in both languages from the code; the review's "No warnings." line is
    never shown (the Warnings section only shows with a warning), so the guide says that instead. The test reads every
    setting's name from labels.SETTINGS and checks each in bold, matches every name exactly unless its words take a
    number or a name, checks that each tab's sections sit at the same place in both guides, and names 167 on-screen
    names; it failed on a guide with two names taken out of bold and a planted new setting, then passed once restored.
    The phone test gains a planted word drawn one letter per line, which its broken-word rule must report.
- **2026-12-24 — On a phone, Accounts' names wrap at sensible points and the users table needs no swipe** (pull
  request for the final recheck's spots, the owner's "Fix all four")
  - Produced: at 360 px the users table squeezed the name column to a sliver, since `overflow-wrap: anywhere` let it
    shrink below any word, so "sweepadmin" was drawn on 4 lines and "example-poweruser" on 7; the Password column
    still needed a swipe inside the table.
  - Wrong: a name a reader has to piece together from a few letters a line, and a field out of reach without a swipe.
  - Caught by: the owner's final recheck on their own computer.
  - Decision: settled by the agent, at the owner's "Fix all four": under 700 px, each person's row stacks: the
    name on a line of its own (`overflow-wrap: break-word`, so it breaks at a hyphen first and inside a word only when
    one word is wider than the line), then the role and the active box, which shows its word there, then the password
    field under its heading and its button. Wider than that the table is unchanged. The phone test gains two names,
    checks each short name on one line, the hyphenated one broken only after hyphens, the long word on no more lines
    than the line's width makes it, 8 px or more between a name and its role (beside it or above it), and no swipe
    inside the table. The guide's worked examples gain a browser check at 360 px and 1280 px, in both languages: no
    box wider than the screen or its contents, and its last line, the expected answer, whole.
- **2026-12-24 — The Accounts table keeps its names, roles and gaps at every width** (pull request for the final
  recheck's spots, the owner's "Fix all four")
  - Produced: on a phone the active box showed the word "Active" ("Activa") while its name for a screen reader was
    "Deactivate {name}" ("Desactivar a {name}"); the table, drawn as blocks and flex rows on a phone, relied on the
    browser to keep its table roles; only the phone was tested in team mode, and at 1280 px the one-word long name
    touched its role dropdown (0 px); the hyphenated test name fit one phone line, so its break-after-a-hyphen check
    tested nothing.
  - Wrong: a box whose spoken name does not start with the word it shows (WCAG 2.5.3, label in name); a stacked table
    that some browsers (older Safari) read as plain blocks; a name drawn against the control beside it; a check that
    passes without measuring anything.
  - Caught by: the separate review of this pull request.
  - Decision: settled by the agent: the box's name is "Active: {name}" ("Activa: {name}") at every width, its ticked
    state saying on or off, and the two old names are gone (nothing else used them); the table, its row groups, rows,
    column headings and cells carry their roles written out; the name cell keeps 12 px to its right at every width; the
    hyphenated test name is long enough to wrap at 360 px, and the test says it wraps. A new browser test opens team
    mode at 1280 px in English and Spanish: the headings drawn (not sr-only), each row a table row, the box's own word
    hidden, every name 8 px or more left of its role, and each box found by its new name, ticked or not as the person
    is active.
- **2026-12-24 — A guide number stays on the line of its unit, and a very long name no longer cuts the roles** (pull
  request for the last four spots, the owner's "Fix all four, then done")
  - Produced: at 360 px the guide's example boxes broke a value between its number and the word after it ("1,211.7 /
    pieces", "1 / person"; 16 in English and 27 in Spanish in this headless Chromium, 17 and 26 on the owner's
    computer); and wider than a phone, team mode's Accounts let the 52-letter name keep its full width, which pressed
    every role dropdown to 33 px, so "PowerUser" and "Usuario avanzado" were cut.
  - Wrong: a number read without the thing it counts, and a role a reader cannot read in the box that sets it.
  - Caught by: the owner's final recheck on their own computer.
  - Decision: settled by the agent, at the owner's "Fix all four, then done": in every example box's label and value,
    each number and the word after it are drawn in one no-wrap run at render time (`keepTogether` in
    `src/guide/parse.ts`); the guide's text is unchanged, its characters and their tests the same. Every role dropdown
    in the users table is as wide as its longest role at every width (`w-auto`, as the phone already had), and wider
    than a phone a long name wraps (`overflow-wrap: anywhere`, at its hyphens first) instead of widening its column;
    the phone's stacked rows are as before. Two browser checks, shown failing on main in CI first: the guide's numbers
    at 360 px and 1280 px in both languages, and Accounts at 1280 px and 900 px in both languages, both long names
    shown, every role's words fitting every role dropdown, 8 px or more from each name to its role, and no sideways
    scroll. The tests' commit message gave English as 26 splits; the run shows 16.
    The pull request's review added two more: wider than a phone, "Active" touched "Password" and each role dropdown its
    active box (0 px, already so on main), so every column but the last keeps 12 px on its right, heading and cells
    alike, checked at 720, 900, 1280 and 1920 px in both languages (shown failing in CI first), the phone's rows as
    before; and a unit test shows `keepTogether` gives every example label and value of both guides back unchanged.
- **2027-01-01 — The running speed's pull request: browser checks, sources, the cycle chart and the hand-off lines**
  (pull request for the Jan 1 audit's findings 2 to 4)
  - Produced: the change to the average running speed left three browser checks expecting the worked job's old 4.4
    pieces an hour and the old count of 13 estimated settings; SPEC's running-speed row named two sources with figures
    and no address; the PDF's cycle chart still said sewing runs at the set 800 stitches a minute; the README and SPEC
    described the hand-off file's work lines without the new setup lines; the cost worked out the cones to buy a
    second time; and the new backend tests were not shown failing on the old code.
  - Wrong: checks that would go red in CI, figures a reader could not trace to a public page, a chart caption the
    code no longer made true, a file format documented wrong, one figure worked out in two places, and tests with no
    evidence that they catch the fault.
  - Caught by: the publication check and the separate review of this pull request (the reviewer agent).
  - Decision: settled by the agent: the checks expect 3.4 and 15; the two unaddressed sources and their figures are
    gone, and the ASI article, opened signed out, is listed with its date and the trims its 13.78 min assumes; the
    chart says "Sewing runs at an average of 600 stitches a minute, 75% of the set 800" for a result with the running
    speed and keeps its set speed for one saved before; the README and SPEC name the "Set up" lines; the cost reads
    the cones to buy; the setting's name reads "Average running speed (% of set speed)" so a list of names does not
    split it; the setup that does not fit before the date is marked as the agent's choice; two tests were added (cone
    changes on every piece and head, a result saved before keeping its set speed and no setup), and the eight new
    backend tests were run against main's code, where all eight fail.
