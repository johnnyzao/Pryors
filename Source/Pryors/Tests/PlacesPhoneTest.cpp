#if !UE_BUILD_SHIPPING
#include "PlacesPhone.h"
#include "PryorsConnection.h"
#include "Plantation/PryorsPlantationFloor.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"

// Each peer builds its own private fixtures. No network sound events or test input bindings.
struct FPlacesPhoneTest
{
    static void Tick(UWorld* W,ELevelTick,float)
    {
        static int Step=0;
        static double Next=0;
        static FPryorsPlantationFloor Floor;
        static TWeakObjectPtr<AActor> Yard;
        if (!W || !W->IsGameWorld() || !W->GetMapName().EndsWith(TEXT("TestZone")) || Step<0) return;
        auto* PC=Cast<APryorsPlayerController>(W->GetFirstPlayerController());
        if (!PC || !PC->FieldReady() || !PC->GetPawn() || !W->GetGameState() || W->GetGameState()->PlayerArray.Num()<2) return;
        const double Now=W->GetTimeSeconds();
        if (Now<Next) return;
        if (Step==0)
        {
            Yard=W->SpawnActor<AActor>();
            if (!Yard.IsValid()) return;
            const FVector Desk(0,0,180);
            PC->SetAudioListenerOverride(nullptr,Desk+FVector(0,70,0),FRotator::ZeroRotator);
            PlacesPhone::Phone(*Yard.Get(),TEXT("Cave_Ring"),Desk,.153f);
        }
        else if (Step==1) PlacesPhone::Phone(*Yard.Get(),TEXT("Cave_Lift"),FVector(0,0,180),.072f);
        else if (Step==2) PlacesPhone::Phone(*Yard.Get(),TEXT("Cave_Down"),FVector(0,0,180),.081f);
        else if (Step==3)
        {
            PlacesPhone::Fixed(*Yard.Get(),5,FVector(0,320,180),.14f,120,6000);
            PlacesPhone::Lobby(*Yard.Get());
            using namespace PryorsMatinePlan;
            const FSpot Corn=At(Bar,-4.5,-2.68);
            PC->SetAudioListenerOverride(nullptr,PryorsMatine::Point(Corn.X,Corn.Y,1.66),FRotator::ZeroRotator);
        }
        else if (Step==4)
        {
            Yard->Destroy();
            Floor.Room=W->SpawnActor<AActor>();
            PryorsPlantation::State Farm{};
            Farm.Upgrades[2]=Farm.Upgrades[3]=1;
            Floor.Refresh(*W,Farm);
            Floor.Refresh(*W,Farm);
            PC->SetAudioListenerOverride(nullptr,Floor.Layout.Floor()+Floor.Layout.Plant(1),FRotator::ZeroRotator);
        }
        else
        {
            Floor.LeaveRoom();
            PC->ClearAudioListenerOverride();
            UE_LOG(LogTemp,Display,TEXT("PLACES_TEST PASS"));
            Step=-1;
            return;
        }
        Next=W->GetTimeSeconds()+(Step==3 ? 5. : Step==4 ? 12. : 1.);
        ++Step;
    }
};

static FDelayedAutoRegisterHelper RegisterPlacesPhone(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
{
    if (FParse::Param(FCommandLine::Get(),TEXT("PlacesPhoneTest")))
        FWorldDelegates::OnWorldPostActorTick.AddStatic(&FPlacesPhoneTest::Tick);
});
#endif
