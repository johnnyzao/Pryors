# Render a repeatable side view. Inspect both tyre contacts in each PNG before accepting the effect.
param([string]$Models='all',[switch]$Plan,[switch]$MaterialOnly,[switch]$StraightBrake,[int]$TimeoutSeconds=240,
      [Alias('DriftSurfaceTest')][ValidateSet('Default','Mixed','Asphalt','Cobbles','Dirt','Sand','Grass')][string]$Surface='Default')
$ErrorActionPreference='Stop'
$surfaceMasks=@{Default=0;Asphalt=1;Cobbles=2;Dirt=4;Sand=8;Grass=16;Mixed=31}
$wanted=$surfaceMasks[$Surface]
$root=Split-Path $PSScriptRoot -Parent
$header=Get-Content -Raw -LiteralPath (Join-Path $root 'Source/Pryors/Gameplay/Vehicles/PryorsCar.h')
$garage=[regex]::Match($header,'GarageCars\[\]\s*=\s*\{([\d, ]+)\}').Groups[1].Value.Split(',')
$bikes=[regex]::Matches([regex]::Match($header,'IsMotorcycle\(\) const [^}]+').Value,'FleetVariant==(\d+)') | ForEach-Object {[int]$_.Groups[1].Value}
$fleet=@($garage | ForEach-Object {[int]$_} | Where-Object {$_ -notin $bikes})
if ($fleet.Count -ne 10) { throw "Unexpected fleet: $fleet" }
$ids=if($Models -eq 'all'){$fleet}else{$Models.Split(',') | ForEach-Object {[int]$_}}
foreach($id in $ids){if($id -notin $fleet){throw "Not a car: $id"}}
$project=Join-Path $root 'Pryors.uproject'
$version=(Get-Content -Raw -LiteralPath $project | ConvertFrom-Json).EngineAssociation
$engine=$env:UE_ROOT
if(!$engine){$engine=(Get-ItemProperty -LiteralPath "HKLM:/SOFTWARE/EpicGames/Unreal Engine/$version").InstalledDirectory}
$editor=Join-Path $engine 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
if(!(Test-Path -LiteralPath $editor)){throw "Missing $editor"}
if($Plan){Write-Output "Development $editor | TestZone / 1280x720 / 60 Hz | models $ids | surface $Surface | mask $wanted";return}
if(!$env:PRYORS_IN_QUEUE){throw 'Use python Tools/RunTest.py -n 1 -- Tests/DriftFX.ps1'}
function Read-DriftLog($path) {
    $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
    $reader=[IO.StreamReader]::new($stream)
    try {return $reader.ReadToEnd()} finally {$reader.Dispose()}
}
Add-Type -AssemblyName System.Drawing
$out=(New-Item -ItemType Directory -Path (Join-Path $root ("output/drift-fx-"+(Get-Date -Format 'yyyyMMdd-HHmmss-fff')))).FullName
Write-Output "Report $out"
$rows=@()
foreach($id in $ids){
    $dir=(New-Item -ItemType Directory -Path (Join-Path $out "car-$id")).FullName
    $log=Join-Path $dir 'solo.log'
    $shot=Join-Path $dir 'DriftFX.png'
    $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
    try { $listener.Start(); $port=$listener.LocalEndpoint.Port } finally { $listener.Stop() }
    $flags='"'+$project+'" /Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0 -game -PryorsWalkthrough -PryorsDrift -CurveDrift -DriftFXSide -PryorsCapture -CurveModel='+$id+' -DriftFXCapture="'+$shot+'" -NoSound -nosplash -nop4 -NoLiveCoding -unattended -NoSteam -NoAnalytics -NoCrashDialog -NoLogTimes -forcelogflush -windowed -ResX=1280 -ResY=720 -ExecCmds="t.MaxFPS 60" -UseFixedTimeStep -FPS=60 -RenderOffscreen -ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384 -ModelContextProtocolPort='+$port+' -UserDir="'+$dir+'\user" -abslog="'+$log+'"'
    if($wanted){$flags+=" -DriftSurfaceTest=$Surface"}
    if($StraightBrake){$flags+=" -DriftBrake"}
    if($MaterialOnly){$flags+=" -DriftMaterialOnly"}
    Set-Content -LiteralPath (Join-Path $dir 'command.txt') -Value $flags
    $proc=$null
    $row=[ordered]@{model=$id;evidence='FAIL';marks=0;smoke=0;png=$false;peak='';path='';kmh='';handling='INCOMPLETE';module='';sha256='';error=''}
    $row.surface=$Surface
    $row.left=0
    $row.right=0
    $row.mixed=0
    try {
        $proc=& (Join-Path $root 'Tools/Invoke-PryorsEditor.ps1') -FilePath $editor -ArgumentList $flags
        $module=$proc.Modules | Where-Object {$_.ModuleName -match '^UnrealEditor-Pryors(-[0-9]+)?\.dll$'} | Select-Object -First 1
        if(!$module){throw 'No loaded Development DLL identified'}
        $row.module=$module.ModuleName
        $row.sha256=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($module.FileName))).Replace("-","")
        $timer=[Diagnostics.Stopwatch]::StartNew()
        do {
            Start-Sleep -Milliseconds 500
            if($timer.Elapsed.TotalSeconds -gt $TimeoutSeconds){throw 'Timed out'}
            $text=if(Test-Path -LiteralPath $log){(Read-DriftLog $log)}else{''}
        } until($text -match 'PRYORS_TEST (PASS|FAIL)\b|Fatal error|Assertion failed' -or $proc.HasExited)
        # The render thread can finish the capture after the handling verdict.
        for($i=0; $i -lt 100 -and !$proc.HasExited -and !(Test-Path -LiteralPath $shot); $i++){
            Start-Sleep -Milliseconds 150
        }
        if(!$proc.HasExited){[void]$proc.WaitForExit(1700)}
        $text=(Read-DriftLog $log)
        if($text -match 'PRYORS_TEST (PASS|FAIL)\b'){$row.handling=$Matches[1]}
        if($text -match "PRYORS_CHECK curve model=$id drop=0 drift=1 peak=([-\d.]+) path=([-\d.]+) kmh=([-\d.]+)"){
            $row.peak=$Matches[1];$row.path=$Matches[2];$row.kmh=$Matches[3]
        }
        foreach($hit in [regex]::Matches($text,"DRIFT_FX model=$id marks=(\d+) smoke=(\d+)")){
            $row.marks=[Math]::Max([int]$row.marks,[int]$hit.Groups[1].Value)
            $row.smoke=[Math]::Max([int]$row.smoke,[int]$hit.Groups[2].Value)
        }
        if($wanted){
            if($text -notmatch "DRIFT_FIXTURE surface=$Surface blocks=\d+"){throw "Missing $Surface fixture"}
            foreach($hit in [regex]::Matches($text,"DRIFT_SURFACES model=$id left=(\d+) right=(\d+) mixed=(\d+)")){
                $row.left=$row.left -bor [int]$hit.Groups[1].Value
                $row.right=$row.right -bor [int]$hit.Groups[2].Value
                $row.mixed=[Math]::Max([int]$row.mixed,[int]$hit.Groups[3].Value)
            }
        }
        if(Test-Path -LiteralPath $shot){
            $bitmap=[Drawing.Bitmap]::new($shot)
            try{
                $values=for($x=80;$x -lt $bitmap.Width;$x+=60){for($y=60;$y -lt $bitmap.Height;$y+=60){$bitmap.GetPixel($x,$y).GetBrightness()}}
                $range=$values | Measure-Object -Minimum -Maximum
                $row.png=($bitmap.Width -eq 1280 -and $bitmap.Height -eq 720 -and ($range.Maximum-$range.Minimum) -gt .08)
            }finally{$bitmap.Dispose()}
        }
        if($text -match 'Fatal error|Assertion failed|Failed to compile Material'){throw $Matches[0]}
        foreach($warning in [regex]::Matches($text,'(?im)^.*missing usage flag.*$')){
            # The TestZone also loads interior props unrelated to the tyres or test surface.
            if($warning.Value -match '/Environments/Interiors/'){Write-Warning $warning.Value;continue}
            throw $warning.Value
        }
        if($wanted -and ($row.left -ne $wanted -or $row.right -ne $wanted -or
            (($Surface -eq 'Mixed') -ne ($row.mixed -gt 0)))){
            throw "Expected $Surface mask $wanted on each tyre, got $($row.left)/$($row.right), split frames $($row.mixed)"
        }
        # Walkthrough checks the unrounded slip and speed for the selected manoeuvre.
        $motion=$row.handling -eq 'PASS' -and $row.peak -ne ''
        if($row.png -and $row.marks -gt 0 -and $row.smoke -gt 0 -and $motion){$row.evidence='PASS'}
    }catch{$row.error=$_.Exception.Message}finally{
        if($proc -and !$proc.HasExited){$proc.Kill();$proc.WaitForExit()}
    }
    $rows+=[pscustomobject]$row
    $rows | Export-Csv -NoTypeInformation -Encoding utf8 -LiteralPath (Join-Path $out 'results.csv')
    Write-Output ($row | ConvertTo-Json -Compress)
}
if(@($rows | Where-Object evidence -ne 'PASS').Count -or @($rows.sha256 | Sort-Object -Unique).Count -ne 1){throw 'Missing FX evidence or mixed builds. Check results.csv.'}
Write-Output 'Handling, FX telemetry and PNG checks passed. Inspect tyre contact and smoke in each PNG.'
