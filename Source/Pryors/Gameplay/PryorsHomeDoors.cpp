#include "PryorsHomeDoors.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Engine/OverlapResult.h"
#include "GameFramework/Pawn.h"
#include "PryorsCar.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "PryorsHomeAudio.h"
#include "PryorsHomeMode.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodPlan.h"
#include "PryorsNeighbourhoodSpots.h"
#include "PryorsOnline.h"
#include "Plantation/PryorsPlantationStore.h"

using namespace PryorsNeighbourhoodPlan;

namespace
{
    constexpr float OpenCue=.05f, ShutCue=.57f, GarageSeconds=1.4f;
    FDoorway Find(int32 Kind,int32 Door)
    {
        FDoorway List[MostDoors];
        const int32 Total=ResidentDoors(Kind,List);
        return Door>=0 && Door<Total ? List[Door] : FDoorway{};
    }
    // The own house is on the zero of the world.
    FVector Middle(const FDoorway& D) { return FVector(D.X,D.Y,1.1)*100; }
}

int32 FPryorsHomeDoors::Count(int32 Kind)
{
    FDoorway List[MostDoors];
    return ResidentDoors(Kind,List);
}

FPryorsHomeDoors::FAim FPryorsHomeDoors::Aim(int32 Kind,int32 Door,bool bOpen)
{
    const FDoorway D=Find(Kind,Door);
    const double Half=D.Wide*50;
    FVector At=Middle(D);
    // A garage door goes up under the ceiling: the key still looks at its opening.
    if (!bOpen || D.bGate) return {At,D.bAlongX ? FVector(Half,12,105) : FVector(12,Half,105)};
    // Swung into the room, against the selected jamb.
    (D.bAlongX ? At.X : At.Y)+=(D.bFarHinge ? 1 : -1)*(Half-4);
    (D.bAlongX ? At.Y : At.X)-=D.Out*(Half+2);
    // Include the hinge and handle when looking obliquely from the narrow bathroom.
    if (Home[Kind].Data==&FirstData && Door==1) return {At,FVector(Half+10,14,105)};
    return {At,D.bAlongX ? FVector(8,Half,105) : FVector(Half,8,105)};
}

uint32 FPryorsHomeDoors::Saved()
{
    PryorsCity::FBase Base;
    return Base.Load() && Base.House && PryorsNeighbourhood::ResidenceChoice()==Base.HouseChoice() ? Base.Doors : MAX_uint32;
}

bool FPryorsHomeDoors::Keep(APryorsPlayerController* PC,uint32 Doors)
{
    PryorsCity::FBase Base;
    if (!Base.Load()) return false;
    if (!Base.House || PryorsNeighbourhood::ResidenceChoice()!=Base.HouseChoice()) return true;
    FDoorway Exterior[MostDoors];
    Base.Doors=Doors & ((1u<<Doorways(Base.HouseTier(),Exterior))-1);
    if (!PryorsPlantation::WithVaultWrite([&] { return Base.Save(); })) return false;
    if (auto* Mode=PC ? PC->GetWorld()->GetAuthGameMode<APryorsHomeMode>() : nullptr) Mode->HomeAccount=Base;
    return true;
}

