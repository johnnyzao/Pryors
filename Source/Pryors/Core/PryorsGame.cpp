#include "PryorsGame.h"
#include "PryorsFightDesk.h"
#include "PryorsArena.h"
#include "PryorsProgress.h"
#include "Heists/PryorsCaseWatch.h"
#include "PryorsMaps.h"
#include "Identity/PryorsPlayerName.h"
#if !UE_BUILD_SHIPPING
#include "PryorsDownTest.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "UnrealClient.h"
#endif
#include "PryorsGuildTicket.h"
#include "PryorsChatComponent.h"
#include "PryorsGuild.h"
#include "PryorsGuildEmblem.h"
#include "PryorsDownRules.h"
#include "PryorsAlpha.h"
#include "PryorsCombatKits.h"
#include "PryorsHomeMode.h"
#include "PlacesPhone.h"
#include "PryorsHomeAudio.h"
#include "PryorsLobbyMode.h"
#include "PryorsCity.h"
#include "PryorsBay.h"
#include "PryorsRiver.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "PryorsBayTest.h"
#include "PryorsPort.h"
#include "PryorsBlock.h"
#include "PryorsBlockScene.h"
#include "PryorsConnection.h"
#include "../Commerce/PryorsPryorsBundle.h"
#include "PryorsCar.h"
#include "PryorsHelicopter.h"
#include "PryorsSfx.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PryorsShapes.h"
#include "UObject/ConstructorHelpers.h"
#include "Components/CapsuleComponent.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/GameViewportClient.h"
#include "InputKeyEventArgs.h"
#include "Engine/TargetPoint.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#if !UE_BUILD_SHIPPING
#include "PryorsKeys.h"
#include "Heists/PortoGuards.h"
#include "Heists/PortoLocal.h"
#endif

namespace
{
    void FinishShape(UStaticMeshComponent* Shape, const TCHAR* Name)
    {
        Shape->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
        const FString Path = FString::Printf(TEXT("/Game/Pryors/Art/Palette/M_%s.M_%s"),Name,Name);
        if (UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, *Path))
            Shape->SetMaterial(0,Material);
    }

    int32 RunnerId(const APawn* Runner)
    {
        if (const auto* Bot=Cast<APryorsCharacter>(Runner); Bot && Bot->IsBot()) return 10000+Bot->BotNumber;
        const auto* PS = Runner ? Runner->GetPlayerState() : nullptr;
        return PS ? PS->GetPlayerId() : -1;
    }
}

void APryorsPlayerState::AddCivilianKill(bool bNpc)
{
    if (!HasAuthority() || Profile!=PryorsCity::Thief || IsMostWanted()) return;
    WantedPoints=FMath::Min<int32>(MostWantedThreshold,WantedPoints+(bNpc ? 4 : 1));
    if (IsMostWanted()) UpdateWantedLocation();
    ForceNetUpdate();
}

void APryorsPlayerState::ClearWanted()
{
    if (!HasAuthority()) return;
    if (Profile==PryorsCity::Thief)
        if (const auto* GS=GetWorld()->GetGameState<APryorsGameState>(); GS && GS->bCity && !GS->Block)
        {
            if (auto* GM=GetWorld()->GetAuthGameMode<APryorsGameMode>()) GM->Patrol.CloseSuspect(*GM,GetPlayerId());
            for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
                It->Dispatch.CloseSuspect(**It,GS->GetServerWorldTimeSeconds(),GetPlayerId());
        }
    if (!IsWanted()) return;
    WantedPoints=0;
    WantedLocation=FVector_NetQuantize(0,0,0);
    NextWantedUpdate=0;
    ForceNetUpdate();
}

void APryorsPlayerState::UpdateWantedLocation()
{
    if (!HasAuthority() || !IsMostWanted()) return;
    const double Now=GetWorld()->GetTimeSeconds();
    if (Now<NextWantedUpdate) return;
    NextWantedUpdate=Now+.25;
    if (const auto* Runner=Cast<APryorsCharacter>(GetPawn()); Runner && !Runner->Out())
    {
        const FVector At=Runner->GetActorLocation();
        if (!WantedLocation.Equals(At,1.))
        {
            WantedLocation=FVector_NetQuantize(At);
            ForceNetUpdate();
        }
    }
}

void APryorsPlayerState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsPlayerState,Profile);
    DOREPLIFETIME(APryorsPlayerState,bOnDuty);
    DOREPLIFETIME(APryorsPlayerState,MarketPack);
    DOREPLIFETIME(APryorsPlayerState,Street);
    DOREPLIFETIME(APryorsPlayerState,bZingut);
    DOREPLIFETIME(APryorsPlayerState,bGetaway);
    DOREPLIFETIME(APryorsPlayerState,WantedPoints);
    DOREPLIFETIME(APryorsPlayerState,WantedLocation);
    DOREPLIFETIME(APryorsPlayerState,bEast);
    DOREPLIFETIME(APryorsPlayerState,RoomTeam);
    DOREPLIFETIME(APryorsPlayerState,Squad);
    DOREPLIFETIME(APryorsPlayerState,SquadInviteFrom);
    DOREPLIFETIME(APryorsPlayerState,Knockouts);
    DOREPLIFETIME(APryorsPlayerState,ArenaKills);
    DOREPLIFETIME(APryorsPlayerState,ArenaDeaths);
    DOREPLIFETIME(APryorsPlayerState,ArenaDeposited);
    DOREPLIFETIME(APryorsPlayerState,bReturning);
    DOREPLIFETIME(APryorsPlayerState,SocialPlayerId);
    DOREPLIFETIME(APryorsPlayerState,SocialName);
    DOREPLIFETIME_CONDITION(APryorsPlayerState,SocialChallenge,COND_OwnerOnly);
    DOREPLIFETIME(APryorsPlayerState,GuildTag);
    DOREPLIFETIME(APryorsPlayerState,GuildLook);
    DOREPLIFETIME(APryorsPlayerState,Burned);
}

void APryorsGameState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsGameState,bCity);
    DOREPLIFETIME(APryorsGameState,bAlpha);
    DOREPLIFETIME(APryorsGameState,ArenaWinner);
    DOREPLIFETIME(APryorsGameState,ArenaWinningCash);
    DOREPLIFETIME(APryorsGameState,bPeaceful);
    DOREPLIFETIME(APryorsGameState,bLobby);
    DOREPLIFETIME(APryorsGameState,bSealBroken);
    DOREPLIFETIME(APryorsGameState,Carrier);
    DOREPLIFETIME(APryorsGameState,Revision);
    DOREPLIFETIME(APryorsGameState,Courier);
    DOREPLIFETIME(APryorsGameState,Cargo);
    DOREPLIFETIME(APryorsGameState,bLocked);
    DOREPLIFETIME(APryorsGameState,bFlying);
    DOREPLIFETIME(APryorsGameState,BagYaw);
    DOREPLIFETIME(APryorsGameState,BotCount);
    DOREPLIFETIME(APryorsGameState,Beacon);
    DOREPLIFETIME(APryorsGameState,BeaconTime);
    DOREPLIFETIME(APryorsGameState,Bag);
    DOREPLIFETIME(APryorsGameState,Pier);
    DOREPLIFETIME(APryorsGameState,StartSeconds);
    DOREPLIFETIME(APryorsGameState,HoldStart);
    DOREPLIFETIME(APryorsGameState,Folders);
}

int32 APryorsGameState::Elapsed() const
{
    return StartSeconds < 0 ? 0 :
        static_cast<int32>((GetServerWorldTimeSeconds()-StartSeconds)*1000.0);
}

UStaticMeshComponent* PryorsShapes::BagModel(AActor* Owner,FVector Bag)
{
    auto* CaseVisual = NewObject<UStaticMeshComponent>(Owner);
    CaseVisual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Tide/SM_TideBag.SM_TideBag")))
    {
        CaseVisual->SetStaticMesh(Mesh);
        CaseVisual->SetWorldLocation(Bag);
        CaseVisual->RegisterComponent();
        return CaseVisual;
    }
    FinishShape(CaseVisual,TEXT("bag"));
    CaseVisual->SetWorldScale3D(FVector(.32,.68,.46));
    CaseVisual->SetWorldLocation(Bag);
    CaseVisual->RegisterComponent();
    PryorsShapes::Detail(CaseVisual,FVector(0,0,26),FVector(8,24,7),TEXT("slate"));
    for (int32 Side : {-1,1})
        PryorsShapes::Detail(CaseVisual,FVector(0,Side*22,0),FVector(34,5,47),TEXT("slate"));
    return CaseVisual;
}

