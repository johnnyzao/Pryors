#include "PryorsMuzzle.h"
#include "PryorsWeaponLevels.h"
#include "PryorsZingut.h"
#include "PryorsGetaway.h"
#include "PryorsAccessories.h"
#include "PryorsWeaponDesigns.h"
#include "Components/StaticMeshComponent.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/DynamicMeshComponent.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/GameStateBase.h"
#include "Materials/MaterialInterface.h"
#include "Containers/Ticker.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"

namespace
{
    using namespace UE::Geometry;

    constexpr int32 SmokeSlots=192,SparkSlots=32,FlashSlots=24;
    constexpr int32 SparkStart=SmokeSlots,FlashStart=SparkStart+SparkSlots,QuadSlots=FlashStart+FlashSlots;
    constexpr float MaxViewDistance=6000.f;

    enum class EShape : uint8 { Report, Needle, Ports, Afterburn };
    struct FRecipe
    {
        EShape Shape;
        int32 Puffs,MaxCinders,Flashes;
        float Life,Radius,Opacity,Forward,Side,Up,FlashLife,FlashLength,FlashWidth;
        float CinderChance,Light;
    };

    // Weapon design order. Lengths in cm, velocities in cm/s, durations in seconds.
    constexpr FRecipe Profiles[]={
        {EShape::Ports,    20,3,3,1.08f,12.f,.20f,18.f,27.f,42.f,.062f,48.f,17.f,.060f,1.f},  // MK4-A
        {EShape::Report,    8,2,1, .67f, 8.f,.13f,20.f, 6.f,35.f,.040f,23.f,10.f,.025f,.62f}, // PX9-S
        {EShape::Afterburn,28,8,3,1.42f,18.f,.23f,55.f,23.f,63.f,.083f,82.f,28.f,.225f,1.2f}, // R-880
        {EShape::Ports,    26,4,3,1.48f,15.f,.21f,27.f,48.f,47.f,.069f,62.f,19.f,.080f,1.3f}, // AWX
        {EShape::Afterburn,16,6,3, .94f,12.f,.17f,43.f,14.f,48.f,.058f,53.f,17.f,.165f,1.05f},// KA-47
        {EShape::Needle,    8,2,1, .74f, 7.f,.12f,46.f, 4.f,31.f,.038f,34.f, 7.f,.020f,.55f}, // MX7
        {EShape::Afterburn,22,6,3, .91f,16.f,.19f,53.f,21.f,58.f,.065f,69.f,25.f,.185f,1.1f}, // GR-12
        {EShape::Report,    7,2,1, .61f, 8.f,.12f,22.f, 7.f,33.f,.035f,24.f,11.f,.020f,.58f}, // VX-9
        {EShape::Report,   17,3,1,1.00f,13.f,.18f,25.f, 8.f,47.f,.048f,39.f,14.f,.050f,.92f}  // Desert Hawk
    };
    static_assert(UE_ARRAY_COUNT(Profiles)==WeaponDesigns::StandardCount);

    // Reuse Report (Desert Hawk, VX-9), Ports (MK4-A) and Afterburn (KA-47).
    // Suppression is determined by the actual model, not the borrowed effect.
    constexpr int32 TrialEffects[]={8,7,0,4};
    static_assert(UE_ARRAY_COUNT(TrialEffects)+WeaponDesigns::StandardCount==WeaponDesigns::Count);
    constexpr const FRecipe& Recipe(int32 Design)
    {
        return Profiles[WeaponDesigns::IsTrial(Design) ? TrialEffects[Design-WeaponDesigns::StandardCount] : Design];
    }

    // These three bodies include a suppressor even with an empty accessory row.
    float MuzzlePower(int32 Design,uint8 Kit,const UStaticMesh* Body)
    {
        if (PryorsAccessories::Pick(Kit,2)==3) return .25f;
        // A level model has its silencer only on the Masterwork.
        if (const int32 Level=PryorsWeaponLevels::LevelOf(Design,Body); Level!=INDEX_NONE)
            return PryorsWeaponLevels::Silenced(Design,Level) ? .40f : 1.f;
        return Design==1 || Design==5 || Design==7 ? .40f : 1.f;
    }

    // The next tile of the texture is solid, and small on the screen it bled in as a bright frame. These stop short of it.
    constexpr float SmokeLeft=.633f, SmokeRight=.742f, SmokeFit=(SmokeRight-SmokeLeft)/.123f;

