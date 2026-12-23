# W55RP20-EVB-PICO • IR6 bench candidates • HOLD

A successful build only establishes the file contents. No board was plugged in, flashed, powered, debugged or tested. There is no live camera release. The source is derived from SRC4.1. Keep the previous images, settings and display together for rollback. The two new editions share an on-flash data file. Do not install both at once.

| Image | Use after separate approval | Explicit interlocks |
|---|---|---|
| DIAG5.1/artifacts/firmware.uf2 | Inspect ADC, chain, memory and reset status over USB. Start the local website from USB. | No frozen serial driver or routing engine. GP15 starts low in C and stays low. No movement endpoints. |
| OP5.2/artifacts/firmware.uf2 | Four serial channels, controls, monitoring and P4 display. Emulator only. | No website module. Nothing auto-arms. Capture GP15, U2.4 and all outputs independently. |

## Repeat the build

Use Linux x86-64, curl, tar, gzip, xz, sha256sum, Bash, Git (patch application), GNU Make, native GCC/G++, Python 3 with pip and a directory without spaces. Use Arm GNU 13.3.Rel1, CMake 3.30.5, and the pinned archives in Archives.lock. Includes WIZnet's MicroPython port at 6b84c3dc, RP2040 SDK, TinyUSB, lwIP, Mbed TLS, WIZnet I/O library, micropython-lib and picotool. Host tests require only Python 3.10+ except the browser replay (Playwright and Chromium). Optional read-only banner tool needs pyserial 3.5. For USB terminal use a local serial monitor such as minicom. SWD requires a CMSIS-DAP probe, Raspberry Pi-compatible OpenOCD and arm-none-eabi-gdb or gdb-multiarch. Avoid mixing host headers with ARM newlib. Keep the supplied notices. Review licensing before distribution.

Run in a disposable copy of 01_Firmware. No command in this block connects to hardware.

```bash
set -e
work=$(mktemp -d)
bash tools/prepare_linux.sh "$work/toolchain"
source "$work/toolchain/activate"
bash tools/rebuild.sh "$work/clean"
python3 -B verify_images.py "$work/clean/out/op" OP5.2
python3 -B verify_images.py "$work/clean/out/diag" DIAG5.1
python3 -B -m unittest discover -s src/tests -v
[ ! -e P4/verify_panel.py ] || python3 -B P4/verify_panel.py --candidate
bash tools/smoke.sh "$work/clean/vendor"
```

If a source archive hash changes, stop and review upstream. Builds use two manifests and separate build directories. Rebuild generates webpage.py from web/index.html. The vendor board definition selects the shared wiznet_w5100s_evb_pico SDK descriptor. The actual MicroPython board directory is W55RP20_EVB_PICO and the network selection is W5500. Never select a different board merely because the SDK name appears in metadata. Check the build logs, image hashes and module names before choosing an edition.

## Resource and fault boundaries

- Each flash image starts at 0x10000000. LittleFS starts at 0x100a0000. After padding DIAG leaves 97,792 bytes and OP leaves 90,880 bytes below that boundary. Each ELF has a separate BSS allocation. Heap, native stack, IRQ load, GC pauses, minimum remaining SRAM, link latency and peak temperatures require real instrumentation. The displayed heap figure is a sample.
- Serial OP uses PIO state machines 0–3 for TX and 4–7 for RX. The vendor Ethernet SPI path claims an unused PIO state machine. Separate images prevent a live configuration change and resource collision. OP never starts the NIC. DIAG uses the vendor WIZNET_PIO_SPI constructor with clock GP21, MOSI 23, MISO 22, CS 20, reset 24, and periodic lwIP polling. Do not use the board header's GP21 interrupt alias as well. Confirm the silicon and link behavior on a fixture.
- Cold startup asserts GP15 low before interpreter initialization. Only frozen modules run. No boot.py, main.py or filesystem import path. A missing, damaged or uncalibrated record prevents OP startup. The monitor runs a 1 s watchdog during the control loop. No watchdog is claimed for an idle prompt. A detected watchdog reset prevents permission in OP. The service loop uses 6 s. Faults latch or reset to a locked prompt. Firmware cannot enforce the external state during reset. A stalled output may not stop a moving head.
- A held key beyond 3 s, encoder phase skip, broken reserved-bit pattern, stale serial data, lost panel or bad ADC envelope must inhibit or latch as tested. The joystick must stay inside normalized 0.08–0.88. A floating ADC or static, plausible encoder level can still pass. The 3 ms active sampling limit and PIO timing require scope evidence. Status can become stale. Stop use on any discrepancy.

## Future USB session, only on an approved isolated module