UStaticMeshComponent* PryorsShapes::SafeModel(AActor* Owner,FVector Position)
{
    auto* Safe=NewObject<UStaticMeshComponent>(Owner);
    Safe->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    FinishShape(Safe,TEXT("steel"));
    if (auto* Rounded=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Clay/SM_Bevel.SM_Bevel")))
        Safe->SetStaticMesh(Rounded);
    Safe->SetWorldScale3D(FVector(.88,1.35,1.26));
    Safe->SetWorldLocation(Position);
    Safe->RegisterComponent();
    PryorsShapes::Detail(Safe,FVector(-45,0,0),FVector(5,119,108),TEXT("rubber"));
    PryorsShapes::Detail(Safe,FVector(-49,0,0),FVector(4,105,95),TEXT("slate"));
    PryorsShapes::Detail(Safe,FVector(-53,0,29),FVector(5,91,5),TEXT("bag"));
    PryorsShapes::Detail(Safe,FVector(-54,23,-7),FVector(7,28,33),TEXT("steel"));
    for (int32 I=0;I<3;++I)
    {
        PryorsShapes::Detail(Safe,FVector(-59,23,-15+I*8),FVector(3,18,3),TEXT("cyan"));
        PryorsShapes::Detail(Safe,FVector(-48,-54,-35+I*35),FVector(11,14,15),TEXT("paving"));
    }
    PryorsShapes::Detail(Safe,FVector(-59,-18,-8),FVector(10,9,38),TEXT("foam"));
    return Safe;
}

bool APryorsGameState::Peaceful(const UWorld* World)
{
    const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr;
    return State && State->bPeaceful;
}

void APryorsGameState::BeginPlay()
{
    Super::BeginPlay();
    if (GetWorld()->GetAuthGameMode<APryorsLobbyMode>()) return;
    if (GetWorld()->GetAuthGameMode<APryorsHomeMode>())
    {
        // Only the tracers and marks of the shots of a trial raid.
        SetActorHiddenInGame(false);
        if (FApp::CanEverRender()) PrepareEffects();
        return;
    }
    if (!HasAuthority() && (PryorsArena::Active(GetWorld()) || GetWorld()->GetMapName().EndsWith(TEXT("TestZone"))))
    {
        Block=MakeShared<FPryorsBlock>();
        Block->Shop.bLab=true;
    }
    if (PryorsArena::Active(GetWorld()))
    {
        PryorsFFAScene::Build(GetWorld());
        FTimerHandle GateTimer;
        GetWorldTimerManager().SetTimer(GateTimer,FTimerDelegate::CreateWeakLambda(this,[this]
        {
            PryorsFFAScene::Tick(GetWorld());
        }),.05f,true);
        if (HasAuthority()) PryorsArena::StartRefills(*GetWorld());
    }
    else if (Block) PryorsBlockScene::Build(GetWorld(),FPryorsBlock::Origin,Block->Shop.bLab);
    else if (bCity)
    {
        PryorsPort::Build(GetWorld());
        // The original district's painted horizon overlaps the playable Porto bank.
        // Leave the actual Foz scenery and all collidable geometry intact.
        for (TActorIterator<APryorsScenery> It(GetWorld());It;++It)
        {
            if (!It->ActorHasTag("PryorsGenerated") || It->ActorHasTag("FozWorld") || It->GetActorEnableCollision()) continue;
            auto* Instances=It->Pieces.Get();
            TArray<int32> Backdrop;
            for (int32 I=Instances->GetInstanceCount()-1;I>=0;--I)
            {
                FTransform T;
                if (Instances->GetInstanceTransform(I,T,true) && T.GetLocation().Y>19000.) Backdrop.Add(I);
            }
            if (!Backdrop.IsEmpty()) Instances->RemoveInstances(Backdrop,true);
        }
    }
    if (GetNetMode()==NM_DedicatedServer) return;
    if (bLobby) PlacesPhone::Lobby(*this);
    else FPryorsHomeAudio::StartCity(*this);
    SetActorHiddenInGame(false);
    SetNetUpdateFrequency(50);
    if (FApp::CanEverRender()) PrepareEffects();
    if (Block && Block->Shop.bLab) return;
    CaseVisual=PryorsShapes::BagModel(this,Bag);
    auto* Safe=PryorsShapes::SafeModel(this,Block ? FPryorsBlock::Vault : PryorsMaps::Vault(GetWorld()));
    UStaticMeshComponent* Seal=nullptr;
    if (bCity)
    {
        Seal=PryorsShapes::Detail(Safe,{-67,0,0},{9,147,21},TEXT("coral"));
        PryorsShapes::Detail(Seal,{-6,0,0},{5,25,26},TEXT("bag"));
        const auto Station=[this](FVector At,const TCHAR* Color)
        {
            auto* Box=NewObject<UStaticMeshComponent>(this);
            FinishShape(Box,Color);
            Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Box->SetWorldLocation(At-FVector(0,0,42));
            Box->SetWorldScale3D(FVector(.66,.93,1.04));
            Box->RegisterComponent();
            PryorsShapes::Detail(Box,{0,0,53},{70,96,7},TEXT("slate"));
            PryorsShapes::Detail(Box,{0,0,60},{27,43,6},TEXT("foam"));
            PryorsShapes::Detail(Box,{0,0,64},{26,9,3},Color);
        };
        if (Block) Station(FPryorsBlock::Card,TEXT("bag"));
        Station(Block ? FPryorsBlock::Dispatch : PryorsMaps::Dispatch(GetWorld()),TEXT("mint"));
        if (Block) Station(FPryorsBlock::Depot,TEXT("mint"));
        else for (int32 I=0;I<PryorsMaps::Counters(GetWorld());++I)
            Station(PryorsMaps::Quay(GetWorld(),I).TransformPosition(PryorsCity::Depot),TEXT("mint"));
    }
    if (bCity && !Block)
    {
        Safe->SetVisibility(false,true);
        CaseVisual->SetVisibility(false,true);
        return;
    }
    GetWorldTimerManager().SetTimer(VisualTimer, FTimerDelegate::CreateWeakLambda(this,[this,Safe,Seal](){
        FVector Location=Bag;
        bool bShow=true;
        if (Courier)
        {
            Location=Courier->GetActorLocation()+Courier->GetActorRightVector()*50
                +Courier->GetActorForwardVector()*25-FVector(0,0,27);
            bShow=Courier->IsBot() || !Courier->IsLocallyControlled();
        }
        else if (Cargo) Location=Cargo->Boot();
        if (Safe->IsVisible()!=(bLocked)) Safe->SetVisibility(bLocked,true);
        if (Seal && Seal->IsVisible()!=(bLocked && !bSealBroken)) Seal->SetVisibility(bLocked && !bSealBroken,true);
        const bool Visible=bShow && !Cargo && !bLocked;
        if (CaseVisual->IsVisible()!=Visible) CaseVisual->SetVisibility(Visible,true);
        if (!Visible) return;
        CaseVisual->SetWorldLocationAndRotation(Location,FRotator(0,BagYaw,0));
    }),.016f,true);
}

APryorsGameMode::APryorsGameMode()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup=TG_PostUpdateWork; // Controllers, then cars, then swept bag.
    DefaultPawnClass = APryorsCharacter::StaticClass();
    PlayerControllerClass = APryorsPlayerController::StaticClass();
    HUDClass = APryorsHUD::StaticClass();
    PlayerStateClass = APryorsPlayerState::StaticClass();
    GameStateClass = APryorsGameState::StaticClass();
}

