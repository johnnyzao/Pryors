"""Check the real TestZone dispensary tables, inventory cells, stacks and display assignments."""
import json
from pathlib import Path
import subprocess
import tempfile
from town_loot import ROOT, compiler, game, fits, picture


def test_stock():
    folder = ROOT / "Assets/Environments/Pharmacy/Hall/inside"
    models = [f["model"] for f in json.loads((folder / "fixtures.json").read_text())]
    with tempfile.TemporaryDirectory(prefix="pharmacy-stock-", dir=ROOT / "output") as tmp:
        cpp = Path(tmp) / "Stock.cpp"
        cpp.write_text("""
#include <cmath>
#include <cstdio>
struct FVector
{
    double X,Y,Z;
    FVector operator-(FVector B) const { return {X-B.X,Y-B.Y,Z-B.Z}; }
};
struct FMath { static double Abs(double D) { return std::abs(D); } };
#include "PryorsDispensary.h"
int main()
{
    using namespace PryorsDispensary;
    if (!Inside({10000.,12800.,0.}) || Inside({0.,13200.,0.}) || Inside({5000.,13200.,0.})) return 1;
    const int Models[]={""" + ",".join(map(str, models)) + """};
    int Twins[64]={}, Index=0;
    for (int Model:Models)
    {
        const auto* Set=Goods(Model,Twins[Model]++);
        if (!Set || !Set->Picks[0].Kind) return 2;
        for (auto Pick:Set->Picks)
        {
            if (!Pick.Kind) break;
            std::printf("%d %d %d %d\\n",Index,Pick.Kind,Pick.Low,Pick.High);
        }
        ++Index;
    }
}
""")
        headers = ROOT / "Source/Pryors/Gameplay/Modes/Simulation"
        cmd = (compiler() + f'cl.exe /nologo /std:c++20 /utf-8 /W4 /WX /EHsc /I"{headers}" "{cpp}" '
               f'/Fo"{tmp}\\\\" /Fe"{tmp}\\stock.exe" && "{tmp}\\stock.exe"')
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        assert not result.returncode, result.stdout + result.stderr
        items = game()
        fixtures = [[] for _ in models]
        for line in result.stdout.splitlines():
            if not line or not line[0].isdigit():
                continue
            index, kind, low, high = map(int, line.split())
            assert 0 < low <= high <= items[kind][3], (kind, low, high)
            assert (ROOT / "Content/Pryors" / (picture(kind, 0, []) + ".uasset")).is_file(), kind
            fixtures[index].append(kind)
    shown = 0
    for model, stock in zip(models, fixtures):
        assert stock and fits([items[kind][:2] for kind in stock]), (model, stock)
        if model in (10, 11, 17, 36):
            assert set(stock) <= {17, 20, 21, 114, 119}
            assert len(stock) <= {10: 15, 11: 8, 17: 10, 36: 4}[model]
            shown += len(stock)
    count = sum(map(len, fixtures))
    kinds = len(set().union(*fixtures))
    assert (len(fixtures), count, shown) == (88, 788, 732), (len(fixtures), count, shown)
    print(f"PASS {len(fixtures)} fixtures, {count} stock entries, {shown} on display, {kinds} kinds")


if __name__ == "__main__":
    test_stock()
