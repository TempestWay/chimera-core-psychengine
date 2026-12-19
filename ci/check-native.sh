#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
kit="$PWD/../Builds/psych-kit"
mesa="$PWD/../Builds/cne-reference/build/mesa"
meson setup "$kit/build/meson-cpp" "$kit" -Dguest_cpp=true
meson compile -C "$kit/build/meson-cpp"
mkdir -p "$mesa"
curl -fsSL --retry 3 https://archive.mesa3d.org/mesa-24.0.9.tar.xz -o build/mesa.tar.xz
echo '51aa686ca4060e38711a9e8f60c8f1efaa516baf411946ed7f2c265cd582ca4c  build/mesa.tar.xz' | sha256sum -c -
tar xJf build/mesa.tar.xz --strip-components=1 -C "$mesa" mesa-24.0.9/include
PSYCH_NATIVE_CHECK=1 bash ci/guest.sh
