"""Exercise four Porto counters and two cargo trucks in queued Development."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
from pryors_editor import ROOT, run_game


def main():
    if not os.getenv('PRYORS_IN_QUEUE'):
        raise SystemExit('Run with Tools/RunTest.py --editor-root . -n 1 -- python -B Tests/porto_sales.py')
    folder = Path(tempfile.mkdtemp(prefix='porto-sales-', dir=ROOT/'output'))
    log = folder/'game.log'
    engine = Path(os.environ.get('UE_ROOT', 'E:/EpicGames/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    cmd = [str(engine), str(ROOT/'Pryors.uproject'), '/Game/Pryors/Maps/PortoGaia?Profile=0',
           '-game', '-unattended', '-PryorsPortoLootCheck', '-PryorsPortoSaleCheck',
           '-NullRHI', '-nosplash', '-nop4', '-NoSound', '-NoSteam', '-NoLiveCoding',
           '-NoAnalytics', '-FullHouses', '-NoCrashDialog', '-NoMCP', '-multiprocess',
           '-NoSaveConfig', '-NoAssetRegistryCacheWrite', '-forcelogflush',
           f'-abslog={log}', f'-UserDir={folder}/player']
    print(log, flush=True)
    game = run_game(cmd, cwd=ROOT, timeout=300, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    data = log.read_text(encoding='utf-8', errors='replace')
    for line in data.splitlines():
        if 'PORTO_BUYER' in line or 'PORTO_SALES' in line:
            print(line)
    assert game.returncode == 0, game.returncode
    assert 'PORTO_SALES inventory=4 cargo=2' in data
    assert 'PORTO_BUYER PASS stops=6' in data and 'PORTO_BUYER FAIL' not in data
    sales = re.findall(r'PORTO_BUYER sold=(\d+) cargo=([01]) paid=([1-9]\d*)', data)
    assert [int(index) for index, _, _ in sales] == list(range(6))
    assert sum(int(cargo) for _, cargo, _ in sales) == 2


if __name__ == '__main__':
    main()
