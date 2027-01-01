#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "PryorsBout.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsKeys.h"
#include "PryorsLobbyMode.h"
#include "PryorsMatine.h"
#include "PryorsMatinePlan.h"
#include "PryorsPlayerState.h"
#include "UnrealClient.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "RHIStats.h"
#include "Misc/FileHelper.h"

namespace
{
struct FHillProbe
{
    int32 Index=0,Trip=0,Frame=0;
    double Best=DBL_MAX,Stalled=0,Speed=0;
    bool bBad=false,bAir=false;
    int32 Attempt=0;
    double Apex=0;
    FString Folder;
    TWeakObjectPtr<ACameraActor> Camera;
    TArray<double> Samples;
    FString Counters;
    double LastTime=0;
    static FVector At(double X,double Y,double Z=0) { return PryorsMatine::Point(X,Y,Z); }
    static void Press(APryorsPlayerController& PC,FKey Key)
    {
        PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key,IE_Pressed,1.f));
        PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key,IE_Released,0.f));
    }
    static void Place(APryorsPlayerController& PC,APryorsCharacter& P,FVector Feet,double Yaw)
    {
        P.GetCharacterMovement()->StopMovementImmediately();
        P.SetActorLocationAndRotation(Feet+FVector(0,0,100),FRotator(0,Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
        PC.SetControlRotation(FRotator(-10,Yaw,0));
    }
    bool Finish(const TCHAR* Mode)
    {
        UE_LOG(LogTemp,Display,TEXT("HILL_%s %s"),Mode,bBad ? TEXT("FAIL") : TEXT("PASS"));
        FPlatformMisc::RequestExit(false);
        return false;
    }
    bool Views(APryorsPlayerController& PC,APryorsCharacter& P)
    {
        struct FView { const TCHAR* Name; FVector From; FRotator Rotation; double Focal; };
        const FView ViewsList[]={
            {TEXT("yard"),At(23.6,.23,1.65),(At(39,-4.3,2.85)-At(23.6,.23,1.65)).Rotation(),.61},
            {TEXT("top"),At(56.30,-9.15,4.05),(At(62.3,-9.15,-.72)-At(56.30,-9.15,4.05)).Rotation(),.405},
            {TEXT("sand"),At(62.68,-6.27,.064),(At(56.4,-9.6,1.14)-At(62.68,-6.27,.064)).Rotation(),.43},
            {TEXT("hill"),At(6.48,.46,23.67),FRotator(-31.8,97.225,0),931.24/1506},
            {TEXT("above"),At(5.62,25.5,138.91),FRotator(-77.595,177.695,0),878.75/1914},
            {TEXT("plan"),At(48,-8,68),FRotator(-90,0,0),.67},
            {TEXT("gallery-map"),At(55.45,-9.15,2.4),FRotator(-10,90,0),0},
            {TEXT("lane-map"),At(55.45,-9.15,-1.6),FRotator(-10,90,0),0}};
        if (Index==UE_ARRAY_COUNT(ViewsList) || (Index==2 && PryorsMatine::HillBaseline())) return Finish(TEXT("VIEWS"));
        const auto& V=ViewsList[Index];
        if (!Frame)
        {
            if (Folder.IsEmpty()) FParse::Value(FCommandLine::Get(),TEXT("HillShots="),Folder);
            if (auto* HUD=PC.GetHUD()) HUD->bShowHUD=V.Focal==0;
            if (V.Focal)
            {
                if (!Camera.IsValid()) Camera=PC.GetWorld()->SpawnActor<ACameraActor>();
                auto* Lens=Camera->GetCameraComponent();
                Lens->bConstrainAspectRatio=false;
                // Reproduce the hill photograph's shifted lens without tilting the horizon.
                const bool Shift=FCString::Strcmp(V.Name,TEXT("hill"))==0;
                constexpr float X=2*66.f/1506.f,Y=2*58.f/1506.f*16/9;
                const float Scale=Shift ? 1.2f : 1.f;
                Lens->SetScaleResolutionWithOverscan(false);
                Lens->SetCropOverscan(false);
                Lens->SetAsymmetricOverscan(Shift ? FVector4f(Scale*(1+X)-1,Scale*(1-X)-1,Scale*(1-Y)-1,Scale*(1+Y)-1) : FVector4f::Zero());
                Lens->SetFieldOfView(FMath::RadiansToDegrees(2.*FMath::Atan(.5/(Scale*V.Focal))));
                Camera->SetActorLocationAndRotation(V.From,V.Rotation);
                PC.SetViewTarget(Camera.Get());
            }
            else { Place(PC,P,V.From,V.Rotation.Yaw); PC.SetViewTarget(&P); }
        }
        ++Frame;
        const int32 Last=Index<2 ? 300 : 90;
        const double Now=FPlatformTime::Seconds();
        if (Index<2 && Frame>120 && Frame<=Last)
        {
            if (Counters.IsEmpty()) Counters=TEXT("frame_ms,game_ms,render_ms,gpu_ms,draws,primitives\n");
            Samples.Add(1000.*(Now-LastTime));
            Counters+=FString::Printf(TEXT("%.4f,%.4f,%.4f,%.4f,%u,%u\n"),Samples.Last(),
                FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),
                FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),uint32(GNumDrawCallsRHI[0]),uint32(GNumPrimitivesDrawnRHI[0]));
        }
        LastTime=Now;
        if (Frame==Last)
        {
            if (Samples.Num())
            {
                Samples.Sort();
                UE_LOG(LogTemp,Display,TEXT("HILL_FRAME %s baseline=%d n=%d median=%.3f p95=%.3f"),V.Name,
                    int32(PryorsMatine::HillBaseline()),Samples.Num(),Samples[90],Samples[171]);
                Samples.Reset();
                bBad|=!FFileHelper::SaveStringToFile(Counters,*(Folder/FString::Printf(TEXT("%s.csv"),V.Name)));
                Counters.Reset();
            }
            FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("game-%s.png"),V.Name),!V.Focal,false);
        }
        if (Frame>Last+12) { ++Index; Frame=0; }
        return true;
    }

    bool Walk(APryorsPlayerController& PC,APryorsCharacter& P,float Dt)
    {
        const FVector Route[]={
            At(0,1.5),At(7,-3.8),At(26,-3.8),At(34,-3.8,.8),At(42,-3.8,1.6),At(55.3,-3.8,2.4),
            At(55.3,-17,2.4),At(55.3,-1.3,2.4),At(55.3,-3.2,2.4),At(63.8,-3.2,.8),At(63.8,-1.2,.8),
            At(58.5,-1.2,-1.6),At(63.8,-1.2,.8),At(63.8,-3.2,.8),At(68.35,-3.2,.8),At(68.35,-15.1,.8),
            At(55.3,-15.1,2.4),At(63.8,-15.1,.8),At(63.8,-17.1,.8),At(58.2,-17.1,-1.6),
            At(58.2,-20.35,-1.6),At(43,-20.35),At(32,-9),At(36,-9.15),At(52,-9.15,-1.6),At(62.4,-9.15,-1.6)};
        constexpr int32 Count=UE_ARRAY_COUNT(Route);
        const FKey Run=PryorsKeys::Get(EPryorsAction::Run);
        if (Trip>=4) return Fixtures(PC,P);
        if (!Trip && !Index && !Frame) Place(PC,P,Route[0],90);
        if (++Frame<30) return true;
        const FVector Here=P.GetActorLocation(),Delta=Route[Trip%2 ? Count-1-Index : Index]-Here;
        const double Gap=Delta.Size2D();
        Speed=FMath::Max(Speed,double(P.GetVelocity().Size2D()));
        if (Gap<Best-4) { Best=Gap; Stalled=0; } else Stalled+=Dt;
        if (Stalled>1.25 || Gap<26)
        {
            const bool Good=Gap<26 && FMath::Abs(Delta.Z+P.GetCapsuleComponent()->GetScaledCapsuleHalfHeight())<42;
            UE_LOG(LogTemp,Display,TEXT("HILL_LEG %s trip=%d leg=%d pos=%s speed=%.1f"),Good ? TEXT("ok") : TEXT("BAD"),Trip,Index,*Here.ToString(),Speed);
            bBad|=!Good;
            Best=DBL_MAX;
            Stalled=0;
            if (!Good || ++Index==Count)
            {
                if (Trip>=2 && Speed<400) bBad=true;
                Speed=0;
                Index=1;
                if (!Good) Trip=4; else ++Trip;
                if (Trip==2) PC.InputKey(FInputKeyEventArgs::CreateSimulated(Run,IE_Pressed,1.f));
                if (Trip==4) { PC.InputKey(FInputKeyEventArgs::CreateSimulated(Run,IE_Released,0.f)); Index=Frame=0; }
            }
        }
        else
        {
            PC.SetControlRotation(FRotator(-10,Delta.Rotation().Yaw,0));
            P.AddMovementInput(Delta.GetSafeNormal2D(),float(FMath::Clamp(Gap/110.,.35,1.)));
        }
        return true;
    }

    TWeakObjectPtr<APryorsPlayerController> Guests[2];
    TWeakObjectPtr<UBoxComponent> Obstruction;
    bool Gate(APryorsPlayerController& PC,APryorsCharacter& P,APryorsBout& Ring)
    {
        const auto On=[&](double X,double Y) { return Ring.GetActorTransform().TransformPosition(FVector(X,Y,0)); };
        auto* World=PC.GetWorld();
        if (!Frame)
        {
            Place(PC,P,At(55.45,-9.15,2.4),90);
            int32 Free=0;
            const auto* Capsule=P.GetCapsuleComponent();
            const FCollisionQueryParams Query(SCENE_QUERY_STAT(HillFan),false,&P);
            for (int32 I=0;I<36;++I)
            {
                const auto Site=PryorsMatinePlan::Hill::ExitSite(I);
                const FVector Base=On(Site.X,Site.Y),Up(0,0,25);
                FHitResult Floor;
                if (!World->LineTraceSingleByChannel(Floor,Base+Up,Base-Up,ECC_Pawn,Query) ||
                    !P.GetCharacterMovement()->IsWalkable(Floor) || FMath::Abs(Floor.ImpactPoint.Z-Base.Z)>2) continue;
                const FVector Where=Floor.ImpactPoint+FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+2);
                if (!World->OverlapBlockingTestByChannel(Where,FQuat::Identity,ECC_Pawn,Capsule->GetCollisionShape(),Query)) ++Free;
            }
            UE_LOG(LogTemp,Display,TEXT("HILL_GATE clear exits=%d"),Free);
            bBad|=Free!=36;
            for (int32 I=0;I<2;++I)
            {
                auto* Guest=World->SpawnActor<APryorsPlayerController>();
                Guests[I]=Guest;
                auto* State=Guest ? Guest->GetPlayerState<APryorsPlayerState>() : nullptr;
                if (!State) { bBad=true; return Finish(TEXT("WALK")); }
                State->SetPlayerId(8100+I);
                State->Profile=PryorsCity::Thief;
                const FVector Spawn=On(-440,I ? 190 : 75)+FVector(0,0,100);
                auto* Body=World->SpawnActor<APryorsCharacter>(Spawn,FRotator::ZeroRotator);
                if (!Body) { bBad=true; return Finish(TEXT("WALK")); }
                Guest->Possess(Body);
                Body->StartLife(Spawn,FRotator(0,90,0));
                Body->bHolstered=true;
                Body->Utility=0;
                Ring.Sign(*Guest);
            }
        }
        if (++Frame==45)
        {
            for (int32 I=0;I<2;++I)
            {
                auto* Guest=Guests[I].Get();
                auto* Body=Guest ? Cast<APryorsCharacter>(Guest->GetPawn()) : nullptr;
                if (!Body) { bBad=true; return Finish(TEXT("WALK")); }
                UE_LOG(LogTemp,Display,TEXT("HILL_CALL %d %s"),I,*Guest->CityMessage);
                bBad|=Guest->CityMessage!=TEXT("Enter the ring / 20 seconds");
                Place(*Guest,*Body,On(I ? 100 : -100,0),I ? -90 : 90);
            }
        }
        if (Frame==90)
        {
            UE_LOG(LogTemp,Display,TEXT("HILL_GATE window=%d remaining=%d"),int32(Ring.Taking()),int32(Ring.Seconds));
            bBad|=!Ring.Taking() || Ring.Seconds<17;
            Place(PC,P,On(0,160),90);
        }
        if (Frame==150)
        {
            const FVector Where=P.GetActorLocation();
            const bool Safe=Ring.Taking() && FVector::Dist2D(Where,Ring.GetActorLocation())>400 &&
                P.GetCharacterMovement()->IsMovingOnGround() && P.GetCharacterMovement()->CurrentFloor.IsWalkableFloor() &&
                FMath::Abs(Where.Z-P.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-Ring.GetActorLocation().Z)<6;
            UE_LOG(LogTemp,Display,TEXT("HILL_GATE ejected=%d position=%s"),int32(Safe),*Where.ToString());
            bBad|=!Safe;
            Place(PC,P,On(0,160),90);
            auto* Block=NewObject<UBoxComponent>(&Ring);
            Block->SetBoxExtent(FVector(460,220,40));
            Block->SetWorldLocation(On(-690,0)+FVector(0,0,90));
            Block->SetCollisionResponseToAllChannels(ECR_Ignore);
            Block->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
            Block->SetGenerateOverlapEvents(false);
            Block->RegisterComponent();
            Obstruction=Block;
        }
        // The three people are still on the sand. Sample the cancellation before another walk-in.
        if (Frame>150 && Obstruction.IsValid() && !Ring.Phase)
        {
            Obstruction->DestroyComponent();
            Obstruction.Reset();
            for (int32 I=0;I<2;++I)
                if (Guests[I].IsValid() && Guests[I]->GetPawn()) Guests[I]->GetPawn()->SetActorLocation(At(32,-9-2*I,1));
            PC.SetControlRotation(FRotator(0,-90,0));
        }
        if (Frame<360)
        {
            if (!Obstruction.IsValid() && Frame>150) P.AddMovementInput((On(-475,0)-P.GetActorLocation()).GetSafeNormal2D());
            return true;
        }
        const bool Released=!Obstruction.IsValid() && !Ring.Phase && FVector::Dist2D(P.GetActorLocation(),On(-475,0))<100;
        UE_LOG(LogTemp,Display,TEXT("HILL_GATE blocked exits cancelled and walked out=%d"),int32(Released));
        bBad|=!Released;
        return Finish(TEXT("WALK"));
    }

    bool Fixtures(APryorsPlayerController& PC,APryorsCharacter& P)
    {
        auto* Ring=APryorsBout::Find(P.GetWorld());
        if (!Ring) { bBad=true; return Finish(TEXT("WALK")); }
        if (Trip==4)
        {
            if (!Frame)
            {
                if (Index<3)
                {
                    const FVector Out=Ring->Boards[Index]->GetForwardVector();
                    Place(PC,P,Ring->PromptPoint(Index)+Out*113-FVector(0,0,100),(-Out).Rotation().Yaw);
                }
                else Place(PC,P,Index==3 ? At(58,-10.41,-1.6) : At(32.5,9),90);
            }
            if (++Frame==45)
            {
                const int32 Spot=Ring->PlaceFor(P);
                if (Index<4) Press(PC,PryorsKeys::Get(EPryorsAction::Use));
                const bool Good=Spot==(Index==3 ? -2 : Index==4 ? -1 : Index) && Ring->Panel.Seated()==(Index<3);
                UE_LOG(LogTemp,Display,TEXT("HILL_USE %s index=%d spot=%d"),Good ? TEXT("ok") : TEXT("BAD"),Index,Spot);
                bBad|=!Good;
            }
            if (Frame==90)
            {
                if (Index<3) Press(PC,EKeys::BackSpace);
                if (Index==3 && PC.CityMessage==TEXT("In the queue")) Ring->Sign(PC);
                bBad|=Ring->Panel.Seated();
                Frame=0;
                if (++Index==5) { Index=0; ++Trip; }
            }
            return true;
        }

        // Guard midpoints and approach normals in plan centimetres relative to the sand.
        struct FGuard { double X,Y,Z,NX,NY; };
        static const FGuard Guards[]={
            {494,180,240,-1,0},{694,0,240,1,0},
            {91,494,240,0,-1},{-128,694,240,0,1},{460,694,240,0,1},{140,884,240,0,1},{225,786,240,1,0},
            {91,-494,240,0,1},{-128,-694,240,0,-1},{460,-694,240,0,-1},{140,-884,240,0,-1},{225,-788,240,1,0},
            {-594,-794,400,1,0},{-594,794,400,1,0},{-594,0,400,1,0},{-824,-252,400,-1,0},{-824,787,400,-1,0},
            {-709,884,400,0,1},{-1037,690,400,0,1},{-709,-884,400,0,-1},{-1037,380,400,0,-1},
            {-2765,360,240,0,-1},{-2765,710,240,0,1},{-1965,360,320,0,-1},{-1965,710,320,0,1},
            {-1370,360,400,0,-1},{-1370,710,400,0,1}};
        constexpr int32 Straight=UE_ARRAY_COUNT(Guards);
        if (Index==Straight+2*UE_ARRAY_COUNT(PryorsMatinePlan::Hill::Flights)) return Gate(PC,P,*Ring);
        FVector Target,Direction;
        if (Index<Straight)
        {
            const auto G=Guards[Index];
            Target=Ring->GetActorLocation()+FVector(G.Y,G.X,G.Z);
            Direction=FVector(G.NY,G.NX,0);
        }
        else
        {
            const int32 Flight=(Index-Straight)/2;
            const auto G=PryorsMatinePlan::Hill::Flights[Flight];
            const bool bRight=(Index-Straight)%2!=0;
            const double Tread=FMath::Abs(G.X1-G.X0)/(Flight>=4 ? 5 : Flight%2 ? 10 : 15);
            // The two inner rails touch a second, level rail on the stand.
            // Cross both from the last tread where the two floors are level.
            const bool AlongStand=(Flight==0 && bRight) || (Flight==2 && !bRight);
            const double Step=AlongStand ? 14 : FMath::FloorToDouble(.5*FMath::Abs(G.X1-G.X0)/Tread+.01);
            const double X=G.X0+FMath::Sign(G.X1-G.X0)*(Step+.16)*Tread;
            Target=At(X,bRight ? G.Y1-.05 : G.Y0+.05,G.Z+(Step+1)*.16);
            Direction=FVector(bRight ? 1 : -1,0,0);
        }
        // A standing jump against the rail loses horizontal speed before the apex.
        // Give the player a short run-up. Never override the jump or the collision.
        static constexpr double Starts[]={117,101,134,91};
        if (!Frame) { Place(PC,P,Target-Direction*Starts[Attempt],Direction.Rotation().Yaw); bAir=false; Apex=0; }
        ++Frame;
        if (Frame==36) P.Jump();
        if (Frame==46) P.StopJumping();
        if (Frame>=30 && Frame<78) P.AddMovementInput(Direction);
        Apex=FMath::Max(Apex,P.GetActorLocation().Z-P.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-Target.Z);
        if (Frame>36 && P.GetVelocity().Z>100) bAir=true;
        if (Frame>135)
        {
            const double Gap=(P.GetActorLocation()-Target)|Direction;
            const bool Landed=P.GetCharacterMovement()->IsMovingOnGround();
            UE_LOG(LogTemp,Display,TEXT("HILL_JUMP rail=%d airborne=%d landed=%d distance=%.1f attempt=%d apex=%.1f"),Index,int32(bAir),int32(Landed),Gap,Attempt,Apex);
            Frame=0;
            if (Gap<=40 && ++Attempt<UE_ARRAY_COUNT(Starts)) return true;
            bBad|=!bAir || !Landed || Gap<=40;
            Attempt=0;
            ++Index;
        }
        return true;
    }
};
FAutoConsoleCommand HillTest(TEXT("Pryors.TestHill"),TEXT("Walk the Pipas hill or capture paired views with -HillViews."),
    FConsoleCommandDelegate::CreateLambda([]()
    {
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Probe=MakeShared<FHillProbe>()](float Dt)
        {
            UWorld* World=GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
            if (!World || !World->HasBegunPlay() || World->GetTimeSeconds()<4 || !World->GetAuthGameMode<APryorsLobbyMode>()) return true;
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!P) return true;
            return FParse::Param(FCommandLine::Get(),TEXT("HillViews")) ? Probe->Views(*PC,*P) : Probe->Walk(*PC,*P,Dt);
        }));
    }));
}
#endif
