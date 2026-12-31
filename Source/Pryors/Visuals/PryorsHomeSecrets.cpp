#include "PryorsHomeSecrets.h"
#include "PryorsNeighbourhood.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeMode.h"
#include "PryorsInteraction.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#if WITH_EDITOR
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/HUD.h"
#include "PryorsKeys.h"
#include "UnrealClient.h"
#endif

namespace PryorsHomeSecrets
{
    // Private plot coordinates in centimetres. Counter tops include the finish above the collision boxes.
    struct FPlacement { FVector Board; double Yaw; FVector Jar; double Facing; };
    static const FPlacement Homes[]={
        {{-601,-966.5,107},90,{-619,-378,92.5},-90},
        {{-1650,-556.5,109},90,{-430,-557,103.5},90},
        {{-1343.5,-1000,112},180,{-1600,-113,92.5},-90},
        {{-1005,-1207.5,134},90,{-1345,-1620,92},90},
        {{-2005,-828.5,105},90,{-1040,-440,92.5},-90},
        {{386,-1287.5,104},90,{692,-1820,90},90}
    };
    using FPart=TWeakObjectPtr<UStaticMeshComponent>;
    struct FHiddenPart
    {
        FPart Original;
        int32 Instance;
        FTransform Pose;
    };
    struct FMotion
    {
        float Phase=0;
        bool Open=false;
        bool Step(float Dt,float Duration)
        {
            const float Was=Phase;
            Phase=FMath::Clamp(Phase+(Open ? Dt : -Dt)/Duration,0.f,1.f);
            return Phase!=Was;
        }
        double Ease(double From=0,double To=1) const
        {
            const double T=FMath::Clamp((Phase-From)/(To-From),0.,1.);
            return T*T*(3-2*T);
        }
    };
    struct FRoom
    {
        TWeakObjectPtr<AActor> Actor;
        FPart Board,Cover,Pleat,Jar,Lid,Safe,Body,Door,Dial,Lever,Bolts;
        FMotion Paper,Cap,Lock;
        int32 Choice=0;
        bool WasModal=false;
        TArray<FHiddenPart> Replaced;
    };
    static FRoom Room;

    static UStaticMeshComponent* Part(AActor& Owner,const TCHAR* Name,const FTransform& Where,bool Solid=false)
    {
        const FString Path=FString(TEXT("/Game/Pryors/Environments/"))+(Name[0]=='/' ? FString(Name+1) : FString(TEXT("Interiors/"))+Name);
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
        if (!Mesh) return nullptr;
        auto* Piece=NewObject<UStaticMeshComponent>(&Owner);
        Piece->SetMobility(EComponentMobility::Movable);
        Piece->SetupAttachment(Owner.GetRootComponent());
        Piece->SetStaticMesh(Mesh);
        Piece->SetRelativeTransform(Where);
        Piece->SetCollisionProfileName(Solid ? TEXT("BlockAllDynamic") : TEXT("NoCollision"));
        Piece->SetGenerateOverlapEvents(false);
        Piece->SetCanEverAffectNavigation(false);
        Piece->RegisterComponent();
        return Piece;
    }

    #include "PryorsHomeSecretsRooms.inl"

    static void Fold()
    {
        const double Share=Room.Paper.Ease();
        const auto Sheet=[&](UStaticMeshComponent* Page,double Length)
        {
            Page->SetVisibility(Length>.001);
            Page->SetWorldTransform(FTransform(FQuat::Identity,FVector(2.72,0,76.5),FVector(1,1,FMath::Max(.001,Length)))*Room.Board->GetComponentTransform());
        };
        Sheet(Room.Cover.Get(),1-Share);
        Sheet(Room.Pleat.Get(),Share);
    }

