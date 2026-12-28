#include "PryorsConnection.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsCharacter.h"
#include "PryorsFieldCache.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsLootGesture.h"
#include "PryorsLootReveal.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "UnrealClient.h"

// Pryors.TestLoot FOLDER in the TestZone: both items of the drawers through the server path, then a full shelf, one
// taken on the run, one with the other hand and one cut short by a shot. Slow motion, seen from the side of the free
// hand, or from the front or the back with "front" or "back" as second argument. The free hand has to reach ahead, shut
// behind the back and leave the pose when the gesture ends. Driven by Tests/loot_gesture.py.
struct FPryorsLootTest
{
    enum ECase { Drawer0, Drawer1, Shelf, Running, Mirrored, Shot, Count };

    static void Run(const TArray<FString>& Args)
    {
        const FString Folder=Args.Num() ? Args[0] : FString();
        const FString Angle=Args.Num()>1 ? Args[1] : FString(TEXT("side"));
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Folder,Angle,Case=0,Next=0,Ready=-1.,Begun=-1.,Ahead=0.,Behind=0.,Left=0,Pack=0,bFailed=false,bFired=false,
            Drawer=TWeakObjectPtr<APryorsFieldCache>(),Lens=TWeakObjectPtr<ACameraActor>()](float) mutable
        {
            UWorld* World=nullptr;
            for (const FWorldContext& Context:GEngine->GetWorldContexts())
                if (Context.WorldType==EWorldType::Game && Context.World()) World=Context.World();
            auto* PC=World ? Cast<APryorsPlayerController>(World->GetFirstPlayerController()) : nullptr;
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Runner || !PC->FieldReady()) return true;
            // Town furniture spawns over many ticks. Keep the same reachable drawer
            // throughout the run, including the time spent waiting for the camera.
            const double Height=Runner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4.;
            if (Ready<0)
            {
                for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                {
                    if (It->HeistSite!=-2 || It->Stock.Num()<2 || It->FurnitureIndex!=INDEX_NONE) continue;
                    const FVector Front=It->GetActorForwardVector();
                    const FVector At=It->GetActorLocation()+Front*105.+FVector(0,0,Height);
                    if (!Runner->TeleportTo(At,(-Front).Rotation()) || !It->CanReach(*Runner)) continue;
                    Drawer=*It;
                    break;
                }
                if (!Drawer.IsValid()) return true;
            }
            auto* Box=Drawer.Get();
            if (!Box)
            {
                UE_LOG(LogTemp,Error,TEXT("LOOT_TEST FAIL lost drawer"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const double Now=World->GetTimeSeconds();
            const auto Fail=[&](const TCHAR* Why)
            {
                bFailed=true;
                UE_LOG(LogTemp,Error,TEXT("LOOT_TEST FAIL case=%d %s"),Case,Why);
            };
            const auto Press=[&](FKey Key,EInputEvent Event)
            {
                PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),Key,Event,
                    Event==IE_Pressed ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            };
            const FVector Front=Box->GetActorForwardVector();
            const auto Pose=[&]
            {
                const FVector At=Box->GetActorLocation()+Front*105.+FVector(0,0,Height);
                Runner->GetCharacterMovement()->StopMovementImmediately();
                if (!Runner->TeleportTo(At,(-Front).Rotation())) Fail(TEXT("blocked drawer approach"));
                PC->SetControlRotation((-Front).Rotation());
            };
            if (Ready<0)
            {
                Ready=Now+2.;
                Pose();
                if (PC->MyHUD) PC->MyHUD->bShowHUD=false;
                auto* Camera=World->SpawnActor<ACameraActor>();
                auto* View=Camera->GetCameraComponent();
                View->SetFieldOfView(78);
                View->PostProcessSettings.bOverride_MotionBlurAmount=true;
                View->PostProcessSettings.MotionBlurAmount=0.f;
                Lens=Camera;
                Box->SetFurnitureState(1);
                Box->RevealAll();
                return true;
            }
            if (Now<Ready) return true;
            auto* Body=CastChecked<UPryorsBodyMesh>(Runner->GetMesh());
            if (Begun<0)
            {
                World->GetWorldSettings()->SetTimeDilation(.12f);
                if (Case<=Drawer1)
                {
                    PC->ServerFieldAccess(++PC->FieldRequest,uint8(PryorsFieldInventoryUI::EMode::Loot),Box);
                    if (Box->Stock.IsEmpty()) { Fail(TEXT("empty drawers")); Case=Shelf; return true; }
                    const auto Item=Box->Stock[0];
                    Left=Box->Stock.Num();
                    const auto Units=[&]()
                    {
                        int32 Total=0;
                        for (const auto& Entry:PC->FieldPack) if (Entry.Kind==Item.Kind) Total+=Entry.Count;
                        return Total;
                    };
                    Pack=Units();
                    PC->ServerFieldMove(PC->FieldRequest,Item.Id,uint8(PryorsFieldInventoryUI::EZone::Pack),INDEX_NONE);
                    UE_LOG(LogTemp,Display,TEXT("LOOT_TEST drawer=%s reachable=%d mode=%d item=%d kind=%d count=%d received=%d"),
                        *Box->GetName(),int32(Box->CanReach(*Runner)),int32(PC->FieldAuthorityMode),Item.Id,int32(Item.Kind),int32(Item.Count),Units()-Pack);
                    if (Box->Stock.Num()!=Left-1 || Box->Stock.ContainsByPredicate([&](const auto& Entry){return Entry.Id==Item.Id;}) ||
                        Units()!=Pack+Item.Count)
                        Fail(TEXT("the item did not change hands"));
                }
                else
                {
                    PC->CloseFieldInventory();
                    PryorsLootGesture::Play(*Runner,Case==Shelf ? 8 : 1);
                }
                if (PryorsLootGesture::Phase(*Runner)<0.) { Fail(TEXT("no gesture")); ++Case; return Case<Count; }
                if (Case==Mirrored && !Runner->Loot.bMirror) Fail(TEXT("the weapon stayed in the right hand"));
                Begun=Now;
                Next=0;
                Ahead=-UE_BIG_NUMBER;
                Behind=UE_BIG_NUMBER;
            }
            const double T=Now-Begun;
            if (Case==Running) Runner->AddMovementInput(-Runner->GetActorForwardVector(),1.f);
            const FVector Forward=Runner->GetActorForwardVector();
            const FVector Free=Runner->GetActorRightVector()*(Runner->Loot.bMirror ? 1. : -1.);
            const FVector Eye=Runner->GetActorLocation()+(Angle==TEXT("front") ? Forward*110.+Free*58. : Angle==TEXT("back") ? Forward*-130.+Free*50. :
                Forward*6.+Free*140.)+FVector(0,0,70);
            if (auto* Camera=Lens.Get())
            {
                Camera->SetActorLocationAndRotation(Eye,(Runner->GetActorLocation()+Forward*6.+FVector(0,0,15)-Eye).Rotation());
                PC->SetViewTarget(Camera);
            }
            const double Hand=(Body->GetBoneLocation(Runner->Loot.bMirror ? TEXT("hand_r") : TEXT("hand_l"))-Runner->GetActorLocation())|Forward;
            const double Whole=PryorsLootReveal::ReachLength(PryorsLootReveal::ReachStrokes(Case==Shelf ? 8 : 1));
            if (PryorsLootGesture::Phase(*Runner)>=0.) { Ahead=FMath::Max(Ahead,Hand); Behind=FMath::Min(Behind,Hand); }
            if (Case==Shot && T>.4)
            {
                // The real button, held for a moment.
                if (!bFired) Press(EKeys::LeftMouseButton,IE_Pressed);
                bFired=true;
                if (T<.5) return true;
                Press(EKeys::LeftMouseButton,IE_Released);
                if (Runner->Loot.Start>=0. && Runner->Loot.Cancelled<0.) Fail(TEXT("a shot must drop the gesture"));
                Case=Count;
            }
            constexpr double At[]={.12,.28,.44,.58,.70,.82,1.05};
            if (Next<int32(UE_ARRAY_COUNT(At)) && T>=At[Next] && !FScreenshotRequest::IsScreenshotRequested())
                FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("%d-%d.png"),Case,Next++),false,false);
            if (Case<Count && T<Whole+.1) return true;
            if (Case<Count)
            {
                UE_LOG(LogTemp,Display,TEXT("LOOT_TEST case=%d shots=%d ahead=%.1f behind=%.1f"),Case,Next,Ahead,Behind);
                if (Ahead<25.) Fail(TEXT("the hand did not reach the loot"));
                if (Behind>-10.) Fail(TEXT("the hand did not get to the bag"));
                if (PryorsLootGesture::Phase(*Runner)>=0.) Fail(TEXT("the gesture did not end"));
                Begun=-1;
                World->GetWorldSettings()->SetTimeDilation(1.f);
                Pose();
                Ready=Now+1.;
                ++Case;
                if (Case==Mirrored || Case==Shot) Runner->PerspectiveOptions.bShoulderFlipped=true;
                return true;
            }
            UE_LOG(LogTemp,Display,TEXT("LOOT_TEST %s"),bFailed ? TEXT("DONE WITH FAILURES") : TEXT("PASS"));
            FPlatformMisc::RequestExit(false);
            return false;
        }));
    }
};

namespace
{
    FAutoConsoleCommand LootTest(TEXT("Pryors.TestLoot"),TEXT("Photograph the loot gesture in the TestZone. Args: folder and optionally front or back."),
        FConsoleCommandWithArgsDelegate::CreateStatic(&FPryorsLootTest::Run));
}
#endif
