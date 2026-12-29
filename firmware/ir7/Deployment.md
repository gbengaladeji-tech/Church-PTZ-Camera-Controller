# W55RP20-EVB-PICO · IR8.1 build and verification

HOLD. Do not flash a controller. Never connect USB and DC simultaneously. The build itself needs no hardware. GPIO15 defaults low. OP has no working board transmitter. DIAG has no camera transport. Both are candidates for independent review only. The archived IR6 build remains separate and must never be used to bypass these restrictions.

## Repeat the build

Use Linux x86-64, curl, tar, gzip, xz, sha256sum, Bash, Git (patch application), GNU Make, native GCC/G++, Python 3 with pip and a directory without spaces. Use Arm GNU 13.3.Rel1, CMake 3.30.5, and the pinned archives in Archives.lock. Includes WIZnet's MicroPython port at 6b84c3dc, RP2040 SDK, TinyUSB, lwIP, Mbed TLS, WIZnet I/O library, micropython-lib and picotool. Host tests require only Python 3.10+ except the browser replay (Playwright and Chromium). Optional read-only banner tool needs pyserial 3.5. For USB terminal use a local serial monitor such as minicom. SWD requires a CMSIS-DAP probe, Raspberry Pi-compatible OpenOCD and arm-none-eabi-gdb or gdb-multiarch. Avoid mixing host headers with ARM newlib. Keep the supplied notices. Review licensing before distribution.

Run in a disposable copy. No new target images are supplied. Do not install the parent images as a substitute.

```sh
work=$(mktemp -d)
bash tools/prepare_linux.sh "$work/toolchain"
source "$work/toolchain/activate"
for build in a b; do
  bash tools/rebuild.sh "$work/$build" || { result=$?; [ "$result" = 3 ] && [ -s "$work/$build/candidate-hashes.txt" ] || exit 1; }
  test "$(wc -l < "$work/$build/candidate-hashes.txt")" = 2 || exit 1
  python3 -B verify_images.py "$work/$build/out/op" OP8.1 || exit 1
  python3 -B verify_images.py "$work/$build/out/diag" DIAG8.1 || exit 1
done
for build in op diag; do
  for ext in bin uf2; do
    cmp "$work/a/out/$build/firmware.$ext" "$work/b/out/$build/firmware.$ext" || exit 1
  done
done
```

Until independent verification, rebuild.sh exits 3 at the end for an unpinned pair. Compare hashes, module separation and image bounds before requesting review. Do not self-approve hashes. No script performs deployment.
