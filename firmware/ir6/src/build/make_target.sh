#!/usr/bin/env bash
# Run against the exact vendor tarball + submodules, patched as described in Build.md
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
vendor=$(realpath "$1")
picotool=$(realpath "$2")
out=$(realpath -m "$3")
export SOURCE_DATE_EPOCH=1797638400 TZ=UTC LC_ALL=C
b=W55RP20_EVB_PICO
make -C "$vendor/mpy-cross" -j6
for type in op diag;do
 m=manifest
 if [ "$type" = diag ];then m=diag;fi
 cmake -S "$vendor/ports/rp2" -B "$out/$type" -DMICROPY_BOARD="$b" -DMICROPY_BOARD_DIR="$vendor/ports/rp2/boards/$b" -DPICO_BUILD_DOCS=0 -DFETCHCONTENT_SOURCE_DIR_PICOTOOL="$picotool" -DMICROPY_FROZEN_MANIFEST="$root/build/$m.py"
 cmake --build "$out/$type" --parallel 6
done