    struct FParticle
    {
        FVector Origin=FVector::ZeroVector,Velocity=FVector::ZeroVector;
        float Age=0.f,Life=0.f,Radius=0.f,Aspect=1.f,Angle=0.f,Spin=0.f,Opacity=0.f;
        TWeakObjectPtr<UStaticMeshComponent> Lip;
        TWeakObjectPtr<UStaticMesh> Original;
        int32 Design=INDEX_NONE;
        uint8 Kind=0; // 0 smoke, 1 ember, 2 flash core
        FVector3f Tint=FVector3f::ZeroVector;
    };

    struct FPool
    {
        TWeakObjectPtr<UWorld> World;
        TWeakObjectPtr<UDynamicMeshComponent> Batch;
        FTSTicker::FDelegateHandle Ticker;
        FParticle Particles[QuadSlots];
        int32 NextSmoke=0,NextSpark=SparkStart,NextFlash=FlashStart,Serial=0;
        bool bProbe=false;
        int32 ProbeShots=0;
        int32 ProbeSequence[WeaponDesigns::Count]={};
        int32 CapturePhase=0;
        double ShotTime=0;
    } Pool;

    bool Camera(UWorld* World,FVector& Eye,FRotator& Turn)
    {
        APlayerController* PC=World ? World->GetFirstPlayerController() : nullptr;
        if (!PC || !PC->PlayerCameraManager) return false;
        Eye=PC->PlayerCameraManager->GetCameraLocation();
        Turn=PC->PlayerCameraManager->GetCameraRotation();
        return true;
    }

    bool Start(AActor* Owner)
    {
        if (Pool.Batch.IsValid()) return true;
        UMaterialInterface* Material=LoadObject<UMaterialInterface>(nullptr,
            TEXT("/Game/Pryors/Effects/Drift/M_DriftSurfaces.M_DriftSurfaces"));
        if (!Material || !Owner) return false;

        auto* Component=NewObject<UDynamicMeshComponent>(Owner);
        Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Component->SetDeferredCollisionUpdatesEnabled(true,false);
        Component->SetGenerateOverlapEvents(false);
        Component->SetCanEverAffectNavigation(false);
        Component->SetCastShadow(false);
        Component->SetMaterial(0,Material);

        FDynamicMesh3 Mesh;
        Mesh.EnableAttributes();
        Mesh.Attributes()->EnablePrimaryColors();
        auto* UV=Mesh.Attributes()->PrimaryUV();
        auto* Colors=Mesh.Attributes()->PrimaryColors();
        for (int32 I=0;I<QuadSlots;++I)
        {
            const bool bSmoke=I<SmokeSlots || I>=FlashStart;
            for (int32 J=0;J<4;++J)
            {
                Mesh.AppendVertex(FVector::ZeroVector);
                UV->AppendElement(bSmoke
                    ? FVector2f(J&1 ? SmokeRight : SmokeLeft,J<2 ? .002f : .998f)
                    : FVector2f(.8125f,.5f));
                Colors->AppendElement(FVector4f(0,0,0,0));
            }
            const int32 K=I*4;
            for (FIndex3i Face : {FIndex3i(K,K+1,K+2),FIndex3i(K+2,K+1,K+3)})
            {
                const int32 Triangle=Mesh.AppendTriangle(Face);
                UV->SetTriangle(Triangle,Face);
                Colors->SetTriangle(Triangle,Face);
            }
        }
        Component->SetMesh(MoveTemp(Mesh));
        Component->SetVisibility(false);
        Component->RegisterComponent();
        Pool.Batch=Component;
        Pool.World=Owner->GetWorld();
        Pool.bProbe=FParse::Param(FCommandLine::Get(),TEXT("MuzzleProbe"));
        Pool.ProbeShots=0;
        FMemory::Memzero(Pool.ProbeSequence);
        return true;
    }

    template<typename TColors>
    void HideQuad(FDynamicMesh3& Mesh,TColors& Colors,int32 Slot,FVector At)
    {
        const int32 K=Slot*4;
        for (int32 J=0;J<4;++J)
        {
            Mesh.SetVertex(K+J,At);
            Colors.SetElement(K+J,FVector4f(0,0,0,0));
        }
    }

