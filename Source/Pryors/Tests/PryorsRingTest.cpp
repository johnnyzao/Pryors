#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PryorsBout.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "UnrealClient.h"

// Pryors.TestRing, in the yard: walks into the ring by the way in, is stopped by the tyres, and measures a frame with and without it.
// Pictures go to -RingShots=<folder>.
struct FPryorsRingProbe
{
    int32 Stage=0,Frames=0;
    double Waited=0,Total=0,Cost[2]={};
    FString Folder;
    bool bShot=false,bBad=false;
    TWeakObjectPtr<ACameraActor> Eye;

    void Next() { ++Stage; Waited=0; Frames=0; bShot=false; }
    void Check(bool bGood,const FString& What) { UE_LOG(LogTemp,Display,TEXT("RING_TEST %s %s"),bGood ? TEXT("ok") : TEXT("BAD"),*What); bBad|=!bGood; }
    void Shot(const TCHAR* Name) { if (!bShot && !Folder.IsEmpty()) FScreenshotRequest::RequestScreenshot(Folder/Name,false,false); bShot=true; }
    void Look(APryorsPlayerController& PC,const FVector& From,const FVector& To)
    {
        if (!Eye.IsValid()) { Eye=PC.GetWorld()->SpawnActor<ACameraActor>(); Eye->GetCameraComponent()->bConstrainAspectRatio=false; Eye->GetCameraComponent()->SetFieldOfView(70); }
        Eye->SetActorLocationAndRotation(From,(To-From).Rotation());
        PC.SetViewTarget(Eye.Get());
    }
    static void Stand(APryorsPlayerController& PC,APryorsCharacter& P,const FVector& At,double Yaw)
    {
        P.SetActorLocationAndRotation(At+FVector(0,0,100),FRotator(0,Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
        PC.SetControlRotation(FRotator(-8,Yaw,0));
    }
    bool Tick(APryorsPlayerController& PC,APryorsCharacter& P,float Dt)
    {
        Waited+=Dt;
        Total+=Dt;
        if (Folder.IsEmpty()) FParse::Value(FCommandLine::Get(),TEXT("RingShots="),Folder);
        APryorsBout* Ring=nullptr;
        for (TActorIterator<APryorsBout> It(P.GetWorld());It;++It) Ring=*It;
        if (!Ring || Total>90) { Check(false,Ring ? TEXT("out of time") : TEXT("no ring in the yard")); FPlatformMisc::RequestExit(false); return false; }
        const FTransform At=Ring->GetActorTransform();
        const auto On=[&](double X,double Y,double Z=0){ return At.TransformPosition(FVector(X,Y,Z)); };
        const double Away=FVector::Dist2D(P.GetActorLocation(),At.GetLocation());
        const double In=At.Rotator().Yaw;
        switch (Stage)
        {
        case 0:
        {
            TArray<UStaticMeshComponent*> Parts;
            Ring->GetComponents(Parts);
            bool bAll=Parts.Num()==3;
            for (auto* Each : Parts) bAll&=Each->GetStaticMesh()!=nullptr;
            Check(bAll,TEXT("three parts with their models"));
            Look(PC,On(-900,-800,330),On(0,0,30));
            Stand(PC,P,On(-620,0),In);
            Next(); break;
        }
        case 1: if (Waited>4) Shot(TEXT("1-ring.png")); if (Waited>5) { Look(PC,On(-560,-260,110),On(-330,-190,30)); Next(); } break;
        case 2: if (Waited>1.5) Shot(TEXT("2-tyres.png")); if (Waited>2.2) { Look(PC,On(-250,130,165),On(410,400,60)); Next(); } break;
        case 3: if (Waited>1.5) Shot(TEXT("3-drum.png")); if (Waited>2.2) { Look(PC,PryorsMatine::Point(12,-1.5,3.2),PryorsMatine::Point(26,8,.5)); Next(); } break;
        case 4: if (Waited>1.5) Shot(TEXT("4-tables.png")); if (Waited>2.2) { PC.SetViewTarget(&P); Next(); } break;
        case 5: // by the way in
            P.AddMovementInput(-(P.GetActorLocation()-At.GetLocation()).GetSafeNormal2D());
            if (Waited>1 && Away>380) Shot(TEXT("5-walking.png"));
            if (Away<60 || Waited>8) { Check(Away<60,FString::Printf(TEXT("walked in, %.0f cm from the middle"),Away)); Next(); }
            break;
        case 6: if (Waited>1) Shot(TEXT("6-inside.png")); if (Waited>1.8) { PC.SetControlRotation(FRotator(-8,In+90,0)); Next(); } break;
        case 7: // against the tyres from the inside
            P.AddMovementInput(FRotator(0,In+81,0).Vector());
            if (Waited>4) { Check(Away>250 && Away<388,FString::Printf(TEXT("tyres stop from the inside at %.0f cm"),Away)); Stand(PC,P,On(-61,-700),In+90); Next(); }
            break;
        case 8:
            P.AddMovementInput(FRotator(0,In+90,0).Vector());
            if (Waited>4) { Check(Away>400,FString::Printf(TEXT("tyres stop from the outside at %.0f cm"),Away)); Look(PC,On(-900,-800,330),On(0,0,30)); Next(); }
            break;
        case 9: case 10:
            if (Stage==10 && Frames==0) Ring->SetActorHiddenInGame(true);
            if (Waited>1.5) { Cost[Stage-9]+=Dt; ++Frames; }
            if (Waited>6.5) { Cost[Stage-9]*=1000./FMath::Max(1,Frames); Next(); }
            break;
        default:
            UE_LOG(LogTemp,Display,TEXT("RING_TEST frame with=%.2f ms without=%.2f ms"),Cost[0],Cost[1]);
            UE_LOG(LogTemp,Display,TEXT("RING_TEST %s"),bBad ? TEXT("FAIL") : TEXT("PASS"));
            FPlatformMisc::RequestExit(false);
            return false;
        }
        return true;
    }
};

namespace
{
FAutoConsoleCommand RingTest(TEXT("Pryors.TestRing"),TEXT("Pipas: the ring of the fist fights, its way in, its tyres and its pictures."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Probe=MakeShared<FPryorsRingProbe>()](float Dt)
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay() || World->GetTimeSeconds()<4) return true;
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            return World->GetAuthGameMode<APryorsLobbyMode>() && Runner ? Probe->Tick(*PC,*Runner,Dt) : true;
        }));
    }));
}
#endif
