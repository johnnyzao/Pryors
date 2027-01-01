#include "PryorsAdminMenu.h"
#include "PryorsAdminProp.h"
#include "PryorsAlpha.h"
#include "PryorsCar.h"
#include "PryorsWater.h"
#include "PryorsMaps.h"
#include "PryorsNeighbourhood.h"
#include "Engine/Level.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "GameFramework/WorldSettings.h"
#include "PryorsFleetMeshes.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsGameState.h"
#include "PryorsHeistAdmin.h"
#include "PryorsHelicopter.h"
#include "PryorsHomeMode.h"
#include "PryorsInkBody.h"
#include "PryorsKeys.h"
#include "PryorsCarWorkshop.h"
#include "PryorsSfx.h"
#include "../Commerce/PryorsPryorsBundle.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "TimerManager.h"

// Objects in the world: the preview, what the player points at, moving, copying and the quick travel.
namespace
{
    using FMenu=FPryorsAdminMenu;
    constexpr int32 MostObjects=200,MostCars=8;
    // Ink out, the step and ink in, faster than the noclip.
    constexpr float TravelRate=1.5f;

    int32 PieceModel(const FMenu::FEntry& Entry)
    {
        return Entry.Kind==FMenu::TestAction && Entry.Index>=PryorsHeistAdmin::Piece && Entry.Index<PryorsHeistAdmin::Site ?
            Entry.Index-PryorsHeistAdmin::Piece : INDEX_NONE;
    }

    // Height of the actor above the ground it stands on.
    float LiftOf(const FMenu::FEntry& Entry)
    {
        const int32 Car=Entry.Index-1;
        return Entry.Kind!=FMenu::DrivableCar ? 0.f : APryorsCar::IsFourWheeled(Car) && !APryorsCar::HasDoorParts(Car) ? 65.f : 73.f;
    }

    bool Busy(const AActor& Actor)
    {
        const auto* Car=Cast<APryorsCar>(&Actor);
        if (Car) return Car->Driver || Car->Seats() || Car->HasRemainingRiders();
        const auto* Flight=Cast<APryorsHelicopter>(&Actor);
        return Flight && Flight->Ridden();
    }

    bool Ground(const UWorld& World,const FVector& From,double Down,const FCollisionQueryParams& Query,FVector& Out)
    {
        FHitResult Hit;
        if (!World.LineTraceSingleByChannel(Hit,From,From-FVector(0,0,Down),ECC_WorldStatic,Query)) return false;
        Out=Hit.ImpactPoint;
        return true;
    }
}

// Fail closed if collision disappears (for example during map teardown).
static FString AdminSiteUnavailable() { return TEXT("All spots occupied"); }

#include "PryorsAdminSite.inl"

bool FPryorsAdminMenu::Flying(const APryorsPlayerController& PC)
{
    const auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
    return Runner && Runner->GetCharacterMovement()->IsFlying();
}

bool FPryorsAdminMenu::Placeable(const FEntry& Entry)
{
    return Entry.Kind==AssetMesh || Entry.Kind==DrivableCar || Entry.Kind==Helicopter || PieceModel(Entry)!=INDEX_NONE;
}

float FPryorsAdminMenu::PlaceYaw(const APryorsPlayerController& PC,const FEntry& Entry) const
{
    // Objects face the camera. A car and the shipping container show their side.
    const bool bSide=Entry.Kind==DrivableCar || Entry.Kind==Helicopter;
    return FRotator::NormalizeAxis(PC.GetControlRotation().Yaw+(bSide || PieceModel(Entry)==22 ? 90.f : 180.f)+Turn);
}

