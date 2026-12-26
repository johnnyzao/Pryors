#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Plantation/PryorsPlantationStations.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeDoors.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodSpots.h"

// Run on a disposable, owned Ranch profile with every door initially shut.
static FAutoConsoleCommandWithWorld RanchPassages(TEXT("Pryors.TestRanch"),TEXT("Check Ranch door cycles and swept player movement."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !FParse::Param(FCommandLine::Get(),TEXT("RanchTest")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Scene=TWeakObjectPtr<UWorld>(World)](float)
        {
            using namespace PryorsNeighbourhoodPlan;
            auto* W=Scene.Get();
            auto* PC=W ? Cast<APryorsPlayerController>(W->GetFirstPlayerController()) : nullptr;
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P || PryorsNeighbourhood::ResidenceChoice()!=3 || !P->GetCapsuleComponent()->IsQueryCollisionEnabled())
            {
                UE_LOG(LogTemp,Error,TEXT("RANCH wrong profile or player"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            auto* Capsule=P->GetCapsuleComponent();
            FPryorsHomeDoors Doors;
            Doors.Begin();
            UE_LOG(LogTemp,Display,TEXT("RANCH radius=%.1f half=%.1f mask=%u"),Capsule->GetScaledCapsuleRadius(),Capsule->GetScaledCapsuleHalfHeight(),Doors.Open());
            int32 Id=0,Errors=Doors.Open()!=0;
            int32 Layers=0;
            for (const auto& Mesh : RanchMeshes)
                if (Mesh.Name[0]=='_')
                {
                    ++Layers;
                    Errors+=FMath::Abs(Mesh.Y-2.30-RanchData.Front.Y)>.001;
                }
            UE_LOG(LogTemp,Display,TEXT("RANCH shell=%d errors=%d"),Layers,Errors);
            Errors+=Layers!=9;
            for (const auto& Wall : WallsRanch)
            {
                const bool X=Wall.X1-Wall.X0>Wall.Y1-Wall.Y0;
                for (int I=0;I<Wall.Count;++I)
                {
                    const auto& Hole=Wall.Holes[I];
                    if (Hole.bShutter) continue;
                    const FVector Mid(100*(X ? Hole.At : (Wall.X0+Wall.X1)/2),100*(X ? (Wall.Y0+Wall.Y1)/2 : Hole.At),Capsule->GetScaledCapsuleHalfHeight()+6);
                    const FVector Step=X ? FVector(0,80,0) : FVector(80,0,0);
                    const auto Across=[&](int Sign,bool Block)
                    {
                        const FVector Start=Mid-Step*Sign;
                        if (!P->TeleportTo(Start,FRotator::ZeroRotator) || FVector::Dist(Start,P->GetActorLocation())>1) return false;
                        FHitResult Hit;
                        P->SetActorLocation(Mid+Step*Sign,true,&Hit);
                        return Block ? Hit.bBlockingHit && !Hit.bStartPenetrating && Hit.Time<.5f :
                            !Hit.bBlockingHit && FVector::Dist(P->GetActorLocation(),Mid+Step*Sign)<1;
                    };
                    const auto Toggle=[&](bool Open)
                    {
                        using namespace PryorsPlantation;
                        FStations Stations;
                        Stations.Doors=Doors.Open();
                        const FVector Aim=FPryorsHomeDoors::Aim(PryorsNeighbourhood::Chosen(),Id,!Open).At;
                        for (int Side : {-1,1})
                        {
                            if (!P->TeleportTo(Mid+Step*Side,FRotator::ZeroRotator)) return false;
                            FPryorsInteractionRay Ray(*P);
                            Ray.Origin=P->GetActorLocation()+FVector(0,0,60);
                            Ray.Direction=(Aim-Ray.Origin).GetSafeNormal();
                            const auto Focus=Stations.Find(State{},P->GetActorLocation(),Ray.Direction,false,&Ray);
                            if (Focus.Station!=EStation::Door || Focus.Index!=Id) return false;
                        }
                        if (!Doors.Use(*PC,Id)) return false;
                        for (int Frame=0;Frame<100;++Frame) Doors.Tick(*W,.016f);
                        return !Doors.Moving(Id) && bool(Doors.Open()&(1u<<Id))==Open;
                    };
                    const bool Opened=!Wall.Out || Toggle(true);
                    const bool A=Across(1,false),B=Across(-1,false);
                    const bool Closed=!Wall.Out || Toggle(false);
                    const bool C=!Wall.Out || Across(1,true),D=!Wall.Out || Across(-1,true);
                    const bool Good=Opened && A && B && Closed && C && D;
                    Errors+=!Good;
                    UE_LOG(LogTemp,Display,TEXT("RANCH %d %.0f %.0f leaf=%d gate=%d forward=%d reverse=%d %s %s"),
                        Id,Mid.X,Mid.Y,int(Wall.Out!=0),int(Hole.bGate),A,B,
                        Wall.Out ? *FString::Printf(TEXT("focus_open=%d focus_close=%d blocked=%d/%d"),Opened,Closed,C,D) : TEXT("passage"),
                        Good ? TEXT("PASS") : TEXT("FAIL"));
                    ++Id;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("RANCH total=%d errors=%d"),Id,Errors);
            FPlatformMisc::RequestExit(false);
            return false;
        }),4.f);
    }));
#endif
