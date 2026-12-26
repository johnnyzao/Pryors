#include "PryorsLobbyMode.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "Kismet/GameplayStatics.h"

void APryorsLobbyMode::Travel(UObject* Context)
{
    // The same empty, lit level that My Base uses.
    UGameplayStatics::OpenLevel(Context,TEXT("/Game/Pryors/Maps/Menu"),true,TEXT("game=/Script/Pryors.PryorsLobbyMode"));
}

void APryorsLobbyMode::InitGameState()
{
    Super::InitGameState();
    auto* GS=GetGameState<APryorsGameState>();
    GS->bPeaceful=true;
    GS->bLobby=true;
    GS->Block=MakeShared<FPryorsBlock>();
    GS->Block->bLobby=GS->Block->bHome=GS->Block->Shop.bLab=true;
    // There is no case to carry here.
    GS->Bag=FVector(0,0,-1e6);
    PryorsMatine::Build(*GetWorld(),FString());
}

void APryorsLobbyMode::BeginPlay()
{
    Super::BeginPlay();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_LOBBY ready"));
}

void APryorsLobbyMode::RestartPlayer(AController* Player)
{
    if (!Player || Player->IsPendingKillPending()) return;
    FTransform Feet=PryorsMatine::Start();
    Feet.AddToTranslation(FVector(0,0,100));
    RestartPlayerAtTransform(Player,Feet);
}

void APryorsLobbyMode::ResetRunner(APryorsCharacter* Player,bool bNewLife)
{
    Super::ResetRunner(Player,bNewLife);
    if (!Player) return;
    const FRotator Facing=PryorsMatine::Start().Rotator();
    Player->SetActorRotation(Facing);
    if (auto* PC=Player->GetController()) PC->SetControlRotation(Facing);
}

// Nobody dies here. Tick puts the player back, because this can run in the middle of a hit.
void APryorsLobbyMode::Eliminate(APryorsCharacter*,bool) { bFell=true; }
void APryorsLobbyMode::Fall(APryorsCharacter*) { bFell=true; }

bool APryorsLobbyMode::AtShop(const APryorsCharacter& Player)
{
    const auto Spot=PryorsMatinePlan::Use(PryorsMatinePlan::Shop);
    const FVector Counter=PryorsMatine::Point(Spot.At.X,Spot.At.Y,Spot.High);
    return Player.OnFootNow() && FVector::DistSquared(Player.GetActorLocation(),Counter)<=FMath::Square(Spot.Reach*100.);
}

void APryorsLobbyMode::Tick(float Dt)
{
    Super::Tick(Dt);
    auto* PC=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController());
    auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    if (!Player) return;
    if (bFell)
    {
        bFell=false;
        ResetRunner(Player,true);
    }
}
