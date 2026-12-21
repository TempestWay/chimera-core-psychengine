#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
deps="$(cd ../Builds && pwd)"
platform="$deps/cne-reference"
tools="$deps/psych-tools"
mkdir -p "$tools"/{haxe,neko,libs}
fetch_tool() {
    local name="$1" tag="$2" file="$3"
    curl -fsSL --retry 3 -o "$tools/$file" "https://github.com/HaxeFoundation/$name/releases/download/$tag/$file"
    echo "$(cat "$platform/waterbox/sums/${file%.tar.gz}.sha256")  $tools/$file" | sha256sum -c -
    tar -xzf "$tools/$file" -C "$tools/$name" --strip-components=1
}
fetch_tool haxe 4.3.7 haxe-4.3.7-linux64.tar.gz
fetch_tool neko v2-4-1 neko-2.4.1-linux64.tar.gz
python3 ci/libraries.py
export PATH="$tools/haxe:$tools/neko:$PATH"
export LD_LIBRARY_PATH="$tools/neko${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export HAXE_STD_PATH="$tools/haxe/std" HAXELIB_PATH="$tools/libs"
export LIME_CONFIG="$tools/lime-config.xml"
echo '<config/>' > "$LIME_CONFIG"
for lib in lime openfl flixel flixel-addons flxanimate hxcpp hxp hscript-iris tjson format; do
    haxelib dev "$lib" "$tools/$lib"
done
haxelib dev linc_luajit "$deps/psych-lua"
python3 prepare.py "$deps/psych-source" "$platform"
cd build/PsychEngine
haxelib run lime update linux -64 -release -Dchimera -Dstatic_link -Dforce-synchronous -nocffi
mkdir -p export/overlay/lime/system
sed 's/#if (webassembly || force_synchronous)/#if (webassembly || ((cpp || neko) \&\& force_synchronous))/' \
    "$tools/lime/src/lime/system/ThreadPool.hx" > export/overlay/lime/system/ThreadPool.hx
sed -e '/^-D lime-curl$/d' -e 's|^-cpp .*|-cpp ../cpp|' export/release/linux/haxe/release.hxml > export/guest.hxml
grep -qx -- '-cpp ../cpp' export/guest.hxml
grep -qx -- '-D no-compilation' export/guest.hxml
echo '-cp export/overlay' >> export/guest.hxml
python3 ../../ci/fonts.py
python3 ../../ci/save.py
haxe export/guest.hxml
grep -q 'core-fonts/DejaVuSans.ttf' ../cpp/src/openfl/text/_internal/TextEngine.cpp
test -s ../cpp/src/PsychState.cpp
test -s ../cpp/src/psychlua/FunkinLua.cpp
test -s ../cpp/src/psychlua/HScript.cpp
