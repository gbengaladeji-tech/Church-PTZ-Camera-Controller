# Church PTZ Camera Controller

**Project started:** 2026-08-23
**Current phase (2026-12-22):** IR6 bench and manufacturing review. Hardware release is on hold.
**Prototype target:** December 31, 2026 (conditional planning target, not a release date)
**Goal:** Build a practical physical PTZ camera controller for real use by my church media team

## About This Project

I am a Grade 12 student in Brampton, Ontario with hands-on experience operating robotic camera systems for church productions. I am designing a PTZ controller around the real workflow of my church media team rather than building a classroom-only demo.

The project combines embedded electronics, camera-control protocols, firmware/software, PCB/interface design, CAD, user-interface design, testing, documentation, and operator feedback.

The goal is not to copy the existing controller. The goal is to learn how the system works, preserve compatibility with the church's existing equipment, and create a controller that is intuitive, reliable, maintainable, and expandable.

## Existing Church System

Confirmed equipment:

- Datavideo RMC-180 MARK II camera controller
- Datavideo PTR-10/T MARK II robotic pan/tilt heads
- Panasonic AG-CX350 professional 4K camcorders
- dedicated RS-422 camera-control wiring on the existing robotic-head system
- Sony VISCA-style command generation already explored in software

The PTR-10/T hardware already performs the physical movement. This project focuses on safely communicating with the existing system rather than driving the motors directly.

## Current Hardware Architecture

The August PC-based architecture was useful for proving the software, but it is no longer the final hardware plan.

The current design is a standalone embedded hybrid controller:

```text
Physical controls
  |
  +-- 3-axis joystick
  +-- CAM 1-10 buttons
  +-- presets
  +-- zoom / focus controls
  +-- speed / function controls
  +-- STOP / lock (requirement, independent stop unresolved)
  +-- status display
  |
  v
W55RP20-EVB-PICO
(embedded controller + wired Ethernet)
  |
  +--> 4 x dedicated full-duplex RS-422 camera-control channels
  |      |
  |      +--> existing Datavideo PTR-10/T MARK II systems
  |
  +--> 1 x wired Ethernet connection
         |
         +--> future verified DVIP/IP camera-control support
```

### Camera-selection model

- The physical user interface has **CAM 1-10** selection buttons.
- **CAM 1-4** are intended to map to the four physical RS-422 camera-control channels.
- **CAM 5-10** are reserved as logical profiles for future network-controlled cameras.
- CAM 5-10 must remain unassigned as camera outputs. In the bench emulator C10 is temporary consent. Keep these profiles unavailable until compatible network-camera support is implemented and verified.
- The Ethernet port is a real network connection and is electrically/logically separate from the dedicated RS-422 camera-control ports.

## What Has Already Been Proven

The earlier Python software remains an important test/reference harness.

Proven so far:

- VISCA packet generation for camera addressing, pan/tilt, stop, zoom, speed modes, and presets
- keyboard simulation
- Xbox analog input
- Arduino serial input
- physical analog joystick input through Arduino into the software path
- dead-zone and direction logic
- controller-state handling
- automated tests for important controller and packet behavior

Current simulated path:

```text
Keyboard / Xbox / Arduino
          |
          v
    controller.py
          |
          v
       visca.py
          |
          v
    transport.py
          |
          v
 printed VISCA packet
```

**Important:** real RS-422 transmission to a church PTR-10/T has not yet been completed. The electrical interface, connector pinout, device mode, and first controlled hardware test still need to be verified.

## Current Build Status — December 22, 2026

**Hold for independent review.** Do not order, flash, power, attach field wiring or drive cameras from this candidate. There is no independent stopping path. The original desktop demonstration above is separate from the target code.

[Bench source, configuration site and tests](firmware/ir6/README.md) · [Build and recovery](firmware/ir6/Deployment.md) · [Service protocol](firmware/ir6/Service.md)

