# Called on the queue thread. All state belongs to this entry.
param([string]$Project,[string]$Ticket,[string]$Queue,[string]$Engine,[hashtable]$State,[switch]$Stop)
$ErrorActionPreference='Stop'
if (!$State) {
    $State=@{}
    $Project=(Get-Item -LiteralPath $Project).FullName
    if (!$Engine) { $Engine='E:\EpicGames\UE_5.9\Engine' }
    $Queue='Pryors-Build-'+([BitConverter]::ToString([Security.Cryptography.SHA1]::Create().ComputeHash(
        [Text.Encoding]::UTF8.GetBytes($Engine.ToLowerInvariant()))) -replace '-').Substring(0,16)
    $Ticket=$Project
    $argsForCheck=@{Project=$Project;Ticket=$Ticket;Queue=$Queue;Engine=$Engine;State=$State}
    try {
        do {
            & $PSCommandPath @argsForCheck
            if ($State.Process) { Start-Sleep -Milliseconds 100 }
        } while ($State.Process)
    } finally { & $PSCommandPath @argsForCheck -Stop }
    if ($State.Code -eq 23) { exit 23 }
    exit 0
}
try {
    if (!$State.Process -and !$Stop -and !$State.Done) {
        if (!$State.Memory) {
            Add-Type -AssemblyName Microsoft.VisualBasic
            $State.Memory=[Microsoft.VisualBasic.Devices.ComputerInfo]::new()
            $State.Lock=[Threading.Mutex]::new($false,"Local\$(Split-Path -Leaf $Queue)-Check")
        }
        if ($State.Memory.AvailablePhysicalMemory -lt 4608MB) { return }
        try { $State.Held=$State.Lock.WaitOne(0) }
        catch [Threading.AbandonedMutexException] { $State.Held=$true }
        if (!$State.Held) { return }
        $State.Done=$true
        $info=[Diagnostics.ProcessStartInfo]::new('python.exe',
            ('-B -X utf8 "{0}\CheckSources.py" "{1}" "{2}" "{3}" {4}' -f $PSScriptRoot,$Project,$Ticket,$Engine,$PID))
        $info.UseShellExecute=$false
        $info.CreateNoWindow=$true
        $info.RedirectStandardOutput=$true
        $info.StandardOutputEncoding=[Text.Encoding]::UTF8
        $info.RedirectStandardError=$true
        $State.Clock=[Diagnostics.Stopwatch]::StartNew()
        $State.Process=[Diagnostics.Process]::Start($info)
        $State.Report=$State.Process.StandardOutput.ReadToEndAsync()
        $State.Errors=$State.Process.StandardError.ReadToEndAsync()
    }
    $p=$State.Process
    if ($p -and $p.HasExited) {
        $State.Code=$p.ExitCode
        if ($p.ExitCode -in 0,23 -and $State.Report.IsCompleted -and $State.Report.Result) {
            Write-Host $State.Report.Result.TrimEnd()
        }
        $Stop=$true
    }
    if ($p -and ($State.Clock.Elapsed.TotalSeconds -ge 55 -or $State.Memory.AvailablePhysicalMemory -lt 4352MB)) {
        $Stop=$true
    }
} catch { $Stop=$true }
finally {
    if ($Stop) {
        $State.Done=$true
        if ($State.Process) {
            try { if (!$State.Process.HasExited) { $State.Process.Kill() } } catch {}
            $State.Process.Dispose()
            $State.Process=$null
        }
        if ($State.Held) { $State.Lock.ReleaseMutex(); $State.Held=$false }
        if ($State.Lock) { $State.Lock.Dispose(); $State.Lock=$null }
    }
}
