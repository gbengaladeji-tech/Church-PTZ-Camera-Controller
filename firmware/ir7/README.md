# Banna 1 · IR7 HOLD

This candidate is for review and computer simulation. Nothing is authorized for fabrication, power, deployment or camera motion. Keep the church installation separate. No device or head was tested. OP7.0 refuses arming, leaves PIO transmitters inactive and rejects hardware packet writes. There is no field override. MAIN R4D has a corresponding unpopulated isolation link. A physical independent stop at the far end remains mandatory.

## Run locally

Use Python 3.10 or later from this directory with assertions enabled.

```sh
python3 -B src/build/web.py
python3 -B -m unittest discover -s src/tests -v
python3 -B Drift_lab.py
python3 -B replay.py
python3 -B hold_capture.py
python3 -B P5/verify_panel.py --candidate
python3 -B P5/verify_panel.py --candidate P5/Synthetic_capture.csv
python3 -B P5/test_identify.py
```

For the browser replay set CHROME to the Chromium executable, install Playwright and run `python3 -B browser.py`. The service and website exchange local test traffic. The physical service is restricted to an isolated maintenance link after review. See [service notes](Service.md) and [build details](Deployment.md).

## What the tests mean

IR6 rate screens rejected 12 large steps but 48 slow ramps demanded movement while C10 was held in the simulated rig. The IR7 host model requires a fresh second direction key after neutral consent. PRESET 1 through 6 represent pan minus, pan plus, tilt minus, tilt plus, zoom minus and zoom plus in the simulation. Admission requires 40 ms at centre. Unselected, simultaneous, changed or mismatched direction requests latch. There is a two-second consent limit. This deliberately limited test mapping is separate from normal preset operation.

The new host model rejected all 60 unrequested ramps. A matching fault during explicit consent still looks like movement and a passing adverse test demonstrates that limitation. Both keys use the same shift chain. These controls cannot establish hardware independence. A terminal STOP in a double means an attempt only. A broken link, loss of power or stalled head could prevent a stop. Do not infer physical timing or braking from simulated results.

The new service rechecks link presence before keeping a proposal and verifies the local confirmation deadline before saving. The P5 driver works by physical MENU and rejects P4 signatures. Its interface assets require the exact panel identity and a real Editor build. The host checker needs only the text fixtures. No third-party tools, native board files, device binaries, supplier or private records are published here.
