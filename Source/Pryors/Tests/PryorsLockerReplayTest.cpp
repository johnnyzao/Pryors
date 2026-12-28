#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "UnrealClient.h"

namespace
{
struct FLockerReplay
{
    int32 Step=0;
    double Next=4;
    FVector Start=FVector::ZeroVector;
    FString Folder;
    static void Key(FKey K,bool Down)
    {
        const FKeyEvent Event(K,FModifierKeysState(),0,false,0,0);
        if (Down) FSlateApplication::Get().ProcessKeyDownEvent(Event);
        else FSlateApplication::Get().ProcessKeyUpEvent(Event);
    }
    void Shot(const TCHAR* Name) const
    {
        if (!Folder.IsEmpty()) FScreenshotRequest::RequestScreenshot(Folder/Name,true,false);
    }
    bool Finish(bool Ok,const TCHAR* Why) const
    {
        UE_LOG(LogTemp,Display,TEXT("LOCKER_REPLAY %s step=%d %s"),Ok ? TEXT("PASS") : TEXT("FAIL"),Step,Why);
        FPlatformMisc::RequestExit(false);
        return false;
    }
    bool Tick(float)
    {
        using namespace PryorsMatinePlan;
        UWorld* W=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
        auto* L=W ? W->GetAuthGameMode<APryorsLobbyMode>() : nullptr;
        auto* PC=L ? Cast<APryorsPlayerController>(W->GetFirstPlayerController()) : nullptr;
        auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!P || W->GetTimeSeconds()<4) return true;
        const double Now=W->GetTimeSeconds();
        if (PC->SettingsOpen()) return Finish(false,TEXT("settings intercepted the locker"));
        if (Step>=5 && L->Modal()) return Finish(false,TEXT("locker did not close or reopened"));
        if (Now<Next) return true;
        Next=Now+.15;
        switch (Step++)
        {
        case 0:
        {
            FParse::Value(FCommandLine::Get(),TEXT("LockerShots="),Folder);
            FSlateApplication::Get().SetAllUserFocusToGameViewport();
            const auto Front=At(Bar,3.9,-3.9);
            P->SetActorLocation(PryorsMatine::Point(Front.X,Front.Y,1.2));
            PC->SetControlRotation(FRotator(-7,-FMath::RadiansToDegrees(Bar.Turn),0));
            Next=Now+1;
            break;
        }
        case 1:
            if (L->Spot(*PC)!=Cans || L->Modal()) return Finish(false,TEXT("not facing cans"));
            Shot(TEXT("01-cans.png"));
            break;
        case 2: Key(EKeys::E,true); break;
        case 3:
            Key(EKeys::E,false);
            if (!L->Modal()) return Finish(false,TEXT("E did not open locker"));
            Shot(TEXT("02-open.png"));
            Next=Now+1.5;
            break;
        case 4:
            if (!L->Modal()) return Finish(false,TEXT("closed before Escape"));
            Key(EKeys::Escape,true);
            break;
        case 5:
            Key(EKeys::Escape,false);
            Next=Now+.55;
            break;
        case 6:
            if (PC->bShowMouseCursor || PC->IsMoveInputIgnored() || PC->IsLookInputIgnored() || !P->InputEnabled())
                return Finish(false,TEXT("controls blocked"));
            Shot(TEXT("03-escape.png"));
            Start=P->GetActorLocation();
            Key(EKeys::A,true);
            Next=Now+.033;
            break;
        case 7: Key(EKeys::S,true); Next=Now+.40; break;
        case 8:
        {
            const FVector Delta=P->GetActorLocation()-Start;
            const double Speed=P->GetVelocity().Size2D();
            Key(EKeys::S,false);
            Key(EKeys::A,false);
            const FVector Local=FRotator(0,PC->GetControlRotation().Yaw,0).UnrotateVector(Delta);
            UE_LOG(LogTemp,Display,TEXT("LOCKER_REPLAY E Escape A+S settings=%d locker=%d back=%.1f left=%.1f distance=%.1f cm speed=%.1f cm/s"),
                int(PC->SettingsOpen()),int(L->Modal()),-Local.X,-Local.Y,Delta.Size2D(),Speed);
            if (Local.X>=-10 || Local.Y>=-10 || Speed<30) return Finish(false,TEXT("no diagonal walk"));
            Shot(TEXT("04-walking.png"));
            Next=Now+1;
            break;
        }
        default: return Finish(true,TEXT("walking and settings stayed closed"));
        }
        return true;
    }
};
FAutoConsoleCommand LockerReplayCommand(TEXT("Pryors.TestLockerReplay"),TEXT("Replay the film cans exit and walk away."),
    FConsoleCommandDelegate::CreateLambda([](){
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Test=FLockerReplay()](float Dt) mutable {return Test.Tick(Dt);}));
    }));
}
#endif
