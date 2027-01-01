#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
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
#include "PryorsBlock.h"
#include "PryorsTestTown.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsKeys.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "UnrealClient.h"

// Pryors.TestRing, in the yard: walks into the ring by the way in, is stopped by the tyres, and measures a frame with and without it.
// Pictures go to -RingShots=<folder>.
struct FPryorsRingProbe
{
    int32 Stage=0,Frames=0,Leg=0,Trip=0;
    double Best=1.e6,Stalled=0,TopSpeed=0;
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
    bool Town(APryorsPlayerController& PC,float Dt)
    {
        Total+=Dt;
        APryorsBout* Ring=APryorsBout::Find(PC.GetWorld());
        if (!Ring && Total<60) return true;
        const FVector O=FPryorsBlock::Origin;
        const FVector Plot=O+PryorsTestTown::FightPlot;
        if (!Ring || FVector::Dist2D(Ring->GetActorLocation(),Plot)>1 || !Ring->Stand->GetStaticMesh() ||
            Ring->Stand->GetStaticMesh()->GetName()!=TEXT("SM_FightStand"))
        {
            UE_LOG(LogTemp,Error,TEXT("FIGHT_PLOT FAIL missing or misplaced ring"));
            FPlatformMisc::RequestExit(false);
            return false;
        }
        if (Folder.IsEmpty()) FParse::Value(FCommandLine::Get(),TEXT("RingShots="),Folder);
        Waited+=Dt;
        if (!Stage) Look(PC,O+FVector(-1390,1480,230),O+FVector(-4640,0,110));
        else Look(PC,Plot+FVector(1470,1070,240),Plot+FVector(0,0,150));
        if (Waited>3) Shot(Stage ? TEXT("west-approach.png") : TEXT("clear-bays.png"));
        if (Waited>4 && !Stage) Next();
        if (Waited<4) return true;
        UE_LOG(LogTemp,Display,TEXT("FIGHT_PLOT PASS"));
        FPlatformMisc::RequestExit(false);
        return false;
    }
    bool Tick(APryorsPlayerController& PC,APryorsCharacter& P,float Dt)
    {
        Waited+=Dt;
        Total+=Dt;
        if (Folder.IsEmpty()) FParse::Value(FCommandLine::Get(),TEXT("RingShots="),Folder);
        APryorsBout* Ring=nullptr;
        for (TActorIterator<APryorsBout> It(P.GetWorld());It;++It) Ring=*It;
        if (!Ring || Total>180) { Check(false,Ring ? TEXT("out of time") : TEXT("no ring in the yard")); FPlatformMisc::RequestExit(false); return false; }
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
            bool bAll=Parts.Num()==8 && Ring->Stand->GetStaticMesh() &&
                Ring->Stand->GetStaticMesh()->GetName()==TEXT("SM_FightHillStand");
            for (auto* Each : Parts) bAll&=Each->GetStaticMesh()!=nullptr;
            Check(bAll,TEXT("ring, stand and three boards"));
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
            if (Waited>4) { Check(Away>250 && Away<388,FString::Printf(TEXT("tyres stop from the inside at %.0f cm"),Away)); Stand(PC,P,On(-61,-610),In+90); Next(); }
            break;
        case 8:
            P.AddMovementInput(FRotator(0,In+90,0).Vector());
            if (Waited>4) { Check(Away>400,FString::Printf(TEXT("tyres stop from the outside at %.0f cm"),Away)); Look(PC,On(-900,-800,330),On(0,0,30)); Next(); }
            break;
        case 9: Look(PC,PryorsMatine::Point(0,1.5,170./100),On(0,0,170)); if (Waited>1) Shot(TEXT("arrival.png")); if (Waited>1.5) Next(); break;
        case 10: Look(PC,On(555,220,409),On(0,0,65)); if (Waited>1) Shot(TEXT("stand.png")); if (Waited>1.5) Next(); break;
        case 11: Look(PC,On(-200,0,154),On(440,0,235)); if (Waited>1) Shot(TEXT("sand.png")); if (Waited>1.5) Next(); break;
        case 12: Look(PC,On(130,0,1800),On(131,0)); if (Waited>1) Shot(TEXT("above.png")); if (Waited>1.5) Next(); break;
        case 13:
        {
            // One start on the ground. No repositioning between flights or at a turn.
            const FKey Run=PryorsKeys::Get(EPryorsAction::Run);
            if (Waited==Dt)
            {
                PC.SetViewTarget(&P);
                Stand(PC,P,On(-455,795),In);
                Check(FMath::IsNearlyEqual(P.GetCapsuleComponent()->GetScaledCapsuleRadius(),40.f),TEXT("80 cm player diameter"));
            }
            const double S=(Trip%2) ? -1. : 1.;
            const FVector Points[]={On(135,795*S),On(135,595*S),On(595,595*S),
                On(595,-595*S),On(135,-595*S),On(135,-795*S),On(-455,-795*S)};
            const FVector Here=P.GetActorLocation();
            const FVector Delta=Points[Leg]-Here;
            const double Gap=Delta.Size2D();
            TopSpeed=FMath::Max(TopSpeed,double(P.GetVelocity().Size2D()));
            if (Gap<Best-4) { Best=Gap; Stalled=0; }
            else Stalled+=Dt;
            if (Stalled>1.25 || Waited>100)
            {
                Check(false,FString::Printf(TEXT("stand stop trip=%d leg=%d local=%s"),Trip,Leg,*At.InverseTransformPosition(Here).ToString()));
                Trip=4;
            }
            else if (Gap<26)
            {
                const double Height=Here.Z-At.GetLocation().Z;
                Check(Leg==6 ? Height<150 : Height>310,FString::Printf(TEXT("stand trip=%d leg=%d height=%.0f"),Trip,Leg,Height));
                Best=1.e6;
                Stalled=0;
                if (++Leg==UE_ARRAY_COUNT(Points))
                {
                    if (Trip>=2) Check(TopSpeed>400,TEXT("running pace reached"));
                    TopSpeed=0;
                    Leg=0;
                    if (++Trip==2) PC.InputKey(FInputKeyEventArgs::CreateSimulated(Run,IE_Pressed,1.f));
                }
            }
            else
            {
                PC.SetControlRotation(FRotator(-10,Delta.Rotation().Yaw,0));
                P.AddMovementInput(Delta.GetSafeNormal2D(),float(FMath::Clamp(Gap/110.,.35,1.)));
            }
            if (Trip==4)
            {
                PC.InputKey(FInputKeyEventArgs::CreateSimulated(Run,IE_Released,0.f));
                Stand(PC,P,On(562,0,240),In+180);
                Next();
            }
            break;
        }
        case 14:
            if (Waited>.5 && !Ring->Panel.Seated())
            {
                const int32 Spot=Ring->PlaceFor(P);
                const FKey Use=PryorsKeys::Get(EPryorsAction::Use);
                PC.InputKey(FInputKeyEventArgs::CreateSimulated(Use,IE_Pressed,1.f));
                PC.InputKey(FInputKeyEventArgs::CreateSimulated(Use,IE_Released,0.f));
                Check(Spot==1 && Ring->Panel.Seated(),TEXT("opened the rear paper"));
            }
            if (Waited>2.7) Shot(TEXT("board.png"));
            if (Waited>3.4)
            {
                PC.InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::BackSpace,IE_Pressed,1.f));
                PC.InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::BackSpace,IE_Released,0.f));
                Check(!Ring->Panel.Seated(),TEXT("board released input"));
                Look(PC,On(-900,-800,330),On(0,0,30));
                Next();
            }
            break;
        case 15: case 16:
            if (Stage==16 && Frames==0)
            {
                Ring->Stand->SetVisibility(false);
                for (auto& Board : Ring->Boards) Board->SetVisibility(false);
            }
            if (Waited>1.5) { Cost[Stage-15]+=Dt; ++Frames; }
            if (Waited>6.5) { Cost[Stage-15]*=1000./FMath::Max(1,Frames); Next(); }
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
            if (PC && FParse::Param(FCommandLine::Get(),TEXT("FightPlotShots"))) return Probe->Town(*PC,Dt);
            return World->GetAuthGameMode<APryorsLobbyMode>() && Runner ? Probe->Tick(*PC,*Runner,Dt) : true;
        }));
    }));
}
#endif
