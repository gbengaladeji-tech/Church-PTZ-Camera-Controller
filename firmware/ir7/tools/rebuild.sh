#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")/.." && pwd)
cd "$D"
w=$(realpath -m "${1:?Pass a new absolute build directory}")
[[ ! -e $w && $w != *' '* ]]
mkdir -p "$w"
cd "$w"
# Download each commit separately. Reject any changed archive before extraction.
while read -r sha url;do
 n=$(basename "$(dirname "$(dirname "$url")")")
 case "$n" in
  WIZnet-ioNIC-micropython) dest=vendor ;;
  picotool) dest=picotool ;;
  wiznet_ioLibrary_Driver) dest=vendor/lib/wiznet5k ;;
  *) dest="vendor/lib/$n" ;;
 esac
 if [ -f "$D/vendor_cache/$n.tgz" ]; then cp "$D/vendor_cache/$n.tgz" "$n.tgz"; else
 curl -fsSL --retry 2 "$url" -o "$n.tgz"
 fi
 echo "$sha  $n.tgz" | sha256sum -c -
 mkdir -p "$dest"
 tar -xf "$n.tgz" --strip-components=1 -C "$dest"
done < "$D/Archives.lock"
(cd vendor; git apply "$D/src/build/bench-startup.patch")
(cd vendor; git apply "$D/src/build/explicit-board-module-order.patch")
python3 "$D/src/build/web.py"
bash "$D/src/build/make_target.sh" "$w/vendor" "$w/picotool" "$w/out"
for v in DIAG7.0 OP7.0;do
 s=op; if [[ $v == DIAG* ]]; then s=diag; fi
 python3 "$D/verify_images.py" "$w/out/$s" "$v"
 sha=$(sha256sum "$w/out/$s/firmware.uf2" | cut -d" " -f1)
 grep -Fx "$sha  $v" "$D/Expected_UF2.txt"
 if [ -e "$D/$v/artifacts/firmware.uf2" ];then cmp "$D/$v/artifacts/firmware.uf2" "$w/out/$s/firmware.uf2";fi
done
