"""Heat of the police file: the game and the service must keep the same share of every sale.

python Tests/progress_rules.py
"""
import subprocess
import tempfile
from loot_reveal import ROOT, compiler

# The service lives in the main folder, also when this runs in a copy.
HOME = next(p for p in (ROOT, *ROOT.parents) if (p / "Services/Guilds").is_dir())
SERVICE = """
import { wharfShare } from %r;
let text = '', wrong = 0, lines = 0;
for await (const part of process.stdin) text += part;
for (const line of text.trim().split(/\\r?\\n/)) {
    const [sold, sale, kept] = line.split(' ').map(Number);
    ++lines;
    if (wharfShare(sold, sale) !== kept) { ++wrong; console.log('different', line, wharfShare(sold, sale)); }
}
console.log(`${lines} sales, ${wrong} different`);
process.exit(wrong || !lines ? 1 : 0);
"""

with tempfile.TemporaryDirectory(prefix="heat-", dir=ROOT / "output") as folder:
    build = (compiler() + f'cl.exe /nologo /std:c++20 /utf-8 /W4 /O2 /EHsc "{ROOT / "Tests/HeatRules.cpp"}" '
             f'/Fo"{folder}\\\\" /Fe"{folder}\\heat.exe"')
    subprocess.run(build, shell=True, check=True)
    sales = subprocess.run([f"{folder}\\heat.exe"], capture_output=True, check=True).stdout
    module = (HOME / "Services/Guilds/src/progress.js").as_uri()
    raise SystemExit(subprocess.run(["node", "--input-type=module", "-e", SERVICE % module], input=sales).returncode)
