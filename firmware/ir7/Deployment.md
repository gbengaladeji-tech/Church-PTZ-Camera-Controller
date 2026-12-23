# W55RP20-EVB-PICO · IR7.1 build and verification

HOLD. Do not flash a controller. Never connect USB and DC simultaneously. The build itself needs no hardware. GPIO15 defaults low. OP has no working board transmitter. DIAG has no camera transport. Both are candidates for independent review only. The archived IR6 build remains separate and must never be used to bypass these restrictions.

## Repeat the build

Use Linux x86-64, curl, tar, gzip, xz, sha256sum, Bash, Git (patch application), GNU Make, native GCC/G++, Python 3 with pip and a directory without spaces. Use Arm GNU 13.3.Rel1, CMake 3.30.5, and the pinned archives in Archives.lock. Includes WIZnet's MicroPython port at 6b84c3dc, RP2040 SDK, TinyUSB, lwIP, Mbed TLS, WIZnet I/O library, micropython-lib and picotool. Host tests require only Python 3.10+ except the browser replay (Playwright and Chromium). Optional read-only banner tool needs pyserial 3.5. For USB terminal use a local serial monitor such as minicom. SWD requires a CMSIS-DAP probe, Raspberry Pi-compatible OpenOCD and arm-none-eabi-gdb or gdb-multiarch. Avoid mixing host headers with ARM newlib. Keep the supplied notices. Review licensing before distribution.

Run in a disposable copy of this directory. No command in this block connects to hardware.

```bash
set -e
work=$(mktemp -d)
bash tools/prepare_linux.sh "$work/toolchain"
source "$work/toolchain/activate"
bash tools/rebuild.sh "$work/clean"
python3 -B verify_images.py "$work/clean/out/op" OP7.1
python3 -B verify_images.py "$work/clean/out/diag" DIAG7.0
python3 -B -m unittest discover -s src/tests -v
[ ! -e P5/verify_panel.py ] || python3 -B P5/verify_panel.py --candidate
bash tools/smoke.sh "$work/clean/vendor"
```

If a source archive hash changes, stop and review upstream. Builds use two manifests and separate build directories. Rebuild generates webpage.py from web/index.html. The vendor board definition selects the shared wiznet_w5100s_evb_pico SDK descriptor. The actual MicroPython board directory is W55RP20_EVB_PICO and the network selection is W5500. Never select a different board merely because the SDK name appears in metadata. Check the build logs, image hashes and module names before choosing an edition.


The image region ends at 0x100a0000. OP7.1 has 88,576 bytes of padded flash headroom and DIAG7.0 has 97,536. RAM, interrupt timing, power behaviour, display operation and watchdog performance need independent testing. Keep all serial ports disconnected. Changing a saved profile cannot enable hardware TX.

The source archive lock pins eight dependencies. Review the bootstrap before use. The rebuild script checks expected UF2 hashes. A source mismatch needs investigation before any reliance on results. On a fresh source-only checkout pass the output directory and version to verify_images.py as shown. The no-argument version expects private artifacts. Build outputs and SDKs are excluded from the public repository.