    static void Unscrew()
    {
        const double Twist=Room.Cap.Ease(0,.64),Lift=Room.Cap.Ease(.48,1);
        Room.Lid->SetWorldTransform(FTransform(FRotator(0,-195*Twist,0),FVector(0,0,16+.4*Twist+6.3*Lift))*Room.Jar->GetComponentTransform());
        Room.Lid->SetCollisionEnabled(Room.Cap.Phase==0 ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
    }

    // Keep the resident safe as the sole collision and station. Only its visible shell changes.
    static void Swing()
    {
        const bool Moving=Room.Lock.Phase>0;
        Room.Safe->SetVisibility(!Moving);
        for (auto P : {Room.Body,Room.Door,Room.Dial,Room.Lever,Room.Bolts}) P->SetVisibility(Moving);
        if (!Moving) return;
        const FTransform Base=Room.Safe->GetComponentTransform();
        const FVector Hinge(16.9,-20.8,19);
        const FTransform Leaf=FTransform(FRotator(0,-90*Room.Lock.Ease(.45,1),0),Hinge)*Base;
        Room.Door->SetWorldTransform(Leaf);
        Room.Dial->SetWorldTransform(FTransform(FRotator(0,0,300*Room.Lock.Ease(0,.28)),FVector(16,-1,19)-Hinge)*Leaf);
        Room.Lever->SetWorldTransform(FTransform(FRotator(0,0,-80*Room.Lock.Ease(.24,.42)),FVector(16,11.5,19)-Hinge)*Leaf);
        Room.Bolts->SetWorldTransform(FTransform(FVector(0,-2.4*(Room.Lock.Ease(.28,.42)-Room.Lock.Ease(.86,1)),0)-Hinge)*Leaf);
    }

    void End()
    {
        for (const auto& Old : Room.Replaced)
            if (Old.Original.IsValid())
            {
                if (auto* Batch=Cast<UInstancedStaticMeshComponent>(Old.Original.Get()))
                    Batch->UpdateInstanceTransform(Old.Instance,Old.Pose,true,true,true);
                else Old.Original->SetVisibility(true);
            }
        if (Room.Safe.IsValid() && Room.Lock.Phase>0) Room.Safe->SetVisibility(true);
        if (Room.Actor.IsValid()) Room.Actor->Destroy();
        Room=FRoom{};
    }

    void Begin(UWorld* World)
    {
        End();
        if (!World || World->GetNetMode()!=NM_Standalone || PryorsNeighbourhood::Vacant(PryorsNeighbourhood::ResidentIndex())) return;
        Room.Choice=PryorsNeighbourhood::ResidenceChoice();
        if (!FMath::IsWithin(Room.Choice,0,int32(UE_ARRAY_COUNT(Homes)))) return;
        const auto& Site=Homes[Room.Choice];
        AActor* Owner=World->SpawnActor<AActor>();
        if (!Owner) return;
        Room.Actor=Owner;
        auto* Root=NewObject<USceneComponent>(Owner);
        Owner->SetRootComponent(Root);
        Root->RegisterComponent();
        DressRooms(*Owner,Room.Choice);
        const FTransform BoardAt(FRotator(0,Site.Yaw,0),Site.Board),JarAt(FRotator(0,Site.Facing,0),Site.Jar);
        Room.Board=Part(*Owner,TEXT("HomeSecrets/SM_HomeMissionBoard_Board"),BoardAt,true);
        Room.Cover=Part(*Owner,TEXT("HomeSecrets/SM_HomeMissionBoard_Cover"),BoardAt);
        Room.Pleat=Part(*Owner,TEXT("HomeSecrets/SM_HomeMissionBoard_Pleat"),BoardAt);
        Room.Jar=Part(*Owner,TEXT("HomeSecrets/SM_HomePantryJar_Jar"),JarAt,true);
        Room.Lid=Part(*Owner,TEXT("HomeSecrets/SM_HomePantryJar_Lid"),JarAt,true);
        if (!Room.Board.IsValid() || !Room.Cover.IsValid() || !Room.Pleat.IsValid() || !Room.Jar.IsValid() || !Room.Lid.IsValid())
        {
            UE_LOG(LogTemp,Error,TEXT("HOME_SECRETS missing residence mesh"));
            End();
            return;
        }
        Fold();
        Unscrew();
        const FVector At=PryorsNeighbourhood::Safe()-FVector(10,0,30);
        for (TActorIterator<AActor> It(World);It && !Room.Safe.IsValid();++It)
        {
            if (!It->ActorHasTag(TEXT("Neighbourhood"))) continue;
            TInlineComponentArray<UStaticMeshComponent*> Pieces(*It);
            for (auto* P : Pieces)
                if (P->GetComponentLocation().Equals(At,1.) && P->GetStaticMesh() && P->GetStaticMesh()->GetFName()==TEXT("SM_SmallSafe"))
                {
                    Room.Safe=P;
                    break;
                }
        }
        if (Room.Safe.IsValid())
        {
            const auto Add=[&](const TCHAR* Name)
            {
                auto* Mesh=Part(*Owner,Name,Room.Safe->GetComponentTransform());
                if (Mesh) Mesh->SetVisibility(false);
                return Mesh;
            };
            Room.Body=Add(TEXT("SM_SmallSafe_Body"));
            Room.Door=Add(TEXT("SM_SmallSafe_Door"));
            Room.Dial=Add(TEXT("SM_SmallSafe_Dial"));
            Room.Lever=Add(TEXT("SM_SmallSafe_Lever"));
            Room.Bolts=Add(TEXT("SM_SmallSafe_Bolts"));
        }
        UE_LOG(LogTemp,Display,TEXT("HOME_SECRETS house=%d safe=%d"),Room.Choice,Room.Safe.IsValid());
    }

    void Tick(float DeltaSeconds)
    {
        if (!Room.Actor.IsValid()) return;
        if (Room.Paper.Step(DeltaSeconds,.46f)) Fold();
        if (Room.Cap.Step(DeltaSeconds,.55f)) Unscrew();
        if (!Room.Safe.IsValid() || !Room.Body.IsValid() || !Room.Door.IsValid() || !Room.Dial.IsValid() || !Room.Lever.IsValid() || !Room.Bolts.IsValid()) return;
        auto* World=Room.Actor->GetWorld();
        auto* Mode=World->GetAuthGameMode<APryorsHomeMode>();
        if (!Mode) return;
        const bool Modal=Mode->PlantationFloor.Modal();
        if (!Modal) Room.Lock.Open=false;
        else if (!Room.WasModal && Mode->PlantationFloor.HasFocus() && !Mode->Raid.IsOn())
        {
            auto* PC=World->GetFirstPlayerController();
            if (const auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr)
            {
                const FVector At=PryorsNeighbourhood::Safe(),Delta=Player->GetActorLocation()-At;
                Room.Lock.Open=Delta.Size2D()<=170 && FMath::Abs(Delta.Z)<150 && FVector::DotProduct(Delta,PryorsNeighbourhood::SafeFront())>0 &&
                    FPryorsInteractionRay(*Player).Score(At,FVector(24,28,26))<DBL_MAX;
            }
        }
        Room.WasModal=Modal;
        if (Room.Lock.Step(DeltaSeconds,.85f)) Swing();
    }

    static bool Focus(const APryorsCharacter& Player,const FVector& At,const FVector& Half,const FQuat& Turn)
    {
        const FVector Delta=Player.GetActorLocation()-At;
        if (Delta.Size2D()>170 || FMath::Abs(Delta.Z)>=150 || FVector::DotProduct(Delta,Turn.GetForwardVector())<=0) return false;
        const FPryorsInteractionRay Ray(Player);
        if (Ray.Score(At,Half,Turn)==DBL_MAX) return false;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(HomeSecrets),false,&Player);
        Query.AddIgnoredActor(Room.Actor.Get());
        for (const FVector& Start : {Ray.Origin,Player.GetPawnViewLocation()})
            if (Player.GetWorld()->LineTraceTestByChannel(Start,At,ECC_Visibility,Query) ||
                Player.GetWorld()->LineTraceTestByChannel(Start,At,ECC_Pawn,Query)) return false;
        return true;
    }

