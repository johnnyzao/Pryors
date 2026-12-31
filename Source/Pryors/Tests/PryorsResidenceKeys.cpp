#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Components/CapsuleComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeMode.h"
#include "PryorsKeys.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodSpots.h"
#include "UnrealClient.h"

// Send the bound key through the local controller, not directly to the door manager.
static FAutoConsoleCommandWithWorld ResidenceKeys(TEXT("Pryors.TestResidenceKeys"),TEXT("Check resident doors with the use key."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !FParse::Param(FCommandLine::Get(),TEXT("ResidenceKeyTest")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [Scene=TWeakObjectPtr<UWorld>(World),Id=0,Phase=0,Errors=0,Start=0.,Checked=0,InitiallyOpen=false,Stepped=false,BeforeUse=false,Placed=false](float) mutable
        {
            using namespace PryorsNeighbourhoodPlan;
            auto* W=Scene.Get();
            auto* Mode=W ? W->GetAuthGameMode<APryorsHomeMode>() : nullptr;
            auto* PC=W ? Cast<APryorsPlayerController>(W->GetFirstPlayerController()) : nullptr;
            auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Player || !Mode || !W->GetGameViewport()) return W!=nullptr;
            const int32 Kind=PryorsNeighbourhood::Chosen();
            FDoorway List[MostDoors];
            const int32 Count=ResidentDoors(Kind,List);
            if (Id>=Count)
            {
                UE_LOG(LogTemp,Display,TEXT("RESIDENT home=%d checked=%d errors=%d"),PryorsNeighbourhood::ResidenceChoice(),Checked,Errors);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const auto& D=List[Id];
            const auto& Doors=Mode->PlantationFloor.HouseDoors();
            const bool Open=(Doors.Open()&(1u<<Id))!=0;
            const FVector Normal=(D.bAlongX ? FVector::RightVector : FVector::ForwardVector)*D.Out;
            const FVector Mid(D.X*100,D.Y*100,Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+7);
            const double Now=W->GetTimeSeconds();
            const int32 Cycle=Phase/3;
            const bool Inside=Cycle==1 || Cycle==2;
            if (Phase%3==0)
            {
                if (!Cycle) InitiallyOpen=Open;
                Stepped=false;
                const FVector At=Mid+Normal*(Inside ? -145. : 120.);
                Placed=Player->TeleportTo(At,(-Normal*(Inside ? -1. : 1.)).Rotation());
                PC->SetControlRotation((-Normal*(Inside ? -1. : 1.)).Rotation());
                Start=Now;
                ++Phase;
                return true;
            }
            if (Phase%3==1)
            {
                FVector Eye; FRotator View;
                PC->GetPlayerViewPoint(Eye,View);
                PC->SetControlRotation((FPryorsHomeDoors::Aim(Kind,Id,Open).At-Eye).Rotation());
                if (Now-Start<.5) return true;
                BeforeUse=Open;
                Placed=Placed && FVector::DotProduct(Player->GetActorLocation()-Mid,Normal)*(Inside ? -1. : 1.)>0;
                for (bool Down : {true,false})
                    PC->InputKey(FInputKeyEventArgs(W->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        PryorsKeys::Get(EPryorsAction::Use),Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
                Start=Now;
                ++Phase;
                return true;
            }
            // After pressing use, step back out of the swept arc, as a resident would.
            if (Inside && !D.bGate && !Stepped && Now-Start>=.08)
            {
                const FVector Along=D.bAlongX ? FVector::ForwardVector : FVector::RightVector;
                const FVector Side=Mid-Normal*150.+Along*(D.bFarHinge ? -1. : 1.)*(D.Wide*50.+60.);
                // A narrow hallway may have a wall beside the latch. Retreat straight down it instead.
                const FVector Back=Mid-Normal*(D.Wide*100.+60.);
                const FVector Offset=Along*(D.bFarHinge ? 25. : -25.);
                // In small rooms the basin and shower can bound both long strides.
                // Keep one capsule radius plus clearance beyond the tip of the swinging leaf.
                const double Reach=D.Wide*100.+Player->GetCapsuleComponent()->GetScaledCapsuleRadius()+12.;
                const double Diagonal=FMath::Sqrt(Reach*Reach-150.*150.)-D.Wide*50.;
                const FVector Short=Mid-Normal*150.+Along*(D.bFarHinge ? -Diagonal : Diagonal);
                const FVector Origin=Player->GetActorLocation();
                const auto Capsule=Player->GetCapsuleComponent()->GetCollisionShape();
                for (const FVector& Target : {Side,Back+Offset,Back,Back-Offset,Short})
                {
                    if (W->SweepTestByChannel(Origin,Target,FQuat::Identity,ECC_Pawn,Capsule,
                        FCollisionQueryParams(NAME_None,false,Player))) continue;
                    Player->SetActorLocation(Target,true);
                    break;
                }
                UE_LOG(LogTemp,Display,TEXT("STEP door=%d from=%s to=%s"),Id,*Origin.ToString(),*Player->GetActorLocation().ToString());
                Stepped=true;
            }
            if (Now-Start<1.7) return true;
            const bool Expected=InitiallyOpen!=(Cycle%2==0);
            FHitResult Hit;
            const bool Blocked=W->SweepSingleByChannel(Hit,Mid-Normal*75,Mid+Normal*75,FQuat::Identity,ECC_Pawn,
                Player->GetCapsuleComponent()->GetCollisionShape(),FCollisionQueryParams(NAME_None,false,Player));
            const bool Good=Placed && BeforeUse!=Open && Open==Expected && Blocked!=Expected && !Doors.Moving(Id);
            UE_LOG(LogTemp,Display,TEXT("RESIDENT id=%d gate=%d cycle=%d focus=%d open=%d blocked=%d moving=%d placed=%d before=%d pass=%d"),Id,D.bGate,Cycle,Mode->PlantationFloor.HasFocus(),Open,Blocked,Doors.Moving(Id),Placed,BeforeUse,Good);
            Errors+=!Good;
            ++Checked;
            if (++Phase==12) { ++Id; Phase=0; }
            return true;
        }),.05f);
    }));
#endif
