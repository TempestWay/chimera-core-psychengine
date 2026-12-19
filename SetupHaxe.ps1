. "$PSScriptRoot/HaxeEnv.ps1"
$archives=@{
 'haxe'='haxe-4.3.7-win64.zip'
 'neko'='neko-2.4.1-win64.zip'
 'flxanimate'='768740a56b26aa0c072720e0d1236b94afe68e3e'
 'lime'='lime-8,1,2.zip'
 'openfl'='openfl-9,3,3.zip'
 'flixel'='flixel-5,6,1.zip'
 'flixel-addons'='flixel-addons-3,2,2.zip'
 'hscript-iris'='hscript-iris-1,1,3.zip'
 'hxcpp'='hxcpp-4,3,2.zip'
 'hxp'='hxp-1,3,2.zip'
 'format'='format-3,8,0.zip'
 'tjson'='tjson-1,4,0.zip'
}
New-Item -ItemType Directory -Force $env:HAXELIB_PATH|Out-Null
foreach($lib in $archives.Keys){
 $dest="$tools/$lib"
 if(!(Test-Path "$dest/.unpacked")){
    New-Item -ItemType Directory -Force $dest|Out-Null
    $count=if($lib -in 'haxe','neko','flxanimate','lime','format','hxcpp','tjson'){1}else{0}
    tar -xf "$tools/$($archives[$lib])" -C $dest "--strip-components=$count"
    if($LASTEXITCODE){throw $lib}
    Set-Content "$dest/.unpacked" $archives[$lib]
 }
}
foreach($lib in $archives.Keys){
 if($lib -notin 'haxe','neko'){haxelib dev $lib "$tools/$lib";if($LASTEXITCODE){throw $lib}}
}
haxelib dev linc_luajit (Resolve-Path "$PSScriptRoot/../Builds/psych-lua").Path
haxe --version
haxelib list