    bool Use()
    {
        if (!Room.Actor.IsValid()) return false;
        auto* PC=Room.Actor->GetWorld()->GetFirstPlayerController();
        const auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Player || !Player->OnFootNow()) return false;
        const auto& Site=Homes[Room.Choice];
        if (Focus(*Player,Site.Board+FVector(0,0,50),FVector(3,75,50),Room.Board->GetComponentQuat()))
        {
            Room.Paper.Open=!Room.Paper.Open;
            return true;
        }
        if (Focus(*Player,Site.Jar+FVector(0,0,11),FVector(6,6,11),Room.Jar->GetComponentQuat()))
        {
            Room.Cap.Open=!Room.Cap.Open;
            return true;
        }
        return false;
    }
}

#if WITH_EDITOR
namespace PryorsHomeSecrets
{
    // Private QA profile only. The camera records the actual residence and the bound input runs through the controller.
    static FAutoConsoleCommandWithWorld CheckSecrets(TEXT("Pryors.TestHomeSecrets"),TEXT("Check the furnished residence in an isolated profile."),
        FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !FParse::Param(FCommandLine::Get(),TEXT("HomeSecretsTest")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [Scene=TWeakObjectPtr<UWorld>(World),Camera=TWeakObjectPtr<ACameraActor>(),Index=0,Phase=0,Errors=0,Since=0.](float) mutable
        {
            auto* W=Scene.Get();
            auto* Mode=W ? W->GetAuthGameMode<APryorsHomeMode>() : nullptr;
            auto* PC=W ? Cast<APryorsPlayerController>(W->GetFirstPlayerController()) : nullptr;
            auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Player || !Mode || !W->GetGameViewport() || W->GetTimeSeconds()<2) return W!=nullptr;
            if (!Room.Actor.IsValid() || !Room.Safe.IsValid())
            {
                UE_LOG(LogTemp,Error,TEXT("SECRETS_TEST missing furnishings or resident safe"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            if (Index==3)
            {
                UE_LOG(LogTemp,Display,TEXT("SECRETS_TEST home=%d errors=%d"),Room.Choice,Errors);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            const auto& Site=Homes[Room.Choice];
            const FVector Aim=Index==0 ? Site.Board+FVector(0,0,50) : Index==1 ? Site.Jar+FVector(0,0,12) : PryorsNeighbourhood::Safe();
            const FVector Front=Index==0 ? Room.Board->GetForwardVector() : Index==1 ? Room.Jar->GetForwardVector() : PryorsNeighbourhood::SafeFront();
            const FVector Side=FVector::CrossProduct(FVector::UpVector,Front);
            const double Now=W->GetTimeSeconds();
            const FMotion& Motion=Index==0 ? Room.Paper : Index==1 ? Room.Cap : Room.Lock;
            const auto Press=[&](FKey Key)
            {
                for (bool Down : {true,false})
                    PC->InputKey(FInputKeyEventArgs(W->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        Key,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            };
            const auto Photo=[&](const TCHAR* State)
            {
                const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/FString::Printf(TEXT("Home%d-%d-%s.png"),Room.Choice,Index,State));
                FScreenshotRequest::RequestScreenshot(Path,false,false);
            };
            if (Phase==0)
            {
                if (!Camera.IsValid())
                {
                    if (Use()) ++Errors;
                    Camera=W->SpawnActor<ACameraActor>();
                    if (!Camera.IsValid()) return false;
                    Camera->GetCameraComponent()->SetFieldOfView(94);
                    Camera->GetCameraComponent()->bConstrainAspectRatio=false;
                    Player->SetActorHiddenInGame(true);
                    if (auto* Hud=PC->GetHUD()) Hud->bShowHUD=false;
                }
                FVector Feet=Aim+Front*(Index==1 ? (Room.Choice==1 ? 147. : 83.) : 108.);
                Feet.Z=(Index==2 ? Aim.Z-30 : 0)+Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+5;
                const bool Placed=Player->TeleportTo(Feet,(-Front).Rotation());
                const FVector Eye=Aim+Front*(Index==0 ? 123. : Index==1 ? 24. : 83.)+
                    Side*(Index==0 ? 17. : Index==1 ? 7. : 33.)+FVector(0,0,Index==0 ? 8. : Index==1 ? 23. : 32.);
                Camera->SetActorLocationAndRotation(Eye,(Aim-Eye).Rotation());
                if (!Placed) ++Errors;
                if (Index==2)
                {
                    FHitResult Hit;
                    FCollisionQueryParams Sight(SCENE_QUERY_STAT(HomeSafePhoto),false,Player);
                    if (W->LineTraceSingleByChannel(Hit,Eye,Aim,ECC_Visibility,Sight) && Hit.GetComponent()!=Room.Safe.Get())
                    {
                        UE_LOG(LogTemp,Error,TEXT("SECRETS_TEST blocked safe by %s"),*GetNameSafe(Hit.GetComponent()));
                        ++Errors;
                    }
                }
                PC->SetControlRotation((Aim-Eye).Rotation());
                PC->SetViewTarget(Camera.Get());
                UE_LOG(LogTemp,Display,TEXT("SECRETS_TEST item=%d placed=%d aim=%s eye=%s"),Index,Placed,*Aim.ToString(),*Eye.ToString());
                Since=Now;
                ++Phase;
                return true;
            }
            if (Now-Since<(Phase==1 ? 1.6 : Phase==2 || Phase==4 ? .35 : 1.2)) return true;
            if (Phase==1) Photo(TEXT("closed"));
            if (Phase==2) Press(PryorsKeys::Get(EPryorsAction::Use));
            if (Phase==3 || Phase==5)
            {
                const bool Pass=Phase==3 ? Motion.Open && Motion.Phase==1 : !Motion.Open && Motion.Phase==0;
                if (!Pass) ++Errors;
                UE_LOG(LogTemp,Display,TEXT("SECRETS_TEST item=%d phase=%d pass=%d focus=%d modal=%d pawn=%s"),Index,Phase,Pass,
                    Mode->PlantationFloor.HasFocus(),Mode->PlantationFloor.Modal(),*Player->GetActorLocation().ToString());
                if (Phase==3) Photo(TEXT("open"));
            }
            if (Phase==4) Press(Index==2 ? EKeys::Escape : PryorsKeys::Get(EPryorsAction::Use));
            Since=Now;
            if (++Phase==6) { Phase=0; ++Index; }
            return true;
        }),.05f);
    }));
}
#endif
