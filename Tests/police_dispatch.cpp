// Standalone MSVC C++20 with /I Tests/Journey.
#include "Journey/CoreMinimal.h"
#include "../Source/Pryors/Gameplay/Heists/PoliceDispatch.h"
#include <cassert>
#include <cstdio>

#ifdef NDEBUG
#error Keep assertions enabled for the police dispatch test.
#endif

namespace
{
    const FVector Origin(0,0,0), Bank(100,300,50), Shop(120,250,10), Street(120,250,90);

    struct Officer
    {
        BayHeists::PoliceDispatch Dispatch;
        FVector Report=Origin;
        double ReportUntil=0;
        int Updates=0;
        bool Authority=true;
        bool HasAuthority() const { return Authority; }
        void ForceNetUpdate() { ++Updates; }
        void Expect(const FVector& Point,double Until,int Count) const
        {
            assert(FVector::DistSquared(Report,Point)==0.);
            assert(ReportUntil==Until);
            assert(Updates==Count);
        }
    };

    void ConcurrentCalls()
    {
        Officer O;
        auto& D=O.Dispatch;
        D.Record(O,5,36,INDEX_NONE,Bank);
        D.Record(O,5,6,INDEX_NONE,Shop);
        O.Expect(Shop,35,2);
        D.Record(O,10,INDEX_NONE,42,Street);
        D.CloseSite(O,11,6);
        O.Expect(Street,40,3);
        D.CloseSuspect(O,20,42);
        O.Expect(Bank,35,4); // Restoring a call does not renew its deadline.
        D.Step(O,34.99,true);
        O.Expect(Bank,35,4);
        D.Step(O,35,true);
        O.Expect(Origin,0,5);
        D.Step(O,36,true);
        O.Expect(Origin,0,5);
    }

    void CameraAndAlarm()
    {
        Officer O;
        auto& D=O.Dispatch;
        D.Record(O,1,36,42,Street);
        D.Record(O,2,36,INDEX_NONE,Bank);
        O.Expect(Street,31,1);
        D.Record(O,3,6,INDEX_NONE,Shop);
        assert(D.Identified(42,30.99) && !D.Identified(42,31));
        assert(!D.Identified(INDEX_NONE,3) && !D.Identified(43,3));
        O.Expect(Shop,33,2);
        D.Record(O,4,36,INDEX_NONE,Bank);
        O.Expect(Shop,33,2);
        D.Step(O,31,true); // Expiry of a hidden call leaves the current one alone.
        O.Expect(Shop,33,2);
        D.Record(O,31,36,INDEX_NONE,Bank);
        O.Expect(Bank,61,3);
        D.Record(O,32,36,43,Street);
        O.Expect(Street,62,4);
        D.CloseSite(O,33,36);
        O.Expect(Origin,0,5); // The shop also expired at this instant.
    }

    void RenewalsAndCleanup()
    {
        Officer O;
        auto& D=O.Dispatch;
        D.Record(O,1,INDEX_NONE,42,Street);
        D.Record(O,2,INDEX_NONE,42,Street);
        O.Expect(Street,32,2);
        D.Record(O,2,INDEX_NONE,42,Street);
        O.Expect(Street,32,2);
        D.Record(O,3,INDEX_NONE,7,Bank);
        D.Record(O,4,36,42,Shop);
        D.Record(O,5,6,42,Street);
        D.CloseSuspect(O,6,42); // All camera fixes and the civilian report for 42.
        O.Expect(Bank,33,6);
        D.CloseSuspect(O,7,7);
        O.Expect(Origin,0,7);
        D.Record(O,8,36,42,Street);
        D.Record(O,9,36,7,Bank);
        D.CloseSuspect(O,10,7);
        O.Expect(Origin,0,10); // No stale fix for the previous suspect at this site.
    }

    void AuthorityAndDuty()
    {
        Officer O;
        auto& D=O.Dispatch;
        D.Record(O,1,INDEX_NONE,INDEX_NONE,Street);
        O.Expect(Origin,0,0);
        D.Record(O,2,36,INDEX_NONE,Bank);
        D.Record(O,3,INDEX_NONE,42,Street);
        D.CloseSite(O,4,INDEX_NONE);
        D.CloseSuspect(O,4,INDEX_NONE);
        O.Authority=false;
        D.Record(O,5,6,INDEX_NONE,Shop);
        D.CloseSite(O,6,36);
        D.CloseSuspect(O,7,42);
        D.Step(O,8,false);
        O.Expect(Street,33,2);
        O.Authority=true;
        D.CloseSuspect(O,9,42);
        O.Expect(Bank,32,3);
        D.Record(O,10,6,INDEX_NONE,Shop);
        D.Step(O,11,false);
        O.Expect(Origin,0,5);
        D.Step(O,12,true);
        D.CloseSite(O,13,6);
        O.Expect(Origin,0,5);
    }
}

int main()
{
    ConcurrentCalls();
    CameraAndAlarm();
    RenewalsAndCleanup();
    AuthorityAndDuty();
    std::puts("PASS police dispatch, concurrent calls, expiry, cameras, renewals, cleanup, authority and duty");
}