    void Spawn(FParticle& P,FVector Origin,FVector Velocity,float Delay,float Life,float Radius,
        float Aspect,float Opacity,uint8 Kind,FVector3f Tint,FRandomStream& Random)
    {
        P.Lip.Reset();
        P.Original.Reset();
        P.Design=INDEX_NONE;
        P.Origin=Origin;
        P.Velocity=Velocity;
        P.Age=-Delay;
        P.Life=Life;
        P.Radius=Radius;
        P.Aspect=Aspect;
        P.Angle=Random.FRandRange(-UE_PI,UE_PI);
        P.Spin=Random.FRandRange(-1.1f,1.1f);
        P.Opacity=Opacity;
        P.Kind=Kind;
        P.Tint=Tint;
    }

    template<typename TColors>
    void PutQuad(FDynamicMesh3& Mesh,TColors& Colors,int32 Slot,
        FVector Centre,FVector A,FVector B,FVector3f Tint,float Alpha,FVector3f TipTint,float TipAlpha)
    {
        const int32 K=Slot*4;
        if (Slot<SmokeSlots || Slot>=FlashStart) A*=SmokeFit;
        const FVector Points[]={Centre-A-B,Centre+A-B,Centre-A+B,Centre+A+B};
        for (int32 J=0;J<4;++J)
        {
            Mesh.SetVertex(K+J,Points[J]);
            const bool bTip=J&1;
            Colors.SetElement(K+J,FVector4f(bTip ? TipTint : Tint,bTip ? TipAlpha : Alpha));
        }
    }

