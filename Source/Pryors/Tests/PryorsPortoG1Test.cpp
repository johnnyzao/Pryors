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

namespace PortoG1Test
{
    struct FPass
    {
        FTimerHandle Timer;
        int32 Leg=0, Failures=0, Views=0, Frames=0;
        double Travel=0,LastTime=-1;
        void Tick(UWorld& World,const FTransform& Site)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* P=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(P);
            if (Players.Num()!=2) { LastTime=-1; return; }
            const double Now=World.GetTimeSeconds();
            if (LastTime<0) { LastTime=Now; return; }
            const double Elapsed=FMath::Clamp(Now-LastTime,0.,.04);
            LastTime=Now;
            if (Elapsed<=0.) return;
            if (Frames==0)
            {
                int32 Count=0;
                for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
                    if (It->HeistSite==9 && It->FurnitureIndex!=INDEX_NONE) ++Count;
                UE_LOG(LogTemp,Display,TEXT("G1_TEST caches=%d"),Count);
                if (Count!=3) ++Failures;
            }
            const double Speed=Leg<2 ? 250. : 600.;
            const double Step=FMath::Min(1580.-Travel,Speed*Elapsed);
            for (int32 I=0;I<2;++I)
            {
                auto* Player=Players[I];
                auto* Move=Player->GetCharacterMovement();
                const double Direction=(I ? -1. : 1.)*(Leg%2 ? -1. : 1.);
                const double X=I ? 60. : -60.;
                const FRotator Look=Site.TransformVectorNoScale(FVector(0,Direction,0)).Rotation();
                const FVector Start=Site.TransformPosition(FVector(X,-460.-790.*Direction,0));
                if (Travel==0.)
                {
                    Move->StopMovementImmediately();
                    FHitResult Floor;
                    if (!World.LineTraceSingleByChannel(Floor,Start+FVector(0,0,60),Start-FVector(0,0,120),ECC_Visibility,
                        FCollisionQueryParams(SCENE_QUERY_STAT(G1Floor),false,Player))) ++Failures;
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
                    if (Failures<5) UE_LOG(LogTemp,Warning,TEXT("G1_TEST blocked leg=%d at %s"),Leg,*Here.ToString());
                    ++Failures;
                }
                const FVector Eye=Here+FVector(0,0,68);
                const auto* Body=CastChecked<UPryorsBodyMesh>(Player->GetMesh());
                for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Player,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1. ||
                        World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,FCollisionQueryParams(SCENE_QUERY_STAT(G1View),false,Player)))
                        ++Failures;
                    ++Views;
                }
            }
            ++Frames;
            Travel+=Step;
            if (Travel<1579.99) return;
            UE_LOG(LogTemp,Display,TEXT("G1_TEST leg=%d speed=%.0f failures=%d"),Leg,Speed,Failures);
            Travel=0;
            LastTime=-1;
            if (++Leg<4) return;
            World.GetTimerManager().ClearTimer(Timer);
            UE_LOG(LogTemp,Display,TEXT("G1_RESULT frames=%d views=%d failures=%d"),Frames,Views,Failures);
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
                if (!PC) return;
                auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn());
                if (!Pawn) return;
                const FVector At=Pawn->GetActorLocation();
                const FVector Delta=At-Previous;
                Previous=At;
                const FVector Local=Site.InverseTransformPosition(At);
                if (FMath::Abs(Local.X)>=140 || Local.Y<-1300 || Local.Y>390 ||
                    Delta.Size2D()<1. || Delta.Size2D()>180.) return;
                FFindFloorResult Floor;
                Pawn->GetCharacterMovement()->FindFloor(At,Floor,false);
                const bool Supported=Floor.IsWalkableFloor() && FMath::Abs(Local.Z-96)<10 &&
                    FMath::Abs(Floor.HitResult.ImpactPoint.Z-Site.GetLocation().Z-2.)<4.;
                const auto* Body=CastChecked<UPryorsBodyMesh>(Pawn->GetMesh());
                const FVector Eye=At+FVector(0,0,68);
                const FRotator Look=Delta.GetSafeNormal2D().Rotation();
                int32 Clipped=0;
                for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,Pawn,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                    if (Lens.ContainsNaN() || Look.UnrotateVector(Lens-Eye).Y*Side<-1. ||
                        World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,FCollisionQueryParams(SCENE_QUERY_STAT(G1GuestView),false,Pawn)))
                        ++Clipped;
                }
                UE_LOG(LogTemp,Display,TEXT("G1_CLIENT y=%.1f floor=%d views=4 clipped=%d"),Local.Y,int32(Supported),Clipped);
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