| Subsystem | Evidence and open questions |
| --- | --- |
| MAIN R4C and KEY-L/R R3A | Three digital KiCad checks clean. C16 via moved on MAIN. Electrical margin, availability and factory review remain open. |
| Mechanical study | 1.60 mm board stack trial. Test caps were tried by the owner. Connector, harness and full enclosure checks are pending. |
| W55RP20-EVB-PICO | DIAG5.1 and OP5.2 cross-compiled. 90 host tests and 48 emulated port sessions. No hardware claim. |
| Display | P4 status pages use physical keys. The exact panel suffix and native Editor build are pending. |
| Motion | A raw step check catches one fault. A slow fault can still command motion. Stop independence and camera qualification remain mandatory. |

AI-assisted implementation and digital tests are distinct from the owner's requirements, design choices, sourcing and trial fit. See the [December 18 milestone](docs/MILESTONE_2026-12-18.md) and [September architecture](docs/MILESTONE_2026-09-22.md) for history.

## Version 1 Goals

V1 should:

1. Provide CAM 1-10 physical selection with safe profile handling.
2. Control the existing church cameras through four dedicated RS-422 outputs.
3. Pan and tilt with a physical joystick.
4. Control supported zoom and focus functions.
5. Adjust movement speed.
6. Save/recall useful shot presets.
7. Provide a dedicated STOP / movement-disable function.
8. Clearly indicate the active camera/profile.
9. Include one wired Ethernet port for future verified DVIP/IP expansion.
10. Successfully complete a controlled real test with at least one PTR-10/T before multi-camera deployment.
11. Be packaged in a durable, serviceable physical enclosure.
12. Be documented well enough that another person can understand the design, testing, limitations, and revisions.

## Physical Design Direction

The current enclosure direction is a polished sloped desktop controller with:

- large 3-axis pan/tilt/twist joystick
- CAM 1-10 selection section
- preset controls
- zoom/focus controls
- status/menu display
- speed/function controls
- dedicated STOP / lock control
- rear I/O panel
- modular/serviceable construction

The mechanical direction is a formed-metal enclosure with printable trial controls and selected internal supports. The original RCA1 is preserved, and economy candidates are being assessed for real manufacturing cost and compatibility. The owner reports successful button-cap trial fits; full-size enclosure fabrication, assembly and all-position fit checks are pending.

## Development Strategy

1. Keep the existing Python software as a reference/test harness.
2. Freeze the first hardware BOM and exact component dimensions.
3. Build the embedded input/control hardware around the W55RP20 platform.
4. Validate one RS-422 channel electrically before using church equipment.
5. Perform one controlled low-speed PTR-10/T test.
6. Expand the proven electrical design to four RS-422 channels.
7. Implement the CAM 1-10 profile layer.
8. Keep CAM 5-10 disabled until future network-camera support is verified.
9. Complete enclosure CAD around measured real parts.
10. Assemble, test, collect operator feedback, revise, and document the final controller.

## Engineering Standard

The project documentation distinguishes between what has actually been tested, what is planned, what is assumed, and what still needs verification.

Major design decisions, failures, measurements, tests, CAD revisions, wiring changes, and operator feedback will continue to be recorded so the engineering process is preserved, not just the final result.
## Key Project Documents

- [Current September architecture milestone](docs/MILESTONE_2026-09-22.md)
- [System architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Hardware plan](docs/HARDWARE.md)
- [Build and documentation plan](docs/BUILD_AND_DOCUMENTATION_PLAN.md)
- [CAD and control-panel design](docs/CAD_AND_PANEL_DESIGN.md)
- [Testing plan](docs/TESTING.md)
- [Safety rules](docs/SAFETY.md)
- [Sponsor project brief](docs/SPONSOR_PROJECT_BRIEF.md)
- [Sponsorship and project support](docs/SPONSORSHIP_AND_SUPPORT.md)

## Project Support

- **OSH Cut** — previously confirmed fabrication support for eligible project parts.
- Component samples have been received. PCB fabrication, assembly, mechanical prototyping and engineering-review support are being discussed. Pending or conditional offers are not represented as confirmed funding.

See the [sponsor brief](docs/SPONSOR_PROJECT_BRIEF.md) for the current support needs. Private sponsor codes, account details, commercial terms and unapproved design/manufacturing files are intentionally excluded.
