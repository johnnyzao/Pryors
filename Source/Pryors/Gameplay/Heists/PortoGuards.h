#pragma once

#include "PryorsCharacter.h"
#include "PryorsPlayerState.h"
#include "PryorsCity.h"
#include "PryorsStreet.h"
#include "GameFramework/CharacterMovementComponent.h"

#if !UE_BUILD_SHIPPING
namespace PortoGuards
{
    // One patrol on each floor. Never hand these IDs to the training range's fixed-size agent list.
    struct FPost
    {
        TWeakObjectPtr<APryorsCharacter> Body;
        double NextSight=0.,WaitUntil=0.;
        bool Far=false,Sees=false,Arrived=false;
        int32 LastPhase=-1;
    };
    struct FWatch { FPost Posts[2]; };
    static TMap<TWeakObjectPtr<UWorld>,FWatch> Watches;

    static APryorsCharacter* SpawnPost(UWorld& W,int32 Index)
    {
        const FTransform T(FRotator(0,Index ? 0. : 90.,0),
            Index ? FVector(-915,-470,4896) : FVector(-65,795,5596));
        auto* Guard=W.SpawnActorDeferred<APryorsCharacter>(APryorsCharacter::StaticClass(),T,nullptr,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Guard) return nullptr;
        auto* State=W.SpawnActor<APryorsPlayerState>();
        if (!State) { Guard->Destroy(); return nullptr; }
        Guard->Tags.AddUnique(TEXT("PortoLocalGuard"));
        Guard->BotNumber=220+Index;
        State->SetPlayerId(10000+Guard->BotNumber);
        State->SetIsABot(true);
        State->Profile=PryorsCity::Police;
        Guard->bBotEast=State->bEast=true;
        // Use the fitted Rider jacket and trousers instead of the default training shorts.
        State->SetPlayerName(TEXT("Guard"));
        auto Uniform=PryorsStreet::Hero(0);
        Uniform[PryorsStreet::Outfit]=1;
        Uniform[PryorsStreet::Cut]=Index ? 4 : 1;
        Uniform[PryorsStreet::Beard]=Index ? 2 : 0;
        State->Street=PryorsStreet::Pack(Uniform);
        Guard->SetPlayerState(State);
        auto* Move=Guard->GetCharacterMovement();
        Move->bRunPhysicsWithNoController=true;
        Guard->FinishSpawning(T);
        Guard->StartLife(T.GetLocation(),T.Rotator());
        Guard->bCompact=Index==0;
        Guard->RefreshPractice();
        Move->SetMovementMode(MOVE_Walking);
        UE_LOG(LogTemp,Display,TEXT("PORTO_GUARD post=%d spawn=%s"),Index,*Guard->GetActorLocation().ToString());
        return Guard;
    }

    static void Tick(UWorld* World,APryorsCharacter* P,bool Alarm,bool Opened,bool Complete,float Delta)
    {
        if (!World || !P || World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("PortoLocalTestZone"))) return;
        const TWeakObjectPtr<UWorld> Id(World);
        if (!Watches.Contains(Id))
        {
            for (auto It=Watches.CreateIterator();It;++It) if (!It.Key().IsValid()) It.RemoveCurrent();
            auto& Fresh=Watches.Add(Id);
            for (int32 I=0;I<2;++I) Fresh.Posts[I].Body=SpawnPost(*World,I);
        }
        auto& Watch=Watches.FindChecked(Id);
        const double Now=World->GetTimeSeconds();
        const int32 Phase=Complete ? 3 : Opened ? 2 : Alarm ? 1 : 0;
        const FVector Player=P->GetActorLocation();
        for (int32 I=0;I<2;++I)
        {
            auto& Post=Watch.Posts[I];
            auto* G=Post.Body.Get();
            if (!G) continue;
            if (G->Out()) { G->ReturnAt=Now+1.e6; continue; }
            if (G->Downed()) continue;
            const FVector Here=G->GetActorLocation();
            if (Post.LastPhase!=Phase)
            {
                Post.LastPhase=Phase;
                Post.Arrived=false;
                Post.WaitUntil=Post.NextSight=0.;
                UE_LOG(LogTemp,Display,TEXT("PORTO_GUARD post=%d phase=%d pos=%s"),I,Phase,*Here.ToString());
            }
            // Keep the lift landing, glass display and the centre of the vault passage clear.
            FVector Goal;
            if (I)
                Goal=Complete ? FVector(-980,-220,4896) : Opened ? FVector(-200,-157,4896) :
                    Alarm ? FVector(-397,-175,4896) : FVector(Post.Far ? -915 : -375,-470,4896);
            else
                Goal=Complete ? FVector(45,1335,5596) : Opened ? FVector(405,1260,5596) :
                    Alarm ? FVector(25,1335,5596) : FVector(-65,Post.Far ? 795 : 1350,5596);
            const FVector To=Goal-Here;
            const bool Close=To.SizeSquared2D()<FMath::Square(32.);
            if (Close && !Post.Arrived)
            {
                Post.Arrived=true;
                Post.WaitUntil=Now+1.6+I*.4;
                UE_LOG(LogTemp,Display,TEXT("PORTO_GUARD post=%d arrived=%d pos=%s"),I,Phase,*Here.ToString());
            }
            if (!Phase && Post.Arrived && Now>=Post.WaitUntil)
            {
                Post.Far=!Post.Far;
                Post.Arrived=false;
            }
            const FVector Towards=Player-Here;
            if (Now>=Post.NextSight)
            {
                Post.NextSight=Now+(Phase ? .12 : .3);
                Post.Sees=false;
                if (!P->Out() && FMath::Abs(Towards.Z)<155. && Towards.SizeSquared2D()<FMath::Square(Phase ? 1450. : 390.))
                {
                    FCollisionQueryParams Skip(SCENE_QUERY_STAT(PortoGuardSight),false,G);
                    Skip.AddIgnoredActor(P);
                    Post.Sees=!World->LineTraceTestByChannel(Here+FVector(0,0,60),Player+FVector(0,0,35),ECC_Visibility,Skip);
                }
            }
            const FVector WatchPoint=I ? FVector(-190,0,4900) : FVector(615,1450,5600);
            const FVector Look=Post.Sees ? Towards : !Close ? To : WatchPoint-Here;
            if (!Look.IsNearlyZero())
                G->SetActorRotation(FMath::RInterpConstantTo(G->GetActorRotation(),FRotator(0,Look.Rotation().Yaw,0),Delta,Phase ? 380.f : 145.f));
            if (!Close && (!Post.Sees || Towards.SizeSquared2D()>FMath::Square(118.)))
            {
                G->GetCharacterMovement()->MaxWalkSpeed=Phase ? 335.f : 118.f;
                G->AddMovementInput(To.GetSafeNormal2D(),1.f,true);
            }
        }
    }
}
#endif
