#include "Misc/AutomationTest.h"
#include "PryorsFootAudio.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodLand.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeStepsTest,"Pryors.Home.Steps",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)

bool FPryorsHomeStepsTest::RunTest(const FString&)
{
    using namespace PryorsNeighbourhoodPlan;
    using EFloor5=EPryorsFloor;
    for (int32 Kind=0;Kind<Homes;++Kind)
    {
        const bool bOwner=Kind==Owner;
        const FSpot Mine=bOwner ? OwnerAt() : PlotAt(0);
        const FHome& H=Home[Kind];
        const auto Check=[&](const TCHAR* What,const FSpot& Street,EFloor5 Expected,double Z=0)
        {
            const FSpot S=Seen(Mine,Street);
            const EFloor5 Got=PryorsNeighbourhood::StepFloor(FVector(S.X*100,S.Y*100,Z),Kind);
            TestEqual(FString::Printf(TEXT("home %d: %s"),Kind,What),int32(Got),int32(Expected));
        };
        const auto Yard=[&](const TCHAR* What,double X,double Y,EFloor5 Expected,double Z=0) { Check(What,From(Mine,X,Y),Expected,Z); };
        // Front path, from the gate to the door, turf beside it, a room, the workshop slab and the basement.
        Yard(TEXT("front path"),0,H.Data ? H.Deep/2-3 : 20,Kind==Phase2 || (Kind==Phase3 && H.Data) ? EFloor5::Hard : Kind==Phase1 || H.Data ? EFloor5::Earth : EFloor5::Stone);
        Yard(TEXT("turf"),-4,H.Deep/2-4,EFloor5::Earth);
        const auto& Room=H.Rooms.front();
        Yard(TEXT("inside the house"),(Room.X0+Room.X1)/2,(Room.Y0+Room.Y1)/2,EFloor5::Hard);
        if (H.Data==&FirstData) Yard(TEXT("front garden slabs"),-2.4,2,EFloor5::Hard);
        if (H.Workshop.X1<=H.Workshop.X0) Yard(TEXT("future workshop lawn"),25.7,.1,EFloor5::Earth);
        else Yard(TEXT("workshop slab"),(H.Workshop.X0+H.Workshop.X1)/2,(H.Workshop.Y0+H.Workshop.Y1)/2,EFloor5::Hard);
        Yard(TEXT("basement"),-4,H.Deep/2-4,EFloor5::Hard,-1100);
        // The street, beside the first lane and round the circle.
        const FSpot Street=RoadAt(20);
        Check(TEXT("road"),From(Street,0,0),EFloor5::Hard);
        Check(TEXT("left pavement"),From(Street,0,-5.7),EFloor5::Stone);
        Check(TEXT("right pavement"),From(Street,0,5.7),EFloor5::Stone);
        Check(TEXT("open land"),From(Street,0,-20),EFloor5::Hard);
        const FSpot Mouth=RoadAt(Lanes[0]);
        Check(TEXT("lane"),From(Mouth,0,Side(0)*50),EFloor5::Gravel);
        Check(TEXT("lane over the pavement"),From(Mouth,1,Side(0)*5.7),EFloor5::Gravel);
        Check(TEXT("lane mouth on the road"),From(Mouth,0,Side(0)*3.8),EFloor5::Hard);
        Check(TEXT("circle"),From(End(),TurnX,TurnY),EFloor5::Hard);
        Check(TEXT("pavement of the circle"),From(End(),TurnX,TurnY+12),EFloor5::Stone);
    }
    // A neighbour keeps its drawn phase whatever the home of the player: plot 3 has a concrete drive in the new layout.
    const FSpot Theirs=From(PlotAt(3),0,Home[Drawn[3]].Deep/2-8), Seen0=Seen(PlotAt(0),Theirs);
    TestEqual(TEXT("neighbour driveway"),
        int32(PryorsNeighbourhood::StepFloor(FVector(Seen0.X,Seen0.Y,PlotHigh[3])*100,Phase1)),int32(Home[Drawn[3]].Data ? EPryorsFloor::Hard : EPryorsFloor::Stone));
    return true;
}

#endif
