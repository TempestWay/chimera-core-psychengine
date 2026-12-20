param(
    [Parameter(Mandatory)][long]$RunId,
    [ValidateRange(1,36000)][int]$Frames=120,
    [switch]$Replay
)
$ErrorActionPreference='Stop'
$chimera='H:\EMULADORES\chimera Nightly 2026-12-12 (414da0c9)'
$runner=Join-Path $chimera 'bin/chimera-run.exe'
if(!(Select-String -LiteralPath "$chimera/BUILD.txt" -SimpleMatch '414da0c9bec8a994f3ed41e0c2044f04c3d8afdb')){throw 'Expected Chimera 12/12'}
$base=(Resolve-Path "$PSScriptRoot/../Builds").Path
$folder="$base/psych-original"
$name='sonicthefunk101_40675.zip'
$local=Join-Path $folder $name
if(!(Test-Path -LiteralPath $local)){
    New-Item -ItemType Directory -Force $folder | Out-Null
    Copy-Item -LiteralPath "$PSScriptRoot/../$name" -Destination $local
}
if((Get-FileHash -LiteralPath $local).Hash -ne '5BA7EDD32D362CAE5BEE45972557F50CB4A6ECACE5A04091B9412229A5D937F9'){
    throw 'Unexpected game ZIP'
}
Push-Location "$base/psych-run-$RunId"
try {
    $core='psychengine.chimeraCore'
    $project='sonic.chimeraProject'
    if(!(Test-Path $project)){
        & $runner --new-project $project $core --file "assets=$local"
        if($LASTEXITCODE){throw 'Project creation failed'}
    }
    $label="boot-$Frames"
    $options=@('--record',"$label.txt")
    if($Replay){
        $movie="$label.txt"
        if(!(Test-Path $movie)){throw 'Run the recording test first'}
        $label="replay-$Frames"
        $project="$label.chimeraProject"
        if(!(Test-Path $project)){
            & $runner --new-project $project $core --file "assets=$local" --movie $movie
            if($LASTEXITCODE){throw 'Replay creation failed'}
        }
        $options=@()
    }
    & $runner --project $project $core --files $folder --cache-dir cache --frames $Frames --screenshot "$($Frames-1)=$label.tga" --meta "$label.json" @options 2>&1 |
        Tee-Object -FilePath "$label.log" | Select-Object -Last 16
    if($LASTEXITCODE){throw "Guest failed. See $PWD/$label.log"}
    if(Select-String -LiteralPath "$label.log" -Pattern 'the program ended|the core crashed|0 will run'){
        throw "Guest stopped early. See $PWD/$label.log"
    }
    Get-FileHash "$label.tga" | Format-List
} finally {Pop-Location}
