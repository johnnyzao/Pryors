#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "PryorsAdminMenu.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeMode.h"
#include "PryorsKeys.h"
#include "PryorsNeighbourhood.h"
#include "UnrealClient.h"

// Keep the normal third-person camera and exercise the real input path in a disposable home.
static FAutoConsoleCommandWithWorld HomeFurnishingsTest(TEXT("Pryors.TestFurnishings"),TEXT("Check use priority in a furnished home."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !FParse::Param(FCommandLine::Get(),TEXT("FurnishingsTest")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [Scene=TWeakObjectPtr<UWorld>(World),Cover=TWeakObjectPtr<UStaticMeshComponent>(),
             Aim=FVector::ZeroVector,Phase=0,Errors=0,Next=1.5](float) mutable
        {
            auto* W=Scene.Get();
            if (!W) return false;
            auto* PC=Cast<APryorsPlayerController>(W->GetFirstPlayerController());
            auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Player || !W->GetGameViewport() || W->GetTimeSeconds()<Next) return true;
            const auto Press=[&](FKey Key)
            {
                for (bool Down : {true,false})
                    PC->InputKey(FInputKeyEventArgs(W->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        Key,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            };
            const auto Use=PryorsKeys::Get(EPryorsAction::Use);
            if (!Phase)
            {
                for (TActorIterator<AActor> It(W);It && !Cover.IsValid();++It)
                {
                    TInlineComponentArray<UStaticMeshComponent*> Pieces(*It);
                    for (auto* Part : Pieces)
                        if (Part->GetStaticMesh() && Part->GetStaticMesh()->GetFName()==TEXT("SM_HomeMissionBoard_Cover"))
                        {
                            Cover=Part;
                            Aim=Part->GetComponentLocation()-FVector(0,0,26.5);
                            FVector Feet=Aim+Part->GetForwardVector()*110;
                            Feet.Z=97;
                            Errors+=!Player->TeleportTo(Feet,(-Part->GetForwardVector()).Rotation());
                            PC->SetControlRotation((-Part->GetForwardVector()).Rotation());
                            break;
                        }
                }
            }
            if (!Cover.IsValid())
            {
                UE_LOG(LogTemp,Error,TEXT("FURNISHINGS missing cover"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            if (Phase==1 || Phase==4)
            {
                FVector Eye;
                FRotator Rotation;
                PC->GetPlayerViewPoint(Eye,Rotation);
                PC->SetControlRotation((Aim-Eye).Rotation());
            }
            if (Phase==2) Press(PryorsKeys::Get(EPryorsAction::Admin));
            if (Phase==3)
            {
                Errors+=!PC->Admin || !PC->Admin->bOpen;
                Press(Use);
                if (PC->Admin && PC->Admin->bOpen) Press(EKeys::Escape);
            }
            if (Phase==5)
            {
                Errors+=(PC->Admin && PC->Admin->bOpen) || !Cover->IsVisible();
                Press(Use);
            }
            if (Phase==6)
            {
                Errors+=Cover->IsVisible();
                const FTransform Start=PryorsNeighbourhood::Start();
                Errors+=!Player->TeleportTo(Start.GetLocation()+FVector(0,0,130),Start.Rotator());
            }
            if (Phase==7) Press(Use);
            if (Phase==8) Errors+=Cover->IsVisible();
            UE_LOG(LogTemp,Display,TEXT("FURNISHINGS phase=%d admin=%d covered=%d errors=%d"),
                Phase,PC->Admin && PC->Admin->bOpen,Cover->IsVisible(),Errors);
            if (++Phase==9)
            {
                FPlatformMisc::RequestExit(false);
                return false;
            }
            Next=W->GetTimeSeconds()+.8;
            return true;
        }));
    }));
#endif
