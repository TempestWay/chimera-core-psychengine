$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$env:ZIG_GLOBAL_CACHE_DIR="$PWD/build/zig-cache"
$zig='../Builds/cc/ziglang/zig.exe'
$kit='../Builds/psych-kit'
$cc=@('cc','-target','x86_64-linux-musl','-mcmodel=large','-mno-red-zone','-DCHIMERA_GUEST','-fno-stack-protector','-fno-pic','-fno-pie','-D_LARGEFILE64_SOURCE','-D_GNU_SOURCE','-g0','-c')
& $zig @cc -DMINIZ_NO_STDIO build/miniz.c -o build/miniz.o
& $zig @cc "$kit/extern/emulibc/emulibc.c" -o build/emulibc.o
& $zig @cc "$kit/source/guest/cxxglue.c" -o build/cxxglue.o
& $zig @cc -Ibuild/devices/sdl/include -DHAVE_LIBC -include stdint.h -include stddef.h -include stdarg.h -include SDL_platform.h build/devices/sdl/src/core/linux/SDL_threadprio.c -o build/threadprio.o
# The Haxe manifest is embedded. Bundle the generated descriptor as a separate program resource too.
$py="$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
& $py -c "import zipfile,pathlib; z=zipfile.ZipFile('build/program.zip','w'); z.writestr(zipfile.ZipInfo('psych/manifest.json'),pathlib.Path('build/PsychEngine/export/release/neko/obj/tmp/manifest/default.json').read_bytes());z.close()"
& $zig @cc '-DPROGRAM_FILES_ZIP="build/program.zip"' build/waterbox/core/program-files.S -o build/program.o
& $zig ld.lld -r build/cne-core.o build/cne-files.o build/cne-seams.o build/coro.o build/miniz.o build/emulibc.o build/cxxglue.o build/threadprio.o build/program.o --whole-archive build/psych-haxe.a build/runtime/runtime.a build/lime/lime.a build/devices/devices.a build/media/media.a --no-whole-archive ../Builds/psych-lua/lib/lua/lib/Linux64/libluajit.a -o build/psych-partial.o
& $py tests/symbols.py build/psych-partial.o




& $py tests/preflight.py
