"""Run after the combined Development build through Tools/RunTest.py -n 2."""
import tempfile
import time
import hashlib
import open_bay as bay

assert bay.args.development
bay.folder=bay.Path(tempfile.mkdtemp(prefix='porto-l1-live-',dir=bay.OUTPUT))
print(bay.folder,flush=True)
module=bay.ROOT/'Binaries/Win64/UnrealEditor-Pryors.dll'
sources=['Source/Pryors/Gameplay/Heists/PryorsL1.cpp','Source/Pryors/Tests/PryorsL1Test.cpp']
assert module.stat().st_mtime>max((bay.ROOT/f).stat().st_mtime for f in sources)
(bay.folder/'module.sha256').write_text(hashlib.sha256(module.read_bytes()).hexdigest())
opts=['-multiprocess','-NoAssetRegistryCacheWrite','-NoSaveConfig']
def wait(name,marker):
    log=bay.folder/(name+'.log')
    deadline=time.monotonic()+240
    while time.monotonic()<deadline and bay.sessions[name].poll() is None:
        if log.exists() and marker in log.read_text('utf8',errors='replace'):
            return
        time.sleep(1)
    raise RuntimeError((name,marker,bay.tail(name)[-10:]))

try:
    bay.start('host','/Game/Pryors/Maps/PortoGaia?listen?Profile=0',f'-port={bay.args.port}','-MULTIHOME=127.0.0.1','-PryorsL1Check',*opts)
    wait('host','L1_RESIDENCE')
    bay.start('guest',bay.endpoint,'-PryorsL1Check',*opts)
    wait('guest','L1_RESIDENCE')
    wait('host','L1_RESULT')
    wait('guest','L1_CLIENT_RESULT')
    guest=(bay.folder/'guest.log').read_text('utf8',errors='replace')
    print(*[s for s in guest.splitlines() if 'L1_' in s],sep='\n')
    result=bay.re.search(r'L1_CLIENT_RESULT floors=(\d+) views=(\d+) errors=0\b',guest)
    assert 'L1_GUEST crossings=4' in guest and result
    assert int(result[1])>=12 and int(result[2])==4*int(result[1])
    assert 'could not resolve the new relative movement base actor' not in guest
    log=(bay.folder/'host.log').read_text('utf8',errors='replace')
    print(*[s for s in log.splitlines() if 'L1_' in s],sep='\n')
    assert 'L1_CACHES count=4 mask=15' in log and bay.re.search(r'L1_RESULT views=[1-9]\d* errors=0\b',log)
finally:
    for name in list(bay.sessions):bay.retire(name)
