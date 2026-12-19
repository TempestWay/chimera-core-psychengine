param([string]$Kit="../Builds/psych-kit",[string]$Zig="../Builds/cc/ziglang/zig.exe")
$ErrorActionPreference='Stop'
$env:ZIG_GLOBAL_CACHE_DIR="$PWD/build/zig-cache"
if((git -c "safe.directory=$((Resolve-Path $Kit).Path.Replace('\','/'))" -C $Kit rev-parse HEAD) -ne 'd675069680e060c1307453bc2833b99f3006594e'){throw 'Unexpected miniBox revision'}
$lib="../Builds/psych-lime/project/lib"
$includes=@("-I$lib/sdl/include","-I$lib/sdl/include/configs/linux","-I$lib/openal/include","-Ibuild/mesa-24.0.9/include")
foreach($unit in 'cne-files','cne-seams','coro'){
 & $Zig cc -target x86_64-linux-musl -mcmodel=large -mno-red-zone -fno-stack-protector -DCHIMERA_GUEST -fno-pic -fno-pie -DCHIMERA_CORE -D_LARGEFILE64_SOURCE -Ibuild @includes "-I$Kit/source/guest/include" "-I$Kit/extern/jsmn" "-I$Kit/extern/emulibc" -c "build/waterbox/core/$unit.c" -o "build/$unit.o"
 if($LASTEXITCODE){throw "Failed to compile $unit"}
}

& $Zig c++ -target x86_64-linux-musl -std=c++17 -include stdint.h -Wno-macro-redefined -mcmodel=large -mno-red-zone -fno-stack-protector -DCHIMERA_GUEST -fno-pic -fno-pie -DCHIMERA_CORE -D_LARGEFILE64_SOURCE -Ibuild @includes "-I$Kit/source/guest/include" "-I$Kit/extern/jsmn" "-I$Kit/extern/emulibc" -c build/waterbox/core/cne-core.cpp -o build/cne-core.o
if($LASTEXITCODE){throw 'Failed to compile platform'}


