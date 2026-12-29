#include "PryorsCharacter.h"
#if !UE_BUILD_SHIPPING
#include "PryorsBodyMesh.h"
#include "PryorsPerspective.h"
#include "PryorsFieldCache.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

namespace PortoH1Test
{
    static int32 CheckViews(UWorld& World,APryorsCharacter& Player,const FRotator& Look)
    {
        const auto* Body=CastChecked<UPryorsBodyMesh>(Player.GetMesh());
        const FVector Eye=Player.GetActorLocation()+FVector(0,0,68);
        FCollisionQueryParams Query(SCENE_QUERY_STAT(H1View),false,&Player);
        int32 Clipped=0;
        for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
        {
            FRotator Actual;
            const FVector Lens=PryorsPerspective::Place(World,&Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
            const FVector Offset=Look.UnrotateVector(Lens-Eye);
            if (Lens.ContainsNaN() || !Actual.Equals(Look) || Offset.Y*Side<-.1 || Offset.X>.1 ||
                (Offset.X>-55. && FVector2D(Offset.Y,Offset.Z).Size()<20.) ||
                World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Clipped;
        }
        return Clipped;
    }

    // Sample the autonomous pawn after network updates. Never move it or set its base here.
    static void Observe(UWorld& World,const FTransform& Site)
    {
        FTimerHandle Timer;
        World.GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateLambda([&World,Site,Previous=FVector::ZeroVector]() mutable
        {
            auto* PC=World.GetFirstPlayerController();
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || !Pawn->IsLocallyControlled() || Pawn->GetLocalRole()!=ROLE_AutonomousProxy) return;
            const FVector Here=Pawn->GetActorLocation();
            const FVector Local=Site.InverseTransformPosition(Here);
            const FVector Delta=Here-Previous;
            Previous=Here;
            if (FMath::Abs(Local.X)>200. || FMath::Abs(Local.Y)>655. || Delta.Size2D()<.1 || Delta.Size2D()>180.) return;
            FFindFloorResult Floor;
            auto* Movement=Pawn->GetCharacterMovement();
            Movement->FindFloor(Here,Floor,false);
            const auto* Ground=Floor.HitResult.GetComponent();
            const auto* Base=Pawn->GetMovementBaseObject();
            const bool Stable=Ground && Ground->GetOwner() && Ground->GetOwner()->ActorHasTag(TEXT("PryorsSmallHouseH1")) &&
                Ground->GetMobility()==EComponentMobility::Static && Ground->IsNameStableForNetworking() &&
                Ground->GetOwner()->IsNameStableForNetworking();
            // Both ramps join the level slab at 350 cm and the pavement at 550 cm.
            const double Expected=(Local.Y>0 ? -22. : -6.6)*FMath::Clamp((FMath::Abs(Local.Y)-350.)/200.,0.,1.);
            const double Height=Floor.HitResult.ImpactPoint.Z-Site.GetLocation().Z;
            const double Gap=Local.Z-Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-Height;
            const bool Supported=Floor.IsWalkableFloor() && Movement->IsMovingOnGround() &&
                FMath::Abs(Height-Expected)<5. && FMath::Abs(Gap)<10.;
            const int32 Clipped=CheckViews(World,*Pawn,Delta.GetSafeNormal2D().Rotation());
            UE_LOG(LogTemp,Display,TEXT("H1_CLIENT x=%.1f y=%.1f height=%.2f gap=%.2f floor=%d house=%d base=%d views=4 clipped=%d"),
                Local.X,Local.Y,Height,Gap,int32(Supported),int32(Stable),int32(Base && Base==Ground),Clipped);
        }),.025f,true);
    }

    struct FPass
    {
        FTimerHandle Timer;
        int32 Leg=0, Failures=0, Views=0, Frames=0;
        double Travel=0,LastTime=0,ResumeAt=0,Closest=1.e6;
        void Tick(UWorld& World,const FTransform& Site)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* P=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(P);
            if (Players.Num()!=2) return;
            const double Now=World.GetTimeSeconds();
            if (ResumeAt==0.)
            {
                int32 Count=0;
                for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
                    if (It->HeistSite==0 && It->FurnitureIndex!=INDEX_NONE) ++Count;
                UE_LOG(LogTemp,Display,TEXT("H1_TEST caches=%d"),Count);
                if (Count!=3) ++Failures;
                ResumeAt=Now+1.;
            }
            if (Now<ResumeAt) return;
            const double Speed=Leg<2 ? 250. : 600.;
            const double Step=FMath::Min(1260.-Travel,Speed*FMath::Clamp(Now-LastTime,.001,.04));
            LastTime=Now;
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                auto* Move=Player->GetCharacterMovement();
                const double Direction=(I ? -1. : 1.)*(Leg%2 ? -1. : 1.);
                const double X=I ? 80. : -80.;
                const FRotator Look=Site.TransformVectorNoScale(FVector(0,Direction,0)).Rotation();
                const FVector Start=Site.TransformPosition(FVector(X,-630.*Direction,0));
                if (Travel==0.)
                {
                    Move->StopMovementImmediately();
                    FHitResult Floor;
                    if (!World.LineTraceSingleByChannel(Floor,Start+FVector(0,0,60),Start-FVector(0,0,120),ECC_Visibility,
                        FCollisionQueryParams(SCENE_QUERY_STAT(H1Floor),false,Player))) ++Failures;
                    const double Z=Floor.ImpactPoint.Z+Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.;
                    Player->SetActorLocationAndRotation(FVector(Start.X,Start.Y,Z),Look,false,nullptr,ETeleportType::TeleportPhysics);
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
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("H1_TEST blocked leg=%d at %s"),Leg,*Here.ToString());
                    ++Failures;
                }
                Failures+=CheckViews(World,*Player,Look);
                Views+=4;
            }
            Closest=FMath::Min(Closest,FVector::Dist2D(Players[0]->GetActorLocation(),Players[1]->GetActorLocation()));
            ++Frames;
            Travel+=Step;
            if (Travel<1259.99) return;
            if (Closest<150. || Closest>170.) ++Failures;
            UE_LOG(LogTemp,Display,TEXT("H1_TEST leg=%d speed=%.0f closest=%.1f failures=%d"),Leg,Speed,Closest,Failures);
            Travel=0;
            Closest=1.e6;
            ResumeAt=Now+.5;
            if (++Leg<4) return;
            World.GetTimerManager().ClearTimer(Timer);
            UE_LOG(LogTemp,Display,TEXT("H1_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
        }
    };

    void Start(UWorld& World,const FTransform& Site)
    {
        if (World.GetNetMode()==NM_Client)
        {
            Observe(World,Site);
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
