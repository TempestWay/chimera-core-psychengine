#!/usr/bin/env bash
# Only builds the native platform dependencies. Does not read game content.
set -euo pipefail

kit="$(cd "$1" && pwd)"
platform="$(cd "$2" && pwd)"
test "$(git -C "$kit" rev-parse HEAD)" = d675069680e060c1307453bc2833b99f3006594e
test "$(git -C "$platform" rev-parse HEAD)" = e9017fc262bd64e65793798d4bb99b887feea0ca
mb="$kit/build/meson-cpp"
test -f "$mb/build.ninja" || meson setup "$mb" "$kit" -Dguest_cpp=true
meson compile -C "$mb"
cd "$platform"
bash waterbox/build-llvm.sh native
bash waterbox/build-llvm.sh guest -m "$kit"
bash waterbox/setup-mesa.sh -n
bash waterbox/setup-mesa.sh -m "$kit"
mesa=build/mesa/build-guest2
test -f "$mb/guest-sysroot/lib/libc.a"
test -f "$mb/guest-sysroot/lib/libstdc++.a"
mapfile -t libs < <(find "$mesa" -name '*.a' | sort)
mapfile -t target < <(find "$mesa/src/gallium/targets/osmesa" -name target.c.o)
test "${#target[@]}" -eq 1
test "${#libs[@]}" -gt 0

