#include "PryorsShopGlass.h"
#include "PryorsCharacter.h"
#include "PryorsGlass.h"
#include "PryorsArc.h"
#include "PryorsSfx.h"
#include "PryorsPanelAudio.h"
#include "PryorsContact.h"
#include "Heists/PryorsHouse.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundAttenuation.h"
#if !UE_BUILD_SHIPPING
#include "HAL/IConsoleManager.h"
#endif

namespace
{
    struct FPaneSpec
    {
        FVector Center; // Local to shop root, cm.
        float Yaw;      // Local +X points outward from the shopfront.
        float Width;    // Along local +Y, cm.
        float Height;   // Along local +Z, cm.
        float Sill;     // Height of pane bottom above floor, cm.
    };

    const TArray<FPaneSpec>& PresetSpecs(EPryorsShopGlassPreset Preset)
    {
        // Pharmacy (SM_PharmacyHall): street is at -Y (Y = -1340 cm), outward normal is -Y (Yaw = -90).
        // Bottom rail top is at 64.3 cm, top rail bottom at 328.7 cm (height 264.4 cm, center Z 196.5 cm).
        // Three bays per side; the two wide bays are split by a 6 cm central green mullion -> 10 panes total,
        // plus the two open glass entrance door leaves at X = +-190 cm, Y = -1246 cm -> 12 panes total.
        static const TArray<FPaneSpec> PharmacyPanes=[]()
        {
            TArray<FPaneSpec> Out;
            constexpr float Y=-1340.f, Z=196.5f, H=264.4f, Sill=64.3f, Yaw=-90.f;
            for (const float S : {-1.f, 1.f})
            {
                Out.Add({FVector(S*365.f, Y, Z), Yaw, 208.f, H, Sill});
                Out.Add({FVector(S*639.f, Y, Z), Yaw, 216.f, H, Sill});
                Out.Add({FVector(S*861.f, Y, Z), Yaw, 216.f, H, Sill});
                Out.Add({FVector(S*1132.75f, Y, Z), Yaw, 203.5f, H, Sill});
                Out.Add({FVector(S*1342.25f, Y, Z), Yaw, 203.5f, H, Sill});
                // Open glass entrance door leaves (hinged at X = +-190, extending inward along Y = -1332..-1160).
                Out.Add({FVector(S*190.f, -1246.f, 143.7f), S<0.f ? 0.f : 180.f, 172.7f, 245.f, 21.2f});
            }
            return Out;
        }();
        static const TArray<FPaneSpec> ElectronicsPanes=[]()
        {
            // Electronics (SM_ElectronicsHall): Blender (x, y, z) -> Unreal (100x, -100y, 4 + 100z).
            // Storefront at Y = +1242 cm, outward normal +Y (Yaw = +90), Z = 60..310 cm (H = 250, center Z = 185, Sill = 60).
            // Plus 2 open glass sliding door leaves at Y = +1257.2 cm, X = +-274.4 cm, Z = 25.7..293.8 cm.
            TArray<FPaneSpec> Out;
            constexpr float Y=1242.f, Z=185.f, H=250.f, Sill=60.f, Yaw=90.f;
            for (const float S : {-1.f, 1.f})
            {
                Out.Add({FVector(S*288.22f, Y, Z), Yaw, 111.44f, H, Sill});
                Out.Add({FVector(S*503.22f, Y, Z), Yaw, 308.56f, H, Sill});
                Out.Add({FVector(S*867.70f, Y, Z), Yaw, 310.40f, H, Sill});
                Out.Add({FVector(S*1087.70f, Y, Z), Yaw, 119.60f, H, Sill});
                // Fixed open sliding glass door leaves on the exterior track.
                Out.Add({FVector(S*274.4f, 1257.2f, 159.75f), Yaw, 173.2f, 268.1f, 25.7f});
            }
            return Out;
        }();
        static const TArray<FPaneSpec> MarketHallPanes=[]()
        {
            // CornerMarket Hall (SM_MarketHall): local storefront is at +Y (Y = +1491.4 cm), outward normal +Y (Yaw = +90).
            TArray<FPaneSpec> Out;
            constexpr float Y=1491.4f, Z=171.f, H=204.f, Sill=69.f, Yaw=90.f;
            for (const float S : {-1.f, 1.f})
                for (const float Bay : {492.f, 1000.f, 1508.f})
                {
                    Out.Add({FVector(S*(Bay-110.f), Y, Z), Yaw, 214.f, H, Sill});
                    Out.Add({FVector(S*(Bay+110.f), Y, Z), Yaw, 214.f, H, Sill});
                }
            return Out;
        }();
        static const TArray<FPaneSpec> K1HallPanes=[]()
        {
            // Porto K1 Market (SM_K1Hall): local storefront is at +Y (Y = +871.4 cm), outward normal +Y (Yaw = +90).
            TArray<FPaneSpec> Out;
            constexpr float Y=871.4f, Z=171.f, H=204.f, Sill=69.f, Yaw=90.f;
            for (const float S : {-1.f, 1.f})
                for (const float Bay : {492.f, 1000.f})
                {
                    Out.Add({FVector(S*(Bay-110.f), Y, Z), Yaw, 214.f, H, Sill});
                    Out.Add({FVector(S*(Bay+110.f), Y, Z), Yaw, 214.f, H, Sill});
                }
            return Out;
        }();
        static const TArray<FPaneSpec> CornerMarketPanes=[]()
        {
            // TestZone small village grocer (SM_CornerMarket): local storefront at +Y (+441.4 cm), outward normal +Y (Yaw = +90).
            TArray<FPaneSpec> Out;
            constexpr float Y=441.4f, Z=147.5f, H=157.f, Sill=69.f, Yaw=90.f;
            for (const float S : {-1.f, 1.f})
            {
                Out.Add({FVector(S*237.f, Y, Z), Yaw, 176.f, H, Sill});
                Out.Add({FVector(S*418.5f, Y, Z), Yaw, 175.f, H, Sill});
            }
            return Out;
        }();
        static const TArray<FPaneSpec> PortoF2Panes=[]()
        {
            // Gaia Pharmacy (SM_PortoF2): Pharmacy hall shortened in Y (+203 cm at the storefront and door leaves).
            TArray<FPaneSpec> Out=PharmacyPanes;
            for (auto& Pane : Out) Pane.Center.Y+=203.f;
            return Out;
        }();
        static const TArray<FPaneSpec> G1Panes=[]()
        {
            // Porto Gaia G1 (SM_G1): Blender (x, y, z) -> Unreal (100x, -100y, 100z).
            // 5 shopfront panes per side at Y = -210 cm (Yaw = -90), Z = 56..260 cm (H = 204, center Z = 158, Sill = 56),
            // plus 4 entrance glass door leaves (front Y = -225, back Y = -1075, W = 152, H = 255, center Z = 131).
            TArray<FPaneSpec> Out;
            for (const float S : {-1.f, 1.f})
            {
                for (int32 I=0;I<5;++I)
                {
                    const float X=S*(290.f+134.f*I);
                    Out.Add({FVector(X, -210.f, 158.f), -90.f, 126.5f, 204.f, 56.f});
                }
                Out.Add({FVector(S*228.f, -225.f, 131.f), -90.f, 152.f, 255.f, 3.5f});
                Out.Add({FVector(S*228.f, -1075.f, 131.f), 90.f, 152.f, 255.f, 3.5f});
            }
            return Out;
        }();
        static const TArray<FPaneSpec> PurpleJewellerPanes=[]()
        {
            // TestZone Purple Jeweller (SM_PJ_Gallery): 6 front windows at Y = -1408.5 cm (Yaw = -90), Z = 82..308 cm.
            TArray<FPaneSpec> Out;
            for (const float X : {-1210.f, -780.f, -350.f, 350.f, 780.f, 1210.f})
                Out.Add({FVector(X, -1408.5f, 195.f), -90.f, 346.f, 226.f, 82.f});
            return Out;
        }();
        static const TArray<FPaneSpec> LegendaryJewellerPanes=[]()
        {
            // Legendary Jeweller (SM_LegendaryHall & SM_PortoJ1): 8 arched front windows at Y = +1246 cm (Yaw = +90), Z = 81..284 cm.
            TArray<FPaneSpec> Out;
            for (const float S : {-1.f, 1.f})
                for (const float X : {300.f, 700.f, 1100.f, 1500.f})
                    Out.Add({FVector(S*X, 1246.f, 182.5f), 90.f, 280.f, 203.f, 81.f});
            return Out;
        }();
        switch (Preset)
        {
        case EPryorsShopGlassPreset::Electronics: return ElectronicsPanes;
        case EPryorsShopGlassPreset::MarketHall: return MarketHallPanes;
        case EPryorsShopGlassPreset::K1Hall: return K1HallPanes;
        case EPryorsShopGlassPreset::CornerMarket: return CornerMarketPanes;
        case EPryorsShopGlassPreset::PortoF2: return PortoF2Panes;
        case EPryorsShopGlassPreset::G1: return G1Panes;
        case EPryorsShopGlassPreset::PurpleJeweller: return PurpleJewellerPanes;
        case EPryorsShopGlassPreset::LegendaryJeweller: return LegendaryJewellerPanes;
        default: return PharmacyPanes;
        }
    }