1. Record module serial, revision, image hash and saved settings. Remove the EVB from MAIN. Disconnect field wiring and DC. Never parallel USB and external power. Have the reviewer approve the single power source, ESD handling and isolation. Preserve the existing LittleFS data before changing versions.
2. With a data cable and the exact EVB confirmed, hold BOOTSEL while connecting to the approved USB host. Release when RPI-RP2 appears. If enumeration or identity is wrong, stop. Copy only the approved diagnostic UF2 and wait for re-enumeration. A transfer interruption requires recovery, never automatic continuation.
3. Open the USB CDC prompt at 115200. Check the edition, reset reason and TX LOCK banner. If the banner was missed, read `import edition; print(edition.VERSION)` in the MicroPython console. A banner is not electrical evidence. On a separately approved carrier fixture, a supervisor must independently measure GP15, actual U2 pin 4 and the four differential outputs through boot, soft reset, loss and watchdog.
4. Inspect `import diag_volume; print(diag_volume.status)`. On a confirmed new, blank and approved device only, `diag_volume.initialize_blank()` checks every filesystem block before provisioning. A mount failure alone never authorizes formatting. Preserve nonblank media and recover separately.
5. DIAG prompt commands are `import service5`, `service5.status()` and, on the approved isolated LAN, `service5.start()`. Bare-module ADC readings and floating scan inputs have no calibration value. Capture real controls only on a separately released isolated fixture with the correct wiring and no cameras. Consult Service.md.
6. After separate emulator authorization, install the OP UF2 by the same isolated method. Check its version. `import board4; board4.observe()` runs without consent. Use the matched P4 panel and isolated dummy receivers only after electrical release. With the harness de-energized, move the EVB back only as directed by the fixture plan. The isolated fixture must provide an approved console path without backfeeding VBUS. Do not connect an ordinary USB cable on the assembled carrier.
7. The TX-capable entry is board4.emulator. Keep it off until independent authorization, isolated loads on every port, neutral verified and a physical inhibit present. The software requires a clean interval, released controls, a fresh SLOW hold of at least 1 s, release, 550 ms neutral, then selection and recentering. OP5.2 adds the separate C10 hold described below. No output requires church equipment for this engineering test. A fault ends the trial. Never force the gate from the prompt.

## SWD and rollback

After separate approval confirm the EVB SWDIO, SWCLK and reference ground from the board drawing. Use a 3.3 V compatible probe and the approved single source. Do not feed the target from the probe. The probe and host grounds need review. Use an isolated module with no outputs connected. A debugger halt can freeze outputs and alter watchdog behavior.

```bash
openocd -f interface/cmsis-dap.cfg -f target/rp2040.cfg -c "adapter speed 1000"
# In a second terminal, select the exact ELF for the loaded edition.
arm-none-eabi-gdb DIAG5.1/artifacts/firmware.elf -x tools/swd_inspect.gdb
```

This proposed session halts and inspects. It does not load a file. Check target identity, vector words, watchdog reason and text comparison. If bring-up fails, isolate the module, preserve logs and settings and restore the last independently accepted recovery UF2 via BOOTSEL. Prior DIAG-R1 is the historical recovery candidate in the supplied archive. Verify it and use its own display contract. Reinstalling firmware does not erase settings. Preserve /profile5.dat, /banna4.cfg and /banna_diag_cal.json separately. Do not interpret schemas across editions. If the boot ROM does not enumerate with a verified cable, stop for supervised SWD investigation. Do not erase the chip or connect cameras to diagnose.

[Board](https://docs.wiznet.io/Product/Chip/MCU/W55RP20/w55rp20-evb-pico) · [Debug probe](https://www.raspberrypi.com/documentation/microcontrollers/debug-probe.html) · [RP2040 bring-up](https://datasheets.raspberrypi.com/pico/getting-started-with-pico.pdf) · [Vendor source](https://github.com/WIZnet-ioNIC/WIZnet-ioNIC-micropython/tree/6b84c3dce220abd1cb27eee6a155b3975f5a3f66)

## OP5.2 change after the joystick fault replay

The board wrapper instantiates ScreenedEngine, derived from GuardedEngine. The parent Engine is retained for synthetic comparison. The previously unused **CAM10 / C10** key (KEY-L U2 pin 5, scan bit 9) is a temporary bench hold input. Label it on the emulator fixture. Never confuse it with a camera selection or a safety-rated stop. This is a software interlock on the same chain.

After normal startup consent and selection of CAM1–4, leave controls neutral and fully released at least 50 ms after the operator is armed. Press only C10 while centred. Maintain neutral at least 150 ms, until the held indication is seen. Only then may the emulator see joystick movement. The maximum interval from the press is 2 s. Releasing C10, timeout or another button locks the trial. If the link is potentially active the engine attempts its bounded terminal STOP first. Restart and repeat the checks to begin another trial. This deliberately limits the test window and is unsuitable for normal filming.

A simulated extra 1 kΩ on the high-side joystick contact caused a pan command despite stationary mechanics in the comparison engine. OP5.2 locks when an axis step exceeds 1600 counts per scan, including the tested abrupt fault while C10 is held. Gradual drift during consent still generates pan. Thresholds are provisional. A worsening connector, an intermittent wiper or a false C10 signal could defeat the intent. Do not use extra dead band to declare the fault solved. Require independent movement consent, a hardware stop and validated plausibility coverage before live use.
