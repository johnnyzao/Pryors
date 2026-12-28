# Imports the sounds of the hand that takes an object.
$ErrorActionPreference='Stop'
$root=(Get-Item (Join-Path $PSScriptRoot '../../../..')).FullName
$engine=(Get-ItemProperty 'HKLM:/SOFTWARE/EpicGames/Unreal Engine/5.9').InstalledDirectory
$out="$root/output/loot-take-sounds"
New-Item -ItemType Directory -Force $out | Out-Null
$log="$out/import.log"
$opts=@("$root/Pryors.uproject",'-unattended','-nosplash','-nop4','-NoLiveCoding','-NoAnalytics','-multiprocess',"-abslog=$log",'-run=pythonscript',"-script=$root/Tools/Audio/import_support.py",'-NullRHI','-PryorsLootTake')
$p=& "$root/Tools/Invoke-PryorsEditor.ps1" -FilePath "$engine/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" -ArgumentList $opts -WindowStyle Hidden
if(!$p.WaitForExit(280000)){$p.Kill();throw 'timeout'}
Select-String -Path $log -Pattern 'LogPython|Traceback' | Select-Object -Last 14 | ForEach-Object Line
exit $p.ExitCode
