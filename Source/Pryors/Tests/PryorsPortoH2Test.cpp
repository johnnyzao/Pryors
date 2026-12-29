#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPerspective.h"
#include "PryorsFieldCache.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoH2Test
{
    struct FPass
    {
        FTimerHandle Timer;
        int32 Leg=0, Failures=0, Views=0, Frames=0;
        double Travel=0, LastTime=0, Closest=1.e6;
        void Tick(UWorld& World,const FTransform& Site)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* P=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(P);
            if (Players.Num()!=2 || Players[0]->IsLocallyControlled()==Players[1]->IsLocallyControlled()) return;
            if (!Players[0]->IsLocallyControlled()) Players.Swap(0,1);
            if (Frames==0)
            {
                int32 Count=0;
                for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
                    if (It->HeistSite==2 && It->FurnitureIndex!=INDEX_NONE) ++Count;
                UE_LOG(LogTemp,Display,TEXT("H2_TEST caches=%d"),Count);
                if (Count!=3) ++Failures;
            }
            const bool Across=Leg>=4;
            const double Half=Across ? 410. : 750.;
            const double Speed=Leg%4<2 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Dt=Travel==0. ? .01 : FMath::Clamp(Now-LastTime,.001,.04);
            LastTime=Now;
            const double Step=FMath::Min(2*Half-Travel,Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                auto* Move=Player->GetCharacterMovement();
                const double Direction=(I ? -1. : 1.)*(Leg%2 ? -1. : 1.);
                const double Lane=I ? 55. : -55.;
                const FRotator Look=Site.TransformVectorNoScale(Across ? FVector(Direction,0,0) : FVector(0,Direction,0)).Rotation();
                const FVector Start=Site.TransformPosition(Across ?
                    FVector(-Half*Direction,(Leg%2 ? 360. : -360.)+Lane,0) : FVector(Lane,-Half*Direction,0));
                if (Travel==0.)
                {
                    Move->StopMovementImmediately();
                    FHitResult Floor;
                    if (!World.LineTraceSingleByChannel(Floor,Start+FVector(0,0,60),Start-FVector(0,0,120),ECC_Visibility,
                        FCollisionQueryParams(SCENE_QUERY_STAT(H2Floor),false,Player))) ++Failures;
                    Player->SetActorLocationAndRotation(FVector(Start.X,Start.Y,Floor.ImpactPoint.Z+94.),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                }
                Move->SetMovementMode(MOVE_Walking);
                Move->MoveSmooth(Look.Vector()*Speed,float(Step/Speed));
                Move->StopMovementImmediately();
                const FVector Here=Player->GetActorLocation();
                const FVector Expected=Start+Look.Vector()*(Travel+Step);
                if (FVector::Dist2D(Here,Expected)>14. || Here.Z<Start.Z+50. || Here.Z>Start.Z+108.)
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("H2_TEST blocked leg=%d at %s"),Leg,*Here.ToString());
                    ++Failures;
                }
                const FVector Eye=Here+FVector(0,0,68);
                const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
                for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1. ||
                        World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,FCollisionQueryParams(SCENE_QUERY_STAT(H2View),false,Player)))
                        ++Failures;
                    ++Views;
                }
            }
            Closest=FMath::Min(Closest,FVector::Dist2D(Players[0]->GetActorLocation(),Players[1]->GetActorLocation()));
            ++Frames;
            Travel+=Step;
            if (Travel<2*Half-.01) return;
            UE_LOG(LogTemp,Display,TEXT("H2_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            if (Closest<80. || Closest>125.) ++Failures;
            UE_LOG(LogTemp,Display,TEXT("H2_PASSING leg=%d closest=%.1f"),Leg,Closest);
            Closest=1.e6;
            Travel=0;
            if (++Leg<8) return;
            World.GetTimerManager().ClearTimer(Timer);
            UE_LOG(LogTemp,Display,TEXT("H2_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
        }
    };

    void Start(UWorld& World,const FTransform& Site)
    {
        if (World.GetNetMode()==NM_Client)
        {
            FTimerHandle Observer;
            World.GetTimerManager().SetTimer(Observer,FTimerDelegate::CreateLambda([&World,Site]()
            {
                for (TActorIterator<APryorsCharacter> It(&World);It;++It)
                {
                    if (!It->GetPlayerState()) continue;
                    const FVector P=Site.InverseTransformPosition(It->GetActorLocation());
                    if (FMath::Abs(P.X)<450. && FMath::Abs(P.Y)<800. && FMath::Abs(P.Z-94.)<15.)
                        UE_LOG(LogTemp,Display,TEXT("H2_CLIENT local=%d x=%.1f y=%.1f"),int32(It->IsLocallyControlled()),P.X,P.Y);
                }
            }),.1f,true);
            return;
        }
        auto Pass=MakeShared<FPass>();
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Pass->Timer,FTimerDelegate::CreateLambda([Pass,&World,Site](){ Pass->Tick(World,Site); }),.01f,Params);
    }
}
#endif