void APryorsGameMode::InitGameState()
{
    Super::InitGameState();
    auto* GS=GetGameState<APryorsGameState>();
    GS->bCity=true;
    if (PryorsArena::Active(GetWorld()) || GetWorld()->GetMapName().EndsWith(TEXT("TestZone")))
    {
        GS->Block=MakeShared<FPryorsBlock>();
        GS->bAlpha=PryorsArena::Active(GetWorld()) || UGameplayStatics::HasOption(OptionsString,TEXT("Alpha"));
        // Opt into the original solo vault drill without changing the normal TestZone or Alpha.
        GS->Block->Shop.bLab=GS->bAlpha || GetNetMode()!=NM_Standalone ||
            !UGameplayStatics::HasOption(OptionsString,TEXT("VaultPractice"));
        GS->Pier=FPryorsBlock::Ferry;
        GS->Bag=CaseStart=FPryorsBlock::Vault;
    }
}

void APryorsGameMode::BeginPlay()
{
    Super::BeginPlay();
    auto* GS = GetGameState<APryorsGameState>();
    if (GS->Block)
    {
        GS->StartSeconds=GS->GetServerWorldTimeSeconds();
        if (PryorsArena::Active(GetWorld())) return;
        GS->Block->Begin(*this);
#if !UE_BUILD_SHIPPING
        int32 Delivered=FParse::Param(FCommandLine::Get(),TEXT("TestAuroch")) ? APryorsCar::AurochVariant :
            FParse::Param(FCommandLine::Get(),TEXT("TestLambo")) ? APryorsCar::LamboVariant : 0;
        FParse::Value(FCommandLine::Get(),TEXT("TestCar="),Delivered); // Any garage ID
        if (GetNetMode()==NM_Standalone && APryorsCar::IsGarageCar(Delivered))
        {
            FTimerHandle Delivery;
            GetWorldTimerManager().SetTimer(Delivery,FTimerDelegate::CreateWeakLambda(this,[this,Delivered]()
            {
                auto* PC=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController());
                if (!PC) return;
                auto& Shop=GetGameState<APryorsGameState>()->Block->Shop;
                Shop.DeliverCar(*PC,Delivered);
                if (Shop.Fleet.IsEmpty() || !Shop.Fleet.Last().IsValid() || !PC->GetPawn()) return;
                const auto* Car=Shop.Fleet.Last().Get();
                PC->GetPawn()->TeleportTo(Car->GetActorLocation()+FVector(-95,-204,30),FRotator(0,70,0));
                PC->SetControlRotation(FRotator(-12,70,0));
            }),2.f,false);
        }
        const TCHAR* Args=FCommandLine::Get();
        if (FParse::Param(Args,TEXT("PryorsWalkthrough")))
        {
            bBalcony=FParse::Param(Args,TEXT("PryorsBalcony")) || FParse::Param(Args,TEXT("PryorsPass")) ||
                FParse::Param(Args,TEXT("PryorsDuel"));
            if (FParse::Param(Args,TEXT("PryorsBalcony")))
                for (int32 Side : {-1,1})
                    if (auto* Car=GetWorld()->SpawnActor<APryorsCar>(FVector(-3500,44175+Side*450,73),FRotator::ZeroRotator))
                    {
                        Car->bEast=Side>0;
                        Car->SetGarageHome(Car->GetActorLocation());
                        Car->Park();
                    }
        }
#endif
        return;
    }
    for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
    {
        const FVector P = It->GetActorLocation();
        if (It->ActorHasTag(TEXT("CaseStart"))) CaseStart = P;
    }
    GS->Bag = CaseStart;
    GS->Pier=PryorsPort::Destination(GetWorld(),FVector::ZeroVector);
    SpawnFieldCaches();
    GS->StartSeconds=GS->GetServerWorldTimeSeconds();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_CITY active=%d"),int32(GS->bCity));
    const auto& URL=GetWorld()->URL;
    const int32 Variant=GetNetMode()==NM_Standalone && GS->bCity && URL.HasOption(TEXT("Garagem"))
        ? APryorsCar::GarageSelection(FCString::Atoi(URL.GetOption(TEXT("Garagem="),TEXT("0")))) : 0;
#if !UE_BUILD_SHIPPING
    const TCHAR* Args=FCommandLine::Get();
    if (GS->bCity) PryorsBayTest::Run(*GetWorld());
    int32 GarageTest=0;
    if (Variant && FParse::Value(Args,TEXT("PryorsGarageTest="),GarageTest))
    {
        struct FGarageRun { int32 PhotoTick=0; TWeakObjectPtr<ACameraActor> Camera; int32 Steps=0; FVector Start; bool Mounted=false; };
        const auto Run=MakeShared<FGarageRun>();
        FTimerHandle GarageTestTimer;
        GetWorldTimerManager().SetTimer(GarageTestTimer,FTimerDelegate::CreateWeakLambda(this,[this,Run,GarageTest]()
        {
            auto* PC=GetWorld()->GetFirstPlayerController();
            auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (Player && !Run->Mounted)
            {
                Player->UseCar();
                Run->Mounted=Player->Ride && Player->Ride->FleetIndex()==GarageTest &&
                    FString(Player->Ride->FleetName())==APryorsCar::FleetName(GarageTest);
                if (Run->Mounted)
                {
                    Run->Start=Player->Ride->GetActorLocation();
                    if (Player->Ride->IsMotorcycle() && FParse::Param(FCommandLine::Get(),TEXT("BikeContactTest")))
                    {
                        Run->Camera=GetWorld()->SpawnActor<ACameraActor>();
                        if (Run->Camera.IsValid())
                        {
                            Run->Camera->GetCameraComponent()->bConstrainAspectRatio=false;
                            Run->Camera->GetCameraComponent()->SetFieldOfView(46.f);
                            PC->SetViewTarget(Run->Camera.Get());
                            return;
                        }
                    }
                    PC->InputKey(FInputKeyEventArgs(GetWorld()->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        EKeys::W,IE_Pressed,1.f,false,FPlatformTime::Cycles64()));
                }
                else if (Player->Ride) Player->UseCar();
            }
            double Moved=0;
            if (Run->Mounted && Player && Player->Ride)
            {
                if (Run->Camera.IsValid() && ++Run->PhotoTick<=28)
                {
                    const auto T=Player->Ride->GetActorTransform();
                    const FVector Eye=T.TransformPosition(Run->PhotoTick<=14 ? FVector(0,395,14) : FVector(320,-270,62));
                    const FVector Target=T.TransformPosition(FVector(0,0,20));
                    Run->Camera->SetActorLocationAndRotation(Eye,(Target-Eye).Rotation());
                    if (Run->PhotoTick==12 || Run->PhotoTick==25)
                    {
                        const FString File=FString::Printf(TEXT("bike%d-%d.png"),GarageTest,Run->PhotoTick);
                        FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/TEXT("output/bike-ground")/File,false,false);
                    }
                    if (Run->PhotoTick==28)
                    {
                        PC->SetViewTarget(Player);
                        PC->InputKey(FInputKeyEventArgs(GetWorld()->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                            EKeys::W,IE_Pressed,1.f,false,FPlatformTime::Cycles64()));
                    }
                    return;
                }
                Moved=FVector::Dist2D(Run->Start,Player->Ride->GetActorLocation());
            }
            if (Moved>450 || ++Run->Steps>=70)
            {
                if (Run->Mounted && PC)
                    PC->InputKey(FInputKeyEventArgs(GetWorld()->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        EKeys::W,IE_Released,0.f,false,FPlatformTime::Cycles64()));
                UE_LOG(LogTemp,Display,TEXT("PRYORS_GARAGE_TEST %s city=%d mounted=%d moved_cm=%.0f"),
                    Moved>450 ? TEXT("PASS") : TEXT("FAIL"),GarageTest,int32(Run->Mounted),Moved);
                FPlatformMisc::RequestExit(false);
            }
        }),.10f,true,1.5f);
    }
#endif
}

namespace
{
    bool BayFloor(UWorld& World,FVector& At,const AActor* Ignore=nullptr)
    {
        FHitResult Hit;
        const FCollisionQueryParams Q(SCENE_QUERY_STAT(BayFloor),false,Ignore);
        if (!World.LineTraceSingleByChannel(Hit,At+FVector(0,0,180),At-FVector(0,0,70),ECC_WorldStatic,Q)
            || Hit.ImpactNormal.Z<.9 || FMath::Abs(Hit.ImpactPoint.Z-At.Z)>35.) return false;
        At.Z=Hit.ImpactPoint.Z;
        return true;
    }

