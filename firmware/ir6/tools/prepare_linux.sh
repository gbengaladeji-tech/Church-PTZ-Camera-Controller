#!/usr/bin/env bash
# Build tools only. Install within a fresh directory, no system changes.
set -euo pipefail
test "$(uname -sm)" = 'Linux x86_64'
dest=${1:?provide a new absolute directory without spaces}
[[ $dest = /* && $dest != *' '* && ! -e $dest ]]
mkdir -p "$dest"
cd "$dest"
file=arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi.tar.xz
curl -fsSL --retry 2 -o "$file" "https://developer.arm.com/-/media/Files/downloads/gnu/13.3.rel1/binrel/$file"
echo "95c011cee430e64dd6087c75c800f04b9c49832cc1000127a92a97f9c8d83af4  $file" | sha256sum -c -
tar -xf "$file"
python3 -m pip install --target py 'cmake==3.30.5'
printf 'export PATH="%s/%s/bin:%s/py/cmake/data/bin:$PATH"\n' "$dest" "${file%.tar.xz}" "$dest" >activate
echo "Run source $dest/activate"
