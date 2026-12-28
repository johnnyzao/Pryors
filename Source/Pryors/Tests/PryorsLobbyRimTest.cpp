#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsCharacter.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "UnrealClient.h"

namespace
{
FAutoConsoleCommand LobbyRimTest(TEXT("Pryors.TestLobbyRim"),TEXT("Capture the Pipas approaches, sides and corners."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FString Folder;
        if (!FParse::Value(FCommandLine::Get(),TEXT("LobbyRimShots="),Folder) || Folder.IsEmpty()) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Folder,Step=0,Frame=0](float) mutable
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay() || !World->GetAuthGameMode<APryorsLobbyMode>() || World->GetTimeSeconds()<5) return true;
            auto* PC=World->GetFirstPlayerController();
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P) return true;
            using namespace PryorsMatinePlan;
            struct FView { double X,Y,Yaw; };
            constexpr FView Views[]={{8,68,0},{44,68,45},{44,28,90},{44,-12,135},{8,-12,180},{-28,-12,-135},{-28,28,-90},{-28,68,-45},{32,68,0},{1.5,-12,180},{45,69,45},{-29,69,-45},{45,-13,135},{-29,-13,-135},
                // Across both verges, towards the slope and back to the yard.
                {5.4,-12,-135},{5.4,-10,-45},{28,67,45},{28,65,135}};
            if (Step==UE_ARRAY_COUNT(Views))
            {
                UE_LOG(LogTemp,Display,TEXT("LOBBY_RIM PASS"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const auto& V=Views[Step];
            if (Frame==0)
            {
                P->GetCharacterMovement()->StopMovementImmediately();
                P->SetActorLocationAndRotation(PryorsMatine::Point(V.X,V.Y,1),FRotator(0,V.Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(FRotator(Step>=10 ? -27 : -11,V.Yaw,0));
            }
            if (Frame==35)
            {
                const FVector At=P->GetActorLocation();
                UE_LOG(LogTemp,Display,TEXT("LOBBY_RIM %d %s"),Step,*At.ToString());
                if (At.Z<40 || At.Z>200 || FVector::Dist2D(At,PryorsMatine::Point(V.X,V.Y))>70)
                {
                    UE_LOG(LogTemp,Error,TEXT("LOBBY_RIM FAIL displaced"));
                    FPlatformMisc::RequestExit(false);
                    return false;
                }
                FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("rim%d.png"),Step),true,false);
            }
            if (++Frame==41) { ++Step; Frame=0; }
            return true;
        }));
    }));
}
#endif