    bool BayFree(UWorld& World,FVector& At,const APawn* Ignore=nullptr)
    {
        if (!BayFloor(World,At,Ignore)) return false;
        At.Z+=105;
        if (World.OverlapBlockingTestByChannel(At,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(44.f,99.f),
            FCollisionQueryParams(SCENE_QUERY_STAT(BaySpawn),false,Ignore))) return false;
        const auto* GM=World.GetAuthGameMode<APryorsGameMode>();
        return GM && GM->IsBayClear(At,Ignore);
    }

    TArray<int32> BayOrder(const UWorld* World,int32 Preferred=INDEX_NONE)
    {
        TArray<int32> Order;
        for (int32 I=0;I<PryorsMaps::Entries(World).Entries.Num();++I) Order.Add(I);
        for (int32 I=Order.Num()-1;I>0;--I) Order.Swap(I,FMath::RandHelper(I+1));
#if !UE_BUILD_SHIPPING
        int32 Id=0;
        if (Preferred==INDEX_NONE && FParse::Value(FCommandLine::Get(),TEXT("BayEntry="),Id)
            && Id>0)
            for (int32 I=0;I<PryorsMaps::Entries(World).Entries.Num();++I)
                if (PryorsMaps::Entries(World).Ids[I]==Id) { Preferred=I; break; }
#endif
        if (Preferred!=INDEX_NONE) Order.Swap(0,Order.IndexOfByKey(Preferred));
        return Order;
    }
}

void APryorsGameMode::NoteBayConflict(FVector From,FVector To)
{
    const auto* GS=GetGameState<APryorsGameState>();
    if (!GS || !GS->bCity || GS->Block) return;
    From.Z=To.Z=0.;
    for (int32 Id=0;Id<PryorsMaps::Entries(GetWorld()).Entries.Num();++Id)
    {
        FVector Point=PryorsMaps::Entries(GetWorld()).Entries[Id].Floor();
        Point.Z=0.;
        if (FVector::DistSquared2D(Point,FMath::ClosestPointOnSegment(Point,From,To))<=FMath::Square(PryorsBay::ConflictRadius+650.))
            BayQuietUntil.Add(Id,GetWorld()->GetTimeSeconds()+PryorsBay::QuietSeconds);
    }
}

bool APryorsGameMode::IsBayClear(FVector At,const APawn* Ignore) const
{
    const auto& Map=PryorsMaps::Entries(GetWorld());
    const int32 Id=Map.Nearest(At);
    if (BayQuietUntil.FindRef(Id)>GetWorld()->GetTimeSeconds()) return false;
    for (const auto& Entry:Map.LootSites)
        if (FVector::DistSquared2D(Entry.Loot(),At)<FMath::Square(7500.)) return false;
    const auto Scenery=FCollisionObjectQueryParams(ECC_WorldStatic);
    FCollisionQueryParams CoverQuery(SCENE_QUERY_STAT(BayCover),false,Ignore);
    for (TActorIterator<APryorsCar> Car(GetWorld());Car;++Car) CoverQuery.AddIgnoredActor(*Car);
    for (TActorIterator<APryorsCharacter> Runner(GetWorld());Runner;++Runner) CoverQuery.AddIgnoredActor(*Runner);
    // A lateral parking bay must preserve the same cover as the centre.
    if (!GetWorld()->LineTraceTestByObjectType(At+FVector(0,0,60),
            Map.Entries[Id].Loot()+FVector(0,0,145),Scenery,CoverQuery)) return false;
    for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
    {
        if (*It==Ignore || It->Out()) continue;
        const FVector Other=It->Ride ? It->Ride->GetActorLocation() : It->GetActorLocation();
        const double Distance2=FVector::DistSquared2D(Other,At);
        if (Distance2<FMath::Square(PryorsBay::Separation)) return false;
        if (Distance2>FMath::Square(PryorsBay::VisibleRange)) continue;
        // Only permanent cover counts. Another pawn or a parked car can move.
        if (!GetWorld()->LineTraceTestByObjectType(At+FVector(0,0,60),Other+FVector(0,0,65),Scenery,CoverQuery)) return false;
    }
    return true;
}

bool APryorsGameMode::AssignGarageVehicle(APryorsPlayerController& PC,int32 Variant,bool bEast,int32 Coat,int32 Skin)
{
    Skin=PryorsSC::WearableSkin(Skin,Variant,PC.IsLocalController());
    const FVector Extent=APryorsCar::FleetExtent(Variant);
    auto* Previous=PC.GarageVehicle.Get();
    FCollisionQueryParams Query(SCENE_QUERY_STAT(GarageParking),false,Previous);
    auto* World=GetWorld();
    const APawn* Pawn=PC.GetPawn();
    const auto Order=BayOrder(World,Pawn ? PryorsMaps::Entries(World).Nearest(Pawn->GetActorLocation()) : INDEX_NONE);
    for (double Lane : {0.,-650.,650.})
        for (int32 Id:Order)
        {
            const auto& Entry=PryorsMaps::Entries(GetWorld()).Entries[Id];
            const bool River=PryorsMaps::IsTwin(World);
            const auto Heading=FRotator(0,Entry.Yaw,0);
            FVector Spot=River ? PryorsRiver::Slots[Id][Lane==0 ? 1 : Lane<0 ? 0 : 2].Point() : Entry.Floor()+FVector(Lane,285,0);
            FVector Foot=Spot-(River ? Heading.RotateVector(FVector(0,285,0)) : FVector(0,285,0));
            if (!BayFree(*World,Foot,Pawn) || !BayFloor(*World,Spot)) continue;
            Spot.Z+=73.;
            bool Reserved=false;
            for (TActorIterator<APryorsCar> It(World);It;++It)
            {
                if (*It==Previous) continue;
                const auto Delta=It->Home()-Spot;
                const FVector Width=It->CollisionExtent();
                if (FMath::Abs(Delta.X)<Extent.X+Width.X+55. &&
                    FMath::Abs(Delta.Y)<Extent.Y+Width.Y+40.)
                {
                    Reserved=true;
                    break;
                }
            }
            if (Reserved || APryorsCar::IsParkingBlocked(*World,Variant,Spot,Query)) continue;

            FActorSpawnParameters Spawn;
            Spawn.Owner=&PC;
            Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            Spawn.bDeferConstruction=true;
            auto* Car=World->SpawnActor<APryorsCar>(Spot,FRotator::ZeroRotator,Spawn);
            if (!Car) return false;
            Car->SetSkin(APryorsCar::FitSkin(Skin,Variant));
            Car->FinishSpawning(FTransform(Spot));
            Car->bEast=bEast;
            Car->SetGarageHome(Spot);
            if (!Car->SelectFleetCar(Variant)) { Car->Destroy(); return false; }
            Car->SetSkin(APryorsCar::FitSkin(Skin,Variant)); // before that, only the starting model could take one
            Car->SetCoat(Coat);
            if (Previous && !Previous->RetireDelivery(Car)) { Car->Destroy(); return false; }
            Car->Park();
            if (River) Car->SetActorRotation(Heading);
            PC.GarageVehicle=Car;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_GARAGE network=%d car=%s east=%d bay=%s"),
                Variant,Car->FleetName(),int32(bEast),*Spot.ToString());
            return true;
        }
    return false;
}

