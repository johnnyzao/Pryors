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

namespace PryorsL1Test
{
    struct FPass
    {
        FTimerHandle Timer;
        FTransform Floor;
        double Distance=0,LastTime=0,ReadyAt=0;
        int32 Leg=0,Errors=0,Views=0;
        int32 LastEnd=0,FloorSamples=0;
        double PreviousY=0;
        bool bSawCentre=false;

        void CheckViews(UWorld& World,APryorsCharacter* Pawn,const FRotator& Look)
        {
            const FVector Eye=Pawn->GetActorLocation()+FVector(0,0,68);
            const auto* Body=CastChecked<UPryorsBodyMesh>(Pawn->GetMesh());
            for (float Side:{-1.f,1.f}) for (float Aim:{0.f,1.f})
            {
                FRotator Actual;
                const FVector Lens=PryorsPerspective::Place(World,Pawn,Eye,Look,Aim,Actual,Body->ShoulderHeight()-160.f,Side);
                FCollisionQueryParams Query(SCENE_QUERY_STAT(L1Camera),false,Pawn);
                if (Lens.ContainsNaN() || FVector::DotProduct(Lens-Eye,FRotationMatrix(Look).GetUnitAxis(EAxis::Y))*Side<-1 ||
                    World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Errors;
                ++Views;
            }
        }

        void Observe(UWorld& World)
        {
            const auto* PC=World.GetFirstPlayerController();
            APryorsCharacter* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || !Pawn->IsLocallyControlled()) return;
            const FVector At=Pawn->GetActorLocation();
            const FVector Local=Floor.InverseTransformPosition(At);
            if (FMath::Abs(Local.X)>85 || FMath::Abs(Local.Y)>1100) return;
            if (FloorSamples && FMath::Abs(Local.Y-PreviousY)<1.) return;
            const double Direction=FloorSamples ? Local.Y-PreviousY : -Local.Y;
            PreviousY=Local.Y;
            FHitResult Ground;
            FCollisionQueryParams Query(SCENE_QUERY_STAT(L1ClientFloor),false,Pawn);
            if (FMath::Abs(Local.Z-96)>12 ||
                !World.LineTraceSingleByChannel(Ground,At,At-FVector(0,0,130),ECC_Visibility,Query) ||
                FMath::Abs(Ground.Distance-94.)>10. || Ground.ImpactNormal.Z<.9) ++Errors;
            ++FloorSamples;
            CheckViews(World,Pawn,Floor.TransformVectorNoScale(FVector(0,Direction,0)).Rotation());
            if (LastEnd && FMath::Abs(Local.Y)<200) bSawCentre=true;
            const int32 End=Local.Y>900 ? 1 : Local.Y<-880 ? -1 : 0;
            if (!End || End==LastEnd) return;
            if (LastEnd && bSawCentre) ++Leg;
            bSawCentre=false;
            LastEnd=End;
            UE_LOG(LogTemp,Display,TEXT("L1_GUEST crossings=%d end=%d local=%s"),Leg,End,*Local.ToString());
            if (Leg==4)
            {
                UE_LOG(LogTemp,Display,TEXT("L1_CLIENT_RESULT floors=%d views=%d errors=%d"),FloorSamples,Views,Errors);
                World.GetTimerManager().ClearTimer(Timer);
            }
        }

        void Tick(UWorld& World)
        {
            TArray<APryorsCharacter*> Players;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (auto* PC=It->Get())
                    if (auto* Pawn=Cast<APryorsCharacter>(PC->GetPawn())) Players.Add(Pawn);
            if (Players.Num()!=2) return;
            // Wait for possession and the local observer before the first crossing.
            if (ReadyAt==0) ReadyAt=World.GetTimeSeconds()+3.;
            if (World.GetTimeSeconds()<ReadyAt) return;
            if (Leg==0 && Distance==0)
            {
                int32 Mask=0,Count=0;
                for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
                    if (It->HeistSite==25 && It->FurnitureIndex>=0 && It->FurnitureIndex<4)
                    {
                        Mask|=1<<It->FurnitureIndex;
                        ++Count;
                    }
                if (Mask!=15 || Count!=4) ++Errors;
                UE_LOG(LogTemp,Display,TEXT("L1_CACHES count=%d mask=%d"),Count,Mask);
            }
            const double Speed=Leg<2 ? 250. : 600.;
            const double Now=World.GetTimeSeconds();
            const double Step=LastTime>0 ? FMath::Clamp(Now-LastTime,.001,.05) : .01;
            LastTime=Now;
            const double Next=FMath::Min(2100.,Distance+Speed*Step);
            for (int32 I=0;I<2;++I)
            {
                APryorsCharacter* Pawn=Players[I];
                const double Sign=(I ? 1. : -1.)*(Leg%2 ? -1. : 1.);
                const auto Path=[&](double D){ return Floor.TransformPosition(FVector(I ? 50 : -50,Sign*(D-1050.),96)); };
                const FRotator Look=(Path(1)-Path(0)).Rotation();
                auto* Move=Pawn->GetCharacterMovement();
                if (Distance==0)
                {
                    Move->StopMovementImmediately();
                    Pawn->SetActorLocationAndRotation(Path(0),Look,false,nullptr,ETeleportType::TeleportPhysics);
                    Pawn->GetController()->SetControlRotation(Look);
                }
                Move->SetMovementMode(MOVE_Walking);
                Move->MoveSmooth(Look.Vector()*Speed,float((Next-Distance)/Speed));
                Move->StopMovementImmediately();
                const FVector At=Pawn->GetActorLocation();
                if (FVector::Dist2D(At,Path(Next))>12 || FMath::Abs(At.Z-Path(Next).Z)>10) ++Errors;
                CheckViews(World,Pawn,Look);
            }
            Distance=Next;
            if (Distance<2100.) return;
            UE_LOG(LogTemp,Display,TEXT("L1_PASS leg=%d speed=%.0f errors=%d"),Leg,Speed,Errors);
            Distance=0;
            LastTime=0;
            if (++Leg<4) return;
            UE_LOG(LogTemp,Display,TEXT("L1_RESULT views=%d errors=%d"),Views,Errors);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    void Start(UWorld& World,const FTransform& Floor)
    {
        auto Pass=MakeShared<FPass>();
        Pass->Floor=Floor;
        FTimerManagerTimerParameters Params;
        Params.bLoop=true;
        Params.bMaxOncePerFrame=true;
        Params.FirstDelay=.01f;
        World.GetTimerManager().SetTimer(Pass->Timer,FTimerDelegate::CreateLambda([Pass,&World]()
        {
            if (World.GetNetMode()==NM_Client) Pass->Observe(World);
            else Pass->Tick(World);
        }),.01f,Params);
    }
}
#endif