bool FPryorsHomeDoors::Taken(UWorld& World,int32 Door,double Share)
{
    const FDoorway D=Find(PryorsNeighbourhood::Chosen(),Door);
    const double Half=D.Wide*50, Swing=D.bFarHinge ? -1. : 1.;
    const FVector Along=D.bAlongX ? FVector::ForwardVector : FVector::RightVector;
    const FVector Out=(D.bAlongX ? FVector::RightVector : FVector::ForwardVector)*D.Out;
    const FQuat Rotation(FVector::UpVector,FMath::DegreesToRadians(Share*Swing*92.*(D.bAlongX ? -D.Out : D.Out)));
    const FVector At=D.bGate ? Middle(D)-Out*11 :
        Middle(D)-Along*Swing*Half-Out*2+Rotation.RotateVector(Along*Swing*Half+Out*4);
    const FCollisionShape Leaf=FCollisionShape::MakeBox(D.bAlongX ? FVector(Half,6,109) : FVector(6,Half,109));
    FCollisionObjectQueryParams Who(ECC_Pawn);
    // Parked cars use BlockAllDynamic. Ignore unrelated dynamic components and loose debris.
    Who.AddObjectTypesToQuery(ECC_WorldDynamic);
    Who.AddObjectTypesToQuery(ECC_Vehicle);
    TArray<FOverlapResult> Hits;
    World.OverlapMultiByObjectType(Hits,At,D.bGate ? FQuat::Identity : Rotation,Who,Leaf);
    for (const auto& Hit : Hits)
        if (Cast<APawn>(Hit.GetActor()) || Cast<APryorsCar>(Hit.GetActor())) return true;
    return false;
}

bool FPryorsHomeDoors::Use(APryorsPlayerController& PC,int32 Door)
{
    if (PryorsOnline::On() || Door<0 || Door>=Count(PryorsNeighbourhood::Chosen()) || Moving(Door)) return false;
    const uint32 Next=Mask^(1u<<Door);
    FDoorway Exterior[MostDoors];
    if (Door<Doorways(PryorsNeighbourhood::Chosen(),Exterior) && !Keep(&PC,Next)) return false;
    Mask=Next;
    Swings.Add({Door,(Mask>>Door&1)!=0,0});
    return true;
}

