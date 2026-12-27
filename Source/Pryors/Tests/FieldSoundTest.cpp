#if !UE_BUILD_SHIPPING
#include "Misc/DelayedAutoRegister.h"
#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "FieldSound.h"
#include "PryorsRaidLoot.h"
#include "PryorsCharacter.h"

struct FFieldSoundTest
{
    TWeakObjectPtr<UWorld> World;
    double Started=0;
    int32 Next=0;
    bool bReady=false;

    bool bPlaced=false;
    PryorsPlantation::State Plot;
    PryorsRaidLoot::FHaul Haul;

    bool Contact(AActor& Source,FVector At)
    {
        using namespace PryorsPlantation;
        using namespace PryorsFieldGrid;
        if (Next<5)
        {
            constexpr Action Actions[]={Action::Plant,Action::Harvest,Action::Clear,Action::Process,Action::CollectBag};
            const Command Cmd{Actions[Next]};
            int Credits=0;
            if (Next==0) { Plot.Now=100000; Plot.Depot.Cuttings=1; }
            if (Next==1) Plot.Now=Plot.Pots[0].Ready;
            if (Next==2) Plot.Pots[0]={Rules.Crops[0].HarvestLimit,0,true};
            if (!Apply(Plot,Cmd,Credits)) return false;
            FieldSound::OnPlantation(Source,Cmd,At);
            return true;
        }
        if (Next<8)
        {
            const uint8 Kinds[]={Cash,WeaponBase,PryorsTrade::MedicKit};
            Haul.Places.Reset();
            Haul.Places.AddDefaulted();
            Haul.Places[0].Items.Add(PryorsRaidLoot::Make(Kinds[Next-5]));
            uint8 Moved=0;
            if (!Haul.Grab(0,&Moved) || Haul.Grab(0)) return false;
            FieldSound::OnLoot(Source,Moved,At);
            return true;
        }
        if (Next==9 && (!Haul.Load() || Haul.Load())) return false;
        FieldSound::Play(Source,Next==8 ? FieldSound::ECue::Key : FieldSound::ECue::Cargo,At);
        return true;
    }

    bool Tick(float)
    {
        UWorld* W=World.Get();
        if (!W || !W->IsGameWorld()) return false;
        const ENetMode Mode=W->GetNetMode();
        if (Mode!=NM_Standalone && Mode!=NM_ListenServer && Mode!=NM_Client) return true;
        auto* PC=W->GetFirstPlayerController();
        auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Runner) return true;
        if (!bReady)
        {
            bReady=true;
            Started=W->GetTimeSeconds();
            UE_LOG(LogTemp,Display,TEXT("FIELD_SOUND ready net=%d"),int32(Mode));
            return true;
        }
        if (Mode==NM_Client) return true;
        if (Mode==NM_ListenServer && !bPlaced)
        {
            for (auto It=W->GetPlayerControllerIterator();It;++It)
            {
                auto* Other=It->Get();
                if (!Other || Other==PC || !Other->GetNetConnection()) continue;
                APawn* Listener=Other->GetPawn();
                if (!Listener) return true;
                Listener->SetActorLocation(Runner->GetActorLocation()+Runner->GetActorRightVector()*140.,false,nullptr,ETeleportType::TeleportPhysics);
                Listener->ForceNetUpdate();
                bPlaced=true;
                Started=W->GetTimeSeconds()+3.;
                break;
            }
            return true;
        }
        constexpr float Interval=.85f;
        if (Next<10 && W->GetTimeSeconds()-Started>=1.+Next*Interval)
        {
            const FVector At=Runner->GetActorLocation()+Runner->GetActorForwardVector()*140.f+
                Runner->GetActorRightVector()*(Next%2 ? -155.f : 155.f);
            UE_LOG(LogTemp,Display,TEXT("FIELD_SOUND source id=%d at=%s"),Next,*At.ToString());
            if (!Contact(*PC,At))
            {
                UE_LOG(LogTemp,Error,TEXT("FIELD_SOUND FAIL action=%d"),Next);
                return false;
            }
            ++Next;
            return true;
        }
        if (Next==10 && W->GetTimeSeconds()-Started>10.)
        {
            UE_LOG(LogTemp,Display,TEXT("FIELD_SOUND PASS net=%d"),int32(Mode));
            if (Mode==NM_Standalone) FPlatformMisc::RequestExit(false);
            return false;
        }
        return true;
    }

    static void Run(UWorld* W)
    {
        if (!W || !FParse::Param(FCommandLine::Get(),TEXT("FieldSoundTest"))) return;
        auto* Test=new FFieldSoundTest;
        Test->World=W;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Test](float Dt)
        {
            const bool Keep=Test->Tick(Dt);
            if (!Keep) delete Test;
            return Keep;
        }));
    }
};

static FAutoConsoleCommandWithWorld FieldSoundTestCommand(
    TEXT("Pryors.TestFieldSound"),TEXT("Exercise all field sounds in solo or multiplayer."),
    FConsoleCommandWithWorldDelegate::CreateStatic(&FFieldSoundTest::Run));
#endif