    const TCHAR* PresetGlassMaterial(EPryorsShopGlassPreset Preset)
    {
        switch (Preset)
        {
        case EPryorsShopGlassPreset::Pharmacy:
        case EPryorsShopGlassPreset::PortoF2:
            return TEXT("/Game/Pryors/Environments/Pharmacy/M_Pharmacy_Glass.M_Pharmacy_Glass");
        default:
            return TEXT("/Game/Pryors/Environments/Interiors/M_ShopGlass.M_ShopGlass");
        }
    }

    static constexpr float ShopGlassNear=700.f, ShopGlassReach=2600.f;
    USoundAttenuation* ShopGlassAttenuation()
    {
        static TStrongObjectPtr<USoundAttenuation> Room;
        if (!Room.IsValid())
        {
            Room.Reset(NewObject<USoundAttenuation>(GetTransientPackage(),NAME_None,RF_Transient));
            Room->Attenuation.bAttenuate=Room->Attenuation.bSpatialize=true;
            Room->Attenuation.AttenuationShapeExtents=FVector(ShopGlassNear);
            Room->Attenuation.FalloffDistance=ShopGlassReach-ShopGlassNear;
        }
        return Room.Get();
    }
}

APryorsShopGlass::APryorsShopGlass()
{
    bReplicates=true;
    bAlwaysRelevant=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("ShopGlass")));
    Tags.Add(TEXT("Glass"));
}

