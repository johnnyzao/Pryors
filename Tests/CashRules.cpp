#include "../Source/Pryors/Gameplay/PryorsCashRules.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
using namespace PryorsCashRules;
int main()
{
    Layout L;
    auto check=[&](int Balance){
        L.Set(Balance);
        int Full=0;
        for (int I=0;I<Slots;++I) { assert(!L.Has(I) || L.Whole(I)); Full+=L.Whole(I); }
        const int Loose=L.Worth(Slots);
        assert(Loose>=0 && Loose<Stack && Full*Count(Stack)+Count(Loose)==Count(Balance));
        assert(L.Balance()==Visible(Balance));
    };
    // Every stack above the table rests on four earlier stacks, and none share a place or leave the 154 x 58 cm top.
    for (int I=0;I<Slots;++I)
    {
        const Spot& S=Spots[I];
        assert(std::abs(S.Y)+7.5<77 && S.X-3.5>-17 && S.X+3.5<41);
        int Support=0;
        for (int J=0;J<Slots;++J)
        {
            const Spot& O=Spots[J];
            if (I!=J && O.Z==S.Z) assert(std::abs(O.X-S.X)>7 || std::abs(O.Y-S.Y)>15);
            if (S.Z-O.Z==Height(Stack) && std::abs(O.X-S.X)<4 && std::abs(O.Y-S.Y)<8) { assert(J<I); ++Support; }
        }
        assert(Support==(S.Z>0 ? 4 : 0));
        if (!S.Z) assert(std::abs(Spots[Slots].X-S.X)>7 || std::abs(Spots[Slots].Y-S.Y)>15);
    }
    for (int I=-Stack;I<=Cap+Stack;I+=500) check(I);
    unsigned Seed=123;
    int Balance=0;
    for (int I=0;I<100000;++I)
    {
        Seed=1664525*Seed+1013904223;
        const int Move=Amount(int(Seed%85000));
        Balance+=(Seed&0x80000000) && Balance>=Move ? -Move : Move;
        check(Balance);
    }
    assert(Height(5000)==.9 && Height(Stack)==9. && Count(500001)==51 && Cap==2100000);
    // One action never takes more than 10 000, never more than there is, and always finishes the pile.
    assert(Take(-1)==0 && Take(0)==0 && Take(1)==1 && Take(9999)==9999 && Take(10000)==10000 && Take(10001)==10000 && Take(Cap)==10000);
    // Nothing leaves from under another stack, and stopping after any action is safe.
    const auto Stands=[](const Layout& Pile)
    {
        for (int I=0;I<Slots;++I)
        {
            if (!Pile.Has(I) || !Spots[I].Z) continue;
            int Support=0;
            for (int J=0;J<Slots;++J) Support+=Pile.Whole(J) && RestsOn(Spots[J],Spots[I]);
            if (Support!=4) return false;
        }
        return true;
    };
    int Actions=0;
    for (int Money=0;Money<=Cap;Money+=15000)
        for (double Y:{-60.,0.,45.})
        {
            L.Set(Money);
            int Expected=Money/Stack*(Stack/Grab)+(Money%Stack+Grab-1)/Grab, Done=0;
            for (int Slot;(Slot=L.Next(Y,65))>=0 || (Slot=L.Next(Y,1000))>=0;++Done)
            {
                const int Before=L.Balance(), Part=PryorsCashRules::Take(L.Worth(Slot));
                assert(Part>0 && Part<=Grab && L.Free(Slot));
                L.Take(Slot,Part);
                assert(L.Balance()==Before-Part && Stands(L));
                // One stack at a time: no second one is opened before the first is gone.
                int Open=0;
                for (int I=0;I<Slots;++I) Open+=L.Has(I) && !L.Whole(I);
                assert(Open<=1);
            }
            assert(!L.Balance() && Done==Expected);
            Actions+=Done;
        }
    // Out of reach, nothing is offered.
    L.Set(Cap);
    assert(L.Next(0,65)>=0 && L.Next(500,65)<0);
    printf("PASS cash layout, support and conservation, 100000 transitions, %d actions\n",Actions);
}
