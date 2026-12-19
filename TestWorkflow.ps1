$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
Push-Location $PSScriptRoot
try {
    $py="$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
    $gitdir=Split-Path (Split-Path (Get-Command git).Source)
    $shell="$gitdir/usr/bin/sh.exe"
    if(!(Test-Path $shell)){$shell=(Get-Command bash.exe).Source}
    & ../Builds/actionlint.exe .github/workflows/linux-deps.yml
    foreach($f in Get-ChildItem *.sh,ci/*.sh){
        & $shell -n $f.FullName
    }
    & $py -m compileall -q ci tests prepare.py runtime.py lime.py devices.py media.py
    & $py ci/libraries.py --verify
    & $py ci/engine.py --check
    & $py tests/symbols.py build/psych-partial.o
    & $py tests/preflight.py
    Write-Host 'Local checks passed. No remote action was started.'
} finally {Pop-Location}
