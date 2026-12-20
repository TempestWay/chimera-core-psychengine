param([string[]]$Units=@('PsychState','states/PlayState','Main','backend/Mods','backend/Conductor','states/TitleState','psychlua/FunkinLua','psychlua/HScript','linc_lua','ApplicationMain','lime/_internal/backend/native/NativeApplication','lime/_internal/backend/native/NativeCFFI'),[int]$Jobs=3)
. "$PSScriptRoot/HaxeEnv.ps1"
Push-Location $PSScriptRoot
try {
$env:ZIG_GLOBAL_CACHE_DIR="$PWD/build/zig-cache";$zig=(Resolve-Path ../Builds/cc/ziglang/zig.exe).Path; $flags=@('c++','-target','x86_64-linux-musl','-mcmodel=large','-mno-red-zone','-DCHIMERA_GUEST','-fno-pic','-fno-pie','-std=c++17','-DHX_LINUX','-DHXCPP_VISIT_ALLOCS','-fno-stack-protector','-ffp-contract=off','-g0','-DHXCPP_M64','-DHXCPP_API_LEVEL=430','-DHX_SMART_STRINGS','-DSTATIC_LINK','-DHXCPP_STACK_TRACE','-DHXCPP_STACK_LINE','-DHXCPP_CHECK_POINTER','-Ibuild/cpp/include',"-I$tools/hxcpp/include",'-I../Builds/psych-lua/linc','-w','-c'); 
New-Item -ItemType Directory -Force build/objects |Out-Null
# Clang defines NULL as nullptr. These four Lua debug fields are int in lua.h.
$lua=Get-Content ../Builds/psych-lua/linc/linc_lua.cpp -Raw
$lua -replace '(dbg\.(?:linedefined|lastlinedefined|currentline|nups) != )NULL','${1}0'|Set-Content build/objects/linc_lua.cpp
$errors=@($Units|ForEach-Object -Parallel {
    $unit=$_
    $src=if($unit -eq 'linc_lua'){'build/objects/linc_lua.cpp'}else{"build/cpp/src/$unit.cpp"}
    $name=$unit.Replace('/','_')
    $argsCC=$using:flags
    & $using:zig @argsCC $src -o "build/objects/$name.o" 2>"build/objects/$name.log"
    if($LASTEXITCODE){$unit}
} -ThrottleLimit $Jobs)
if($errors.Count){throw "Failed C++ units (see build/objects logs): $errors"}
Write-Host "Compiled $($Units.Count) guest translation units for x86_64-linux-musl"
} finally {Pop-Location}


