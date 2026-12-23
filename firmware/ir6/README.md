# PTZ Camera Controller  /  IR6  /  review only

This directory is an AI-assisted engineering candidate for the WIZnet W55RP20-EVB-PICO. It is for software tests and isolated emulators only. It has no authorization for fabrication, power, field wiring, deployment or motion. Keep the existing church system separate. Do not connect a camera. No physical test or third-party approval is represented here.

## Reproduce on a computer

From this directory, with Python 3.10 or later, run these offline checks. Keep assertions on.

```sh
python3 -B src/build/web.py
python3 -B -m unittest discover -s src/tests -v
python3 -B replay.py
python3 -B hold_capture.py
```

The tests use transport doubles. The drift regression passes when it reproduces an unsafe condition. Read it before interpreting a green result. For the web replay install Playwright 1.62.0 and set CHROME to your Chromium executable, then run `python3 -B browser.py`. Requests go to a local test double. No controller is needed. The isolated target service uses the same request handler and HTML.

For target dependencies and reproducible builds see [Deployment](Deployment.md) and [Service](Service.md). Build into a new path on Linux. The archive lock lists the exact upstream commits and checksums. Obtain dependencies under their respective licenses. No vendor SDK, compiled image, private design package or supplier records are distributed here. The boot patch targets the pinned open-source MicroPython port. The original upstream licenses apply. Retain the relevant notices when distributing builds.

## What changed on 22 December 2026

- OP5.1 required temporary C10 consent. OP5.2 adds a raw step screen, a five-unit signed speed step per confirmed change and a recent reply indicator. Neutral and reversal cancel the previous direction immediately in software. This does not guarantee a physical stop. The emitter still requires explicit local entry, neutral, link quiet, acknowledgement, selection, and temporary consent. Never treat a button on the same scan chain as an independent safety device.
- DIAG5.1 adds authenticated profile checking before staging, shows the port and address map and rejects incomplete header writes. Saving still requires explicit confirmation at the USB console. The device uses HTTP on an isolated cable with no gateway, one temporary USB-provided key and no motion endpoints. There is no confidentiality against a device on that link. IP profiles are for planning. The network and four-channel PIO builds are separate.
- P4 uses three MENU-driven pages. Home reports recent protocol completion or stale status, not motion. Inputs shows baud and timeout. Diagnostics shows the four configured addresses. Touch model, native display build, optical checks and real timing are pending.
- Main board R4C and keypads R3A preserve the signal assignment. The mechanical study keeps the board component faces fixed with 1.60 mm substrates. Installation, rear-panel flex, insulation and ship-ready manufacturing review remain open.

## Source guide

Read the MCU and scan CSVs, then pins, core, guard, engine4 and routed_control. board4 connects the state machine to the target. camera_link handles per-channel state and timeouts. visca_preview covers reference bytes only. profile5 validates configuration. service5 and web implement isolated diagnostics. Source revisions prior to this directory remain historical.

The application has no commissioned lens, iris, camera preset, shutter, gain, white balance or network camera support. The simulated joystick jump is contained in the new wrapper. Gradual drift remains indistinguishable from deliberate movement. Independent stopping, approved electrical limits, endpoint identification and supervised tests are mandatory before use.