    bool Tick(float DeltaSeconds)
    {
        UWorld* World=Pool.World.Get();
        UDynamicMeshComponent* Component=Pool.Batch.Get();
        if (!World || !Component)
        {
            Pool.Ticker.Reset();
            return false;
        }
        if (World->IsPaused()) return true;

        FVector Eye;
        FRotator View;
        if (!Camera(World,Eye,View)) return true;
        auto* Mesh=Component->GetMesh();
        auto* Colors=Mesh ? Mesh->Attributes()->PrimaryColors() : nullptr;
        if (!Mesh || !Colors)
        {
            Pool.Ticker.Reset();
            return false;
        }

        const float Dt=DeltaSeconds>0.f ? World->GetDeltaSeconds() : 0.f;
        const FVector Right=View.RotateVector(FVector::RightVector);
        const FVector Up=View.RotateVector(FVector::UpVector);
        const FVector Look=View.Vector();
        bool bActive=false;
        int32 VisibleSmoke=0,VisibleHot=0;
        for (int32 I=0;I<QuadSlots;++I)
        {
            FParticle& P=Pool.Particles[I];
            const int32 K=I*4;
            if (P.Life<=0.f) continue;
            const float Age=P.Age;
            P.Age+=Age==0.f ? FMath::Min(Dt,1.f/60.f) : Dt; // Keep a first visible frame through a hitch.
            if (Age<0.f)
            {
                HideQuad(*Mesh,*Colors,I,P.Origin);
                bActive=true;
                continue;
            }
            // Resolve the last wisps at the moving tip only at birth. A weapon swap cancels them.
            if (P.Design!=INDEX_NONE)
            {
                auto* Gun=P.Lip.Get();
                if (Gun && PryorsMuzzle::VisibleBore(*Gun,P.Design) && P.Original.IsValid() && Gun->GetStaticMesh()==P.Original.Get())
                    P.Origin=PryorsAccessories::Muzzle(*Gun,P.Design);
                else P.Life=0.f;
                P.Design=INDEX_NONE;
            }
            if (Age>=P.Life)
            {
                P.Life=0.f;
                for (int32 J=0;J<4;++J)
                {
                    Mesh->SetVertex(K+J,FVector::ZeroVector);
                    Colors->SetElement(K+J,FVector4f(0,0,0,0));
                }
                continue;
            }
            bActive=true;
            const float Q=FMath::Clamp(Age/P.Life,0.f,1.f);
            const float Fade=FMath::Pow(1.f-Q,P.Kind==0 ? 1.18f : 1.55f)*
                (P.Kind==0 ? FMath::Min(1.f,Age/.055f) : 1.f);
            const float Angle=P.Angle+Age*P.Spin;
            const FVector Side=Right*FMath::Cos(Angle)+Up*FMath::Sin(Angle);
            const FVector Across=Up*FMath::Cos(Angle)-Right*FMath::Sin(Angle);
            if (P.Kind==0)
            {
                ++VisibleSmoke;
                const float Drag=1.f-FMath::Exp(-2.2f*Age);
                const FVector Centre=P.Origin+P.Velocity*(Drag/2.2f)+FVector::UpVector*(Age*Age*18.f);
                const float Size=P.Radius*(.56f+1.23f*Q);
                const FVector A=Side*(Size*P.Aspect),B=Across*Size;
                PutQuad(*Mesh,*Colors,I,Centre,A,B,P.Tint,P.Opacity*Fade,P.Tint*.58f,P.Opacity*Fade*.58f);
            }
            else if (P.Kind==1)
            {
                ++VisibleHot;
                const FVector Centre=P.Origin+P.Velocity*Age-FVector::UpVector*(490.f*Age*Age);
                FVector Along=P.Velocity-FVector::UpVector*(980.f*Age);
                Along=FVector::VectorPlaneProject(Along,Look).GetSafeNormal(UE_SMALL_NUMBER,Right);
                const FVector Thin=FVector::CrossProduct(Look,Along).GetSafeNormal(UE_SMALL_NUMBER,Across);
                const float Size=P.Radius*(1.f-Q*.76f);
                const float Alpha=Fade*P.Opacity;
                PutQuad(*Mesh,*Colors,I,Centre,Along*(Size*P.Aspect),Thin*(Size*.055f),
                    P.Tint,Alpha,P.Tint*.18f,Alpha*.10f);
            }
            else
            {
                ++VisibleHot;
                FVector Along=FVector::VectorPlaneProject(P.Velocity,Look).GetSafeNormal(UE_SMALL_NUMBER,Right);
                const float Expand=.82f+.22f*FMath::Sin(UE_PI*Q);
                const float Size=P.Radius*Expand;
                const FVector Thin=FVector::CrossProduct(Look,Along).GetSafeNormal(UE_SMALL_NUMBER,Across);
                const float Alpha=Fade*P.Opacity;
                const FVector Reach=FVector::VectorPlaneProject(P.Velocity,Look)*(Size*P.Aspect*.5f);
                PutQuad(*Mesh,*Colors,I,P.Origin+Reach,Reach+Along*(Size*.42f),Thin*(Size*.68f),
                    P.Tint,Alpha,P.Tint*.62f,Alpha*.62f);
            }
        }
        Component->SetVisibility(VisibleSmoke+VisibleHot>0);
        if (VisibleSmoke+VisibleHot) Component->FastNotifyPositionsUpdated(false,true,false);
#if !UE_BUILD_SHIPPING
        if (Pool.bProbe && Pool.CapturePhase<3 &&
            (Pool.CapturePhase==0 || (Pool.CapturePhase==1 && World->GetTimeSeconds()-Pool.ShotTime>.23) || !bActive))
        {
            const FString File=FString::Printf(TEXT("%s-%02d-%d.png"),
                World->GetNetMode()==NM_Client ? TEXT("client") : TEXT("host"),Pool.ProbeShots,Pool.CapturePhase++);
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectDir()/(FParse::Param(FCommandLine::Get(),TEXT("MuzzleNight")) ? TEXT("output/muzzle-night") : TEXT("output/muzzle-nine"))/File,false,false);
        }
#endif
        if (!bActive)
        {
            if (Pool.bProbe) UE_LOG(LogTemp,Display,TEXT("MUZZLE_FX cleanup=complete"));
            Pool.Ticker.Reset();
            return false;
        }
        return true;
    }
}

bool PryorsMuzzle::VisibleBore(const UStaticMeshComponent& Gun,int32 Design)
{
    if (Gun.IsVisible()) return true;
    // Pump, bolt and reactive magazines draw the fixed body as a child.
    if ((Design!=2 && Design!=3 && Design!=PryorsZingut::Design && Design!=PryorsGetaway::Design) ||
        !Gun.GetVisibleFlag() || !Gun.bHiddenInGame) return false;
    for (const USceneComponent* Child:Gun.GetAttachChildren())
        if (const auto* Layer=Cast<UStaticMeshComponent>(Child); Layer && Layer->IsVisible() &&
            Layer->GetStaticMesh() && Layer->GetRelativeTransform().Equals(FTransform::Identity)) return true;
    return false;
}

float PryorsMuzzle::LightScale(int32 Design,uint8 Kit,const UStaticMesh* Body)
{
    if (Design<0 || Design>=WeaponDesigns::Count) return 0.f;
    return Recipe(Design).Light*FMath::Square(MuzzlePower(Design,Kit,Body));
}

