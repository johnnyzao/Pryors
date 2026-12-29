#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "Components/CapsuleComponent.h"
#include "PryorsPerspective.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoC1Test
{
    void Observe(UWorld& World,const FTransform& Shop)
    {
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Shop]()
        {
            const auto* PC=World.GetFirstPlayerController();
            const auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn) return;
            const FVector Local=Shop.InverseTransformPosition(Pawn->GetActorLocation());
            if (FMath::Abs(Local.X)>180 || Local.Y<-100 || Local.Y>1100 || FMath::Abs(Local.Z-96)>20) return;
            const FVector At=Pawn->GetActorLocation();
            const FVector Eye=At+FVector(0,0,68);
            const auto* Body=CastChecked<UPryorsBodyMesh>(Pawn->GetMesh());
            FCollisionQueryParams Query(SCENE_QUERY_STAT(C1Guest),false,Pawn);
            FHitResult Floor;
            const bool Supported=World.LineTraceSingleByChannel(Floor,At,At-FVector(0,0,122),ECC_Visibility,Query)
                && Floor.ImpactNormal.Z>.9 && Floor.GetActor()
                && (Local.Y>=950.09 || Floor.GetActor()->ActorHasTag(TEXT("PortoC1")));
            int32 Clear=0;
            for (double Heading : {-1.,1.})
            {
                const FRotator Look=Shop.TransformVectorNoScale(FVector(0,Heading,0)).Rotation();
                for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Pawn,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    if (!Lens.ContainsNaN() && FVector::DotProduct(Eye-Lens,Look.Vector())>0 &&
                        FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side>0 &&
                        !World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Clear;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("C1_CLIENT y=%.1f z=%.1f floor=%d views=%d"),Local.Y,Local.Z,int32(Supported),Clear);
        }),.1f,true);
    }

    struct FRun : TSharedFromThis<FRun>
    {
        FTimerHandle Timer;
        int32 Leg=0,Frames=0,Failures=0,Views=0;
        double Along=0,LastTime=-1;
        bool Started=false;
        FTransform Shop;
        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2) return;
            if (!Started)
            {
                Started=true;
                UE_LOG(LogTemp,Display,TEXT("C1_TEST players=2"));
            }
            constexpr double Length=1100.;
            const double Speed=Leg<2 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            if (LastTime<0) { LastTime=Now; return; }
            const double Dt=FMath::Min(.04,Now-LastTime);
            LastTime=Now;
            if (Dt<=0) return;
            const double Travel=FMath::Min(Length,Along+Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                const double Sign=(I==0 ? 1. : -1.)*(Leg%2 ? -1. : 1.);
                auto Point=[&](double D)
                {
                    const double Y=Sign>0 ? 1050.-D : -50.+D;
                    const FVector P=Shop.TransformPosition(FVector(I ? 85 : -85,Y,0));
                    FHitResult Hit;
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(C1Floor),false,Player);
                    Query.AddIgnoredActor(Players[1-I]);
                    if (!World.LineTraceSingleByChannel(Hit,P+FVector(0,0,50),P-FVector(0,0,50),ECC_Visibility,Query))
                    {
                        ++Failures;
                        return P;
                    }
                    return Hit.ImpactPoint+FVector(0,0,Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.);
                };
                const FRotator Look=Shop.TransformVectorNoScale(FVector(0,-Sign,0)).Rotation();
                if (Along==0)
                {
                    Player->GetCharacterMovement()->StopMovementImmediately();
                    Player->SetActorLocationAndRotation(Point(0),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                }
                auto* Movement=Player->GetCharacterMovement();
                Movement->SetMovementMode(MOVE_Walking);
                Movement->FindFloor(Player->GetActorLocation(),Movement->CurrentFloor,false);
                Movement->MoveSmooth(Look.Vector()*Speed,float((Travel-Along)/Speed));
                const FVector At=Player->GetActorLocation();
                if (FVector::Dist2D(At,Point(Travel))>12 || FMath::Abs(At.Z-Point(Travel).Z)>10)
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("C1_TEST blocked leg=%d player=%d at=%s"),Leg,I,*At.ToString());
                    ++Failures;
                }
                Movement->StopMovementImmediately();
                const FVector Eye=At+FVector(0,0,68);
                const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
                for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(C1Camera),false,Player);
                    if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1 ||
                        World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Failures;
                    ++Views;
                }
            }
            ++Frames;
            Along=Travel;
            if (Along<Length) return;
            UE_LOG(LogTemp,Display,TEXT("C1_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            Along=0;
            LastTime=-1;
            if (++Leg<4) return;
            UE_LOG(LogTemp,Display,TEXT("C1_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void Start(UWorld& World,const FTransform& Shop)
    {
        const auto Run=MakeShared<FRun>();
        Run->Shop=Shop;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,
            Params);
    }
}
#endif
