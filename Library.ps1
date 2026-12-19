param([int]$Jobs=3)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    [xml]$manifest=Get-Content build/cpp/Build.xml -Raw
    $sources=@(foreach($group in $manifest.xml.files){
        if($group.id -in 'haxe','__lib__','__resources__'){
            foreach($entry in $group.SelectNodes('file')){if($entry.name -like 'src/*'){$entry.name}}
        }
    })
    if($sources.Count -lt 1000 -or $sources -contains 'src/__main__.cpp'){throw 'Invalid library inputs'}
    New-Item -ItemType Directory -Force build/cpp/src/batches|Out-Null
    $batches=[Collections.Generic.List[string]]::new()
    $lines=[Collections.Generic.List[string]]::new()
    $size=0
    # These shaders use the same private C++ class for onError. Keep one separate.
    $shader="shaders/ErrorHandledShader"
    foreach($file in $sources){
        if($file -eq "src/$shader.cpp"){continue}
        $length=(Get-Item "build/cpp/$file").Length
        $lines.Add('#include "../'+$file.Substring(4)+'"')
        $size+=$length
        if($size -gt 1250000 -or $lines.Count -ge 75 -or $file -eq $sources[-1]){
            $key='batches/unit{0:D3}' -f $batches.Count
            Set-Content "build/cpp/src/$key.cpp" $lines
            $batches.Add($key)
            $lines.Clear()
            $size=0
        }
    }
    $batches.Add($shader)
    $batches.Add('linc_lua')
    Write-Host "$($sources.Count) C++ sources, $($batches.Count) batches including Lua"
    & ./CompileCpp.ps1 -Units $batches.ToArray() -Jobs $Jobs
    $objects=@($batches|ForEach-Object {"build/objects/$($_.Replace('/','_')).o"})
    & ../Builds/cc/ziglang/zig.exe ar rcs build/psych-haxe.next.a @objects
    if($LASTEXITCODE){throw 'Archive failed'}
    Move-Item -LiteralPath build/psych-haxe.next.a -Destination build/psych-haxe.a -Force
} finally {Pop-Location}


