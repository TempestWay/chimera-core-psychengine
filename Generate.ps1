. "$PSScriptRoot/HaxeEnv.ps1"
$PSNativeCommandUseErrorActionPreference=$true
Push-Location "$PSScriptRoot/build/PsychEngine"
try{
 haxelib run lime update linux -64 -release -Dchimera -Dstatic_link -Dforce-synchronous -nocffi
 # Lime selects Neko for cross builds. Its CPP template only changes the output flag.
 $flags=Get-Content export/release/neko/haxe/release.hxml
 if(!($flags -match '^-neko ') -or !($flags -contains '-D linux') -or !($flags -contains '-D no-compilation')){throw 'Unexpected Lime target'}
 $pool=Get-Content "$tools/lime/src/lime/system/ThreadPool.hx" -Raw
 # The macro VM has no __synchronous field. Preserve synchronous execution in the guest.
 New-Item -ItemType Directory -Force export/overlay/lime/system|Out-Null
 $pool.Replace('#if (webassembly || force_synchronous)','#if (webassembly || ((cpp || neko) && force_synchronous))') |Set-Content export/overlay/lime/system/ThreadPool.hx
 # No HTTP backend in miniBox. Keep CFFI registration in sync with the native libraries.
 $flags=$flags|Where-Object {$_ -ne '-D lime-curl'}
 $flags -replace '^-neko .+$','-cpp ../cpp' | Set-Content export/guest.hxml
 Add-Content export/guest.hxml '-cp export/overlay'
 & "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" ../../ci/fonts.py
 & "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" ../../ci/save.py
 haxe export/guest.hxml
 [xml]$manifest=Get-Content ../cpp/Build.xml -Raw
 $count=@($manifest.SelectNodes('//file[starts-with(@name,"src/")]')).Count
 Write-Host "$count C++ sources in hxcpp manifest"
} finally {Pop-Location}

