#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "PryorsLegendaryEntrance.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "PryorsKeys.h"
#include "PryorsWatchmakerPlan.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"

// Use the bound key on the actual TestZone house. Never run this in the player's review window.
struct FLegendaryEntranceTest
{
    using FTarget=APryorsLegendaryEntrance;
    static void Run(UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !World->GetMapName().EndsWith(TEXT("TestZone")) || !FParse::Param(FCommandLine::Get(),TEXT("unattended")) ||
            !FParse::Param(FCommandLine::Get(),TEXT("LegendaryEntranceTest"))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [Scene=TWeakObjectPtr<UWorld>(World),Phase=0,Errors=0,Since=0.](float) mutable
        {
            auto* W=Scene.Get();
            if (!W) return false;
            const double Now=W->GetTimeSeconds();
            auto* PC=Cast<APryorsPlayerController>(W->GetFirstPlayerController());
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            const auto* State=W->GetGameState<APryorsGameState>();
            if (!Runner || !State || !PC->FieldReady() || !W->GetGameViewport() || Now<4.)
            {
                if (Now<45.) return true;
                UE_LOG(LogTemp,Error,TEXT("LEGENDARY_ENTRANCE FAIL player unavailable"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const auto FindAt=[W](FVector Local)->FTarget*
            {
                const FVector Position=FPryorsBlock::Origin+PryorsWatchmaker::At(Local);
                for (TActorIterator<FTarget> It(W);It;++It)
                    if (It->GetActorLocation().Equals(Position,2.)) return *It;
                return nullptr;
            };
            auto* Front=FindAt(FVector(1500,11,8));
            auto* Rear=FindAt(FVector(2170,2189,8));
            auto* Key=FindAt(FVector(1920,-44,97));
            if (!Front || !Rear || !Key)
            {
                if (Now<30.) return true;
                UE_LOG(LogTemp,Error,TEXT("LEGENDARY_ENTRANCE FAIL missing door or key"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const auto Check=[&](bool Ok,const TCHAR* Label)
            {
                Errors+=!Ok;
                UE_LOG(LogTemp,Display,TEXT("LEGENDARY_STEP %d %s %s"),Phase,Label,Ok ? TEXT("PASS") : TEXT("FAIL"));
            };
            const auto Units=[PC]()
            {
                return PryorsFieldGrid::Units(PC->SeizablePack(),PryorsFieldGrid::LegendaryHouseKey);
            };
            const auto Clear=[&](FTarget* Door,bool bOpen)
            {
                const FVector At=Door->Focus(),Offset=Door->GetActorForwardVector()*55.;
                const FCollisionQueryParams Trace(SCENE_QUERY_STAT(LegendaryThresholdTest),false,Runner);
                const bool bBlocked=W->SweepTestByChannel(At-Offset,At+Offset,FQuat::Identity,ECC_Pawn,
                    Runner->GetCapsuleComponent()->GetCollisionShape(),Trace);
                const bool bObscured=W->LineTraceTestByChannel(At-Offset,At+Offset,ECC_Visibility,Trace);
                return bBlocked!=bOpen && bObscured!=bOpen && (Door->UsedAt>0)==bOpen;
            };
            // Front without a key, back from the street, then pickup, front, back from each side.
            FTarget* Stops[]={Front,Rear,Key,Front,Rear,Rear};
            const int32 Step=Phase/3;
            auto* Target=Stops[Step];
            if (Phase%3==0)
            {
                if (!Phase)
                {
                    Check(Front->Opening.Equals(FVector2D(196,295),.1) && Rear->Opening.Equals(Front->Opening,.1) &&
                        Front->GetActorForwardVector().Equals(FVector::ForwardVector,.001) &&
                        Rear->GetActorForwardVector().Equals(-FVector::ForwardVector,.001),TEXT("door_dimensions_and_facing"));
                    Check(Front->KeyKind==PryorsFieldGrid::LegendaryHouseKey && Key->KeyKind==Front->KeyKind &&
                        Rear->KeyKind==Front->KeyKind,TEXT("matching_key"));
                    Check(!Units() && Clear(Front,false) && Clear(Rear,false),TEXT("locked"));
                    Check(Front->Model->GetStaticMesh() && Rear->Model->GetStaticMesh() &&
                        Key->Model->GetStaticMesh() && Key->Model->IsVisible(),TEXT("physical_models"));
                    const auto Def=PryorsFieldGrid::Describe(PryorsFieldGrid::LegendaryHouseKey);
                    Check(Def.Rarity==PryorsFieldGrid::Legendary && Def.Width==1 && Def.Height==1,TEXT("legendary_item"));
                }
                const FVector Out=Target->GetActorForwardVector()*(Step==5 ? -1. : 1.);
                FVector At=Target->GetActorLocation()+Out*115.;
                At.Z=Front->GetActorLocation().Z+Runner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4.;
                Check(Runner->TeleportTo(At,(-Out).Rotation()),TEXT("stand"));
                PC->SetControlRotation((-Out).Rotation());
            }
            else if (Phase%3==1)
            {
                FVector Eye;
                FRotator View;
                PC->GetPlayerViewPoint(Eye,View);
                PC->SetControlRotation((Target->Focus()-Eye).Rotation());
                if (Now-Since<.6) return true;
                Check(FTarget::Nearby(*Runner)==Target,TEXT("target"));
                bool bLocked=false;
                Target->Prompt(*Runner,bLocked);
                Check(bLocked==(Step==0 || Step==1 || Step==4),TEXT("caption"));
                for (bool bDown : {true,false})
                    PC->InputKey(FInputKeyEventArgs(W->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        PryorsKeys::Get(EPryorsAction::Use),bDown ? IE_Pressed : IE_Released,bDown ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            }
            else
            {
                if (Now-Since<.9) return true;
                if (Step==2)
                {
                    Check(Units()==1 && !Key->Model->IsVisible(),TEXT("picked_up"));
                    PC->ServerUseLoose(State->Revision,Key);
                    PC->ServerUseLoose(State->Revision,Front);
                    Check(Units()==1 && Clear(Front,false),TEXT("no_duplicate_or_remote_unlock"));
                }
                else Check(Clear(Target,Step==3 || Step==5),TEXT("threshold"));
                if (Step==5)
                {
                    Check(Units()==1 && Clear(Front,true),TEXT("reusable_key_shared_access"));
                    UE_LOG(LogTemp,Display,TEXT("LEGENDARY_ENTRANCE %s errors=%d"),Errors ? TEXT("FAIL") : TEXT("PASS"),Errors);
                    FPlatformMisc::RequestExit(false);
                    return false;
                }
            }
            ++Phase;
            Since=Now;
            return true;
        }));
    }
};

static FAutoConsoleCommandWithWorld LegendaryEntranceCommand(TEXT("Pryors.TestLegendaryEntrance"),
    TEXT("Check the legendary key, the entrance lock and the rear exit in the TestZone."),
    FConsoleCommandWithWorldDelegate::CreateStatic(&FLegendaryEntranceTest::Run));
#endif
