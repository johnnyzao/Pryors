#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "Engine/World.h"
#include "PryorsPerspective.h"
#include "PryorsBodyMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"
#include "Misc/CommandLine.h"

namespace PortoT2Test
{
    static const FTransform Site(FRotator(0,137.323475641,0),FVector(47970,38477.4,3398));
    // Development listen-server check. Move two real pawns in opposite directions.
    struct FCrossing
    {
        struct FLeg { FVector A,B; };
        TArray<FLeg> Legs;
        FTimerHandle Timer;
        int32 Index=0,Errors=0,Views=0;
        double Distance=0;
        FCrossing()
        {
            Legs.Add(FLeg{{0,1500,-431},{0,230,0}});
            for (double Z:{0.,335.}) Legs.Add(FLeg{{0,150,Z},{0,-890,Z+335}});
            for (double Side:{-1.,1.})
            {
                Legs.Add(FLeg{{Side*440,1010,0},{Side*440,-900,0}});
                for (double Z:{335.,670.})
                {
                    Legs.Add(FLeg{{Side*380,960,Z},{Side*380,-960,Z}});
                    for (double Y:{-880.,0.,880.}) Legs.Add(FLeg{{Side*380,Y,Z},{Side*920,Y,Z}});
                }
            }
        }

        void Floors(UWorld& World)
        {
            // Expected street and apron heights, in cm relative to the lobby.
            static constexpr double Profile[2][19]={
                {-428.6,-427.5,-426.5,-425.4,-424.4,-423.3,-422.3,-421.2,-420.2,-419.8,-415.42,-411.04,-406.66,-402.28,-397.9,-393.52,-389.14,-384.76,-380.38},
                {-419.4,-418.4,-417.3,-416.3,-415.3,-414.3,-413.2,-412.2,-411.1,-410.7,-407.23,-403.76,-400.29,-396.82,-393.35,-389.88,-386.41,-382.94,-379.47}
            };
            int32 Samples=0;
            auto Probe=[&](double X,double Y,double Z)
            {
                ++Samples;
                const FVector Expected=Site.TransformPosition(FVector(X,-Y,Z));
                FHitResult Hit;
                FCollisionQueryParams Query(SCENE_QUERY_STAT(T2Floor),false);
                const bool Ground=World.LineTraceSingleByChannel(Hit,Expected+FVector(0,0,38),
                    Expected-FVector(0,0,48),ECC_Visibility,Query);
                if (!Ground || FMath::Abs(Hit.ImpactPoint.Z-Expected.Z)>2.6)
                {
                    if (Errors<5) UE_LOG(LogTemp,Warning,TEXT("T2 floor expected=%s hit=%s"),*Expected.ToString(),*Hit.ImpactPoint.ToString());
                    ++Errors;
                }
            };
            for (int32 Lane=0;Lane<2;++Lane)
            {
                const double X=Lane?55.:-55.;
                for (int32 I=0;I<19;++I) Probe(X,I<9?-1430.+10*I:-1350.+18*(I-9),Profile[Lane][I]);
                for (int32 I=0;I<22;++I) Probe(X,-1155.+30*I,-376.+376.*(I+1)/22.);
                for (double Z:{0.,335.})
                {
                    for (int32 I=0;I<20;++I) Probe(X,18.+36*I,Z+335.*(I+1)/20.);
                    for (double Side:{-1.,1.}) for (double Y:{-880.,0.,880.}) Probe(Side*900,Y+X,Z+335);
                }
            }
            UE_LOG(LogTemp,Display,TEXT("T2_FLOOR samples=%d errors=%d"),Samples,Errors);
        }
        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* P=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(P);
            if (Players.Num()!=2) return;
            if (Index==0 && Distance==0) Floors(World);
            const auto& Leg=Legs[Index%Legs.Num()];
            const double Speed=Index<Legs.Num()?250.:600.;
            const double Length=FVector::Dist2D(Leg.A,Leg.B);
            const double Advance=FMath::Min(Length-Distance,Speed*FMath::Clamp(double(World.GetDeltaSeconds()),.01,.04));
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                auto* Move=Player->GetCharacterMovement();
                const FVector Start=I?Leg.B:Leg.A;
                const FVector Dir=((I?Leg.A:Leg.B)-Start).GetSafeNormal2D();
                const FVector Origin=Site.TransformPosition(Start+FVector(-Dir.Y,Dir.X,0)*55.);
                const FVector Forward=Site.TransformVectorNoScale(Dir);
                if (Distance==0)
                {
                    Move->StopMovementImmediately();
                    Player->SetActorLocationAndRotation(Origin+FVector(0,0,98),Forward.Rotation(),false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Forward.Rotation());
                    Move->SetMovementMode(MOVE_Walking);
                }
                Move->MoveSmooth(Forward*Speed,float(Advance/Speed));
                Move->StopMovementImmediately();
                const FVector At=Player->GetActorLocation();
                const FVector Target=Origin+Forward*(Distance+Advance);
                if (FVector::Dist2D(At,Target)>32 || (Distance+Advance>=Length && FMath::Abs(At.Z-(Site.GetLocation().Z+(I?Leg.A:Leg.B).Z+94))>38))
                {
                    if (Errors<4) UE_LOG(LogTemp,Warning,TEXT("T2 blocked leg=%d at=%s"),Index,*At.ToString());
                    ++Errors;
                }
                const FVector Eye=At+FVector(0,0,68);
                const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
                for (float Shoulder:{-1.f,1.f}) for (float Aim:{0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Forward.Rotation(),Aim,Actual,Body->ShoulderHeight()-160.f,Shoulder);
                    FCollisionQueryParams Query(SCENE_QUERY_STAT(T2Camera),false,Player);
                    if (Lens.ContainsNaN() || World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Errors;
                    ++Views;
                }
            }
            Distance+=Advance;
            if (Distance+.001<Length) return;
            Distance=0;
            UE_LOG(LogTemp,Display,TEXT("T2 leg=%d speed=%.0f errors=%d"),Index,Speed,Errors);
            if (++Index==2*Legs.Num())
            {
                World.GetTimerManager().ClearTimer(Timer);
                UE_LOG(LogTemp,Display,TEXT("T2_RESULT legs=%d views=%d errors=%d"),Index,Views,Errors);
            }
        }
    };
    void Check(UWorld& World)
    {
        if (World.GetNetMode()!=NM_ListenServer || !FParse::Param(FCommandLine::Get(),TEXT("PryorsT2Check"))) return;
        auto Run=MakeShared<FCrossing>();
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World](){ Run->Step(World); }),.01f,Params);
    }
}
#endif

