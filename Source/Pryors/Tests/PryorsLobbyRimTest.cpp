#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Containers/Ticker.h"
#include "Components/CapsuleComponent.h"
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
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Folder,Step=0,Frame=0,FloorZ=0.](float) mutable
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay() || !World->GetAuthGameMode<APryorsLobbyMode>() || World->GetTimeSeconds()<5) return true;
            auto* PC=World->GetFirstPlayerController();
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P) return true;
            using namespace PryorsMatinePlan;
            struct FView { double X,Y,Yaw; };
            TArray<FView> Views={{8,68,0},{44,68,45},{44,28,90},{44,-12,135},{8,-12,180},{-28,-12,-135},{-28,28,-90},{-28,68,-45},{32,68,0},{1.5,-12,180},{45,69,45},{-29,69,-45},{45,-13,135},{-29,-13,-135},
                // Across both verges, towards the slope and back to the yard.
                {5.4,-12,-135},{5.4,-10,-45},{28,67,45},{28,65,135}};
            // Sample each new segment just inside the trigger looking outwards.
            for (int I=Hill::LowerJoin;I<Hill::UpperJoin;++I)
            {
                const FSpot A=Hill::Edge[I],B=Hill::Edge[I+1];
                const FVector Out=FVector(A.X-B.X,B.Y-A.Y,0).GetSafeNormal();
                Views.Add({(A.X+B.X)/2-Out.Y,(A.Y+B.Y)/2-Out.X,Out.Rotation().Yaw});
            }
            if (Step==Views.Num())
            {
                UE_LOG(LogTemp,Display,TEXT("LOBBY_RIM PASS"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const auto& V=Views[Step];
            if (Frame==0)
            {
                P->GetCharacterMovement()->StopMovementImmediately();
                const FVector Site=PryorsMatine::Point(V.X,V.Y);
                const FVector Up(0,0,5000);
                FHitResult Ground;
                if (Room(V.X,V.Y)<=0 || !World->LineTraceSingleByChannel(Ground,Site+Up,Site-Up,ECC_Pawn,
                        FCollisionQueryParams(SCENE_QUERY_STAT(PipasRim),false,P)))
                {
                    UE_LOG(LogTemp,Error,TEXT("LOBBY_RIM FAIL missing floor %d"),Step);
                    FPlatformMisc::RequestExit(false);
                    return false;
                }
                FloorZ=Ground.ImpactPoint.Z;
                P->SetActorLocationAndRotation(Ground.ImpactPoint+FVector(0,0,100),FRotator(0,V.Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(FRotator(Step>=10 ? -27 : -11,V.Yaw,0));
            }
            if (Frame==35)
            {
                const FVector At=P->GetActorLocation();
                UE_LOG(LogTemp,Display,TEXT("LOBBY_RIM %d %s"),Step,*At.ToString());
                if (!P->GetCharacterMovement()->IsMovingOnGround() || Room(At.Y/100,At.X/100)<0 ||
                    FMath::Abs(At.Z-FloorZ-P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight())>35 || FVector::Dist2D(At,PryorsMatine::Point(V.X,V.Y))>70)
                {
                    UE_LOG(LogTemp,Error,TEXT("LOBBY_RIM FAIL displaced step=%d plan=(%.2f,%.2f) floor=%.1f grounded=%d"),
                        Step,V.X,V.Y,FloorZ,int32(P->GetCharacterMovement()->IsMovingOnGround()));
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
