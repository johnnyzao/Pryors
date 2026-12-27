param(
    [Parameter(Mandatory)]$Proc,
    [Parameter(Mandatory)]$Dll,
    [Parameter(Mandatory)][int]$ModuleTimeoutSeconds,
    [switch]$Unattended
)
$ErrorActionPreference='Stop'
try {
    $timer=[Diagnostics.Stopwatch]::StartNew()
    $loaded=$false
    while (!$proc.HasExited) {
        $proc.Refresh()
        if ($proc.Modules.FileName -contains $dll.FullName) { $loaded=$true; break }
        if ($timer.Elapsed.TotalSeconds -ge $ModuleTimeoutSeconds) {
            throw "Could not confirm $($dll.Name) in PID $($proc.Id) within ${ModuleTimeoutSeconds}s. Check the Unreal log."
        }
        Start-Sleep -Milliseconds 250
    }
    if (!$loaded) { throw "Unreal exited before loading $($dll.Name). Exit code $($proc.ExitCode)." }
} catch {
    # The caller only takes ownership after module confirmation. Until then
    # the launcher owns this unattended child, including its log handle.
    if ($unattended -and !$proc.HasExited) { $proc.Kill(); $proc.WaitForExit() }
    throw
}
