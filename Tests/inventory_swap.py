"""Trading places in the inventory: runs the rules of PryorsFieldGrid.cpp without opening Unreal.

python Tests/inventory_swap.py
"""
import re
import subprocess
import tempfile
from loot_reveal import ROOT, compiler

SOURCE = ROOT / "Source/Pryors/Gameplay"

SHIM = r'''
#include "%s/Heists/HeistCapacity.h"
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <algorithm>
#include <utility>
#include <vector>
using int32=int; using uint8=std::uint8_t; using uint64=std::uint64_t;
constexpr int32 INDEX_NONE=-1;
#define MoveTemp std::move
struct FPryorsFieldItem { int32 Id=0; uint8 Kind=0,Cell=0; bool bPersonal=false; int32 Count=1; };
template<class T> struct TArray : std::vector<T>
{
    using std::vector<T>::vector;
    int32 Num() const { return int32(this->size()); }
    void Add(const T& V) { this->push_back(V); }
    template<class F> void RemoveAll(F f) { this->erase(std::remove_if(this->begin(),this->end(),f),this->end()); }
    template<class F> const T* FindByPredicate(F f) const { for (auto& V : *this) if (f(V)) return &V; return nullptr; }
    template<class F> T* FindByPredicate(F f) { for (auto& V : *this) if (f(V)) return &V; return nullptr; }
};
// Shapes: 1 is one cell, 2 is wide, 3 is tall, 4 is two by two. 66 is the case, 67 the notes.
struct FTraits { uint8 Width,Height; };
FTraits Traits(uint8 K) { return K==2 ? FTraits{2,1} : K==3 ? FTraits{1,2} : K==4 || K==66 ? FTraits{2,2} : FTraits{1,1}; }
namespace PryorsFieldGrid
{
    constexpr uint8 HotbarCell=255,Case=66,Cash=67;
    constexpr int32 Columns=6,Rows=5,Capacity=30,SeatCells=-1,PouchCapacity=6,PackRows=9,PackLimit=54;
    constexpr uint64 CellBits(int32 Cell,int32 Width,int32 Height)
    {
        if (Cell<0 || Cell>=PackLimit || Width<1 || Height<1 || Cell%%Columns+Width>Columns || Cell/Columns+Height>PackRows) return 0;
        uint64 Bits=0;
        for (int32 Y=0;Y<Height;++Y) Bits|=((uint64(1)<<Width)-1)<<(Cell+Y*Columns);
        return Bits;
    }
    bool FitsPouch(uint8 K) { return K==1 || K==2 || K==Cash; }
    int32 PouchSize(uint8 K) { return K==2 ? 2 : 1; }
    int32 StackLimit(uint8) { return 5; }
    bool FitsUnderSeat(uint8 K,int32 Cell) { return Cell>=0 && Cell<Columns && K!=Case && Traits(K).Height==1; }
    void CompactPouch(TArray<FPryorsFieldItem>&) {}
    bool FitsPouchLimits(const TArray<FPryorsFieldItem>&,int32);
    bool PlaceInPouch(TArray<FPryorsFieldItem>&,int32,FPryorsFieldItem,int32);
    int32 Occupant(const TArray<FPryorsFieldItem>&,const FPryorsFieldItem&,int32);
    bool CanSwap(const TArray<FPryorsFieldItem>&,int32,const TArray<FPryorsFieldItem>&,int32,const FPryorsFieldItem&,int32);
    int32 PouchOccupant(const TArray<FPryorsFieldItem>&,const FPryorsFieldItem&,int32);
    bool CanSwapPouch(const TArray<FPryorsFieldItem>&,int32,const FPryorsFieldItem&,int32,
        const TArray<FPryorsFieldItem>&,int32,const FPryorsFieldItem&,int32);
}
using namespace PryorsFieldGrid;
'''

