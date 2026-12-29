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

namespace PortoM1Test
{
    static int32 CheckViews(UWorld& World,APryorsCharacter* Player,const FRotator& Look,int32& Views)
    {
        int32 Failures=0;
        const FVector Here=Player->GetActorLocation();
        const FVector Eye=Here+FVector(0,0,68);
        const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
        for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
        {
            FRotator Actual;
            const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
            if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1. ||
                World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,FCollisionQueryParams(SCENE_QUERY_STAT(M1View),false,Player)))
                ++Failures;
            ++Views;
        }
        return Failures;
    }

    struct FPass
    {
        FTimerHandle Timer;
        int32 Leg=0, Failures=0, Views=0, Frames=0;
        double Travel=0, LastTime=0;
        void Tick(UWorld& World,const FTransform& Site)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* P=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(P);
            if (Players.Num()!=2) { LastTime=0; return; }
            if (Frames==0)
            {
                int32 Count=0;
                for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
                    if (It->HeistSite==4 && It->FurnitureIndex!=INDEX_NONE) ++Count;
                UE_LOG(LogTemp,Display,TEXT("M1_TEST caches=%d"),Count);
                if (Count!=3) ++Failures;
            }
            const double Speed=Leg<2 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Elapsed=LastTime>0 ? FMath::Clamp(Now-LastTime,0.,.04) : .01;
            LastTime=Now;
            if (Elapsed<=0.) return;
            const double Step=FMath::Min(2080.-Travel,Speed*Elapsed);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                auto* Move=Player->GetCharacterMovement();
                const double Direction=(I ? -1. : 1.)*(Leg%2 ? -1. : 1.);
                const double X=I ? 60. : -60.;
                const FRotator Look=Site.TransformVectorNoScale(FVector(0,Direction,0)).Rotation();
                const FVector Start=Site.TransformPosition(FVector(X,-1040.*Direction,0));
                if (Travel==0.)
                {
                    Move->StopMovementImmediately();
                    FHitResult Floor;
                    if (!World.LineTraceSingleByChannel(Floor,Start+FVector(0,0,60),Start-FVector(0,0,120),ECC_Visibility,
                        FCollisionQueryParams(SCENE_QUERY_STAT(M1Floor),false,Player))) ++Failures;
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
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("M1_TEST blocked leg=%d at %s"),Leg,*Here.ToString());
                    ++Failures;
                }
                Failures+=CheckViews(World,Player,Look,Views);
            }
            ++Frames;
            Travel+=Step;
            if (Travel<2079.99) return;
            UE_LOG(LogTemp,Display,TEXT("M1_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            Travel=0;
            LastTime=0;
            if (++Leg<4) return;
            World.GetTimerManager().ClearTimer(Timer);
            UE_LOG(LogTemp,Display,TEXT("M1_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
        }
    };

    void Start(UWorld& World,const FTransform& Site)
    {
        if (World.GetNetMode()==NM_Client)
        {
            FTimerHandle Observer;
            World.GetTimerManager().SetTimer(Observer,FTimerDelegate::CreateLambda([&World,Site,Previous=FVector::ZeroVector]() mutable
            {
                const auto* PC=World.GetFirstPlayerController();
                APryorsCharacter* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
                if (!Pawn) return;
                const FVector Here=Pawn->GetActorLocation();
                const FVector Delta=Here-Previous;
                Previous=Here;
                const FVector Local=Site.InverseTransformPosition(Here);
                if (FMath::Abs(Local.X)>=140 || FMath::Abs(Local.Y)>=1100 || FMath::Abs(Local.Z-96)>=20) return;
                FHitResult Floor;
                const bool Grounded=World.LineTraceSingleByChannel(Floor,Here,Here-FVector(0,0,130),ECC_Visibility,
                    FCollisionQueryParams(SCENE_QUERY_STAT(M1ClientFloor),false,Pawn))
                    && FMath::Abs(Floor.Distance-94.)<10. && Floor.ImpactNormal.Z>.9;
                const FRotator Look=Delta.Size2D()>1. && Delta.Size2D()<180.
                    ? Delta.GetSafeNormal2D().Rotation() : FRotator(0,Pawn->GetActorRotation().Yaw,0);
                int32 Views=0;
                const int32 Errors=CheckViews(World,Pawn,Look,Views);
                UE_LOG(LogTemp,Display,TEXT("M1_CLIENT y=%.1f floor=%d views=%d errors=%d"),Local.Y,int32(Grounded),Views,Errors);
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

