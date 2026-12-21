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
