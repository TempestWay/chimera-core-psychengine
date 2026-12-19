$ErrorActionPreference='Stop'
$tools=(Resolve-Path "$PSScriptRoot/../Builds/psych-tools").Path
$env:PATH="$tools/haxe;$tools/neko;$env:PATH"
$env:HAXE_STD_PATH="$tools/haxe/std"
$env:HAXELIB_PATH="$tools/libs"
$env:NEKOPATH="$tools/neko"
$env:HXCPP_CONFIG="$tools/.hxcpp_config.xml"
$env:LIME_CONFIG="$tools/lime-config.xml"
if(!(Test-Path $env:LIME_CONFIG)){Set-Content $env:LIME_CONFIG "<config/>"}