FVector FPryorsAdminMenu::AimSpot(const APryorsPlayerController& PC,float Near,const AActor* Ignore) const
{
    const APawn* Runner=PC.GetPawn();
    const UWorld& World=*PC.GetWorld();
    const bool bFly=Flying(PC);
    FVector Eye;
    FRotator Look;
    PC.GetPlayerViewPoint(Eye,Look);
    const FVector From=bFly || !Runner ? Eye : Runner->GetActorLocation();
    FCollisionQueryParams Trace(SCENE_QUERY_STAT(PryorsAdminAim),false,Runner);
    if (Ignore) Trace.AddIgnoredActor(Ignore);
    const float Far=bFly ? 4000.f : 1200.f;
    FHitResult Hit;
    FVector Out;
    const bool bFoundSurface=World.LineTraceSingleByChannel(Hit,Eye,Eye+Look.Vector()*(Far+300),ECC_WorldStatic,Trace);
    if (Near==600 && Look.Vector().Z<-.001)
    {
        // The river is a visual sheet. Stop the vehicle ray at the water
        // before it reaches the opposite bank or the submerged bed.
        FVector Surface=Eye;
        const auto* Water=World.GetSubsystem<UPryorsWater>();
        if (Water && Water->SurfacePoint(Surface))
        {
            const double T=(Surface.Z-Eye.Z)/Look.Vector().Z;
            const FVector At=Eye+Look.Vector()*T;
            if (T>0 && (!bFoundSurface || T<Hit.Distance) && FVector::Dist(From,At)<=Far+100 && Water->Covers(At)) return At;
        }
    }
    if (bFoundSurface && FVector::Dist(From,Hit.ImpactPoint)<=Far+100)
    {
        if (Hit.ImpactNormal.Z>.6) return Hit.ImpactPoint;
        // Against a wall it stands on the ground in front of it.
        const FVector Back=(Hit.ImpactNormal*FVector(1,1,0)).GetSafeNormal()*40;
        if (Ground(World,Hit.ImpactPoint+Back+FVector(0,0,5),3000,Trace,Out)) return Out;
    }
    const FVector Ahead=From+FRotator(0,Look.Yaw,0).Vector()*Near;
    if (Ground(World,Ahead+FVector(0,0,100),bFly ? 5000 : 800,Trace,Out)) return Out;
    return bFly ? Eye+Look.Vector()*Near : Ahead-FVector(0,0,90);
}

void FPryorsAdminMenu::Track(APryorsPlayerController& PC,AActor& Actor,const FEntry& Entry,float Lift)
{
    PC.AdminPlaced.RemoveAll([](const FPryorsAdminPlaced& Each) { return !IsValid(Each.Actor); });
    for (auto It=Sources.CreateIterator();It;++It) if (!It.Key().IsValid()) It.RemoveCurrent();
    Spawned.AddUnique(&Actor);
    Sources.Add(&Actor,Entry);
    FPryorsAdminPlaced Placed;
    Placed.Actor=&Actor;
    Placed.Name=Entry.Name;
    Placed.Lift=Lift;
    PC.AdminPlaced.Add(Placed);
    // Everyone sees it move when it is picked up again.
    Actor.SetReplicateMovement(true);
}

void FPryorsAdminMenu::ClearSpawned(APryorsPlayerController& PC)
{
    Selected.Reset();
    Grabbed.Reset();
    SiteQueue.Reset();
    LastPreview.Reset();
    if (!PC.HasAuthority())
    {
        PC.ServerAdminClear();
        return;
    }
    for (const auto& Each : Spawned)
        if (AActor* Actor=Each.Get(); Actor && !Busy(*Actor)) Actor->Destroy();
    Spawned.RemoveAll([](const auto& Each) { return !Each.IsValid(); });
    PC.AdminPlaced.RemoveAll([](const FPryorsAdminPlaced& Each) { return !IsValid(Each.Actor); });
    PC.ForceNetUpdate();
    Status=TEXT("Cleared");
}

