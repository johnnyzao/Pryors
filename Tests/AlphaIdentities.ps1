# Local account fixture for the Alpha room tests. Sourced by AlphaNet.ps1.
function Start-AlphaIdentities {
    # Personal vehicles need distinct verified accounts, including in a local room.
    $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
    $listener.Start()
    try { $identityPort=$listener.LocalEndpoint.Port } finally { $listener.Stop() }
    $api="http://127.0.0.1:$identityPort"
    $script:identityService=Start-Process node -WorkingDirectory $root -WindowStyle Hidden -PassThru -ArgumentList @(
        'Services/Guilds/local/server.mjs','--host','127.0.0.1','--port',$identityPort,'--data',('"' + (Join-Path $dir 'service') + '"'))
    $publicKey=$null
    for ($i=0; $i -lt 50; $i++) {
        if ($identityService.HasExited) { throw 'Local Alpha identity service stopped.' }
        try { $publicKey=(Invoke-RestMethod "$api/v1/key" -TimeoutSec 2).ed25519 } catch { Start-Sleep -Milliseconds 200 }
        if ($publicKey) { break }
    }
    if (!$publicKey) { throw 'Missing Alpha identity service key.' }
    foreach ($peer in 'host','guest') {
        if ($GuestUnverified -and $peer -eq 'guest') { continue }
        $profile=Invoke-RestMethod "$api/v1/players" -Method Post -ContentType 'application/json' -Body (@{alias="Alpha$peer"} | ConvertTo-Json)
        if (!$profile.id -or !$profile.secret) { throw "Missing $peer test account." }
        $profile | Add-Member -NotePropertyMembers @{url=$api;key=$publicKey} -Force
        $folder=New-Item -ItemType Directory -Force -Path (Join-Path $dir "$peer/Saved/Pryors")
        [IO.File]::WriteAllText((Join-Path $folder.FullName 'Guild.json'),($profile | ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
    }
}
