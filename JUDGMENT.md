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
