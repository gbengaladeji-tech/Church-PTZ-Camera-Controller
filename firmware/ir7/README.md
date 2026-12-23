# Banna 1 • IR7.1 offline review

HOLD. No board, display, motor or camera was operated. No fabrication, deployment, upload or powered use is authorized. OP7.1 stays in observation mode, keeps transmit state machines inactive and refuses hardware writes. No device supplies a second joystick channel or an independently verified remote stop. The DIAG7.0 build is unchanged.

## Reproduce the digital tests

From this folder with Python 3.10 or newer and assertions enabled, run the following commands. The last command rewrites the synthetic result file in your working copy.

```sh
python3 -B -m unittest discover -s src/tests
python3 -B P5/verify_panel.py --candidate
python3 -B P5/test_identify.py
python3 -B replay.py
python3 -B dual_lab.py
```

The 126 host tests include negative controls. An expected hazardous response in a reference model is a passing regression when it demonstrates the known limitation. The 48 replay sessions use software ports. The legacy Drift_lab.py and test_ir7.py intentionally retain earlier models. The public P5 checker skips the private artwork check. For the diagnostic UI, set CHROME to a local Chromium executable and run browser.py with Playwright installed. See Deployment.md and Service.md for the offline build and service boundary.

## Direction consent and fault injection

In the simulated controller, a fresh direction key follows neutral consent. The additional test fixture supplies an oppositely sloped position sample, sequence number, time and simulated external inhibit state. A missing, stale, malformed, reused or inconsistent sample latches a fault before routing. The assumed 384 count tolerance and 3 ms freshness window require measurement. They do not define an approved electrical interface.

In 60 ramps per profile, the IR7 single-input model made 48 wire requests during matching consent. IR7.1 made zero for an isolated A fault and zero for an isolated B fault, but 48 for complementary correlated faults. That last profile also represents plausible real motion. Shared mechanical failures, common supplies, reference shifts and a frozen controller can defeat these checks. Do not feed a copy of A into B on a device.

## Independent stop and display

stop_review.py checks offline samples only. It requires reviewer-supplied limits, monotonic travel totalizers on all three axes, independent inhibit feedback and a moving baseline. It rejects missing evidence, commands after trip, immediate restart even before both feedbacks arrive, excess travel, time gaps and short observation. See src/tests/test_stop_review.py for synthetic data only. No proof of independence, braking, safe power loss or unsampled motion is inferred.

OP hardware uses the stricter 9600 baud reply timing screen. Invalid clock order, an impossibly early reply, malformed text or a stale panel latch the link. Timed tests use a fake UART. Untimed protocol doubles deliberately bypass only the wire-time simulation. A valid same-page replay within the timing window can still look current. Exact device identification, native Editor compilation and physical UART testing remain open.

Two source builds produced identical BIN and UF2 payloads for each edition. Build B explicitly pins the vendor module order used by build A, following the existing reproducibility branch. No target execution, flash or camera operation occurred.
