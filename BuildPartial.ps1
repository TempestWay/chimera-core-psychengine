param([int]$Jobs=3)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
Push-Location $PSScriptRoot
try {
    $py="$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
    & ./Check.ps1
    & ./SetupHaxe.ps1
    & ./Generate.ps1
    & ./Library.ps1 -Jobs $Jobs
    foreach($part in 'runtime.py','lime.py','media.py','devices.py'){& $py $part}
    & ./LinkPartial.ps1
} finally {Pop-Location}