void FPryorsAdminMenu::Place(APryorsPlayerController& PC,const FEntry& Entry,const FVector& At,float Yaw)
{
    UWorld* World=PC.GetWorld();
    if (!World || !PC.HasAuthority() || !PC.AdminMode()) return;
    if (SpawnedCount()>=MostObjects) { Status=TEXT("Too many objects. Clear some first."); return; }
    const FRotator Facing(0,Yaw,0);
    AActor* Actor=nullptr;
    if (Entry.Kind==DrivableCar || Entry.Kind==Helicopter)
    {
        QueueSite(PC,Entry,At,Yaw);
        return;
    }
    if (Entry.Kind==AssetMesh)
    {
        if (!Entry.AssetPath.StartsWith(TEXT("/Game/Pryors/"))) return;
        const auto* Mesh=LoadObject<UObject>(nullptr,*Entry.AssetPath,nullptr,LOAD_NoWarn|LOAD_Quiet);
        if (Mesh && (Mesh->IsA<UStaticMesh>() || Mesh->IsA<USkeletalMesh>())) Actor=APryorsAdminProp::Create(*World,At,Facing,Entry.AssetPath);
    }
    else if (const int32 Model=PieceModel(Entry); Model!=INDEX_NONE && !PC.SavedAdminSession()) Actor=PryorsHeistAdmin::Spawn(*World,Model,At,Facing);
    if (!Actor)
    {
        Status=TEXT("Model unavailable");
        return;
    }
    Track(PC,*Actor,Entry,0);
    Status=FString::Printf(TEXT("Placed: %s"),*Entry.Name);
}

void FPryorsAdminMenu::PlaceCar(APryorsPlayerController& PC,const FEntry& Entry,const FVector& Spot0,float Yaw)
{
    UWorld* World=PC.GetWorld();
    const int32 Model=Entry.Index-1;
    if (!PC.HasAuthority() || !PC.AdminMode()) return;
    if (!APryorsCar::IsGarageCar(Model)) { Status=TEXT("Model unavailable"); return; }
    int32 Cars=0;
    for (const auto& Each : Spawned) Cars+=Cast<APryorsCar>(Each.Get())!=nullptr;
    if (Cars>=MostCars) { Status=TEXT("Too many cars. Clear some first."); return; }
    const FRotator Facing(0,Yaw,0);
    const float Lift=LiftOf(Entry);
    FActorSpawnParameters Spawn;
    Spawn.Owner=&PC;
    Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    Spawn.bDeferConstruction=true;
    auto* Car=World->SpawnActor<APryorsCar>(Spot0,Facing,Spawn);
    if (!Car) return;
    Car->Tags.Add(TEXT("AdminPlacement"));
    if (!Car->SelectFleetCar(Model))
    {
        Car->Destroy();
        Status=TEXT("Model unavailable");
        return;
    }
    Car->FinishSpawning(FTransform(Facing,Spot0));
    Car->SetCoat(Cars%APryorsCar::Coats().Num());
    Car->SetSkin(PC.IsLocalController() ? PryorsSC::WearableSkin(UPryorsConnection::CarSkin(Model),Model,true) : 0);
    Car->SetGarageHome(Spot0);
    Car->SetActorLocationAndRotation(Spot0,Facing);
    Car->ResetMotion();
    PryorsCarWorkshop::LoadLocal(PC,*Car);
    Track(PC,*Car,Entry,Lift);
    Status=FString::Printf(TEXT("Placed: %s"),*Entry.Name);
}

void FPryorsAdminMenu::Edit(APryorsPlayerController& PC,AActor* Actor,uint8 Action,const FVector& At,float Yaw)
{
    if (!PC.HasAuthority() || !PC.AdminMode() || !IsValid(Actor) || !Spawned.Contains(Actor)) return;
    const auto* Placed=PC.AdminPlaced.FindByPredicate([&](const FPryorsAdminPlaced& Each) { return Each.Actor==Actor; });
    if (!Placed) return;
    if (Action!=Copy && Busy(*Actor)) { Status=TEXT("Somebody is inside"); return; }
    switch (Action)
    {
    case Move:
        if (Cast<APryorsCar>(Actor) || Cast<APryorsHelicopter>(Actor))
        {
            if (const auto* Source=Sources.Find(Actor)) QueueSite(PC,*Source,At,Yaw,Actor);
        }
        else Actor->SetActorLocationAndRotation(At,FRotator(0,Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
        break;
    case Copy:
        if (const FEntry* Source=Sources.Find(Actor))
        {
            Place(PC,FEntry(*Source),At,Yaw);
        }
        break;
    case Remove:
    {
        const FString Name=Placed->Name;
        Actor->Destroy();
        Spawned.RemoveAll([](const auto& Each) { return !Each.IsValid(); });
        PC.AdminPlaced.RemoveAll([](const FPryorsAdminPlaced& Each) { return !IsValid(Each.Actor); });
        PC.ForceNetUpdate();
        Status=FString::Printf(TEXT("Removed: %s"),*Name);
        break;
    }
    }
}

void FPryorsAdminMenu::SendEdit(APryorsPlayerController& PC,AActor& Actor,EEdit Action,const FVector& At,float Yaw)
{
    if (Action==Remove)
    {
        if (Selected==&Actor) Selected.Reset();
        if (Grabbed==&Actor) Grabbed.Reset();
        PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Back);
    }
    if (PC.HasAuthority()) Edit(PC,&Actor,Action,At,Yaw);
    else PC.ServerAdminEdit(&Actor,Action,At,Yaw);
}

void FPryorsAdminMenu::Drop(APryorsPlayerController& PC)
{
    AActor* Actor=Grabbed.Get();
    Grabbed.Reset();
    if (!Actor) return;
    SendEdit(PC,*Actor,Move,Spot,GrabYaw);
    Selected=Actor;
    PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Place);
}

