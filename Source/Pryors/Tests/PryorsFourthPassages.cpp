#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Components/CapsuleComponent.h"
#include "Plantation/PryorsPlantationStations.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeDoors.h"
#include "PryorsNeighbourhood.h"

// Exercise the real use target and player capsule on a disposable owned profile.
static FAutoConsoleCommandWithWorld FourthPassages(TEXT("Pryors.TestFourth"),TEXT("Check the gym and garage doors in an isolated Fourth game."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !FParse::Param(FCommandLine::Get(),TEXT("FourthTest")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Scene=TWeakObjectPtr<UWorld>(World)](float)
        {
            using namespace PryorsPlantation;
            auto* W=Scene.Get();
            auto* PC=W ? Cast<APryorsPlayerController>(W->GetFirstPlayerController()) : nullptr;
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || PryorsNeighbourhood::ResidenceChoice()!=4) return false;
            FPryorsHomeDoors Doors;
            Doors.Begin();
            FStations Stations;
            int32 Errors=0;
            for (int32 Id : {3,5}) for (int32 Side : {-1,1})
            {
                const int32 Kind=PryorsNeighbourhood::Chosen();
                FVector Mid=FPryorsHomeDoors::Aim(Kind,Id,false).At;
                Mid.Z=Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+6;
                const FVector Step=Id==3 ? FVector(0,Side*92,0) : FVector(Side*92,0,0);
                const auto Toggle=[&](bool Open)
                {
                    Stations.Doors=Doors.Open();
                    FPryorsInteractionRay Ray(*Pawn);
                    Ray.Origin=Pawn->GetActorLocation()+FVector(0,0,60);
                    Ray.Direction=(FPryorsHomeDoors::Aim(Kind,Id,!Open).At-Ray.Origin).GetSafeNormal();
                    const auto Focus=Stations.Find(State{},Pawn->GetActorLocation(),Ray.Direction,false,&Ray);
                    if (Focus.Station!=EStation::Door || Focus.Index!=Id || !Doors.Use(*PC,Id)) return false;
                    // Keep the use ray and straight passage centred. Step clear of the
                    // 160 cm leaf on its inward side while the panel is moving.
                    const FVector At=Pawn->GetActorLocation();
                    const FVector Out=Id==3 ? -FVector::RightVector : FVector::ForwardVector;
                    const bool Inside=FVector::DotProduct(At-Mid,Out)<0;
                    const FVector Along=Id==3 ? FVector::ForwardVector : FVector::RightVector;
                    if (Inside) Pawn->SetActorLocation(Mid-Out*172.+Along*64.,true);
                    for (int32 Frame=0;Frame<100;++Frame) Doors.Tick(*W,.01f);
                    if (Inside) Pawn->SetActorLocation(At,true);
                    return !Doors.Moving(Id) && bool(Doors.Open()&(1u<<Id))==Open;
                };
                const bool Start=Pawn->TeleportTo(Mid-Step,FRotator::ZeroRotator);
                const bool Opened=Start && Toggle(true);
                FHitResult Hit;
                Pawn->SetActorLocation(Mid+Step,true,&Hit);
                const bool Passed=!Hit.bBlockingHit && FVector::Dist(Pawn->GetActorLocation(),Mid+Step)<1;
                const bool Closed=Opened && Toggle(false);
                Pawn->SetActorLocation(Mid-Step,true,&Hit);
                const bool Blocked=Hit.bBlockingHit && !Hit.bStartPenetrating && Hit.Time<.5f;
                Errors+=!(Opened && Passed && Closed && Blocked);
                UE_LOG(LogTemp,Display,TEXT("FOURTH door=%d side=%d open=%d pass=%d close=%d blocked=%d"),Id,Side,Opened,Passed,Closed,Blocked);
            }
            UE_LOG(LogTemp,Display,TEXT("FOURTH errors=%d"),Errors);
            FPlatformMisc::RequestExit(false);
            return false;
        }),4.f);
    }));
#endif
