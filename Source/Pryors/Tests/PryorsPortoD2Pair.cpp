#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPerspective.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoD2Pair
{
    struct FRun
    {
        FTimerHandle Timer;
        FTransform Site;
        int32 Leg=0,Steps=0,Failures=0,Views=0;
        double Distance=0,LastTime=0;

        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* P=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(P);
            if (Players.Num()!=2) { LastTime=0; return; }
            struct FLane { double X,Y,DX,DY,Length; };
            static constexpr FLane Routes[]={
                {-1440,1040,0,-1,1250}, {-1400,-240,1,0,2850},
                {-65,-310,0,1,910}, {-650,-670,1,0,1300}
            };
            const auto& Lane=Routes[Leg%4];
            const double Speed=Leg<8 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Elapsed=LastTime>0 ? FMath::Clamp(Now-LastTime,0.,.04) : .01;
            LastTime=Now;
            const double Next=FMath::Min(Lane.Length,Distance+Speed*Elapsed);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                auto* Movement=Player->GetCharacterMovement();
                const bool Reverse=(Leg/4)%2==I;
                const double Offset=I ? 54 : -54;
                auto Point=[&](double D)
                {
                    const double U=Reverse ? Lane.Length-D : D;
                    const double X=Lane.X+U*Lane.DX-Lane.DY*Offset;
                    const double Y=Lane.Y+U*Lane.DY+Lane.DX*Offset;
                    const double Z=(Leg%4==0) ? -FMath::Clamp((Y-100.)/800.,0.,1.)*(229.+.046*(X+1440))-FMath::Max(0.,Y-900.)*.13 : 0.;
                    return Site.TransformPosition(FVector(X,Y,Z+96));
                };
                const FRotator Look=(Point(1)-Point(0)).GetSafeNormal2D().Rotation();
                if (Distance==0)
                {
                    Movement->StopMovementImmediately();
                    Player->SetActorLocationAndRotation(Point(0),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                }
                Movement->SetMovementMode(MOVE_Walking);
                Movement->FindFloor(Player->GetActorLocation(),Movement->CurrentFloor,false);
                Movement->MoveSmooth(Look.Vector()*Speed,float((Next-Distance)/Speed));
                Movement->StopMovementImmediately();
                const FVector At=Player->GetActorLocation();
                if (FVector::Dist2D(At,Point(Next))>15 || FMath::Abs(At.Z-Point(Next).Z)>12)
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("D2_PAIR blocked leg=%d pawn=%d at=%s target=%s"),Leg,I,*At.ToString(),*Point(Next).ToString());
                    ++Failures;
                }
                const FVector Eye=At+FVector(0,0,68);
                const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
                for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(D2PairCamera),false,Player);
                    if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1 ||
                        World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query))
                    {
                        if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("D2_PAIR camera leg=%d pawn=%d side=%.0f"),Leg,I,Side);
                        ++Failures;
                    }
                    ++Views;
                }
            }
            ++Steps;
            Distance=Next;
            if (Distance<Lane.Length) return;
            UE_LOG(LogTemp,Display,TEXT("D2_PAIR leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            Distance=0; LastTime=0;
            if (++Leg<16) return;
            UE_LOG(LogTemp,Display,TEXT("D2_PAIR_RESULT steps=%d views=%d failures=%d"),Steps,Views,Failures);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void Start(UWorld& World,const FTransform& Site)
    {
        if (World.GetNetMode()==NM_Client)
        {
            FTimerHandle Handle;
            World.GetTimerManager().SetTimer(Handle,FTimerDelegate::CreateLambda([&World,Site]()
            {
                for (TActorIterator<APryorsCharacter> It(&World);It;++It)
                {
                    if (!It->GetPlayerState()) continue;
                    const FVector P=Site.InverseTransformPosition(It->GetActorLocation());
                    if (FMath::Abs(P.X+1440)>150 || P.Y<0 || P.Y>1040 || FMath::Abs(P.Z)>225) continue;
                    int32 Blocked=0;
                    const FVector Eye=It->GetActorLocation()+FVector(0,0,68);
                    const FRotator Look=It->GetActorRotation();
                    for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
                    {
                        FRotator Actual;
                        const FVector Lens=PryorsPerspective::Place(World,*It,Eye,Look,Aim,Actual,0.f,Side);
                        const FCollisionQueryParams Query(SCENE_QUERY_STAT(D2ClientCamera),false,*It);
                        if (Lens.ContainsNaN() || World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Blocked;
                    }
                    UE_LOG(LogTemp,Display,TEXT("D2_GUEST local=%d y=%.1f blocked=%d"),int32(It->IsLocallyControlled()),P.Y,Blocked);
                }
            }),.1f,true);
            return;
        }
        const auto Run=MakeShared<FRun>();
        Run->Site=Site;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,Params);
    }
}
#endif