FString APryorsGameMode::InitNewPlayer(APlayerController* PC,const FUniqueNetIdRepl& UniqueId,const FString& Options,const FString& Portal)
{
    // PreLogin is not a reservation. Claim on the game thread before Super selects a start.
    auto* PS=PC->GetPlayerState<APryorsPlayerState>();
    const auto* GS=GetGameState<APryorsGameState>();
    PryorsGuildTicket::FSquad TicketSquad;
    if (!PS || !GS || UGameplayStatics::GetIntOption(Options,TEXT("SpectatorOnly"),0))
        return TEXT("This match only accepts players.");
    if (UGameplayStatics::HasOption(Options,TEXT("FFARoom")) && !PryorsArena::Active(GetWorld()))
        return TEXT("No FFA room at this address.");
    if (UGameplayStatics::HasOption(Options,TEXT("Alpha")) && (!GS->bAlpha || PryorsArena::Active(GetWorld())))
        return PryorsAlpha::WrongRoom;
    if (PryorsArena::Active(GetWorld()))
    {
        if (GetNumPlayers()>=12) return TEXT("Arena full");
        PryorsAlpha::JoinTeam(*GetWorld(),*PS,PryorsAlpha::SoloChoice);
        PS->Profile=PryorsCity::Thief;
    }
    else if (GS->bAlpha)
    {
        // Resolve before Super selects a start. Never inherit the host's options for remote players.
        const FString& Travel=PC->IsLocalController() ? OptionsString : Options;
        // Alone until the player picks a team from the list.
        PryorsAlpha::JoinTeam(*GetWorld(),*PS,PryorsAlpha::SoloChoice);
        const FString Kit=UGameplayStatics::ParseOption(Travel,TEXT("TestKit"));
        if (auto* Tester=Cast<APryorsPlayerController>(PC))
        {
            Tester->bArrivalChoice=!FApp::IsUnattended() || FParse::Param(FCommandLine::Get(),TEXT("TestRoomTeams"));
            for (int32 I=0;I<PryorsCombatKits::Count;++I)
                if (Kit==FString::FromInt(I)) Tester->RoomKit=I;
        }
    }
    else if (GS->bCity)
    {
        const int32 Job=UGameplayStatics::GetIntOption(Options,TEXT("Profile"),0);
        if (Job<0 || Job>PryorsCity::Civil) return TEXT("Invalid role.");
        PS->Profile=uint8(Job);
        PS->bEast=Job==PryorsCity::Police;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_CITY profile=%d"),Job);
        // Guild squad ticket: checked offline before anything is reserved for this player.
        if (const FString Ticket=UGameplayStatics::ParseOption(Options,TEXT("Squad")); !Ticket.IsEmpty())
        {
            const FString Refusal=PryorsGuildTicket::Verify(Ticket,UGameplayStatics::ParseOption(Options,TEXT("Player")),
                Job,PryorsGuildTicket::TrustedKey(),FDateTime::UtcNow().ToUnixTimestamp(),TicketSquad);
            if (!Refusal.IsEmpty()) return Refusal;
            PS->ExpectedPlayer=UGameplayStatics::ParseOption(Options,TEXT("Player"));
            PS->PendingSquad=TicketSquad.Squad;
            PS->PendingGuild=TicketSquad.Guild;
            PS->ReservationUntil=FPlatformTime::Seconds()+45;
            PS->SquadProfile=Job;
            const int32 Room=GuildSquads.FindRef(TicketSquad.Squad);
            int32 Count=0;
            for (const APlayerState* Entry:GS->PlayerArray)
                if (const auto* Other=Cast<APryorsPlayerState>(Entry); Other && Other!=PS)
                {
                    if (Other->ExpectedPlayer==PS->ExpectedPlayer || Other->SocialPlayerId==PS->ExpectedPlayer)
                        return TEXT("This player is already connected.");
                    if ((Room && Other->Squad==Room) || Other->PendingSquad==PS->PendingSquad) ++Count;
                }
            if (Count>=PryorsDown::SquadSize) return TEXT("Your squad is full");
        }
        if (!GS->Block)
        {
            const FString Garage=UGameplayStatics::ParseOption(Options,TEXT("Garagem"));
            if (!Garage.IsEmpty())
            {
                if (Garage!=FString::FromInt(FCString::Atoi(*Garage)) || !APryorsCar::IsGarageCar(FCString::Atoi(*Garage)))
                    return TEXT("Invalid garage car.");
                auto* DriverPC=Cast<APryorsPlayerController>(PC);
                if (!DriverPC) return TEXT("Invalid garage car.");
                const int32 Model=FCString::Atoi(*Garage);
                const int32 Paint=FCString::Atoi(*UGameplayStatics::ParseOption(Options,TEXT("Coat")));
                const int32 Drawing=FCString::Atoi(*UGameplayStatics::ParseOption(Options,TEXT("Skin")));
                if (GetNetMode()!=NM_Standalone)
                {
                    // A returning owner must be identified before any new vehicle is created.
                    DriverPC->PendingGarageModel=Model;
                    DriverPC->PendingGarageCoat=Paint;
                    DriverPC->PendingGarageSkin=Drawing;
                    if (!ChoosePlayerStart_Implementation(PC))
                        return TEXT("All entries to the city are occupied or contested. Try again in a moment.");
                }
                else if (!AssignGarageVehicle(*DriverPC,Model,PS->bEast,Paint,Drawing))
                    return TEXT("No safe entry for you and your car. Try again in a moment.");
                DriverPC->bPendingTravelDrive=UGameplayStatics::HasOption(Options,TEXT("DriveCar"));
            }
            else if (!ChoosePlayerStart_Implementation(PC))
                return TEXT("All entries to the city are occupied or contested. Try again in a moment.");
        }
    }
    const FString Error=Super::InitNewPlayer(PC,UniqueId,Options,FString());
    if (!Error.IsEmpty())
    {
        if (auto* DriverPC=Cast<APryorsPlayerController>(PC); DriverPC && DriverPC->GarageVehicle.IsValid())
            DriverPC->GarageVehicle->ReleaseGarageOwner();
        return Error;
    }
    // 3 to 14 characters, or a unique PlayerNNNN: nobody joins without a name.
    // The host and solo player also get the name signed at the opening when the map opened without one.
    FString Wanted=UGameplayStatics::ParseOption(Options,TEXT("PryorsName"));
    if (Wanted.IsEmpty() && PC->IsLocalController())
        if (const auto* Guild=GetGameInstance() ? GetGameInstance()->GetSubsystem<UPryorsGuild>() : nullptr) Wanted=Guild->TravelName();
    ChangeName(PC,PryorsPlayerName::Clean(Wanted,PS->GetPlayerId()),false);
    PS->SocialChallenge=FGuid::NewGuid().ToString(EGuidFormats::Digits);
    PS->ChallengeAt=FPlatformTime::Seconds();
    // Credentials expire independently of gameplay. Leaving a social guild must not break a rescue.
    FTimerHandle SocialLease;
    GetWorldTimerManager().SetTimer(SocialLease,FTimerDelegate::CreateWeakLambda(PS,[PS]()
    {
        const double Now=FPlatformTime::Seconds();
        auto* Mode=PS->GetWorld()->GetAuthGameMode<APryorsGameMode>();
        if (Mode && PS->Squad && PS->SquadProfile!=INDEX_NONE && PS->Profile!=PS->SquadProfile)
            Mode->LeaveSquad(PS);
        if (!PS->PendingSquad.IsEmpty() && Now>=PS->ReservationUntil)
        {
            PS->PendingSquad.Reset(); PS->PendingGuild.Reset(); PS->ExpectedPlayer.Reset();
            if (auto* Player=Cast<APryorsPlayerController>(PS->GetOwner()))
                Player->CityNotice(TEXT("Squad verification timed out. You are playing solo."));
        }
        if (PS->SocialPlayerId.IsEmpty() || Now<PS->ProofUntil) return;
        PS->SocialPlayerId.Reset(); PS->SocialName.Reset(); PS->GuildTag.Reset(); PS->GuildLook=-1;
        if (AActor* Controller=PS->GetOwner())
            if (auto* Chat=Controller->FindComponentByClass<UPryorsChatComponent>()) Chat->SetVerifiedGuild(FString());
        PS->ForceNetUpdate();
    }),2.f,true);
    PS->ForceNetUpdate();
    return FString();
}

void APryorsGameMode::ChangeName(AController* Controller,const FString& NewName,bool bNameChange)
{
    const auto* PS=Controller ? Controller->GetPlayerState<APlayerState>() : nullptr;
    Super::ChangeName(Controller,PryorsPlayerName::Clean(NewName,PS ? PS->GetPlayerId() : 0),bNameChange);
}