void FPryorsAdminMenu::Click(APryorsPlayerController& PC)
{
    if (Grabbed.IsValid()) Drop(PC);
    else if (Ghost.IsValid() || (bOpen && Current() && Current()->Entry() &&
        (Current()->Entry()->Kind==Helicopter || Current()->Entry()->Kind==DrivableCar))) Use(PC);
    else
    {
        Selected=Hovered;
        if (Selected.IsValid()) PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Value);
    }
}

bool FPryorsAdminMenu::EditorKey(APryorsPlayerController& PC,const FKey& Key,EInputEvent Event)
{
    if (Event==IE_Repeat) return false;
    const bool bFly=Flying(PC);
    AActor* Actor=Grabbed.IsValid() ? Grabbed.Get() : Selected.Get();
    if (!bFly && !Actor) return false;
    const bool bWheel=Key==EKeys::MouseScrollUp || Key==EKeys::MouseScrollDown;
    if (bWheel)
    {
        const int32 Way=Key==EKeys::MouseScrollUp ? 1 : -1;
        if (Grabbed.IsValid()) GrabYaw=FRotator::NormalizeAxis(GrabYaw+Way*15);
        else if (bFly) PC.SetFlightSpeed(FMath::Clamp(int32(PC.FlightSpeed)+Way,0,4));
        else return false;
        return true;
    }
    if (Key==EKeys::LeftMouseButton && (bFly || Grabbed.IsValid())) { Click(PC); return true; }
    if (Key==EKeys::RightMouseButton || (Key==EKeys::Escape && Actor))
    {
        if (Grabbed.IsValid()) Drop(PC);
        Selected.Reset();
        bAwaiting=false;
        return true;
    }
    if (!Actor) return PryorsKeys::Is(EPryorsAction::Fire,Key) || PryorsKeys::Is(EPryorsAction::Aim,Key);

    const auto* Placed=PC.AdminPlaced.FindByPredicate([&](const FPryorsAdminPlaced& Each) { return Each.Actor==Actor; });
    const FVector At=Grabbed.IsValid() ? Spot : Actor->GetActorLocation()-FVector(0,0,Placed ? Placed->Lift : 0);
    const float Yaw=Grabbed.IsValid() ? GrabYaw : Actor->GetActorRotation().Yaw;
    if (Key==EKeys::G)
    {
        if (Grabbed.IsValid()) Drop(PC);
        else
        {
            Grabbed=Actor;
            GrabYaw=Yaw;
            Spot=At;
            PryorsSfx::Menu(&PC,PryorsSfx::EMenu::Value);
        }
    }
    else if (Key==EKeys::R)
    {
        if (Grabbed.IsValid()) GrabYaw=FRotator::NormalizeAxis(GrabYaw+15);
        else SendEdit(PC,*Actor,Move,At,FRotator::NormalizeAxis(Yaw+15));
    }
    else if (Key==EKeys::C)
    {
        if (Grabbed.IsValid()) Drop(PC);
        // The copy arrives in the hand.
        Selected=Actor;
        Awaiting=PC.AdminPlaced.IsEmpty() ? nullptr : PC.AdminPlaced.Last().Actor.Get();
        bAwaiting=true;
        GrabYaw=Yaw;
        SendEdit(PC,*Actor,Copy,At,Yaw);
    }
    else if (Key==EKeys::Delete || Key==EKeys::X) SendEdit(PC,*Actor,Remove,At,Yaw);
    else return false;
    return true;
}

