#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPerspective.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"
#include "EngineUtils.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"

namespace PortoC2Test
{
    static int32 CheckViews(UWorld& World,APryorsCharacter* Player,const FRotator& Look,int32& Views)
    {
        const FVector Eye=Player->GetActorLocation()+FVector(0,0,68);
        const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
        int32 Errors=0;
        for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
        {
            FRotator Actual;
            const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
            FCollisionQueryParams Query(SCENE_QUERY_STAT(C2Camera),false,Player);
            const FVector Offset=Look.UnrotateVector(Lens-Eye);
            if (Lens.ContainsNaN() || !Actual.Equals(Look) || Offset.Y*Side<-.1 || Offset.X>.1 ||
                (Offset.X>-55. && FVector2D(Offset.Y,Offset.Z).Size()<20.) ||
                World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Errors;
            ++Views;
        }
        return Errors;
    }

    struct FCheck
    {
        FTimerHandle Timer;
        FTransform Site;
        int32 Leg=0,Frames=0,Failures=0,Views=0;
        double Distance=0, Closest=1.e6, LastTime=0;

        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2) return;
            struct FLane { double X,Y,DX,DY,Length; };
            static constexpr FLane Lanes[]={
                {0,-1320,0,1,1590}, {-1280,-290,1,0,2560},
                {-894,420,1,0,300}, {594,420,1,0,300},
                {-570,610,1,0,1140}, {-1550,1045,1,0,3100}};
            constexpr int32 Count=UE_ARRAY_COUNT(Lanes);
            const FLane Lane=Lanes[Leg%Count];
            const double Speed=Leg<Count ? 250. : 600.;
            const double Length=Lane.Length;
            const double Now=World.GetTimeSeconds();
            const double Elapsed=LastTime>0 ? Now-LastTime : .01;
            LastTime=Now;
            const double Travel=FMath::Min(Length,Distance+Speed*FMath::Clamp(Elapsed,.001,.04));
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const bool Inbound=(Leg/Count)==I;
                auto Point=[&](double D)
                {
                    const double Offset=I ? 54. : -54.;
                    const double T=Inbound ? D : Length-D;
                    const double X=Lane.X+Lane.DX*T-Lane.DY*Offset;
                    const double Y=Lane.Y+Lane.DY*T+Lane.DX*Offset;
                    const double Z=94.+X*.066*FMath::Clamp((-965.-Y)/375.,0.,1.);
                    return Site.TransformPosition(FVector(X,Y,Z));
                };
                const FRotator Look=(Point(1)-Point(0)).GetSafeNormal2D().Rotation();
                auto* Movement=Player->GetCharacterMovement();
                if (Distance==0)
                {
                    Movement->StopMovementImmediately();
                    Player->SetActorLocationAndRotation(Point(0),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                }
                Movement->SetMovementMode(MOVE_Walking);
                Movement->FindFloor(Player->GetActorLocation(),Movement->CurrentFloor,false);
                Movement->MoveSmooth(Look.Vector()*Speed,float((Travel-Distance)/Speed));
                Movement->StopMovementImmediately();
                const FVector At=Player->GetActorLocation();
                if (FVector::Dist2D(At,Point(Travel))>12 || FMath::Abs(At.Z-Point(Travel).Z)>10)
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("C2 obstruction leg=%d player=%d at=%s"),Leg,I,*At.ToString());
                    ++Failures;
                }
                const int32 ViewErrors=CheckViews(World,Player,Look,Views);
                if (ViewErrors && Failures<5)
                    UE_LOG(LogTemp,Warning,TEXT("C2 camera leg=%d player=%d at=%s"),Leg,I,*At.ToString());
                Failures+=ViewErrors;
            }
            Closest=FMath::Min(Closest,FVector::Dist2D(Players[0]->GetActorLocation(),Players[1]->GetActorLocation()));
            ++Frames;
            Distance=Travel;
            if (Distance<Length) return;
            UE_LOG(LogTemp,Display,TEXT("C2_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            UE_LOG(LogTemp,Display,TEXT("C2_PAIR leg=%d closest_cm=%.2f"),Leg,Closest);
            if (Closest<80. || Closest>120.) ++Failures;
            Closest=1.e6;
            Distance=0;
            LastTime=0;
            if (++Leg<2*Count) return;
            UE_LOG(LogTemp,Display,TEXT("C2_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void Start(UWorld& World,const FTransform& Site)
    {
        const auto Run=MakeShared<FCheck>();
        Run->Site=Site;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,Params);
    }

    static FDelayedAutoRegisterHelper RegisterCafeTest(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("PryorsC2Check")) ||
            !FParse::Param(FCommandLine::Get(),TEXT("unattended"))) return;
        static FDelegateHandle Handle;
        Handle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (!World || !World->IsGameWorld() || (World->GetNetMode()!=NM_ListenServer && World->GetNetMode()!=NM_Client) ||
                World->GetMapName()!=TEXT("PortoGaia") || World->GetTimeSeconds()<.3) return;
            FWorldDelegates::OnWorldPostActorTick.Remove(Handle);
            int32 Tagged=0;
            AStaticMeshActor* Cafe=nullptr;
            for (TActorIterator<AActor> It(World);It;++It)
            {
                if (!It->ActorHasTag(TEXT("PortoC2"))) continue;
                ++Tagged;
                if (auto* A=Cast<AStaticMeshActor>(*It))
                    if (A->GetStaticMeshComponent()->IsQueryCollisionEnabled()) Cafe=A;
            }
            if (!Cafe || Tagged!=8 || FVector::Dist(Cafe->GetActorLocation(),FVector(18937,23646,1014.7))>1.)
            {
                UE_LOG(LogTemp,Error,TEXT("C2 missing saved cafe, tagged=%d"),Tagged);
                return;
            }
            UE_LOG(LogTemp,Display,TEXT("C2 loaded tagged=%d"),Tagged);
            if (World->GetNetMode()==NM_ListenServer)
            {
                Start(*World,Cafe->GetActorTransform());
                return;
            }
            const FTransform Site=Cafe->GetActorTransform();
            FTimerHandle Observation;
            World->GetTimerManager().SetTimer(Observation,FTimerDelegate::CreateLambda([World,Site,Previous=FVector::ZeroVector]() mutable
            {
                const auto* PC=World->GetFirstPlayerController();
                APryorsCharacter* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
                if (!Pawn) return;
                const FVector At=Pawn->GetActorLocation();
                const FVector Delta=At-Previous;
                Previous=At;
                const FVector Local=Site.InverseTransformPosition(At);
                if (FMath::Abs(Local.X)>=1700. || FMath::Abs(Local.Y)>=1400. || FMath::Abs(Local.Z-94.)>=20.) return;
                FHitResult Floor;
                FCollisionQueryParams Query(SCENE_QUERY_STAT(C2ClientFloor),false,Pawn);
                const bool Grounded=World->LineTraceSingleByChannel(Floor,At,At-FVector(0,0,130),ECC_Visibility,Query)
                    && FMath::Abs(Floor.Distance-94.)<10. && Floor.ImpactNormal.Z>.9;
                // Face along replicated travel. Use local yaw when stationary or repositioned between routes.
                const FRotator Look=Delta.Size2D()>1. && Delta.Size2D()<180.
                    ? Delta.GetSafeNormal2D().Rotation() : FRotator(0,Pawn->GetActorRotation().Yaw,0);
                int32 Views=0;
                const int32 Errors=CheckViews(*World,Pawn,Look,Views);
                UE_LOG(LogTemp,Display,TEXT("C2_CLIENT x=%.1f y=%.1f floor=%d views=%d errors=%d"),Local.X,Local.Y,int32(Grounded),Views,Errors);
            }),.1f,true);
        });
    });
}
#endif
