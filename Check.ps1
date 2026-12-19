param(
    [string]$Python="$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe",
    [string]$Zig="../Builds/cc/ziglang/zig.exe",
    [string]$Game="../sonicthefunk101_40675.zip"
)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
Push-Location $PSScriptRoot
try {
    $env:ZIG_GLOBAL_CACHE_DIR="$PWD/build/zig-cache"
    & $Python prepare.py ../Builds/psych-source ../Builds/cne-reference
    if((Get-FileHash ../Builds/miniz.zip).Hash -ne 'ADA38DB0B703A56D3DD6D57BF84A9C5D664921D870D8FEA4DB153979FB5332C5'){throw 'Check miniz 3.0.2'}
    tar -xf ../Builds/miniz.zip -C build miniz.c miniz.h
    & $Zig cc -O1 -Isrc -Ibuild tests/read.c build/miniz.c -o build/read.exe
    & $Python tests/verify.py build/read.exe $Game
    & $Python tests/compare.py ../Builds/PsychEngine-Windows64.zip $Game > build/comparison.txt
    & $Python tests/preflight.py --mesa
    & ./tests/compile.ps1 -Zig $Zig
    Write-Host 'ZIP, binary comparison and C compilation passed. No engine or movie was run.'
} finally { Pop-Location }

