#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "Engine/World.h"
#include "PryorsPerspective.h"
#include "PryorsBodyMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"
#include "Misc/CommandLine.h"

namespace PortoN1Test
{
    static const FTransform Site(FRotator(0,154.7205986196,0),FVector(-26286,25865.5,1438));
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
            Legs.Add(FLeg{{0,1630,0},{0,-700,0}});
            for (double Side:{-1.,1.})
            {
                Legs.Add(FLeg{{0,700,0},{Side*2350,700,0}});
                Legs.Add(FLeg{{Side*2350,700,0},{Side*2350,-700,0}});
                Legs.Add(FLeg{{Side*2350,-700,0},{0,-700,0}});
                Legs.Add(FLeg{{Side*1000,-100,0},{Side*1000,-724,0}});
            }
        }
        void CheckViews(UWorld& World,APryorsCharacter* Player,const FVector& At,const FVector& Forward)
        {
            const FVector Eye=At+FVector(0,0,68);
            const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
            for (float Shoulder:{-1.f,1.f}) for (float Aim:{0.f,1.f})
            {
                FRotator Actual;
                const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Forward.Rotation(),Aim,Actual,Body->ShoulderHeight()-160.f,Shoulder);
                FCollisionQueryParams Query(SCENE_QUERY_STAT(N1Camera),false,Player);
                const double Depth=FVector::DotProduct(Eye-Lens,Forward);
                const double Lateral=FVector::DotProduct(Lens-Eye,FVector(-Forward.Y,Forward.X,0));
                if (Depth<1 || Lateral*Shoulder<-1 || Lens.ContainsNaN() || World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query))
                {
                    if (Errors<4) UE_LOG(LogTemp,Warning,TEXT("N1 camera leg=%d shoulder=%.0f aim=%.0f depth=%.1f lateral=%.1f"),Index,Shoulder,Aim,Depth,Lateral);
                    ++Errors;
                }
                ++Views;
            }
        }

        FVector Last=FVector::ZeroVector;
        void Observe(UWorld& World)
        {
            APlayerController* PC=World.GetFirstPlayerController();
            APryorsCharacter* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Player || !Player->IsLocallyControlled()) return;
            const FVector At=Player->GetActorLocation();
            const FVector Delta=At-Last;
            Last=At;
            const FVector Local=Site.InverseTransformPosition(At);
            if (FMath::Abs(Local.X)>2950 || Local.Y<-1350 || Local.Y>1700 || FMath::Abs(Local.Z-94)>15) return;
            // Do not sample the assisted relocations between legs.
            if (Delta.Size2D()<1. || Delta.Size2D()>250.) return;
            CheckViews(World,Player,At,Delta.GetSafeNormal2D());
            UE_LOG(LogTemp,Display,TEXT("N1_CLIENT local=%s walking=%d views=%d errors=%d"),
                *Local.ToString(),int32(Player->GetCharacterMovement()->IsMovingOnGround()),Views,Errors);
        }

        double ReadyAt=-1.;
        void Step(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* P=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(P);
            if (Players.Num()!=2) return;
            if (ReadyAt<0) ReadyAt=World.GetTimeSeconds()+3.;
            if (World.GetTimeSeconds()<ReadyAt) return;
            const auto& Leg=Legs[Index%Legs.Num()];
            const double Speed=Index<Legs.Num()?250.:600.;
            const double Length=FVector::Dist2D(Leg.A,Leg.B);
            const double Advance=FMath::Min(Length-Distance,Speed*.025);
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
                Move->FindFloor(Player->GetActorLocation(),Move->CurrentFloor,false);
                Move->MoveSmooth(Forward*Speed,float(Advance/Speed));
                Move->StopMovementImmediately();
                const FVector At=Player->GetActorLocation();
                const FVector Target=Origin+Forward*(Distance+Advance);
                if (FVector::Dist2D(At,Target)>20 || (Distance+Advance>=Length && FMath::Abs(At.Z-(Site.GetLocation().Z+(I?Leg.A:Leg.B).Z+94))>15))
                {
                    if (Errors<4) UE_LOG(LogTemp,Warning,TEXT("N1 blocked leg=%d at=%s"),Index,*At.ToString());
                    ++Errors;
                }
                CheckViews(World,Player,At,Forward);
            }
            Distance+=Advance;
            if (Distance+.001<Length) return;
            UE_LOG(LogTemp,Display,TEXT("N1 route=%d speed=%.0f errors=%d views=%d"),Index,Speed,Errors,Views);
            Distance=0;
            if (++Index==2*Legs.Num())
            {
                World.GetTimerManager().ClearTimer(Timer);
                UE_LOG(LogTemp,Display,TEXT("N1_RESULT players=2 legs=%d views=%d errors=%d"),Index,Views,Errors);
            }
        }
    };
    void Check(UWorld& World)
    {
        if (World.GetNetMode()==NM_Client && FParse::Param(FCommandLine::Get(),TEXT("PryorsN1Observe")))
        {
            auto Observer=MakeShared<FCrossing>();
            FTimerManagerTimerParameters ClientParams;
            ClientParams.bLoop=true;
            ClientParams.bMaxOncePerFrame=true;
            World.GetTimerManager().SetTimer(Observer->Timer,FTimerDelegate::CreateLambda([Observer,&World]()
            {
                Observer->Observe(World);
            }),.02f,ClientParams);
            return;
        }
        if (World.GetNetMode()!=NM_ListenServer || !FParse::Param(FCommandLine::Get(),TEXT("PryorsN1Check"))) return;
        auto Run=MakeShared<FCrossing>();
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateLambda([Run,&World]()
        {
            // Fixed movement substeps keep the sampling interval independent of machine load.
            const int32 Current=Run->Index;
            for (int32 Sample=0;Sample<4 && Current==Run->Index;++Sample) Run->Step(World);
        }),.10f,Params);
    }
}
#endif