void APryorsGameMode::JoinGuildSquad(APryorsPlayerState& PS,const FString& GuildSquad,const FString& Tag,const FString& Emblem)
{
    // The nametag shows what the service signed, not what the client claims.
    PryorsGuildEmblem::FDesign Design;
    if (PryorsGuildEmblem::ValidTag(Tag) && PryorsGuildEmblem::Decode(Emblem,Design))
    {
        PS.GuildTag=Tag;
        PS.GuildLook=int32(PryorsGuildEmblem::PackLook(Design));
        PS.bGuildSigned=true;
    }
    // The service id maps to one room squad id; the room still enforces three per squad.
    int32& Squad=GuildSquads.FindOrAdd(GuildSquad);
    if (!Squad) Squad=NextSquad++;
    int32 Members=0;
    for (const APlayerState* Other : GetGameState<APryorsGameState>()->PlayerArray)
        if (const auto* Mine=Cast<APryorsPlayerState>(Other); Mine && Mine!=&PS && Mine->Squad==Squad) ++Members;
    if (Members>=PryorsDown::SquadSize) return;
    PS.Squad=Squad;
    PS.SquadProfile=PS.Profile;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_SQUAD guild=%s room=%d members=%d"),*GuildSquad,Squad,Members+1);
}

AActor* APryorsGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
    auto* PS = Player ? Player->GetPlayerState<APryorsPlayerState>() : nullptr;
    if (!PS) return Super::ChoosePlayerStart_Implementation(Player);
    if (const auto* GS=GetGameState<APryorsGameState>(); GS && GS->bCity && !GS->Block)
    {
        const auto* PC=Cast<APryorsPlayerController>(Player);
        const auto* Car=PC ? PC->GarageVehicle.Get() : nullptr;
        const int32 Preferred=Car && !Player->GetPawn() ? PryorsMaps::Entries(GetWorld()).Nearest(Car->Home()) : INDEX_NONE;
        const auto Order=BayOrder(GetWorld(),Preferred);
#if !UE_BUILD_SHIPPING
        if (!Car && GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("FleetLineup")))
        {
            const FName RowTag(TEXT("BayFleetLineup"));
            for (TActorIterator<APlayerStart> It(GetWorld());It;++It)
                if (It->PlayerStartTag==RowTag) return *It;
            const auto& Models=APryorsCar::GarageCars;
            const FCollisionQueryParams Query(SCENE_QUERY_STAT(FleetLineup),false);
            for (int32 Id:Order)
            for (double Offset:{-850.,850.})
            {
                const FVector Origin=PryorsMaps::Entries(GetWorld()).Entries[Id].Floor();
                FVector Foot=Origin;
                if (!BayFree(*GetWorld(),Foot,Player->GetPawn())) continue;
                TArray<FVector> Spots;
                for (int32 Model:Models)
                {
                    FVector Spot=Origin+FVector(Offset,(Spots.Num()-(APryorsCar::GarageCount-1)*.5)*500.,0);
                    if (!BayFloor(*GetWorld(),Spot)) break;
                    Spot.Z+=73.;
                    if (APryorsCar::IsParkingBlocked(*GetWorld(),Model,Spot,Query)) break;
                    Spots.Add(Spot);
                }
                if (Spots.Num()!=APryorsCar::GarageCount) continue;
                FActorSpawnParameters Spawn;
                Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
                auto* Start=GetWorld()->SpawnActor<APlayerStart>(Foot,FRotator(0,Offset>0 ? 0. : 180.,0),Spawn);
                if (!Start) continue;
                Start->PlayerStartTag=RowTag;
                Start->SetActorEnableCollision(false);
                for (int32 I=0;I<Spots.Num();++I)
                {
                    auto* Vehicle=GetWorld()->SpawnActor<APryorsCar>(Spots[I],FRotator::ZeroRotator,Spawn);
                    if (!Vehicle) continue;
                    Vehicle->bEast=PS->bEast;
                    Vehicle->SetGarageHome(Spots[I]);
                    if (!Vehicle->SelectFleetCar(Models[I])) { Vehicle->Destroy(); continue; }
                    Vehicle->Park();
                    UE_LOG(LogTemp,Display,TEXT("FLEET_ROW %d %s %s"),Models[I],Vehicle->FleetName(),*Spots[I].ToString());
                }
                return Start;
            }
            UE_LOG(LogTemp,Warning,TEXT("FLEET_ROW no space"));
        }
#endif
        for (double Lane : {0.,-650.,650.})
            for (int32 Id:Order)
            {
                const auto& Entry=PryorsMaps::Entries(GetWorld()).Entries[Id];
                FVector P=Entry.Floor()+FVector(Lane,0,0);
                if (PryorsMaps::IsTwin(GetWorld()))
                {
                    P=PryorsRiver::Slots[Id][Lane==0 ? 1 : Lane<0 ? 0 : 2].Point();
                    if (Car && Id==Preferred && Lane==0.) P=Car->Home()-FVector(0,0,73);
                    P-=FRotator(0,Entry.Yaw,0).RotateVector(FVector(0,285,0));
                }
                else if (Car && Id==Preferred && Lane==0.) P.X=Car->Home().X;
                if (!BayFree(*GetWorld(),P,Player->GetPawn())) continue;
                const FName Tag(*FString::Printf(TEXT("Bay_%d_%d"),Id,int32(P.X)));
                for (TActorIterator<APlayerStart> It(GetWorld());It;++It)
                    if (It->PlayerStartTag==Tag) return *It;
                FActorSpawnParameters Params;
                Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
                auto* Start=GetWorld()->SpawnActor<APlayerStart>(P,FRotator(0,Entry.Yaw,0),Params);
                if (!Start) continue;
                Start->PlayerStartTag=Tag;
                Start->SetActorEnableCollision(false);
                UE_LOG(LogTemp,Display,TEXT("BAY_ENTRY id=%d location=%s"),PryorsMaps::Entries(GetWorld()).Ids[Id],*P.ToString());
                return Start;
            }
        return nullptr;
    }
    // Use the same team ring for login and respawn. Parked cars also occupy slots.
    if (PryorsAlpha::Active(GetWorld()))
    {
        const int32 Slots=PryorsArena::Active(GetWorld()) ? 12 : PryorsAlpha::EntryCount;
        const int32 First=FMath::RandHelper(Slots);
        for (int32 I=0;I<Slots;++I)
        {
            const int32 Index=(I+First)%Slots;
            const FTransform Entry=PryorsArena::Active(GetWorld()) ? PryorsArena::ShopStart(Index) : PryorsAlpha::Entry(*PS,Index);
            bool Taken=GetWorld()->OverlapBlockingTestByChannel(Entry.GetLocation(),FQuat::Identity,ECC_Pawn,
                FCollisionShape::MakeCapsule(44.f,90.f),FCollisionQueryParams(SCENE_QUERY_STAT(AlphaSpawn),false,Player->GetPawn()));
            for (TActorIterator<APryorsCharacter> It(GetWorld());It && !Taken;++It)
                Taken=*It!=Player->GetPawn() && !It->Out() &&
                    FVector::DistSquared2D(It->GetActorLocation(),Entry.GetLocation())<14400.;
            if (Taken) continue;
            const FName Tag(*FString::Printf(TEXT("Alpha_%d_%d"),PS->RoomTeam,Index));
            for (TActorIterator<APlayerStart> It(GetWorld());It;++It)
                if (It->PlayerStartTag==Tag) return *It;
            FActorSpawnParameters Params;
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            auto* Start=GetWorld()->SpawnActor<APlayerStart>(Entry.GetLocation(),Entry.Rotator(),Params);
            if (!Start) continue;
            Start->PlayerStartTag=Tag;
            Start->SetActorEnableCollision(false);
            return Start;
        }
        return nullptr;
    }
    // Non-Alpha TestZone has one entrance. Reserve a free position for each live visitor.
    if (const auto* GS=GetGameState<APryorsGameState>(); GS && GS->Block)
    {
        // Bank starts are authored in the square. Check the actual transform,
        // not the procedural TestZone fallback at the shop origin.
        if (GetWorld()->GetMapName()==TEXT("R2PortoLocalTestZone"))
        {
            for (int32 Index=0;Index<32;++Index)
            {
                const FName SlotTag(*FString::Printf(TEXT("TestZone_%d"),Index));
                for (TActorIterator<APlayerStart> Slot(GetWorld());Slot;++Slot)
                {
                    if (Slot->PlayerStartTag!=SlotTag) continue;
                    const FVector Position=Slot->GetActorLocation();
                    bool Occupied=GetWorld()->OverlapBlockingTestByChannel(Position,FQuat::Identity,ECC_Pawn,
                        FCollisionShape::MakeCapsule(42.f,92.f),FCollisionQueryParams(SCENE_QUERY_STAT(BankEntry),false,Player->GetPawn()));
                    for (TActorIterator<APryorsCharacter> Visitor(GetWorld());Visitor && !Occupied;++Visitor)
                        Occupied=*Visitor!=Player->GetPawn() && FVector::DistSquared2D(Visitor->GetActorLocation(),Position)<14400.;
                    if (!Occupied)
                    {
                        UE_LOG(LogTemp,Display,TEXT("BANK_SQUARE slot=%d %s"),Index,*Position.ToString());
                        return *Slot;
                    }
                }
            }
            return nullptr;
        }
        const FVector Origin=GS->Block->Spawn(0);
        for (int32 I=0;I<32;++I)
        {
            const FVector P=Origin+FVector(-180*(I/8),180*((I%8+1)/2)*(I%2 ? 1 : -1),0);
            bool Taken=false;
            for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It)
                if (*It!=Player->GetPawn() && !It->Out() && FVector::DistSquared2D(It->GetActorLocation(),P)<14400.)
                { Taken=true; break; }
            if (Taken) continue;
            const FName Tag(*FString::Printf(TEXT("TestZone_%d"),I));
            for (TActorIterator<APlayerStart> It(GetWorld());It;++It)
                if (It->PlayerStartTag==Tag) return *It;
            FActorSpawnParameters Params;
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            auto* Start=GetWorld()->SpawnActor<APlayerStart>(P,FRotator::ZeroRotator,Params);
            if (!Start) continue;
            Start->PlayerStartTag=Tag;
            Start->SetActorEnableCollision(false);
            return Start;
        }
    }
    return Super::ChoosePlayerStart_Implementation(Player);
}

