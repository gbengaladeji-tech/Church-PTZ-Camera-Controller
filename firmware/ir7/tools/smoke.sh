set -eu
D=$(cd "$(dirname "$0")/.." && pwd)
v=$(realpath "$1")
make -C "$v/ports/unix" -j4 MICROPY_PY_BTREE=0 MICROPY_PY_SSL=0 MICROPY_PY_FFI=0 FROZEN_MANIFEST=
"$v/ports/unix/build-standard/micropython" "$D/src/smoke/check.py" "$v" "$D/src/firmware"
