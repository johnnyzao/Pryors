#include "PryorsRiver.h"
#include "PryorsHomeStore.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsRiverTest,"Pryors.City.River",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter)

bool FPryorsRiverTest::RunTest(const FString&)
{
    using namespace PryorsRiver;
    for (const auto& Gate:Gates)
    {
        const FVector Centre=Gate.Point()+FVector(0,0,73);
        const FVector In=Gate.Inward()*500.;
        const FVector Off=FVector(-In.Y,In.X,0)*3.;
        TestTrue(TEXT("Outbound"),Crossed(Centre+In,Centre-In));
        TestFalse(TEXT("Inbound"),Crossed(Centre-In,Centre+In));
        TestFalse(TEXT("Outside deck"),Crossed(Centre+Off+In,Centre+Off-In));
        TestFalse(TEXT("Submerged"),Crossed(Centre+In-FVector(0,0,500),Centre-In-FVector(0,0,500)));
        TestFalse(TEXT("Already outside"),Crossed(Centre,Centre-In));
        TestFalse(TEXT("Teleport"),Crossed(Centre+In*5.,Centre-In*5.));
    }
    for (const auto& Group:Slots)
        for (const auto& At:Group)
            TestFalse(TEXT("Entering"),Crossed(At.Point(),At.Point()+At.Inward()*1000.));
    for (double Deck:{400.,4500.})
        TestFalse(TEXT("Ponte Luis I"),Crossed(FVector(0,-500,Deck),FVector(0,500,Deck)));
    PryorsCity::FBase Home,Restored;
    Home.Credits=735;
    FPryorsFieldItem Lot;
    Lot.Kind=PryorsFieldGrid::Watch;
    TestTrue(TEXT("Pack watch"),PryorsHomeStore::StoreCargo(Home,Lot));
    Lot.Kind=PryorsFieldGrid::Silk;
    TestTrue(TEXT("Pack silk"),PryorsHomeStore::StoreCargo(Home,Lot));
    TestTrue(TEXT("Profile readable"),Restored.Decode(Home.Encode()));
    TestEqual(TEXT("No sale"),Restored.Credits,735);
    const auto& Pack=Restored.Rooms[PryorsCity::FBase::Backpack];
    TestEqual(TEXT("One watch"),PryorsFieldGrid::Units(Pack,PryorsFieldGrid::Watch),1);
    TestEqual(TEXT("One silk"),PryorsFieldGrid::Units(Pack,PryorsFieldGrid::Silk),1);
    TestEqual(TEXT("Canonical"),Restored.Encode(),Home.Encode());
    return true;
}
#endif