void FPryorsAdminMenu::Aim(APryorsPlayerController& PC,AActor& Actor)
{
    FVector Eye;
    FRotator Look;
    PC.GetPlayerViewPoint(Eye,Look);
    FVector Middle,Extent;
    Actor.GetActorBounds(false,Middle,Extent);
    if (Flying(PC) && FVector::Dist(Eye,Middle)>1200)
    {
        Eye=Middle+FRotator(0,Look.Yaw,0).Vector()*-700+FVector(0,0,320);
        PC.ServerAdminGo(Eye,Look.Yaw,true);
    }
    PC.SetControlRotation((Middle-Eye).Rotation());
}

void FPryorsAdminMenu::Go(APryorsPlayerController& PC,const FVector& At,float Yaw)
{
    auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
    if (!Runner || (!Flying(PC) && !Runner->OnFootNow())) { Status=TEXT("Not available right now."); return; }
    Previous=FTransform(FRotator(0,PC.GetControlRotation().Yaw,0),Runner->GetActorLocation());
    if (Flying(PC)) { PC.ServerAdminGo(At,Yaw,false); return; }
    // The body melts, travels as ink and rises at the other end.
    APryorsInkBody::Play(*Runner,true,TravelRate);
    FTimerHandle Wait;
    PC.GetWorldTimerManager().SetTimer(Wait,FTimerDelegate::CreateWeakLambda(&PC,[&PC,At,Yaw]
    {
        PC.ServerAdminGo(At,Yaw,false);
        // A guest waits for the server to place them.
        FTimerHandle Rise;
        PC.GetWorldTimerManager().SetTimer(Rise,FTimerDelegate::CreateWeakLambda(&PC,[&PC]
        {
            if (auto* Body=Cast<APryorsCharacter>(PC.GetPawn()); Body && !Body->GetCharacterMovement()->IsFlying())
                APryorsInkBody::Play(*Body,false,TravelRate);
        }),PC.HasAuthority() ? .05f : .3f,false);
    }),APryorsInkBody::Length/TravelRate,false);
}

void FPryorsAdminMenu::DropGhost()
{
    if (AActor* Actor=Ghost.Get()) Actor->Destroy();
    Ghost.Reset();
    GhostKey.Reset();
    ++PreviewSerial;
    NextPreview=0;
    bPreviewPending=false;
    bSiteReady=false;
    SiteDistance=0;
}

