#if !UE_BUILD_SHIPPING
#include "Misc/DelayedAutoRegister.h"
#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "TimerManager.h"
#include "PryorsCharacter.h"
#include "PryorsDumpster.h"
#include "PryorsFieldCache.h"
#include "Heists/Security/HeistSecurity.h"
#include "Heists/PryorsHouse.h"

struct FHeistAudioTest
{
    TWeakObjectPtr<UWorld> World;
    TWeakObjectPtr<APryorsHouse> House;
    TWeakObjectPtr<AHeistSecurity> Security;
    TWeakObjectPtr<APryorsFieldCache> Box;
    TWeakObjectPtr<APryorsDumpster> Dumpster;
    double Started=0;
    int32 Step=0;
    bool bSpawned=false;
    bool bFinished=false;

    static int32 Players(UWorld& W)
    {
        int32 Count=0;
        for (FConstPlayerControllerIterator It=W.GetPlayerControllerIterator();It;++It)
            if (It->Get()) ++Count;
        return Count;
    }

    bool Spawn(UWorld& W)
    {
        auto* PC=W.GetFirstPlayerController();
        auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Runner) return false;
        // City spawns may be kilometres apart. Keep normal net culling and put
        // both listeners at the same heist before spawning the test fixtures.
        for (auto It=W.GetPlayerControllerIterator();It;++It)
        {
            auto* Other=It->Get();
            if (!Other || Other==PC) continue;
            APawn* Listener=Other->GetPawn();
            if (!Listener) return false;
            const FVector Beside=Runner->GetActorLocation()+Runner->GetActorRightVector()*140.;
            Listener->SetActorLocation(Beside,false,nullptr,ETeleportType::TeleportPhysics);
            Listener->ForceNetUpdate();
            UE_LOG(LogTemp,Display,TEXT("HEIST_AUDIO listener distance=%.1f"),FVector::Dist(Listener->GetActorLocation(),Runner->GetActorLocation()));
        }
        const FVector Origin=Runner->GetActorLocation()+Runner->GetActorForwardVector()*260.f;
        const FTransform Pose(Runner->GetActorRotation(),Origin);
        auto* Home=W.SpawnActorDeferred<APryorsHouse>(APryorsHouse::StaticClass(),Pose,nullptr,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Home) return false;
        Home->SiteId=37;
        Home->SitePoint=Origin;
        House=Home;
        Home->FinishSpawning(Pose);

        auto* Safe=W.SpawnActorDeferred<AHeistSecurity>(AHeistSecurity::StaticClass(),Pose,Home,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Safe) return false;
        Safe->SiteId=36;
        Security=Safe;
        Safe->FinishSpawning(Pose);
        W.GetTimerManager().ClearTimer(Safe->DoorTimer);
        Safe->SetNetDormancy(DORM_Awake);

        auto* Cache=W.SpawnActorDeferred<APryorsFieldCache>(APryorsFieldCache::StaticClass(),Pose,Home,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Cache) return false;
        Cache->Kind=APryorsFieldCache::Safe;
        Cache->FurnitureIndex=14;
        Cache->HeistSite=36;
        Cache->SetActorLocation(Origin+FVector(0,0,20));
        Box=Cache;
        Cache->FinishSpawning(Pose);

        auto* Bin=W.SpawnActorDeferred<APryorsDumpster>(APryorsDumpster::StaticClass(),Pose,Home,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Bin) return false;
        Dumpster=Bin;
        Bin->FinishSpawning(Pose);
        Home->SetNetDormancy(DORM_Awake);
        Home->ForceNetUpdate();
        Safe->ForceNetUpdate();
        Cache->ForceNetUpdate();
        Bin->ForceNetUpdate();

