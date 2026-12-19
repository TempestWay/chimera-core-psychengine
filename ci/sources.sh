#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p ../Builds
cd ../Builds
checkout() {
    local name="$1" repo="$2" revision="$3"
    shift 3
    if [[ ! -e "$name" ]]; then
        git init -q "$name"
        git -C "$name" remote add origin "https://github.com/$repo.git"
        if (( $# )); then
            git -C "$name" sparse-checkout set "$@"
            git -C "$name" config remote.origin.promisor true
            git -C "$name" config remote.origin.partialclonefilter blob:none
        fi
        git -C "$name" fetch --no-tags --depth=1 origin "$revision"
        git -C "$name" checkout --quiet --detach FETCH_HEAD
    fi
    test "$(git -C "$name" rev-parse HEAD)" = "$revision"
}
checkout psych-kit ToolAssisted-run/chimera-common-minibox d675069680e060c1307453bc2833b99f3006594e
checkout cne-reference ToolAssisted-run/chimera-core-codenameengine e9017fc262bd64e65793798d4bb99b887feea0ca
checkout psych-source ShadowMario/FNF-PsychEngine 5c67ced49e5a98535298a6daa3f8f4ec79ac8399 source assets/embed
checkout psych-lua superpowers04/linc_luajit 1906c4a96f6bb6df66562b3f24c62f4c5bba14a7
checkout psych-luajit-source LuaJIT/LuaJIT 3e4a196777450f7db11067e93a17655ba3ee0d53
checkout psych-lime openfl/lime 1c8ecd30eab3f2b5840a9f8abf3887d8be35aa2d project/src project/include
git -C psych-lime submodule update --init --depth 1 --jobs 4 -- project/lib/{sdl,openal,hashlink,ogg,vorbis,zlib,png,jpeg,freetype,harfbuzz,cairo,pixman,lzma,tinyfiledialogs,curl,mbedtls}
