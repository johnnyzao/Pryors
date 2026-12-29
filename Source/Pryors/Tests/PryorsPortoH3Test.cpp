#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "Components/CapsuleComponent.h"
#include "PryorsPerspective.h"
#include "PryorsFieldCache.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoH3Test
{
    static int32 CheckViews(UWorld& World,APryorsCharacter* Player,const FRotator& Look)
    {
        const FVector Eye=Player->GetActorLocation()+FVector(0,0,68);
        const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
        int32 Failures=0;
        for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
        {
            FRotator Actual;
            const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
            const FVector Offset=Look.UnrotateVector(Lens-Eye);
            if (Lens.ContainsNaN() || !Actual.Equals(Look) || Offset.Y*Side<-.1 || Offset.X>.1 ||
                (Offset.X>-55. && FVector2D(Offset.Y,Offset.Z).Size()<20.) ||
                World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,FCollisionQueryParams(SCENE_QUERY_STAT(H3View),false,Player)))
                ++Failures;
        }
        return Failures;
    }

    void Observe(UWorld& World,const FTransform& Site)
    {
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Site]()
        {
            for (TActorIterator<APryorsCharacter> It(&World);It;++It)
            {
                if (!It->GetPlayerState()) continue;
                const FVector Local=Site.InverseTransformPosition(It->GetActorLocation());
                if (FMath::Abs(Local.X)>=160. || FMath::Abs(Local.Y)>=850.) continue;
                UE_LOG(LogTemp,Display,TEXT("H3_CLIENT local=%d x=%.1f y=%.1f z=%.1f"),int32(It->IsLocallyControlled()),Local.X,Local.Y,Local.Z);
                if (!It->IsLocallyControlled() || FMath::Abs(Local.X-65.)>=25.) continue;
                FFindFloorResult Floor;
                It->GetCharacterMovement()->FindFloor(It->GetActorLocation(),Floor,false);
                const bool Supported=Floor.IsWalkableFloor() && FMath::Abs(Floor.HitResult.ImpactPoint.Z-Site.GetLocation().Z)<4. &&
                    FMath::Abs(Local.Z-It->GetCapsuleComponent()->GetScaledCapsuleHalfHeight())<10.;
                int32 Clipped=0;
                for (double Direction : {-1.,1.})
                    Clipped+=CheckViews(World,*It,Site.TransformVectorNoScale(FVector(0,Direction,0)).Rotation());
                UE_LOG(LogTemp,Display,TEXT("H3_GUEST_CHECK y=%.1f floor=%d views=8 clipped=%d"),Local.Y,int32(Supported),Clipped);
            }
        }),.10f,true);
    }

    struct FPass
    {
        FTimerHandle Timer;
        int32 Leg=0, Failures=0, Views=0, Frames=0;
        double Travel=0, Closest=1.e6, LastTime=0;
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
                    if (It->HeistSite==3 && It->FurnitureIndex!=INDEX_NONE) ++Count;
                UE_LOG(LogTemp,Display,TEXT("H3_TEST caches=%d"),Count);
                if (Count!=3) ++Failures;
            }
            const double Speed=Leg<2 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Dt=Travel==0. ? .01 : FMath::Clamp(Now-LastTime,.001,.04);
            LastTime=Now;
            const double Step=FMath::Min(1560.-Travel,Speed*Dt);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                auto* Move=Player->GetCharacterMovement();
                const double Direction=(I ? -1. : 1.)*(Leg%2 ? -1. : 1.);
                const double X=I ? 65. : -65.;
                const FRotator Look=Site.TransformVectorNoScale(FVector(0,Direction,0)).Rotation();
                const FVector Start=Site.TransformPosition(FVector(X,-780.*Direction,0));
                if (Travel==0.)
                {
                    Move->StopMovementImmediately();
                    FHitResult Floor;
                    if (!World.LineTraceSingleByChannel(Floor,Start+FVector(0,0,60),Start-FVector(0,0,120),ECC_Visibility,
                        FCollisionQueryParams(SCENE_QUERY_STAT(H3Floor),false,Player))) ++Failures;
                    Player->SetActorLocationAndRotation(FVector(Start.X,Start.Y,Floor.ImpactPoint.Z+94.),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Player->GetController()->SetControlRotation(Look);
                }
                Move->SetMovementMode(MOVE_Walking);
                Move->FindFloor(Player->GetActorLocation(),Move->CurrentFloor,false);
                Move->MoveSmooth(Look.Vector()*Speed,float(Step/Speed));
                Move->StopMovementImmediately();
                const FVector Here=Player->GetActorLocation();
                const FVector Expected=Start+Look.Vector()*(Travel+Step);
                if (FVector::Dist2D(Here,Expected)>14. || Here.Z<Start.Z+50. || Here.Z>Start.Z+108.)
                {
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("H3_TEST blocked leg=%d at %s"),Leg,*Here.ToString());
                    ++Failures;
                }
                Failures+=CheckViews(World,Player,Look);
                Views+=4;
            }
            const double Gap=FVector::Dist2D(Players[0]->GetActorLocation(),Players[1]->GetActorLocation());
            Closest=FMath::Min(Closest,Gap);
            ++Frames;
            Travel+=Step;
            if (Travel<1559.99) return;
            UE_LOG(LogTemp,Display,TEXT("H3_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            UE_LOG(LogTemp,Display,TEXT("H3_PAIR leg=%d closest_cm=%.2f"),Leg,Closest);
            if (Closest<80. || Closest>150.) ++Failures;
            Travel=0;
            LastTime=0;
            Closest=1.e6;
            if (++Leg<4) return;
            World.GetTimerManager().ClearTimer(Timer);
            UE_LOG(LogTemp,Display,TEXT("H3_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
        }
    };

    void Start(UWorld& World,const FTransform& Site)
    {
        auto Pass=MakeShared<FPass>();
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=3.f;
        World.GetTimerManager().SetTimer(Pass->Timer,FTimerDelegate::CreateLambda([Pass,&World,Site](){ Pass->Tick(World,Site); }),.01f,Params);
    }
}
#endif

