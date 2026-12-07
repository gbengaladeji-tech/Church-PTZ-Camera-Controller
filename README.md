# Church PTZ Camera Controller

**Project started:** 2026-08-23
**Current phase (2026-12-06):** Digital prototype design and bench firmware candidate; independent review and physical build preparation underway
**Prototype target:** 2026-12-31 (stretch goal, conditional on engineering review and hardware availability)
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
  +-- STOP / lock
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
- CAM 5-10 must remain safely unassigned until compatible network-camera support is implemented and verified.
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

## Current Build Status — December 6, 2026

| Subsystem | Current engineering status |
| --- | --- |
| MAIN carrier PCB | PCB-R4 engineering candidate; independent electrical review requested |
| Left and right keypad PCBs | PCB-R3 engineering candidates; 28 switches and three encoder interfaces in total |
| Enclosure | RCA1 digital mechanical design; physical fit and fabrication pending |
| Firmware | FW2-BENCH source and target build; offline regression tests reported passing |
| Display | Editable interface and simulator available; native panel compilation and hardware validation pending |
| Physical prototype | Not yet assembled or qualified |

Recent AI-assisted engineering work reorganized the schematics, improved selected PCB routes and addressed 17 reported via-drill intersections with solder-paste openings on MAIN. Reported digital design-rule and connectivity checks pass; electrical review, remaining assembly-process questions and physical verification are still required.

The FW2-BENCH candidate addresses a reproduced held reverse-zoom scheduling failure. The development report records 98 firmware/simulator tests and 15 display host tests passing, plus matching target builds. These are offline/build results, not proof of safe camera operation.

My own contributions include identifying schematic readability issues while inspecting KiCad, sourcing hardware, reporting a successful trial button-cap fit and arranging independent engineering feedback. AI-assisted design and software changes are distinguished from my physical observations and future build/test work.

**Not released for fabrication or deployment.** The current prototype is a candidate, not a tested product. No real-camera operation is claimed.

The earlier architecture milestone is preserved in [docs/MILESTONE_2026-09-22.md](docs/MILESTONE_2026-09-22.md).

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

The current RCA1 mechanical candidate uses a formed metal enclosure. Printed control caps and knobs remain trial parts; one cap fit has been reported by the owner. Fabrication, assembly and all-position fit checks are pending.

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

## Confirmed Project Support

- **OSH Cut** — confirmed fabrication support for eligible project parts. Private sponsor codes and account-specific terms are intentionally not stored in the public repository.