bool PryorsMuzzle::Emit(AActor* Owner,UStaticMeshComponent* Gun,int32 Design,FVector Origin,FVector Direction,uint8 Kit)
{
    if (!Owner || !Gun || Design<0 || Design>=WeaponDesigns::Count) return false;
    const FRecipe& Spec=Recipe(Design);
    const float Power=MuzzlePower(Design,Kit,Gun->GetStaticMesh());
    const bool Suppressed=Power<1.f;
    const bool Ports=Spec.Shape==EShape::Ports && !Suppressed;
    const bool Wide=Spec.Shape==EShape::Afterburn;
    const bool Needle=Spec.Shape==EShape::Needle;
    UWorld* World=Owner->GetWorld();
    FVector Eye;
    FRotator View;
    if (!World || !Camera(World,Eye,View) || FVector::DistSquared(Eye,Origin)>FMath::Square(MaxViewDistance)) return false;

    Direction=Direction.GetSafeNormal(UE_SMALL_NUMBER,FVector::ForwardVector);
    if (!Pool.World.IsValid() || Pool.World.Get()!=World || !Pool.Batch.IsValid())
    {
        if (Pool.Ticker.IsValid()) FTSTicker::GetCoreTicker().RemoveTicker(Pool.Ticker);
        Pool.Ticker.Reset();
        Pool.World=World;
        Pool.Batch.Reset();
        for (FParticle& P:Pool.Particles) P.Life=0.f;
        Pool.NextSmoke=0;
        Pool.NextSpark=SparkStart;
        Pool.NextFlash=FlashStart;
        Pool.Serial=0;
        AActor* BatchOwner=World->GetGameState();
        if (!BatchOwner) BatchOwner=Owner;
        if (!Start(BatchOwner)) return false;
    }

    UDynamicMeshComponent* Batch=Pool.Batch.Get();
    if (!Batch || !Batch->GetMesh()) return false;
    const FVector Side=Gun->GetRightVector();
    const FVector Up=Gun->GetUpVector();
    const FLinearColor Colour=FLinearColor(.052f,.058f,.061f);
    const FVector3f SmokeTint(Colour.R,Colour.G,Colour.B);
    FRandomStream Random(HashCombineFast(GetTypeHash(Origin),uint32(++Pool.Serial)^uint32(GFrameCounter)^uint32(Design)));
#if !UE_BUILD_SHIPPING
    // Repeatable samples across peers, including a positive Cinders case on the R-880.
    if (Pool.bProbe) Random.Initialize(2026+37*Design+Pool.ProbeSequence[Design]++);
#endif

    const int32 Cinders=!Suppressed && Random.FRand()<Spec.CinderChance ? Random.RandRange(2,Spec.MaxCinders) : 0;
    // Keep already emitted smoke, replace only pending residue from the same barrel.
    for (int32 I=0;I<SmokeSlots;++I)
    {
        FParticle& Old=Pool.Particles[I];
        if (Old.Design!=INDEX_NONE && Old.Lip.Get()==Gun) Old.Life=0.f;
    }
    for (int32 I=0;I<Spec.Puffs;++I)
    {
        FParticle& P=Pool.Particles[Pool.NextSmoke];
        const int32 Slot=Pool.NextSmoke;
        Pool.NextSmoke=(Pool.NextSmoke+1)%SmokeSlots;
        HideQuad(*Batch->GetMesh(),*Batch->GetMesh()->Attributes()->PrimaryColors(),Slot,Origin);
        if (I>=Spec.Puffs-3)
        {
            const float Delay=.16f+.095f*(I+3-Spec.Puffs);
            Spawn(P,Origin,FVector::UpVector*Random.FRandRange(22.f,37.f)+Side*Random.FRandRange(-6.f,6.f),
                Delay,.48f+.28f*Spec.Life,Spec.Radius*.48f,.65f,.11f*Power,0,SmokeTint,Random);
            P.Lip=Gun;
            P.Original=Gun->GetStaticMesh();
            P.Design=Design;
            continue;
        }
        const float Sign=I&1 ? 1.f : -1.f;
        const float Delay=Random.FRandRange(0.f,Wide ? .18f : .095f);
        const FVector Start=Origin+Direction*Random.FRandRange(1.f,Spec.Forward*.25f)+
            Side*(Ports ? Sign*Random.FRandRange(2.f,Spec.Side*.24f) : Random.FRandRange(-Spec.Side*.14f,Spec.Side*.14f));
        const FVector Velocity=Direction*Random.FRandRange(Spec.Forward*.55f,Spec.Forward*1.35f)+
            Side*(Ports ? Sign*Random.FRandRange(19.f,Spec.Side*1.5f) : Random.FRandRange(-Spec.Side,Spec.Side))+
            Up*Random.FRandRange(Spec.Up*.48f,Spec.Up*1.42f);
        const float Radius=Spec.Radius*Random.FRandRange(.62f,1.22f)*FMath::Sqrt(Power);
        const float Life=Spec.Life*Random.FRandRange(.72f,1.15f);
        Spawn(P,Start,Velocity,Delay,Life,Radius,Needle ? .72f : Random.FRandRange(.72f,1.48f),Spec.Opacity*Power,0,
            SmokeTint*Random.FRandRange(.82f,1.16f),Random);
    }

    for (int32 I=0;I<Cinders;++I)
    {
        FParticle& P=Pool.Particles[Pool.NextSpark];
        const int32 Slot=Pool.NextSpark;
        Pool.NextSpark=SparkStart+(Pool.NextSpark-SparkStart+1)%SparkSlots;
        HideQuad(*Batch->GetMesh(),*Batch->GetMesh()->Attributes()->PrimaryColors(),Slot,Origin);
        const FVector Velocity=Direction*Random.FRandRange(180.f,430.f)+
            Side*Random.FRandRange(-165.f,165.f)+Up*Random.FRandRange(-70.f,140.f);
        const float Life=Random.FRandRange(.075f,.19f);
        Spawn(P,Origin+Direction*Random.FRandRange(1.f,5.f),Velocity,Random.FRandRange(0.f,.025f),Life,
            Random.FRandRange(1.0f,2.4f)*FMath::Sqrt(Power),Random.FRandRange(1.3f,2.1f),.95f*Power,1,
            FVector3f(1.f,.39f,.075f),Random);
    }

    for (int32 I=0;I<(Suppressed ? 1 : Spec.Flashes);++I)
    {
        FParticle& Flash=Pool.Particles[Pool.NextFlash];
        const int32 Slot=Pool.NextFlash;
        Pool.NextFlash=FlashStart+(Pool.NextFlash-FlashStart+1)%FlashSlots;
        HideQuad(*Batch->GetMesh(),*Batch->GetMesh()->Attributes()->PrimaryColors(),Slot,Origin);
        const float Sign=I&1 ? 1.f : -1.f;
        const bool Vent=Ports && I<2;
        const float SidePush=Vent ? Sign*(Design==3 ? 1.65f : .85f) : Wide && I<2 ? Sign*.22f : 0.f;
        const FVector FlameAxis=(Direction+Side*SidePush+Up*Random.FRandRange(-.075f,.095f)).GetSafeNormal();
        const FVector At=Origin+Direction*Random.FRandRange(1.f,3.f)+Side*(Vent ? Sign*2.f : 0.f);
        const float Width=Spec.FlashWidth*FMath::Sqrt(Power)*(Vent ? .76f : 1.f);
        const float Length=Spec.FlashLength*FMath::Sqrt(Power)*Random.FRandRange(.87f,1.1f)*(Vent ? .78f : 1.f);
        Spawn(Flash,At,FlameAxis,0.f,Spec.FlashLife*Random.FRandRange(.82f,1.12f),
            Width,Length/Width,Power,2,FVector3f(1.f,.68f,.29f)*Random.FRandRange(.91f,1.f),Random);
    }

#if !UE_BUILD_SHIPPING
    if (Pool.bProbe)
    {
        ++Pool.ProbeShots;
        Pool.CapturePhase=0;
        Pool.ShotTime=World->GetTimeSeconds();
        UE_LOG(LogTemp,Display,TEXT("MUZZLE_FX emit design=%d smoke=%d cinders=%d strength=%.2f origin=%.1f,%.1f,%.1f shots=%d"),
            Design,Spec.Puffs,Cinders,Power,Origin.X,Origin.Y,Origin.Z,Pool.ProbeShots);
    }
#endif
    Tick(0.f);
    if (!Pool.Ticker.IsValid()) Pool.Ticker=FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&Tick));
    return true;
}
