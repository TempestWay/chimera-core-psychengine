#!/usr/bin/env bash
# Use the miniBox compiler wrappers for every object, including the Lua VM.
set -euo pipefail
cd "$(dirname "$0")/.."
deps="$(cd ../Builds && pwd)"
platform="$deps/cne-reference"
kit="$deps/psych-kit"
mb="$kit/build/meson-cpp"
sr="$mb/guest-sysroot"
lime="$deps/psych-lime/project"
tools="$(bash "$platform/waterbox/toolchain.sh" guest -m "$kit")"
export GUEST_TOOLS="$tools" PSYCH_DRIVER="$PWD/ci/guest_driver.py"
chmod +x "$PSYCH_DRIVER"
bash "$platform/waterbox/fetch-miniz.sh"
mkdir -p build/guest "$platform/build/cpp-assets"
bash "$platform/waterbox/make-program-files.sh"
if [[ ${PSYCH_CLASSES_READY:-0} == 1 ]]; then
    test -s build/haxe-objects/haxe.a
else
    python3 ci/engine.py
fi
for part in runtime lime media devices; do
    python3 "$part.py" || { find "build/$part" -name '*.log' -size +0 -print -exec head -n 15 {} \; ; exit 1; }
done
python3 tests/preflight.py
# GC64 is required for allocations at guest addresses above 4 GiB.
make -C "$deps/psych-luajit-source/src" -j3 BUILDMODE=static HOST_CC=gcc \
    STATIC_CC="$tools/gcc" TARGET_CC="$tools/gcc" TARGET_SYS=Linux \
    XCFLAGS="-DLUAJIT_ENABLE_GC64 -DLUAJIT_DISABLE_JIT" libluajit.a
inc=(-Ibuild/waterbox/core -I"$platform/build/deps/miniz" -I"$lime/lib/sdl/include"
     -I"$lime/lib/sdl/include/configs/linux" -I"$platform/build/mesa/include"
     -I"$lime/lib/openal/include" -I"$kit/source/guest/include" -I"$kit/extern/jsmn" -I"$kit/extern/emulibc")
objs=()
for src in build/waterbox/core/{cne-files,cne-seams,coro}.c "$platform/build/deps/miniz/miniz.c" "$platform/waterbox/jit-symbols.c"; do
    dst="build/guest/$(basename "$src").o"
    "$tools/gcc" -std=gnu11 -O2 -D_LARGEFILE64_SOURCE -DMINIZ_NO_STDIO "${inc[@]}" -c "$src" -o "$dst"
    objs+=("$dst")
done
"$tools/gcc" -O2 -DHAVE_LIBC -Ibuild/devices/sdl/include -include stdint.h -include stddef.h -include stdarg.h -include SDL_platform.h \
    -c build/devices/sdl/src/core/linux/SDL_threadprio.c -o build/guest/prio.o
"$tools/gcc" -c "-DPROGRAM_FILES_ZIP=\"$platform/build/program-files.zip\"" build/waterbox/core/program-files.S -o build/guest/program.o
"$tools/g++" -std=gnu++17 -O2 -include stdint.h -D_LARGEFILE64_SOURCE "${inc[@]}" -c build/waterbox/core/cne-core.cpp -o build/guest/core.o
objs+=(build/guest/{prio,program,core}.o)
if [[ ${PSYCH_NATIVE_CHECK:-0} == 1 ]]; then
    echo "Native compilation checks passed. Link and packaging omitted."
    exit 0
fi
mesa="$platform/build/mesa/build-guest2"
mapfile -t target < <(find "$mesa/src/gallium/targets/osmesa" -name target.c.o)
test "${#target[@]}" = 1
mapfile -t libs < <(find "$mesa" -name '*.a' | sort)
wraps=()
for sym in fopen fopen64 open open64 opendir readdir readdir64 closedir mkdir rmdir unlink remove rename \
    access stat lstat stat64 lstat64 getcwd chdir realpath getpwuid clock_gettime gettimeofday time localtime localtime_r \
    mktime rand random srand srandom getenv secure_getenv dlopen dlsym dlclose SDL_GetBasePath SDL_GetPrefPath SDL_GetUserFolder \
    fork vfork system popen posix_spawn posix_spawnp execv execvp execve uname sysconf get_nprocs get_nprocs_conf times clock getpid; do
    wraps+=("-Wl,--wrap=$sym")
done
g++ -specs "$sr/lib/musl-gcc.specs" -static -no-pie -Wl,--eh-frame-hdr,-O2,--no-relax,--strip-debug,-z,stack-size=8388608 \
    -T "$kit/source/guest/linkscript.T" -Wl,-u,pthread_mutexattr_init,-u,pthread_mutexattr_settype,-u,pthread_mutexattr_destroy \
    -Wl,-u,pthread_once,-u,pthread_cond_wait,-u,pthread_cond_broadcast,-u,pthread_key_create \
    -o build/guest/core.wbx "${objs[@]}" -Wl,--start-group \
    build/haxe-objects/haxe.a build/runtime/runtime.a build/lime/lime.a build/devices/devices.a build/media/media.a \
    "$deps/psych-luajit-source/src/libluajit.a" "${target[@]}" "${libs[@]}" "$platform"/build/llvm-guest/lib/libLLVM*.a \
    -Wl,--end-group "$mb/source/guest/"{cxxglue,emulibc}.c.o "${wraps[@]}" -L"$sr/lib" -lstdc++ -lm -lgcc -lgcc_eh -lc
python3 "$kit/source/guest/wbx-tp-rewrite.py" build/guest/core.wbx
nm -g build/guest/core.wbx | grep ' R __wbx_machine_spec$'
sh "$kit/source/guest/check-wbx.sh" build/guest/core.wbx
python3 ci/package.py