void FPryorsAdminMenu::ShowGhost(APryorsPlayerController& PC)
{
    const auto Now=bOpen && !Grabbed.IsValid() ? Current() : TSharedPtr<FNode>();
    const FEntry* Entry=Now ? Now->Entry() : nullptr;
    if (!Entry || !Placeable(*Entry)) { DropGhost(); return; }
    UWorld* World=PC.GetWorld();
    const FString Key=FString::Printf(TEXT("%d/%d/%s"),int32(Entry->Kind),Entry->Index,*Entry->AssetPath);
    if (Key!=GhostKey)
    {
        DropGhost();
        GhostKey=Key;
        GhostAt=FPlatformTime::Seconds();
    }
    Spot=AimSpot(PC,Entry->Kind==AssetMesh || Entry->Kind==TestAction ? 350 : 600,nullptr);
    const bool Vehicle=Entry->Kind==DrivableCar || Entry->Kind==Helicopter;
    if (Vehicle && !bPreviewPending && FPlatformTime::Seconds()>=NextPreview && FPlatformTime::Seconds()-GhostAt>=.12)
    {
        const float Yaw=PlaceYaw(PC,*Entry);
        const bool Changed=NextPreview==0 || !PreviewAim.Equals(Spot,5.) || !FMath::IsNearlyEqual(Yaw,PreviewYaw,.5f);
        if (Changed || bSiteReady)
        {
            if (Changed)
            {
                bSiteReady=false;
                SiteDistance=0;
                PreviewAim=Spot;
                PreviewYaw=Yaw;
                PreviewModel=Entry->Kind==Helicopter ? INDEX_NONE : Entry->Index-1;
            }
            NextPreview=FPlatformTime::Seconds()+(Changed ? .12 : .8);
            ++PreviewSerial;
            bPreviewPending=true;
            if (PC.HasAuthority()) PreviewVehicle(PC,PreviewModel,PreviewAim,PreviewYaw,PreviewSerial);
            else PC.ServerAdminSite(PreviewModel,PreviewAim,PreviewYaw,PreviewSerial);
        }
    }
    if (!Ghost.IsValid())
    {
        // Running down the list does not load every model on the way.
        if (GhostAt<0 || FPlatformTime::Seconds()-GhostAt<.12) return;
        const int32 Car=Entry->Index-1;
        if (Vehicle && bPreviewPending) return;
        if (Entry->Kind==DrivableCar && !PryorsFleetMeshes::PrepareGarageCar(Car)) return;
        GhostAt=-1;
        static TWeakObjectPtr<UMaterialInterface> Look;
        if (!Look.IsValid()) Look=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Effects/Ink/M_AdminGhost.M_AdminGhost"),nullptr,LOAD_NoWarn|LOAD_Quiet);
        FActorSpawnParameters Spawn;
        Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        Spawn.ObjectFlags|=RF_Transient;
        auto* Actor=World->SpawnActor<AActor>(AActor::StaticClass(),FTransform::Identity,Spawn);
        if (!Actor) return;
        auto* Root0=NewObject<USceneComponent>(Actor);
        Actor->SetRootComponent(Root0);
        Root0->RegisterComponent();
        const auto Add=[&](UObject* Mesh,const FTransform& At) -> UMeshComponent*
        {
            UMeshComponent* Out=nullptr;
            if (auto* Static=Cast<UStaticMesh>(Mesh))
            {
                auto* Part=NewObject<UStaticMeshComponent>(Actor);
                Part->SetStaticMesh(Static);
                Out=Part;
            }
            else if (auto* Skel=Cast<USkeletalMesh>(Mesh))
            {
                auto* Part=NewObject<USkeletalMeshComponent>(Actor);
                Part->SetSkeletalMesh(Skel);
                Out=Part;
            }
            if (!Out) return nullptr;
            Out->SetupAttachment(Root0);
            Out->SetRelativeTransform(At);
            Out->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Out->SetCanEverAffectNavigation(false);
            Out->SetCastShadow(false);
            if (Look.IsValid()) for (int32 I=0;I<Out->GetNumMaterials();++I) Out->SetMaterial(I,Look.Get());
            Out->RegisterComponent();
            return Out;
        };
        if (Entry->Kind==AssetMesh || Entry->Kind==Helicopter)
        {
            const FString Path=Entry->Kind==Helicopter ? FString(TEXT("/Game/Pryors/Art/Helicopter/SM_Body.SM_Body")) : Entry->AssetPath;
            if (Entry->Kind==Helicopter)
            {
                Add(LoadObject<UObject>(nullptr,*Path),FTransform(FVector(0,0,-145)));
                Add(LoadObject<UObject>(nullptr,TEXT("/Game/Pryors/Art/Helicopter/SM_MainRotor.SM_MainRotor")),FTransform(FVector(0,0,160)));
                Add(LoadObject<UObject>(nullptr,TEXT("/Game/Pryors/Art/Helicopter/SM_TailRotor.SM_TailRotor")),FTransform(FVector(-569.166667,-31,43.333333)));
            }
            else if (auto* Part=Add(LoadObject<UObject>(nullptr,*Path,nullptr,LOAD_NoWarn|LOAD_Quiet),FTransform::Identity))
                Part->AddWorldOffset(FVector(0,0,-Part->Bounds.GetBox().Min.Z));
        }
        else
        {
            // The real thing dresses the preview and leaves in the same frame.
            const FVector Away(0,0,-60000);
            AActor* Real=nullptr;
            if (Entry->Kind==DrivableCar)
            {
                Spawn.bDeferConstruction=true;
                auto* Model=World->SpawnActor<APryorsCar>(Away,FRotator::ZeroRotator,Spawn);
                if (Model) Model->Tags.Add(TEXT("AdminPlacement"));
                if (Model && !Model->SelectFleetCar(Car)) { Model->Destroy(); Model=nullptr; }
                if (Model) Model->FinishSpawning(FTransform(Away));
                Real=Model;
            }
            else Real=PryorsHeistAdmin::Spawn(*World,PieceModel(*Entry),Away,FRotator::ZeroRotator);
            if (Real)
            {
                const FTransform Base=Real->GetActorTransform();
                for (auto* Part : TInlineComponentArray<UMeshComponent*>(Real))
                {
                    if (!Part->IsVisible() || Part->bHiddenInGame) continue;
                    UObject* Mesh=nullptr;
                    if (const auto* Static=Cast<UStaticMeshComponent>(Part)) Mesh=Static->GetStaticMesh();
                    else if (const auto* Skel=Cast<USkeletalMeshComponent>(Part)) Mesh=Skel->GetSkeletalMeshAsset();
                    Add(Mesh,Part->GetComponentTransform().GetRelativeTransform(Base));
                }
                Real->Destroy();
            }
        }
        Ghost=Actor;
    }
    if (Vehicle)
    {
        Ghost->SetActorHiddenInGame(!bSiteReady);
        if (bSiteReady) Ghost->SetActorTransform(PreviewPose);
        return;
    }
    Ghost->SetActorLocationAndRotation(Spot+FVector(0,0,LiftOf(*Entry)),FRotator(0,PlaceYaw(PC,*Entry),0));
}