CHECKS = r'''
#define CHECK(X) do { if (!(X)) { std::printf("FAIL line %d: %s\n",__LINE__,#X); return 1; } } while (0)
using Stock=TArray<FPryorsFieldItem>;
int main()
{
    // One against one, in the same grid and between grids.
    Stock A{{1,1,0},{2,1,5}}, B{{3,1,7}};
    CHECK(Occupant(A,A[0],5)==2 && Occupant(A,A[0],0)==0 && Occupant(A,A[0],9)==0);
    CHECK(CanSwap(A,30,A,30,A[0],5));
    CHECK(CanSwap(A,30,B,30,A[0],7));
    CHECK(!CanSwap(A,30,B,30,A[0],8));
    CHECK(!CanSwap(A,30,A,30,A[0],0));
    // A wide object over a small one: the small one goes back to the corner that was left.
    Stock Wide{{1,2,0},{2,1,8}};
    CHECK(CanSwap(Wide,30,Wide,30,Wide[0],7) && CanSwap(Wide,30,Wide,30,Wide[0],8));
    // The other way round there is no room beside the edge or beside another object.
    CHECK(CanSwap(Wide,30,Wide,30,Wide[1],0));
    Stock Tight{{1,2,0},{2,1,8},{3,1,9}};
    CHECK(!CanSwap(Tight,30,Tight,30,Tight[1],0));
    Stock Edge{{1,2,0},{2,1,11}};
    CHECK(!CanSwap(Edge,30,Edge,30,Edge[1],0));
    // Two objects under the footprint never trade.
    Stock Two{{1,2,0},{2,1,6},{3,1,7}};
    CHECK(Occupant(Two,Two[0],6)==0 && !CanSwap(Two,30,Two,30,Two[0],6));
    // Both landing on each other in the same grid.
    Stock Near{{1,2,0},{2,2,2}};
    CHECK(CanSwap(Near,30,Near,30,Near[0],2) && !CanSwap(Near,30,Near,30,Near[0],1));
    // A small drawer, and the seat of a motorcycle.
    Stock Drawer{{5,1,0}};
    Stock Big{{1,4,0}};
    CHECK(!CanSwap(Big,30,Drawer,2,Big[0],0) && CanSwap(A,30,Drawer,2,A[0],0));
    Stock Tall{{1,3,0}};
    CHECK(!CanSwap(Tall,30,Drawer,SeatCells,Tall[0],0) && CanSwap(A,30,Drawer,SeatCells,A[0],0));
    // The largest backpack and the pockets. What lies below a small grid does not stop the rest.
    Stock Tower{{1,1,53},{2,1,0},{3,1,1}};
    CHECK(CanSwap(Tower,54,Tower,54,Tower[0],0) && CanSwap(Tower,18,Tower,18,Tower[1],1));
    CHECK(!CanSwap(Tower,18,Tower,18,Tower[1],53) && !CanSwap(Tower,54,B,30,Tower[0],40));
    // The case and what sits on a key never trade.
    Stock Bag{{1,66,0}}, Key{{1,1,HotbarCell}};
    CHECK(!CanSwap(Bag,30,B,30,Bag[0],7) && !CanSwap(Key,30,B,30,Key[0],7));
    CHECK(Occupant(Key,A[1],0)==0);
    // Pouch: same size trades, notes stay, and what it refuses stays outside.
    Stock Pouch{{7,1,0},{8,67,1}};
    CHECK(PouchOccupant(Pouch,A[0],0)==7);
    CHECK(CanSwapPouch(A,30,A[0],0,Pouch,2,Pouch[0],0));
    CHECK(!CanSwapPouch(A,30,A[0],1,Pouch,2,Pouch[1],0));
    CHECK(PouchOccupant(Pouch,Tall[0],0)==0 && !CanSwapPouch(Tall,30,Tall[0],0,Pouch,2,Pouch[0],0));
    CHECK(PouchOccupant(Pouch,Wide[0],1)==0);
    Stock Kit{{9,2,0}};
    CHECK(CanSwapPouch(A,30,A[0],0,Kit,2,Kit[0],0));
    CHECK(!CanSwapPouch(Tight,30,Tight[1],0,Kit,2,Kit[0],8));

    // Whatever it allows leaves both grids without overlaps, and nothing is lost.
    unsigned Seed=7;
    const auto Roll=[&](int N) { Seed=Seed*1103515245u+12345u; return int((Seed>>16)%unsigned(N)); };
    int Allowed=0;
    for (int Round=0;Round<20000;++Round)
    {
        Stock G[2]; int Id=0;
        for (int S=0;S<2;++S)
            for (int N=0;N<9;++N)
            {
                FPryorsFieldItem P{++Id,uint8(1+Roll(4)),uint8(Roll(30))};
                auto Next=G[S]; Next.Add(P);
                if (LaidWithin(Next,30,Id)) G[S]=Next;
            }
        const bool Same=Roll(2)!=0;
        if (G[0].empty()) continue;
        const auto Item=G[0][Roll(G[0].Num())];
        const int Cell=Roll(30);
        auto& To=Same ? G[0] : G[1];
        if (!CanSwap(G[0],30,To,30,Item,Cell)) continue;
        ++Allowed;
        const int Other=Occupant(To,Item,Cell), Total=G[0].Num()+G[1].Num();
        auto Back=*To.FindByPredicate([&](const auto& P){ return P.Id==Other; });
        auto Moved=Item; Moved.Cell=uint8(Cell); Back.Cell=Item.Cell;
        TakeOut(G[0],Item.Id); TakeOut(To,Other);
        To.Add(Moved); G[0].Add(Back);
        CHECK(LaidWithin(G[0],30,Other) && LaidWithin(G[1],30,Item.Id) && G[0].Num()+G[1].Num()==Total);
    }
    CHECK(Allowed>500);
    std::printf("PASS / %d random trades and the fixed cases\n",Allowed);
    return 0;
}
'''


def function(text, head):
    """The whole function or helper that starts with this line."""
    start = text.index(head)
    end = re.compile(r"^" + re.match(r" *", text[text.rfind("\n", 0, start) + 1:]).group() + r"\}", re.M).search(text, start).end()
    return text[start:end]


def main():
    grid = (SOURCE / "PryorsFieldGrid.cpp").read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    parts = [function(grid, head) for head in (
        "bool Fits(int32 Cell,const FTraits& Shape,", "bool Overlaps(int32 A,", "bool LaidWithin(", "void TakeOut(",
        "bool PryorsFieldGrid::FitsPouchLimits(", "bool PryorsFieldGrid::PlaceInPouch(", "int32 PryorsFieldGrid::Occupant(",
        "bool PryorsFieldGrid::CanSwap(", "int32 PryorsFieldGrid::PouchOccupant(", "bool PryorsFieldGrid::CanSwapPouch(")]
    (ROOT / "output").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="inventory-swap-", dir=ROOT / "output") as folder:
        source = f"{folder}/swap.cpp"
        with open(source, "w", encoding="utf-8") as file:
            file.write(SHIM % SOURCE.as_posix() + "\n\n".join(parts) + CHECKS)
        command = (compiler() + f'cl.exe /nologo /std:c++20 /utf-8 /W3 /EHsc "{source}" /Fo"{folder}\\\\" /Fe"{folder}\\swap.exe" '
                   f'&& "{folder}\\swap.exe"')
        return subprocess.run(command, shell=True).returncode


if __name__ == "__main__":
    raise SystemExit(main())
