#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeDoors.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodSpots.h"

// Run on a disposable profile with the Brick practice choice, initially open.
static FAutoConsoleCommandWithWorld BrickPassages(TEXT("Pryors.TestBrick"),TEXT("Check Brick door cycles and swept player movement."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !FParse::Param(FCommandLine::Get(),TEXT("BrickTest")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Scene=TWeakObjectPtr<UWorld>(World)](float)
        {
            using namespace PryorsNeighbourhoodPlan;
            auto* W=Scene.Get();
            auto* PC=W ? Cast<APryorsPlayerController>(W->GetFirstPlayerController()) : nullptr;
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P || PryorsNeighbourhood::ResidenceChoice()!=5 || !P->GetCapsuleComponent()->IsQueryCollisionEnabled())
            {
                UE_LOG(LogTemp,Error,TEXT("BRICK wrong profile or player"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            auto* Capsule=P->GetCapsuleComponent();
            FPryorsHomeDoors Doors;
            Doors.Begin();
            UE_LOG(LogTemp,Display,TEXT("BRICK radius=%.1f half=%.1f mask=%u"),Capsule->GetScaledCapsuleRadius(),Capsule->GetScaledCapsuleHalfHeight(),Doors.Open());
            int32 Id=0,Errors=Doors.Open()!=MAX_uint32,Passages=0;
            for (const auto& Wall : BrickWalls)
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
                        if (!Doors.Use(*PC,Id)) return false;
                        for (int Frame=0;Frame<100;++Frame) Doors.Tick(*W,.016f);
                        return !Doors.Moving(Id) && bool(Doors.Open()&(1u<<Id))==Open;
                    };
                    const bool Opened=!Wall.Out || bool(Doors.Open()&(1u<<Id));
                    const bool A=Across(1,false),B=Across(-1,false);
                    const bool Closed=!Wall.Out || Toggle(false);
                    const bool C=!Wall.Out || Across(1,true),D=!Wall.Out || Across(-1,true);
                    const bool Reopened=!Wall.Out || Toggle(true);
                    const bool Good=Opened && A && B && Closed && C && D && Reopened;
                    Errors+=!Good;
                    UE_LOG(LogTemp,Display,TEXT("BRICK %d %.0f %.0f leaf=%d gate=%d open=%d forward=%d reverse=%d close=%d blocked=%d/%d %s"),
                        Id,Mid.X,Mid.Y,int(Wall.Out!=0),int(Hole.bGate),Opened,A,B,Closed,C,D,Good ? TEXT("PASS") : TEXT("FAIL"));
                    ++Passages;
                    if (Wall.Out) ++Id;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("BRICK total=%d doors=%d errors=%d"),Passages,Id,Errors);
            FPlatformMisc::RequestExit(false);
            return false;
        }),4.f);
    }));
#endif
