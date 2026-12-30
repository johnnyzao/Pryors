# Root Python launchers also own this name. Fixed copies have independent DLLs.
function New-PryorsStartupGate([string]$Root) {
    $key='Local\PryorsEditorStartup'
    $folder=(Get-Item -LiteralPath $Root).FullName
    if ($folder -match '\\output\\copies\\[123]$' -or !(Test-Path -LiteralPath (Join-Path $folder '.git'))) {
        $hash=[Security.Cryptography.SHA256]::Create()
        try {
            $key+='-'+[BitConverter]::ToString($hash.ComputeHash([Text.Encoding]::UTF8.GetBytes($folder.ToLowerInvariant())))
        } finally { $hash.Dispose() }
    }
    [Threading.Mutex]::new($false,$key)
}