void APryorsGameMode::Publish()
{
    auto* GS = GetGameState<APryorsGameState>();
    GS->Carrier = Rules.Owner;
    GS->Courier=Holder.Get();
    GS->Revision = Rules.Revision;
    GS->HoldStart = Rules.Started;
    GS->ForceNetUpdate();
}

void APryorsGameMode::DropCase(bool bRecover)
{
    if (!Rules.Drop(Rules.Owner)) return;
    auto* GS = GetGameState<APryorsGameState>();
    GS->Bag = CaseStart;
    if (Holder.IsValid() && !bRecover)
    {
        FHitResult Floor;
        FVector From = Holder->GetActorLocation();
        FCollisionQueryParams Params(SCENE_QUERY_STAT(BagDrop),false,Holder.Get());
        const FVector Beside=From+Holder->GetActorRightVector()*92;
        if (!GetWorld()->LineTraceTestByChannel(From,Beside,ECC_Visibility,Params) &&
            GetWorld()->LineTraceSingleByChannel(Floor,Beside,Beside-FVector(0,0,158),ECC_Visibility,Params)
            && Floor.ImpactNormal.Z>.8 && Floor.ImpactPoint.Z>=-1)
            From=Beside;
        if (GetWorld()->LineTraceSingleByChannel(Floor,From,From-FVector(0,0,240),ECC_Visibility,Params)
            && Floor.ImpactNormal.Z > .8 && Floor.ImpactPoint.Z >= -1)
            GS->Bag = Floor.ImpactPoint + FVector(0,0,25);
    }
    Holder.Reset();
    Publish();
}

void APryorsGameMode::Interact(APryorsCharacter* Player,int32 ExpectedRevision,bool bDrop,AActor* Target)
{
    auto* GS = GetGameState<APryorsGameState>();
    if (!Target && !bDrop && GS->Elapsed()>=0 && SquadInteract(Player)) return;
    if (!Player || !Player->OnFootNow() || ExpectedRevision != Rules.Revision ||
        GS->Elapsed()<0) return;
    if (GS->bCity)
    {
        auto* PS=Player->GetPlayerState<APryorsPlayerState>();
        if (!PS) return;
        if (!GS->Block && TradeAction(Player,bDrop,Target)) return;
        if (Target && Target!=GS) return;
        if (!bDrop && (PS->Profile!=PryorsCity::Thief || GS->bLocked))
        {
            CityAction(Player,0);
            return;
        }
        if (PS->Profile!=PryorsCity::Thief) return;
    }
    if (bDrop)
    {
        if (Holder.Get() == Player) DropCase(false);
        return;
    }
    if (Holder.Get()==Player)
    {
        if (auto* Car=APryorsCar::Near(Player,true); Car && FMath::Abs(Car->Speed)<60) Store(Car);
        return;
    }
    if (Rules.Owner>=0) return;
    if (GS->Cargo)
    {
        if (APryorsCar::Near(Player,true)!=GS->Cargo || FMath::Abs(GS->Cargo->Speed)>=60 ||
            !GS->Cargo->AllowsStorage(*Player)) return;
    }
    // The crosshair choice comes from the field inventory. Without it, the use key still picks up by reach.
    else if (const auto* Tester=Cast<APryorsPlayerController>(Player->GetController());
        (GS->bCity && (!GS->Block || GS->Block->Shop.bLab) && Tester && Tester->FieldReady() && Target!=GS) ||
        FVector::DistSquared(Player->GetActorLocation(),GS->Bag)>FMath::Square(235.0)) return;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(BagPickup),false,Player);
    if (!GS->Cargo && GetWorld()->LineTraceTestByChannel(Player->GetPawnViewLocation(),GS->Bag,ECC_Visibility,Params))
        return;
    if (GS->bCity && !GS->Block)
        if (auto* PC=Cast<APryorsPlayerController>(Player->GetController()); PC && !PC->FieldFitsCase())
        {
            PC->CityNotice(TEXT("Make 2 × 2 room for the bag"),true);
            return;
        }
    if (GS->bLocked || GS->Cargo)
    {
        if (!Player->UseStart)
        {
            if (auto* User=Cast<APryorsPlayerController>(Player->GetController())) User->DropUse(*Player);
            Player->UseStart=Player->Clock();
            Player->UseLength=GS->bLocked ? 2 : 1;
            Player->UseRevision=ExpectedRevision;
        }
        return;
    }
    if (Rules.Pickup(RunnerId(Player),ExpectedRevision))
    {
        GS->bFlying=false;
        Holder = Player;
        Publish();
    }
}

void APryorsGameMode::ResetRunner(APryorsCharacter* Player,bool bNewLife)
{
    if (!Player || PryorsArena::Active(GetWorld())) return;
    if (!bNewLife && Player->Out() && !Player->IsBot() && PryorsAlpha::Equips(GetWorld()) &&
        (!FApp::IsUnattended() || FParse::Param(FCommandLine::Get(),TEXT("TestRoomTeams")) ||
            FParse::Param(FCommandLine::Get(),TEXT("CombatKitTest"))))
    {
        if (auto* PC=Cast<APryorsPlayerController>(Player->GetController()))
        {
            if (!PC->bAwaitingReturn)
            {
                PC->bAwaitingReturn=true;
                PC->ClientChooseReturn(PC->RoomKit);
            }
            return;
        }
    }
    const bool bRoomRespawn=Player->Out() && PryorsAlpha::Active(GetWorld());
    const bool bKeep=!bNewLife && !Player->Out() && (Player->HP>0 || Player->bKnocked);
    const int32 HP=Player->HP,Armor=Player->Armor,DownHP=Player->DownHP,Charge=Player->Charge,SpareCharge=Player->SpareCharge;
    const bool bKnocked=Player->bKnocked;
    if (bKeep) Player->StopRescue(false);
    const auto Begin=[&](const FVector& Where,const FRotator& Facing)
    {
        Player->StartLife(Where,Facing);
        auto* Tester=Cast<APryorsPlayerController>(Player->GetController());
        if (Tester && (!bKeep || !Tester->FieldReady())) Tester->EquipAlpha(*Player,bRoomRespawn);
        if (Tester && !bKeep) Tester->RestockFieldAmmo();
        // Moving a living runner without a new life keeps the short protection.
        if (Tester && !bKeep && PryorsAlpha::Active(GetWorld()))
            Player->ShieldUntil=Player->Clock()+PryorsAlpha::EntryProtection;
        if (!bKeep) return;
        Player->HP=HP;
        Player->Charge=Charge;
        Player->SpareCharge=SpareCharge;
        Player->Armor=Armor;
        Player->bKnocked=bKnocked;
        Player->DownHP=DownHP;
        Player->ForceNetUpdate();
    };
    if (GetGameState<APryorsGameState>()->bCity) ClearJob(Player);
    if (Player->Ride) Player->Dismount(true);
    if (Holder.Get()==Player) DropCase(true);
    if (auto* GS=GetGameState<APryorsGameState>(); GS->Block && (Player->IsBot() || GetNetMode()==NM_Standalone))
    {
        Begin(GS->Block->Spawn(Player->BotNumber),GS->Block->Shop.bLab && Player->IsBot() ? FRotator(0,180,0) : FRotator::ZeroRotator);
        if (auto* PC=Player->GetController()) PC->SetControlRotation(FRotator::ZeroRotator);
        return;
    }
    if (AController* PC = Player->GetController())
    {
        AActor* Spawn = ChoosePlayerStart(PC);
        // Waiting out of play for a free entrance would turn a living runner's move into a new life.
        if (!Spawn && bKeep && !PryorsAlpha::Active(GetWorld())) Spawn = Super::ChoosePlayerStart_Implementation(PC);
        if (Spawn)
        {
            Begin(Spawn->GetActorLocation(),Spawn->GetActorRotation());
            PC->SetControlRotation(Spawn->GetActorRotation());
            if (auto* LocalPC=Cast<APlayerController>(PC))
                LocalPC->ClientSetRotation(Spawn->GetActorRotation(),true);
        }
        else if (!bKeep && GetGameState<APryorsGameState>()->bCity)
        {
            Player->ReturnAt=Player->Clock()+1.;
            Player->ForceNetUpdate();
        }
    }
}

