#include "PryorsHardcoreMode.h"

#include "Heists/Missions/HeistMissions.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsPlayerState.h"
#include "PryorsCity.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

void APryorsHardcoreMode::Launch(UObject* Context,int32 Requested)
{
    if (!Context || (Requested!=22 && Requested!=23)) return;
    auto* PC=Cast<APryorsPlayerController>(Context);
    if (!PC || !PC->GetWorld() || PC->GetWorld()->GetNetMode()!=NM_Standalone)
    {
        if (PC) PC->CityNotice(TEXT("Private session only"),true);
        return;
    }
    UGameplayStatics::OpenLevel(Context,TEXT("/Game/Pryors/Maps/TestZone"),true,
        FString::Printf(TEXT("game=/Script/Pryors.PryorsHardcoreMode?Mission=%d"),Requested));
}

int32 APryorsHardcoreMode::NextMission()
{
    return UHeistMissions::NextPrivateMission();
}

void APryorsHardcoreMode::InitGameState()
{
    Super::InitGameState();
    auto* GS=GetGameState<APryorsGameState>();
    MissionId=FCString::Atoi(GetWorld()->URL.GetOption(TEXT("Mission="),TEXT("0")));
    TargetBot=MissionId==22 ? 2 : MissionId==23 ? 5 : 0;
    if (!GS || !GS->Block || GetNetMode()!=NM_Standalone || (MissionId!=22 && MissionId!=23))
    {
        if (GS && GS->Block) GS->Block->Shop.bLab=true;
        bReturned=true;
        return;
    }

    // The block's normal combat NPCs are the mission opposition. Its lab
    // setting is disabled so the existing AI fights, while field loot caches
    // are never created on this map.
    GS->Block->Shop.bLab=false;
    GS->bAlpha=false;
    GS->bPeaceful=false;
}

void APryorsHardcoreMode::BeginPlay()
{
    Super::BeginPlay();
    if (bReturned && GetNetMode()==NM_Standalone) { bReturned=false; ReturnToLobby(true); }
}

void APryorsHardcoreMode::PostLogin(APlayerController* NewPlayer)
{
    Super::PostLogin(NewPlayer);
    if (bReturned) return;
    if (auto* PC=Cast<APryorsPlayerController>(NewPlayer))
        if (auto* PS=PC->GetPlayerState<APryorsPlayerState>())
        {
            PS->Profile=PryorsCity::Thief;
            PS->bEast=false;
            PS->ForceNetUpdate();
        }
}

void APryorsHardcoreMode::RestartPlayer(AController* NewPlayer)
{
    if (!NewPlayer || NewPlayer->IsActorBeingDestroyed() || bReturned) return;

    const FVector Start=FPryorsBlock::Origin+FVector(-2300,-1320,173);
    RestartPlayerAtTransform(NewPlayer,FTransform(FRotator::ZeroRotator,Start));
    auto* PC=Cast<APryorsPlayerController>(NewPlayer);
    auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    if (!PC || !Runner) return;

    // The real storage kit is loaded here. EquipAlpha and the TestZone free
    // kit are deliberately never used in this mode.
    if (!PC->EquipHardcore(*Runner))
    {
        PC->CityNotice(TEXT("Kit unavailable / Mission not started"),true);
        ReturnToLobby(true);
        return;
    }
    PC->CityNotice(MissionId==22 ? TEXT("Eliminate courier 02 / Then reach the ferry") :
        TEXT("Eliminate courier 05 / Then reach the ferry"));
}

void APryorsHardcoreMode::Eliminate(APryorsCharacter* Victim,bool bArrest)
{
    if (bReturned || !Victim || Victim->Out()) return;

    if (!Victim->IsBot())
    {
        auto* PC=Cast<APryorsPlayerController>(Victim->GetController());
        Super::Eliminate(Victim,bArrest);
        if (PC)
        {
            // A fatal loss destroys the carried kit and the worn vest. The
            // death cache disappears with this private map on the way out.
            PC->ClearFieldLoot(Victim,true,true,true);
            PC->CityNotice(TEXT("Mission failed / Gear lost"),false,true);
        }
        ReturnToLobby(true);
        return;
    }

    Super::Eliminate(Victim,bArrest);
}

void APryorsHardcoreMode::Confirmed(const APryorsCharacter& Victim,const APryorsCharacter& Killer)
{
    if (bReturned || bTargetRecovered || Victim.BotNumber!=TargetBot) return;
    const auto* Runner=Cast<APryorsCharacter>(UGameplayStatics::GetPlayerCharacter(this,0));
    if (!Runner || Runner!=&Killer) return;

    bTargetRecovered=true;
    if (auto* PC=Runner ? Cast<APryorsPlayerController>(Runner->GetController()) : nullptr)
        PC->CityNotice(MissionId==22 ? TEXT("Ledger recovered / Reach the ferry") :
            TEXT("Shipment secured / Reach the ferry"));
}

void APryorsHardcoreMode::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bReturned || !bTargetRecovered || GetNetMode()!=NM_Standalone) return;

    auto* PC=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController());
    auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    auto* GS=GetGameState<APryorsGameState>();
    if (!PC || !Runner || !GS || !GS->Block || !Runner->OnFootNow() || !GS->Block->Aboard(Runner->GetActorLocation())) return;

    // The extract only succeeds when every surviving item can be stored.
    // Nothing from a mission is granted as a reward.
    if (GetWorld()->GetTimeSeconds()<RetryAt) return;
    if (!PC->TakeHome(*Runner,true,true))
    {
        RetryAt=GetWorld()->GetTimeSeconds()+3.;
        PC->CityNotice(TEXT("Storage unavailable / Extraction paused"),true);
        return;
    }
    if (!UHeistMissions::CompletePrivate(MissionId))
    {
        PC->CityNotice(TEXT("Campaign save failed"),true);
        ReturnToLobby(true);
        return;
    }
    PC->CityNotice(MissionId==22 ? TEXT("Ledger delivered / Mission complete") :
        TEXT("Shipment delivered / Mission complete"));
    ReturnToLobby(false);
}

void APryorsHardcoreMode::ReturnToLobby(bool bFailed)
{
    if (bReturned) return;
    bReturned=true;
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(this,[this]()
    {
        UGameplayStatics::OpenLevel(this,TEXT("/Game/Pryors/Maps/Menu"),true,
            TEXT("game=/Script/Pryors.PryorsLobbyMode"));
    }),bFailed ? .65f : 1.1f,false);
}
