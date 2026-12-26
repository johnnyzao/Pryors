#include "../Source/Pryors/Gameplay/Heists/Missions/Campaign.h"
#include <cassert>
#include <initializer_list>
#include <cstdio>
#include <vector>
using namespace BayHeists::Campaign;

int main()
{
    for (int Id=1;Id<=21;++Id)
    {
        assert(Allowed(0,Id)+Allowed(1,Id)+Allowed(2,Id)==1);
        assert(Prize(Job(Id),90000)==0);
    }
    assert(!Allowed(0,22) && !Allowed(2,23));
    struct Victims : std::vector<int> { void Add(int Key) { push_back(Key); } };
    Victims Active;
    assert(Register(Active,7) && !Register(Active,7) && Register(Active,8));
    Victims Restart;
    assert(Register(Restart,7) && Restart.size()==1);
    Record Fresh;
    assert(!Fresh.FastCalls() && Fresh.Price(107,0)==0 && Fresh.Price(108,0)==0);
    Fresh.Resolve(FirstNight,true);
    assert(Fresh.Chapter()==1 && Fresh.Price(107,0)==3200);
    Fresh.Resolve(FirstNight,true);
    assert(Fresh.Standing[Ksum]==2);
    Fresh.Resolve(PharmacyRun,true);
    assert(Fresh.FastCalls() && Fresh.Price(106,3000)==2700);
    Fresh.Resolve(Patrol,true);
    assert(Fresh.Chapter()==3 && Fresh.Price(108,0)==3600);
    for (int Side: {1,2})
    {
        Record Case=Fresh;
        Case.Resolve(Side==1 ? LostEvidence : GoodWitness,true);
        Case.Resolve(Side==1 ? InsideJob : RecoveredGoods,true);
        assert(Case.Chapter()==4 && Case.Route==Side);
        Case.Resolve(Side==2 ? InsideJob : RecoveredGoods,true);
        assert(Case.Route==Side && !Case.Wholesale());
        assert(Case.Price(Side==1 ? 108 : 107,0)==0);
        Case.Resolve(Side==1 ? LostEvidence : GoodWitness,true);
        assert(Case.Wholesale() && Case.Price(106,3000)==2550);
        for (int I=0;I<40;++I) Case.Resolve(FirstNight,false);
        assert(Case.Standing[Ksum]==-5);
        for (int I=0;I<40;++I) Case.Resolve(FirstNight,true);
        assert(Case.Standing[Ksum]==2);
    }
    puts("PASS 21 city missions, both story routes, rivalries, recovery, perks and trades");
}