        UE_LOG(LogTemp,Display,TEXT("HEIST_AUDIO ready net=%d players=%d"),int32(W.GetNetMode()),Players(W));
        return true;
    }

    void Publish(UWorld& W)
    {
        if (!House.IsValid() || !Security.IsValid() || !Box.IsValid() || !Dumpster.IsValid()) return;
        auto& H=*House;
        auto& S=*Security;
        auto& B=*Box;
        auto& Bin=*Dumpster;
        const double Elapsed=W.GetTimeSeconds()-Started;
        static constexpr double At[]={0.,1.,2.2,3.,4.3,5.,7.8,10.4};
        if (Step>=int32(UE_ARRAY_COUNT(At)) || Elapsed<At[Step]) return;
        switch (Step)
        {
            case 0:
                H.Cycle.Alert.State=BayHeists::Alarm::Silent;
                H.Publish(2);
                UE_LOG(LogTemp,Display,TEXT("HEIST_AUDIO silent_begin net=%d"),int32(W.GetNetMode()));
                S.Vault.State=BayHeists::BankVault::GateOpen;
                S.PublishVault();
                B.FurnitureState=0;
                B.SetDrilling(true);
                B.MulticastHeistContact(1);
                B.MulticastHeistContact(2);
                B.MulticastHeistContact(3);
                S.Publish(S.StateBits|1);
                break;
            case 1:
                UE_LOG(LogTemp,Display,TEXT("HEIST_AUDIO silent_end net=%d"),int32(W.GetNetMode()));
                H.Cycle.Alert.State=BayHeists::Alarm::Loud;
                H.Publish(2);
                S.Vault.State=BayHeists::BankVault::Drilling;
                S.Vault.Clock=W.GetTimeSeconds();
                S.DrillPanel=&B;
                S.PublishVault();
                break;
            case 2:
                H.Cycle.Alert.State=BayHeists::Alarm::Closed;
                H.Publish(1);
                S.Publish(S.StateBits & ~uint8(1));
                S.Vault.State=BayHeists::BankVault::Jammed;
                S.Vault.Clock=.75;
                S.PublishVault();
                break;
            case 3:
                S.Vault.State=BayHeists::BankVault::Drilling;
                S.Vault.Clock=W.GetTimeSeconds()-.75;
                S.PublishVault();
                break;
            case 4:
                S.Vault.State=BayHeists::BankVault::Open;
                S.PublishVault();
                break;
            case 5:
                B.SetFurnitureState(1);
                B.SetDrilling(false);
                Bin.bLeaving=false;
                Bin.OpenAt=W.GetTimeSeconds();
                Bin.OnRep_Lid();
                Bin.ForceNetUpdate();
                break;
            case 6:
                Bin.bLeaving=true;
                Bin.OpenAt=W.GetTimeSeconds();
                Bin.LastLidAge=-1.;
                Bin.OnRep_Lid();
                Bin.ForceNetUpdate();
                break;
            case 7:
                UE_LOG(LogTemp,Display,TEXT("HEIST_AUDIO server_sequence_done net=%d"),int32(W.GetNetMode()));
                break;
        }
        ++Step;
    }

    bool Tick(float)
    {
        UWorld* W=World.Get();
        if (!W || !W->IsGameWorld() || bFinished) return false;
        const ENetMode Mode=W->GetNetMode();
        if (Mode!=NM_Standalone && Mode!=NM_ListenServer) return false;
        if (!bSpawned)
        {
            if (Mode==NM_ListenServer && Players(*W)<2) return true;
            if (!Spawn(*W)) return true;
            bSpawned=true;
            Started=W->GetTimeSeconds()+4.;
            return true;
        }
        if (W->GetTimeSeconds()<Started) return true;
        Publish(*W);
        if (Step>=8 && W->GetTimeSeconds()-Started>13.)
        {
            UE_LOG(LogTemp,Display,TEXT("HEIST_AUDIO PASS net=%d"),int32(Mode));
            bFinished=true;
            return false;
        }
        return true;
    }

    static void Run(UWorld* W)
    {
        if (!W || !FParse::Param(FCommandLine::Get(),TEXT("HeistAudioTest"))) return;
        UE_LOG(LogTemp,Display,TEXT("HEIST_AUDIO listening net=%d"),int32(W->GetNetMode()));
        auto* Test=new FHeistAudioTest;
        Test->World=W;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Test](float Dt)
        {
            const bool Keep=Test->Tick(Dt);
            if (!Keep) delete Test;
            return Keep;
        }));
    }
};

static FAutoConsoleCommandWithWorld HeistAudioTestCommand(
    TEXT("Pryors.TestHeistAudio"),TEXT("Exercise the approved heist sound events in solo or multiplayer."),
    FConsoleCommandWithWorldDelegate::CreateStatic(&FHeistAudioTest::Run));
#endif
