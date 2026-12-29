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

namespace PortoT1Test
{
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
            struct FLane { double X,Y,DX,DY,Length; int32 Level; bool Stairs; };
            static constexpr FLane Lanes[]={
                {2850,180,0,-1,1910,0,true},
                {2850,-1730,-1,0,390,0,false},
                {2460,-1730,0,1,1350,0,false},
                {2460,-1000,-1,0,1960,0,false},
                {2850,-410,0,-1,1320,1,true},
                {2460,-1000,-1,0,2100,1,false},
                {440,-500,0,-1,1000,1,false},
                {1320,-500,0,-1,1000,2,false},
                {2035,-500,0,-1,1000,3,false}};
            constexpr int32 Count=UE_ARRAY_COUNT(Lanes);
            const FLane Lane=Lanes[Leg%Count];
            const double Speed=Leg<Count ? 250. : 600.;
            const double Length=Lane.Length;
            const double Now=World.GetTimeSeconds();
            const double Dt=FMath::Clamp(LastTime>0. ? Now-LastTime : double(World.GetDeltaSeconds()),.001,.04);
            LastTime=Now;
            const double Travel=FMath::Min(Length,Distance+Speed*Dt);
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
                    double Z=94.+335.*Lane.Level;
                    if (Lane.Stairs)
                    {
                        const double Rise=Lane.Level ? 335. : 365.1;
                        const double W=-Y;
                        const auto Steps=[W](double Start)
                        {
                            return FMath::Clamp(FMath::FloorToInt((W-Start)/32.)+1,0,11);
                        };
                        Z+=Rise*((Steps(600.)+Steps(1240.))/22.-1.);
                        if (!Lane.Level && W<300.)
                            Z+=(X-2850.)*.0728*(1.-FMath::Max(W,0.)/300.)+FMath::Min(W,0.)*.164;
                    }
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
                Movement->MoveSmooth(Look.Vector()*Speed,float((Travel-Distance)/Speed));
                Movement->StopMovementImmediately();
                const FVector At=Player->GetActorLocation();
                if (FVector::Dist2D(At,Point(Travel))>12 || FMath::Abs(At.Z-Point(Travel).Z)>(Lane.Stairs ? 36. : 10.))
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("T1 obstruction leg=%d player=%d at=%s"),Leg,I,*At.ToString());
                    ++Failures;
                }
                const FVector Eye=At+FVector(0,0,68);
                const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
                for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(T1Camera),false,Player);
                    if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1 ||
                        World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Failures;
                    ++Views;
                }
            }
            Closest=FMath::Min(Closest,FVector::Dist2D(Players[0]->GetActorLocation(),Players[1]->GetActorLocation()));
            ++Frames;
            Distance=Travel;
            if (Distance<Length) return;
            UE_LOG(LogTemp,Display,TEXT("T1_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            UE_LOG(LogTemp,Display,TEXT("T1_PAIR leg=%d closest_cm=%.2f"),Leg,Closest);
            if (Closest<80. || Closest>120.) ++Failures;
            Closest=1.e6;
            LastTime=0.;
            Distance=0;
            if (++Leg<2*Count) return;
            UE_LOG(LogTemp,Display,TEXT("T1_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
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

    static FDelayedAutoRegisterHelper RegisterHotelTest(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("PryorsT1Check")) ||
            !FParse::Param(FCommandLine::Get(),TEXT("unattended"))) return;
        static FDelegateHandle Handle;
        Handle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (!World || !World->IsGameWorld() || (World->GetNetMode()!=NM_ListenServer && World->GetNetMode()!=NM_Client) ||
                World->GetMapName()!=TEXT("PortoGaia") || World->GetTimeSeconds()<.3) return;
            FWorldDelegates::OnWorldPostActorTick.Remove(Handle);
            int32 Tagged=0;
            AStaticMeshActor* Hotel=nullptr;
            for (TActorIterator<AActor> It(World);It;++It)
            {
                if (!It->ActorHasTag(TEXT("PortoT1"))) continue;
                ++Tagged;
                if (auto* A=Cast<AStaticMeshActor>(*It))
                    if (A->GetStaticMeshComponent()->IsQueryCollisionEnabled()) Hotel=A;
            }
            if (!Hotel || Tagged!=51 || FVector::Dist(Hotel->GetActorLocation(),FVector(-47003.4,-33984.1,3168.1))>1.)
            {
                UE_LOG(LogTemp,Error,TEXT("T1 missing saved hotel, tagged=%d"),Tagged);
                return;
            }
            UE_LOG(LogTemp,Display,TEXT("T1 loaded tagged=%d"),Tagged);
            if (World->GetNetMode()==NM_ListenServer)
            {
                Start(*World,Hotel->GetActorTransform());
                return;
            }
            const FTransform Site=Hotel->GetActorTransform();
            FTimerHandle Observation;
            World->GetTimerManager().SetTimer(Observation,FTimerDelegate::CreateLambda([World,Site]()
            {
                const auto* PC=World->GetFirstPlayerController();
                const APawn* Pawn=PC ? PC->GetPawn() : nullptr;
                if (!Pawn) return;
                const FVector Local=Site.InverseTransformPosition(Pawn->GetActorLocation());
                if (Local.X>0 && Local.X<3300 && Local.Y<250 && Local.Y>-2000)
                    UE_LOG(LogTemp,Display,TEXT("T1_CLIENT x=%.1f y=%.1f z=%.1f"),Local.X,Local.Y,Local.Z);
            }),.1f,true);
        });
    });
}
#endif

