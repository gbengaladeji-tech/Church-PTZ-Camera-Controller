# IR8 • offline firmware review • HOLD

The existing firmware/ir7 directory on the IR8 review branch contains the IR8 continuation to preserve history and the build paths. Do not flash, deploy, energize, bridge R90 or attach cameras. OP8 enters observation with GP15 low and raises on hardware writes. DIAG8 has no motion transport. The board has one stick path. No second reading, shaft instrument or independent shutdown has been fitted.

Run with Python 3.10 or later and assertions enabled from this directory. Use a disposable copy.

```sh
python3 -B -m unittest discover -s src/tests
python3 -B fault8.py
python3 -B lease8.py
python3 -B replay.py
python3 -B P5/verify_panel.py --candidate
python3 -B P5/test_identify.py
python3 -B src/build/web.py
python3 -B browser.py
```

Browser tests use Playwright, CHROME and local doubles. Private background verification may skip on a public checkout. See Deployment.md for the pinned offline rebuild. The service page now displays the span of manual samples for each axis. Reload to clear. Samples do not form a continuous capture or an independent reference.

## What the tests mean

The old WitnessEngine and dual_lab.py remain as controls. With fresh matching direction consent, 48 of 60 synthetic A+B drift ramps produce a request in that model. DiverseEngine requires a separate, timestamped estimate of actual shaft position in common calibrated units. Travel evidence expires, must agree with both channels within 192 counts and share their neutral and signed state. Sequence continuity, power, inhibit and link evidence are required. Trial thresholds have no hardware basis. The board does not provide the interface and may never derive travel evidence from either input.

On an independent neutral reference, the paired fault produces 0 of 60 requests. A genuine moving fixture produces 48 of 60. An all-channel coherent fault with identical values also produces 48 of 60. The same 12 steep ramps are rejected in both cases. This is a known blind spot and nuisance rejection, not an adequate safety function. Running a script successfully means its assertions matched these predictions.

lease8.py models a second clock, two series permissions, freshness and restart inhibition. A healthy heartbeat from bad software or two welded elements can defeat the model. No iteration measures real stopping time. stop_review.py checks offline trace structure against externally approved limits. It cannot establish those limits, device independence or motion between samples. No product safety claim follows from these tests.