void FPryorsHomeDoors::Tick(UWorld& World,float Dt)
{
    for (int32 I=Swings.Num()-1;I>=0;--I)
    {
        auto& Each=Swings[I];
        const bool bGate=Find(PryorsNeighbourhood::Chosen(),Each.Door).bGate;
        const float Before=Each.Gone,Whole=bGate ? GarageSeconds : Each.bOpen ? OpenSeconds : ShutSeconds;
        const float Cue=bGate ? .02f : Each.bOpen ? OpenCue : ShutCue;
        Each.Gone=FMath::Min(Whole,Each.Gone+Dt);
        // Shut on nobody: it goes back, and stays open.
        const bool bDone=Each.Gone>=Whole;
        // Sample the swinging panel even on a long frame. The garage uses a vertical safety curtain.
        bool bObstructed=!Each.bOpen && Taken(World,Each.Door,0);
        if (!bGate)
        {
            const int32 Steps=FMath::Max(1,FMath::CeilToInt((Each.Gone-Before)*80.f/Whole));
            for (int32 Step=1;Step<=Steps && !bObstructed;++Step)
            {
                const float Progress=FMath::Lerp(Before,Each.Gone,float(Step)/Steps)/Whole;
                const float Amount=Progress*Progress*(3-2*Progress);
                bObstructed=Taken(World,Each.Door,Each.bOpen ? Amount : 1-Amount);
            }
        }
        if (bObstructed && Each.bOpen) { Each.Gone=Before; continue; }
        if (bObstructed)
        {
            const int32 Door=Each.Door;
            Mask|=1u<<Door;
            FDoorway Exterior[MostDoors];
            if (Door<Doorways(PryorsNeighbourhood::Chosen(),Exterior)) Keep(Cast<APryorsPlayerController>(World.GetFirstPlayerController()),Mask);
            if (auto* Sound=Each.Running.Get()) Sound->Stop();
            // Smoothstep is symmetric. Reverse from the previous pose without snapping shut first.
            Each={Door,true,(1.f-Before/Whole)*(bGate ? GarageSeconds : OpenSeconds)};
            continue;
        }
        if (Before<Cue && Each.Gone>=Cue)
        {
            const FVector At=Aim(PryorsNeighbourhood::Chosen(),Each.Door,false).At;
            if (bGate) Each.Running=FPryorsHomeAudio::GarageDoor(World,At,Each.bOpen,Whole-Cue);
            else FPryorsHomeAudio::Door(World,At,Each.bOpen);
        }
        const float T=Each.Gone/Whole,Smooth=T*T*(3-2*T);
        PryorsNeighbourhood::TurnDoor(World,Each.Door,Each.bOpen ? Smooth : 1-Smooth,!Each.bOpen && bDone);
        if (bDone) Swings.RemoveAt(I);
    }
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "PryorsGuardRules.h"
#include "PryorsHouseRules.h"
#include "PryorsRaidRules.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeDoorsTest,"Pryors.Home.Doors",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomeDoorsTest::RunTest(const FString&)
{
    PryorsCity::FBase Base,Copy;
    Base.House=1;
    const FString Shut=Base.Encode();
    TestTrue(TEXT("Shut doors leave the profile as it was"),Copy.Decode(Shut) && !Copy.Doors && Copy.Encode()==Shut);
    Base.Doors=5;
    const FString Open=Base.Encode();
    TestTrue(TEXT("Open doors are saved alone"),Copy.Decode(Open) && Copy.Doors==5 && Copy.Encode()==Open);
    Base.Box.Firewalls=3;
    TestTrue(TEXT("And with the gate box"),Copy.Decode(Base.Encode()) && Copy.Doors==5 && Copy.Box.Firewalls==3 && Copy.Encode()==Base.Encode());
    for (const TCHAR* Bad : {TEXT(""),TEXT("0"),TEXT("16"),TEXT("-1"),TEXT("00001"),TEXT("a")})
        TestFalse(TEXT("Broken text"),Copy.Decode(Open.LeftChop(1)+Bad));
    Base.Credits=PryorsCity::FBase{}.Credits+500000;
    TestTrue(TEXT("The works shut every door"),PryorsHouseRules::Apply(Base,PryorsHouseRules::EMove::Buy,1) && !Base.Doors);
    for (int32 Kind=0;Kind<4;++Kind)
        for (int32 I=0;I<FPryorsHomeDoors::Count(Kind);++I)
        {
            const auto Leaf=FPryorsHomeDoors::Aim(Kind,I,true);
            const FDoorway D=Find(Kind,I);
            if (D.bGate) { TestTrue(TEXT("A garage door is aimed at its opening"),Leaf.At==FPryorsHomeDoors::Aim(Kind,I,false).At); continue; }
            const double Side=D.bAlongX ? Leaf.At.Y/100-D.Y : Leaf.At.X/100-D.X;
            TestTrue(TEXT("Every leaf swings into its room"),Side*D.Out<0 && Leaf.Size.Z>100);
        }
    if (Home[Phase1].Data==&FirstData)
    {
        FDoorway Entries[MostDoors];
        TestEqual(TEXT("Only the front door is an entrance"),Doorways(Phase1,Entries),1);
        TestEqual(TEXT("Resident also operates the bathroom"),ResidentDoors(Phase1,Entries),2);
        TestTrue(TEXT("The bathroom opens towards the shower"),Entries[1].Out==1 && !Entries[1].bAlongX);
    }
    PryorsRaidRules::FRaid Raid;
    Raid.Begin(PryorsRaidRules::Trials[1]);
    TestTrue(TEXT("A forgotten door asks for nothing"),Raid.Doors==1 && Raid.Quietly(PryorsRaidRules::ESpot::Door,0).How==PryorsRaidRules::EHow::None &&
        Raid.Quietly(PryorsRaidRules::ESpot::Door,1).How!=PryorsRaidRules::EHow::None);
    PryorsGuardRules::FGround Closed,Walk;
    Closed.Build(0,0);
    Walk.Build(0,1);
    const FDoorway D=Find(0,0);
    TestTrue(TEXT("Guards only pass the open one"),!Closed.Free(FVector2D(D.X,D.Y)) && Walk.Free(FVector2D(D.X,D.Y)));
    return true;
}
#endif