void APryorsGameMode::PostLogin(APlayerController* NewPlayer)
{
    Super::PostLogin(NewPlayer);
    if (auto* PC=Cast<APryorsPlayerController>(NewPlayer); PC && GetNetMode()!=NM_Standalone && !PryorsArena::Active(GetWorld()))
        PC->bAwaitingGarage=true;
}

namespace
{
    void TryDriveOnArrival(APryorsPlayerController& PC,APryorsCar& Car)
    {
        if (!PC.bPendingTravelDrive) return;
        // Restoring ownership does not transfer an occupied wheel. Consume the
        // request even before possession so a later restart cannot steal it.
        if (Car.Driver)
        {
            PC.bPendingTravelDrive=false;
            return;
        }
        auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
        if (!Runner) return;
        PC.bPendingTravelDrive=false;
        if (Runner->Ride) return;
        Car.TakeWheel(Runner);
        if (Car.Driver!=Runner) return;
        Runner->Ride=&Car;
        Runner->RideSeat=0;
        Car.UseSideDoor(0,Runner->GetActorLocation(),false);
        Car.ForceNetUpdate();
        Runner->ForceNetUpdate();
        UE_LOG(LogTemp,Display,TEXT("PRYORS_MAP arrived_driving car=%d coat=%d skin=%d"),
            Car.FleetIndex(),Car.CoatIndex(),Car.SkinIndex());
    }
}

void APryorsGameMode::RestartPlayer(AController* NewPlayer)
{
    Super::RestartPlayer(NewPlayer);
    auto* PC=Cast<APryorsPlayerController>(NewPlayer);
    if (PC && PC->GarageVehicle.IsValid()) TryDriveOnArrival(*PC,*PC->GarageVehicle.Get());
}

void APryorsGameMode::ResolveGarageVisit(APryorsPlayerController& PC)
{
    const auto* Verified=PC.GetPlayerState<APryorsPlayerState>();
    if (!PC.bAwaitingGarage || !Verified || Verified->SocialPlayerId.IsEmpty()) return;
    const FString& Account=Verified->SocialPlayerId;
    for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
        if (const auto* Other=Cast<APryorsPlayerController>(It->Get()); Other && Other!=&PC &&
            Other->GarageAccount==Account)
        {
            PC.CityNotice(TEXT("Car delivery unavailable"),true);
            return;
        }
    PC.GarageAccount=Account;
    PC.bAwaitingGarage=false;
    const int32 Model=PC.PendingGarageModel;
    PC.PendingGarageModel=INDEX_NONE;
    auto* GS=GetGameState<APryorsGameState>();
    // A TestZone guest can order before the account is verified. The old delivery then stays abandoned.
    bool bOrdered=false;
    if (GS->Block)
        for (const auto& Entry:GS->Block->Shop.Deliveries) bOrdered|=Entry.Key.IsValid() && Entry.Value.Get()==&PC;
    for (TActorIterator<APryorsCar> It(GetWorld());It;++It)
    {
        if (bOrdered && GS->Block->Shop.Fleet.Contains(*It)) continue;
        if (!It->RestoreGarageOwner(PC,Account)) continue;
        if (GS->Block && GS->Block->Shop.Fleet.Contains(*It))
            GS->Block->Shop.Deliveries.Add(*It,&PC);
        else PC.GarageVehicle=*It;
        TryDriveOnArrival(PC,**It);
        return;
    }
    const auto* PS=PC.GetPlayerState<APryorsPlayerState>();
    if (Model!=INDEX_NONE && PS && !AssignGarageVehicle(PC,Model,PS->bEast,PC.PendingGarageCoat,PC.PendingGarageSkin))
        PC.CityNotice(TEXT("No safe entry for you and your car. Try again in a moment."),true);
    if (PC.GarageVehicle.IsValid()) TryDriveOnArrival(PC,*PC.GarageVehicle.Get());
}

void APryorsGameMode::LeavePlay(AController* Exiting)
{
    if (auto* PC=Cast<APryorsPlayerController>(Exiting)) APryorsFightDesk::Depart(*PC);
    // Restore the courier before the case check and the engine's pawn destruction.
    if (auto* Aircraft=Cast<APryorsHelicopter>(Exiting->GetPawn())) Aircraft->Disembark(true);
    // Includes TestZone deliveries and borrowed vehicles parked away from the player.
    for (TActorIterator<APryorsCar> It(GetWorld());It;++It) It->PlayerLeaving(Exiting);
    if (auto* P=Cast<APryorsCharacter>(Exiting->GetPawn()); P && P->Ride) P->Dismount(true);
    if (Holder.IsValid() && Holder->GetController()==Exiting) DropCase(false);
    // Leaving the room leaves the squad.
    LeaveSquad(Exiting->GetPlayerState<APryorsPlayerState>());
}

void APryorsGameMode::Logout(AController* Exiting)
{
    if (auto* Leaving=Exiting ? Exiting->GetPlayerState<APryorsPlayerState>() : nullptr)
        Leaving->ClearWanted();
    // A file never stays behind with the rest of the loot.
    if (auto* Player=Cast<APryorsPlayerController>(Exiting))
        if (auto* Online=UPryorsProgress::Of(GetWorld())) Online->KeepFiles(*Player);
    LeavePlay(Exiting);
    if (auto* Player=Cast<APryorsPlayerController>(Exiting))
        if (auto* Online=UPryorsProgress::Of(GetWorld()))
        {
            if (auto* Dossier=UPryorsCaseWatch::Of(Player)) Dossier->Flush();
            Online->Leave(*Player);
        }
    Super::Logout(Exiting);
}

void APryorsGameMode::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
#if !UE_BUILD_SHIPPING
    if (FPryorsDownTest::Enabled()) FPryorsDownTest::Tick(*this);
    TickPortoLocal(GetWorld(),DeltaSeconds);
#endif
    auto* GS = GetGameState<APryorsGameState>();
    if (!GS || GS->StartSeconds<0) return;
    if (GS->Block)
    {
        if (PryorsArena::Active(GetWorld())) { PryorsArena::Step(*this); return; }
        GS->Block->Step(*this);
        if (GS->Block->Shop.bLab)
        {
#if !UE_BUILD_SHIPPING
            if (bBalcony) AdvanceBag(DeltaSeconds);
#endif
            return;
        }
    }
    if (GS->bCity && !GS->Block)
        for (APlayerState* Entry : GS->PlayerArray)
            if (auto* State=Cast<APryorsPlayerState>(Entry); State && State->IsMostWanted())
                State->UpdateWantedLocation();
    CityTick(DeltaSeconds);
}