void APryorsShopGlass::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsShopGlass,Preset,COND_InitialOnly);
    DOREPLIFETIME_CONDITION(APryorsShopGlass,SiteId,COND_InitialOnly);
    DOREPLIFETIME(APryorsShopGlass,Broken);
}

APryorsShopGlass* APryorsShopGlass::Install(UWorld& World,EPryorsShopGlassPreset InPreset,const FTransform& ShopTransform,int32 InSiteId)
{
    if (World.GetNetMode()==NM_Client) return nullptr;
    for (TActorIterator<APryorsShopGlass> It(&World);It;++It)
        if (It->Preset==uint8(InPreset) && FVector::DistSquared(It->GetActorLocation(),ShopTransform.GetLocation())<FMath::Square(100.))
            return *It;
    auto* Actor=World.SpawnActorDeferred<APryorsShopGlass>(StaticClass(),ShopTransform,nullptr,nullptr,
        ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
    if (!Actor) return nullptr;
    Actor->Preset=uint8(InPreset);
    Actor->SiteId=InSiteId;
    Actor->FinishSpawning(ShopTransform);
    return Actor;
}

void APryorsShopGlass::BeginPlay()
{
    Super::BeginPlay();
    BuildPanes();
    ApplyBroken();
    if (HasAuthority()) SetNetDormancy(DORM_DormantAll);
}

void APryorsShopGlass::BuildPanes()
{
    if (!IntactPanes.IsEmpty()) return;
    auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    if (!Cube) return;
    const auto Kind=EPryorsShopGlassPreset(Preset);
    auto* GlassMat=LoadObject<UMaterialInterface>(nullptr,PresetGlassMaterial(Kind));
    if (!GlassMat) GlassMat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/M_ShopGlass.M_ShopGlass"));
    const auto& Specs=PresetSpecs(Kind);
    IntactPanes.Reserve(Specs.Num());
    ShardPanes.SetNum(Specs.Num());
    Applied.Init(false,Specs.Num());
    for (int32 I=0;I<Specs.Num();++I)
    {
        const auto& S=Specs[I];
        auto* Pane=NewObject<UStaticMeshComponent>(this);
        Pane->SetupAttachment(GetRootComponent());
        // 2 cm thick glass slab: thin visually, reliable for traces, melee, and pawn collision.
        Pane->SetRelativeTransform(FTransform(FRotator(0,S.Yaw,0),S.Center,FVector(0.02,S.Width/100.,S.Height/100.)));
        Pane->SetStaticMesh(Cube);
        if (GlassMat) Pane->SetMaterial(0,GlassMat);
        Pane->SetCastShadow(false);
        Pane->SetGenerateOverlapEvents(false);
        Pane->SetCanEverAffectNavigation(false);
        Pane->SetCollisionProfileName(TEXT("BlockAll"));
        Pane->SetCollisionResponseToChannel(PryorsThrown,ECR_Block);
        Pane->RegisterComponent();
        IntactPanes.Add(Pane);
    }
}

bool APryorsShopGlass::IsPaneBroken(int32 Index) const
{
    return Broken.ContainsByPredicate([Index](const FPryorsBrokenPane& Each){ return Each.Index==Index; });
}

bool APryorsShopGlass::BreakAt(const UPrimitiveComponent* Component,const FVector& WorldPoint,APryorsCharacter* Runner)
{
    if (!HasAuthority() || !Component) return false;
    const int32 Index=IntactPanes.IndexOfByPredicate([Component](const TObjectPtr<UStaticMeshComponent>& Each){ return Each.Get()==Component; });
    if (Index==INDEX_NONE) return false;
    return BreakIndex(Index,WorldPoint,Runner);
}

int32 APryorsShopGlass::BreakRadius(const FVector& WorldOrigin,double RadiusCm,APryorsCharacter* Runner)
{
    if (!HasAuthority() || RadiusCm<=0.) return 0;
    const auto& Specs=PresetSpecs(EPryorsShopGlassPreset(Preset));
    int32 Count=0;
    for (int32 I=0;I<IntactPanes.Num();++I)
    {
        if (IsPaneBroken(I) || !Specs.IsValidIndex(I)) continue;
        const auto* Pane=IntactPanes[I].Get();
        if (!Pane) continue;
        const FTransform Pose(Pane->GetComponentQuat(),Pane->GetComponentLocation());
        const FVector Local=Pose.InverseTransformPosition(WorldOrigin);
        const double HalfW=Specs[I].Width*.5, HalfH=Specs[I].Height*.5;
        const FVector Closest(0.,FMath::Clamp(Local.Y,-HalfW,HalfW),FMath::Clamp(Local.Z,-HalfH,HalfH));
        if (FVector::DistSquared(Local,Closest)>FMath::Square(RadiusCm)) continue;
        if (BreakIndex(I,Pose.TransformPosition(Closest),Runner)) ++Count;
    }
    return Count;
}

bool APryorsShopGlass::BreakIndex(int32 Index,const FVector& WorldPoint,APryorsCharacter* Runner)
{
    if (!HasAuthority() || !IntactPanes.IsValidIndex(Index) || IsPaneBroken(Index)) return false;
    const auto& Specs=PresetSpecs(EPryorsShopGlassPreset(Preset));
    if (!Specs.IsValidIndex(Index)) return false;
    const auto* Pane=IntactPanes[Index].Get();
    if (!Pane) return false;

    const FTransform Pose(Pane->GetComponentQuat(),Pane->GetComponentLocation());
    const FVector Local=Pose.InverseTransformPosition(WorldPoint);
    const double HalfW=Specs[Index].Width*.5, HalfH=Specs[Index].Height*.5;
    const FVector2f Hit2D(
        float(FMath::Clamp(Local.Y,-HalfW+6.,HalfW-6.)),
        float(FMath::Clamp(Local.Z,-HalfH+6.,HalfH-6.)));
    const auto* GS=GetWorld()->GetGameState();
    const float Now=float(GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds());

    FlushNetDormancy();
    Broken.Add({uint8(Index),Hit2D,Now});
    ApplyBroken();
    ForceNetUpdate();
    TriggerAlarm(Runner);
    return true;
}

void APryorsShopGlass::TriggerAlarm(APryorsCharacter* Runner) const
{
    if (!HasAuthority() || !Runner) return;
    APryorsHouse* Target=nullptr;
    double Best=FMath::Square(2500.);
    const FVector Here=GetActorLocation();
    for (TActorIterator<APryorsHouse> It(GetWorld());It;++It)
    {
        if (SiteId!=INDEX_NONE && It->SiteId==SiteId) { Target=*It; break; }
        const double D2=FVector::DistSquared2D(It->SitePoint,Here);
        if (D2<Best) { Best=D2; Target=*It; }
    }
    if (Target) Target->BreakWindowAlarm(*Runner);
}

void APryorsShopGlass::ResetAll()
{
    if (!HasAuthority() || Broken.IsEmpty()) return;
    FlushNetDormancy();
    Broken.Reset();
    ApplyBroken();
    ForceNetUpdate();
}

void APryorsShopGlass::OnRep_Broken()
{
    BuildPanes();
    ApplyBroken();
}

void APryorsShopGlass::ApplyBroken()
{
    const auto& Specs=PresetSpecs(EPryorsShopGlassPreset(Preset));
    const double LocalNow=GetWorld()->GetTimeSeconds();
    const auto* GS=GetWorld()->GetGameState();
    const double ServerNow=GS ? GS->GetServerWorldTimeSeconds() : LocalNow;
    const bool bRender=GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender();

    // Handle reset (e.g., site refill): restore any previously broken pane no longer in Broken.
    for (int32 I=0;I<IntactPanes.Num();++I)
    {
        if (!Applied.IsValidIndex(I) || !Applied[I] || IsPaneBroken(I)) continue;
        Applied[I]=false;
        if (auto* Pane=IntactPanes[I].Get())
        {
            Pane->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
            Pane->SetVisibility(true);
        }
        if (ShardPanes.IsValidIndex(I) && ShardPanes[I])
        {
            ShardPanes[I]->SetVisibility(false);
        }
    }

    for (const auto& Entry : Broken)
    {
        const int32 I=Entry.Index;
        if (!IntactPanes.IsValidIndex(I) || !Specs.IsValidIndex(I) || (Applied.IsValidIndex(I) && Applied[I])) continue;
        Applied[I]=true;
        auto* Intact=IntactPanes[I].Get();
        if (!Intact) continue;
        Intact->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Intact->SetVisibility(false);

        const FTransform Pose(Intact->GetComponentQuat(),Intact->GetComponentLocation());
        const FVector WorldHit=Pose.TransformPosition(FVector(0.,Entry.LocalHit.X,Entry.LocalHit.Y));
        const FVector OutNormal=Pose.GetUnitAxis(EAxis::X);
        const bool bFresh=FMath::Abs(ServerNow-double(Entry.BrokeAt))<1.5;

        if (bFresh) FPryorsArc::Emit(*this,EPryorsCue::Glass,WorldHit,ShopGlassReach);

        if (!bRender) continue;
        const auto& S=Specs[I];
        const int32 Seed=HashCombine(int32(Preset)*97+I,GetTypeHash(FIntVector(GetActorLocation())));
        if (auto* Pieces=PryorsGlass::ShatterWindow(Seed,S.Width,S.Height,S.Sill,FVector2D(Entry.LocalHit.X,Entry.LocalHit.Y)))
        {
            auto* Shards=ShardPanes[I].Get();
            if (!Shards)
            {
                Shards=NewObject<UStaticMeshComponent>(this);
                Shards->SetupAttachment(GetRootComponent());
                Shards->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Shards->SetGenerateOverlapEvents(false);
                Shards->SetCanEverAffectNavigation(false);
                Shards->SetCastShadow(false);
                Shards->SetCullDistance(4500.f);
                Shards->SetBoundsScale(3.f);
                Shards->RegisterComponent();
                ShardPanes[I]=Shards;
            }
            Shards->SetRelativeTransform(FTransform(FRotator(0,S.Yaw,0),S.Center));
            Shards->SetStaticMesh(Pieces);
            if (auto* Paint=Shards->CreateDynamicMaterialInstance(0,Pieces->GetMaterial(0)))
            {
                Paint->SetScalarParameterValue(TEXT("BrokeAt"),bFresh ? float(LocalNow) : float(LocalNow-60.));
                Paint->SetScalarParameterValue(TEXT("Crack"),0.f);
            }
            Shards->SetVisibility(true);
        }

        if (bFresh)
        {
            PryorsContact::ShatterGlass(GetWorld(),WorldHit,OutNormal,.85f);
            if (PryorsSfx::CanPlay(GetWorld()))
            {
                if (auto* Cue=UPryorsPanelAudio::GlassBreak(GetWorld(),false))
                    UGameplayStatics::PlaySoundAtLocation(this,Cue,WorldHit,FRotator::ZeroRotator,.32f,1.f,0.f,ShopGlassAttenuation());
            }
        }
    }
}

#if !UE_BUILD_SHIPPING
static FAutoConsoleCommandWithWorld ShopGlassTestCmd(TEXT("Pryors.TestShopGlass"),
    TEXT("Verify breakable shopfront glass collision, penetration, and blast shatter."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (!World) return;
        int32 Actors=0;
        for (TActorIterator<APryorsShopGlass> It(World);It;++It)
        {
            APryorsShopGlass* Target=*It;
            ++Actors;
            const int32 Total=Target->PaneCount();
            TArray<UStaticMeshComponent*> Comps;
            Target->GetComponents(Comps);
            UStaticMeshComponent* First=Comps.Num() ? Comps[0] : nullptr;
            if (!First) { UE_LOG(LogTemp,Error,TEXT("SHOP_GLASS_TEST missing pane")); continue; }
            const FVector Center=First->GetComponentLocation();
            const FVector Out=First->GetForwardVector();
            const FVector From=Center+Out*120., To=Center-Out*120.;
            FHitResult Before, After;
            const FCollisionQueryParams Query(SCENE_QUERY_STAT(ShopGlassTest),false);
            const bool bBlockedBefore=World->LineTraceSingleByChannel(Before,From,To,ECC_Visibility,Query) && Before.GetActor()==Target;
            const bool bBroke=Target->BreakAt(First,Center,nullptr);
            const bool bOpenAfter=!World->LineTraceSingleByChannel(After,From,To,ECC_Visibility,Query);
            const int32 BlastCount=Target->BreakRadius(Center+Out*40.,450.,nullptr);
            UE_LOG(LogTemp,Display,TEXT("SHOP_GLASS_TEST actor=%d panes=%d blockedBefore=%d broke=%d openAfter=%d blast=%d"),
                Actors,Total,int32(bBlockedBefore),int32(bBroke),int32(bOpenAfter),BlastCount);
        }
        if (!Actors) UE_LOG(LogTemp,Error,TEXT("SHOP_GLASS_TEST missing actor"));
    }));
#endif