void FPryorsAdminMenu::Frame(APryorsPlayerController& PC)
{
    if (bAwaiting)
    {
        // Wait for the copy, which a guest only gets from the server.
        AActor* Newest=PC.AdminPlaced.IsEmpty() ? nullptr : PC.AdminPlaced.Last().Actor.Get();
        if (IsValid(Newest) && Awaiting.Get()!=Newest)
        {
            Selected=Grabbed=Newest;
            bAwaiting=false;
        }
    }
    if (AActor* Actor=Grabbed.Get())
    {
        Spot=AimSpot(PC,Cast<APryorsCar>(Actor) || Cast<APryorsHelicopter>(Actor) ? 600 : 350,Actor);
        const double Now=FPlatformTime::Seconds();
        if (Cast<APryorsCar>(Actor) || Cast<APryorsHelicopter>(Actor))
        {
            if (Now-SentMove>.1)
            {
                SentMove=Now;
                if (PC.HasAuthority()) Edit(PC,Actor,Move,Spot,GrabYaw);
                else PC.ServerAdminDrag(Actor,Spot,GrabYaw);
            }
        }
        else if (PC.HasAuthority()) Edit(PC,Actor,Move,Spot,GrabYaw);
        else
        {
            const auto* Placed=PC.AdminPlaced.FindByPredicate([&](const FPryorsAdminPlaced& Each) { return Each.Actor==Actor; });
            Actor->SetActorLocationAndRotation(Spot+FVector(0,0,Placed ? Placed->Lift : 0),FRotator(0,GrabYaw,0));
            if (Now-SentMove>.1)
            {
                SentMove=Now;
                PC.ServerAdminDrag(Actor,Spot,GrabYaw);
            }
        }
    }
    ShowGhost(PC);
    Hovered.Reset();
    if (Grabbed.IsValid() || Ghost.IsValid() || (!bOpen && !Flying(PC))) return;
    FVector Eye;
    FRotator Look;
    PC.GetPlayerViewPoint(Eye,Look);
    const FVector Ray=Look.Vector()*6000;
    double Best=UE_BIG_NUMBER;
    for (const auto& Each : PC.AdminPlaced)
    {
        if (!IsValid(Each.Actor)) continue;
        FVector Middle,Extent;
        Each.Actor->GetActorBounds(false,Middle,Extent);
        const FBox Box=FBox::BuildAABB(Middle,Extent+FVector(4));
        const double Distance=FVector::Dist(Eye,Middle);
        if (Distance<Best && !Box.IsInside(Eye) && FMath::LineBoxIntersection(Box,Eye,Eye+Ray,Ray))
        {
            Best=Distance;
            Hovered=Each.Actor.Get();
        }
    }
}
