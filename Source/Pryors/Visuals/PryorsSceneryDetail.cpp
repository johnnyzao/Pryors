#include "PryorsSceneryDetail.h"
#include "PryorsSceneryRange.h"
#include "PryorsSceneryMesh.h"
#include "StaticMeshSceneProxy.h"
#include "UObject/UObjectIterator.h"
#include "PryorsCar.h"
#include "PryorsFunicular.h"
#include "Engine/Level.h"
#include "Materials/MaterialInterface.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "TimerManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "StaticMeshResources.h"

namespace PryorsSceneryDetail
{
    namespace
    {
        TAutoConsoleVariable<int32> Enabled(TEXT("pryors.Scenery75"),1,
            TEXT("Extend decorative detail outside combat cover."),ECVF_Cheat);

        struct FQuality
        {
            bool Active=Enabled.GetValueOnAnyThread()!=0;
            float Lod=IConsoleManager::Get().FindConsoleVariable(TEXT("r.StaticMeshLODDistanceScale"))->GetFloat();
            float View=IConsoleManager::Get().FindConsoleVariable(TEXT("r.ViewDistanceScale"))->GetFloat();
            float Foliage=IConsoleManager::Get().FindConsoleVariable(TEXT("foliage.LODDistanceScale"))->GetFloat();
            int32 Preset=FMath::Clamp(IConsoleManager::Get().FindConsoleVariable(TEXT("sg.ViewDistanceQuality"))->GetInt(),0,3);
            bool operator==(const FQuality&) const = default;
        };

        struct FPartBand { int32 Full,NearCount,MidCount,FarCount,Millimetres,Metres; bool Outline; };

        // Display meshes are transient. Ambiguous keys keep the more visible result.
        const FPartBand* ParkedBand(const UStaticMesh& Mesh)
        {
            static constexpr FPartBand Parts[]={
#include "PryorsParkedBands.inl"
            };
            const auto& Levels=Mesh.GetRenderData()->LODResources;
            if (Levels.Num()!=4) return nullptr;
            const int32 Size=FMath::RoundToInt(Mesh.GetBounds().SphereRadius*10.);
            const int32 Full=int32(Levels[0].GetNumTriangles());
            for (const auto& Row:Parts)
                if (Row.Full==Full && Row.Millimetres==Size &&
                    Row.NearCount==int32(Levels[1].GetNumTriangles()) &&
                    Row.MidCount==int32(Levels[2].GetNumTriangles()) &&
                    Row.FarCount==int32(Levels[3].GetNumTriangles())) return &Row;
            return nullptr;
        }

        bool LeafCards(const UStaticMeshComponent& Part)
        {
            for (int32 Index=0;Index<Part.GetNumMaterials();++Index)
                if (const auto* Material=Part.GetMaterial(Index))
                    if (Material->GetShadingModels().HasShadingModel(MSM_TwoSidedFoliage)) return true;
            return false;
        }

        // Distances are expressed at the first threshold. The audit folds
        // all later thresholds into that bound, including changes to holes.
        float ShapeDistance(const UStaticMesh& Mesh,int32 Triangles,bool Unit,int32 Nearby)
        {
            struct FBand { int32 Triangles,Metres; };
            static const TMap<FName,FBand> Bands={
#include "PryorsSceneryBands.inl"
            };
            const auto* Package=Mesh.GetOutermost();
            if (const auto* Band=Bands.Find(Package->GetFName()))
            {
                if (Band->Metres<0) return 100000.f; // Missing faces at reduced levels.
                if (Unit && Band->Triangles==Triangles && !PryorsSceneryRange::Cheap(Triangles,Nearby))
                    return float(Band->Metres);
            }
            if (Unit && Package==GetTransientPackage())
                if (const auto* Row=ParkedBand(Mesh)) return float(Row->Metres);
            return PryorsSceneryRange::Fight;
        }

        float Cover(const UStaticMeshComponent& Part,const FTransform& At,int32 Triangles,bool Assembly,bool Probe=false)
        {
            const auto Bounds=Part.GetStaticMesh()->GetBounds();
            const auto Size=Bounds.BoxExtent*At.GetScale3D().GetAbs();
            const auto World=Bounds.TransformBy(At);
            const double Width=FMath::Max3(Size.X,Size.Y,FMath::Max(World.BoxExtent.X,World.BoxExtent.Y));
            const bool Blocking=Part.GetCollisionEnabled()!=ECollisionEnabled::NoCollision;
            const float Height=float(.02*World.BoxExtent.Z);
            if (!PryorsSceneryRange::Cover(.02*Width,Height,0.f,Triangles,Blocking,Assembly)) return 0.f;
            const float Distance=PryorsSceneryRange::Reach(.02*FMath::Max(Size.X,Size.Y),Height,Assembly);
            if (!Assembly && !Blocking)
            {
                // Facade relief is backed by the wall. Keep open railings.
                const FString Path=Part.GetStaticMesh()->GetOutermost()->GetName();
                if (Path.Contains(TEXT("/PortoV3/Depth/")) && !Path.EndsWith(TEXT("_Rail"))) return 0.f;
                // Only the first placement may query the world. Unsampled
                // members retain protection, including mixed or rotated batches.
                if (!Probe || !Part.IsRegistered() || !IsInGameThread()) return Distance;
                auto* Scene=Part.GetWorld();
                if (!Scene) return Distance;
                // A thin sign can be free-standing. Require wall contact across
                // the panel before returning it to its authored cull range.
                if (FMath::Min(Size.X,Size.Y)<=2. && Width>=20 && World.BoxExtent.Z>=15 &&
                    At.GetUnitAxis(EAxis::Z).Z>.99999)
                {
                    const FVector Along=At.GetUnitAxis(Size.X>Size.Y ? EAxis::X : EAxis::Y);
                    const FVector Across=At.GetUnitAxis(Size.X>Size.Y ? EAxis::Y : EAxis::X);
                    FCollisionQueryParams WallQuery;
                    WallQuery.AddIgnoredComponent(&Part);
                    for (int32 Side : {-1,1})
                    {
                        bool Backed=true;
                        for (int32 Sample=-1;Sample<=1 && Backed;++Sample)
                        {
                            const FVector Point=World.Origin+Along*(Sample*.95*FMath::Max(Size.X,Size.Y));
                            FHitResult Wall;
                            Backed=Scene->LineTraceSingleByChannel(Wall,Point,Point+Across*(Side*8.),ECC_WorldStatic,WallQuery) &&
                                FMath::Abs(FVector::DotProduct(Wall.ImpactNormal,Across))>.95;
                        }
                        if (Backed) return 0.f;
                    }
                }
                // Sample the placed underside, never the centred pivot. Restrict
                // queries to shallow trim. A missing floor is not clearance.
                if (World.BoxExtent.Z<15 && Width>=37.5)
                {
                    auto Bottom=World.Origin;
                    Bottom.Z-=World.BoxExtent.Z;
                    FHitResult Hit;
                    FCollisionQueryParams Params;
                    Params.AddIgnoredComponent(&Part);
                    if (Scene->LineTraceSingleByChannel(Hit,Bottom,Bottom-FVector(0,0,5000),ECC_WorldStatic,Params) &&
                        Hit.Normal.Z>.7 && PryorsSceneryRange::Elevated(Bottom.Z*.01,Hit.ImpactPoint.Z*.01)) return 0.f;
                }
            }
            return Distance;
        }

        struct FCull
        {
            float Radius,Desired,Cached,Distance;
            int32 Start,End;

            void Apply(UStaticMeshComponent& Part,const FQuality& Q) const
            {
                const auto Extend=[&](float Value){return PryorsSceneryRange::Cull(Value,Radius,Q.View,Distance);};
                if (Distance==PryorsSceneryRange::Parked)
                {
                    Part.SetCullDistance(Extend(1.f));
                    Part.SetCachedMaxDrawDistance(Extend(1.f));
                    return;
                }
                if (Desired>0) Part.SetCullDistance(Extend(Desired));
                if (Cached>0 && Part.CachedMaxDrawDistance!=Extend(Cached))
                    Part.SetCachedMaxDrawDistance(Extend(Cached));
                if (End>0)
                {
                    const int32 First=Start>0 ? Start : End;
                    const int32 Shift=FMath::CeilToInt(Extend(First))-First;
                    CastChecked<UInstancedStaticMeshComponent>(&Part)->SetCullDistances(Start>0 ? Start+Shift : 0,End+Shift);
                }
            }
        };
        TMap<TWeakObjectPtr<UStaticMeshComponent>,FCull> Culls;

        TArray<TWeakObjectPtr<UStaticMeshComponent>> CullSweep;
        int32 CullCursor=0;

        void Protect(UStaticMeshComponent& Part,float Radius,float Distance,const FQuality& Q)
        {
            if (Culls.Contains(&Part)) return;
            FCull Rule{Radius,Part.LDMaxDrawDistance,Part.CachedMaxDrawDistance,Distance,0,0};
            if (auto* Batch=Cast<UInstancedStaticMeshComponent>(&Part)) Batch->GetCullDistances(Rule.Start,Rule.End);
            if (!Rule.End && !Rule.Desired && !Rule.Cached && Distance!=PryorsSceneryRange::Parked) return;
            CullSweep.Add(&Part);
            Culls.Add(&Part,Rule);
            Rule.Apply(Part,Q);
        }

        TOptional<FQuality> Previous;

        struct FProp
        {
            TWeakObjectPtr<UStaticMesh> Asset;
            float Original,Radius,Screen1,Screen2;
            int32 Triangles;
            float CombatRadius,Safe;

            void Apply(UInstancedStaticMeshComponent& Part,const FQuality& Q) const
            {
                if (Part.GetForcedLodModel() || !Asset.IsValid() || Asset.Get()!=Part.GetStaticMesh()) return;
                const bool Hierarchical=Part.IsA<UHierarchicalInstancedStaticMeshComponent>();
                float Scale=Q.Active ? PryorsSceneryRange::Scale(Original,Radius,Screen1,Screen2,
                    Triangles,Q.Preset,Q.Lod,Q.Foliage,Hierarchical,Asset->GetOutermost()==GetTransientPackage()) : Original;
                if (CombatRadius>0)
                    Scale=PryorsSceneryRange::CombatScale(Scale,Radius,CombatRadius,Screen1,
                        Hierarchical ? 1.f/FMath::Max(.01f,Q.Foliage) : Q.Lod,Safe,Hierarchical);
                Part.SetLODDistanceScale(Scale);
            }
        };
        TMap<TWeakObjectPtr<UInstancedStaticMeshComponent>,FProp> Props;
        TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>> Sweep;
        int32 Cursor=0;

        // Bounded work per burst of spawns, including when quality never changes.
        void Prune(int32 Budget)
        {
            for (int32 I=0;I<Budget && !CullSweep.IsEmpty();++I)
            {
                if (CullCursor>=CullSweep.Num()) CullCursor=0;
                if (CullSweep[CullCursor].IsValid() && Culls.Contains(CullSweep[CullCursor])) ++CullCursor;
                else
                {
                    Culls.Remove(CullSweep[CullCursor]);
                    CullSweep.RemoveAtSwap(CullCursor,1,EAllowShrinking::No);
                }
            }
            for (int32 I=0;I<Budget && !Sweep.IsEmpty();++I)
            {
                if (Cursor>=Sweep.Num()) Cursor=0;
                if (Sweep[Cursor].IsValid() && Props.Contains(Sweep[Cursor])) ++Cursor;
                else
                {
                    Props.Remove(Sweep[Cursor]);
                    Sweep.RemoveAtSwap(Cursor,1,EAllowShrinking::No);
                }
            }
        }

        bool Excluded(const UStaticMesh& Mesh)
        {
            const FString Path=Mesh.GetOutermost()->GetName();
            return Path.StartsWith(TEXT("/Game/Pryors/People/")) || Path.StartsWith(TEXT("/Game/Pryors/Equipment/Weapons/")) ||
                Path.StartsWith(TEXT("/Game/Pryors/Effects/")) || Path.StartsWith(TEXT("/Game/Pryors/Art/Helicopter/"));
        }

        void Track(UInstancedStaticMeshComponent& Part,const FQuality& Q,float GrowingScale=0)
        {
            UStaticMesh* Mesh=Part.GetStaticMesh();
            if (!Mesh || !Part.IsRegistered()) return;
            const auto* Data=Mesh->GetRenderData();
            if (!Data || Data->LODResources.IsEmpty()) return;
            int32 Start,End;
            Part.GetCullDistances(Start,End);
            const bool Detail=!Part.GetForcedLodModel() && Data->LODResources.Num()>1;
            if (!Detail && !End && !Part.LDMaxDrawDistance && !Part.CachedMaxDrawDistance) return;
            const int32 Triangles=Data->LODResources[0].GetNumTriangles();
            float Distance=0.f;
            bool Unit=true;
            // Keep ground planting on its authored range. Solid planters and
            // hedges use the blocking profile, even when they share leaf cards.
            const bool Leaves=LeafCards(Part);
            const bool Scatter=Part.GetCollisionEnabled()==ECollisionEnabled::NoCollision &&
                Mesh->GetBounds().BoxExtent.Z<37.5 && Leaves;
            double Largest=0;
            if (Excluded(*Mesh)) return;
            const auto Bounds=Mesh->GetBounds();
            const bool Hierarchical=Part.IsA<UHierarchicalInstancedStaticMeshComponent>();
            double Radius=GrowingScale>0 ? Bounds.BoxExtent.Size()*GrowingScale : DBL_MAX;
            if (!GrowingScale)
            {
                for (int32 I=0;I<Part.GetInstanceCount();++I)
                {
                    FTransform At;
                    if (!Part.GetInstanceTransform(I,At,!Hierarchical)) continue;
                    const FTransform World=Hierarchical ? At*Part.GetComponentTransform() : At;
                    Unit=Unit && World.GetScale3D().Equals(FVector::OneVector,1.e-5) && World.GetUnitAxis(EAxis::Z).Z>.99999;
                    Largest=FMath::Max(Largest,Bounds.SphereRadius*World.GetMaximumAxisScale());
                    if (!Scatter && Distance<PryorsSceneryRange::Visibility)
                        Distance=FMath::Max(Distance,Cover(Part,World,Triangles,false,I==0));
                    const double R=Hierarchical ? Bounds.TransformBy(At).SphereRadius :
                        (Bounds.BoxExtent*At.GetScale3D()).Size();
                    if (R>0) Radius=FMath::Min(Radius,R);
                }
            }
            if (Radius<=0 || Radius==DBL_MAX) return;
            const bool Combat=Distance>0;
            if (Combat) Protect(Part,float(Largest*.01),Distance,Q);
            if (!Detail) return;
            const auto* Prior=Props.Find(&Part);
            const float Original=Prior ? Prior->Original : Part.GetLODDistanceScale();
            const FProp Rule{Mesh,Original,float(Radius*.01),Data->ScreenSize[1].GetValue(),
                Data->LODResources.Num()>2 ? Data->ScreenSize[2].GetValue() : 0.f,Triangles,Combat ? float(Largest*.01) : 0.f,
                Combat ? (Leaves ? PryorsSceneryRange::Vegetation : ShapeDistance(*Mesh,Triangles,Unit,Part.GetInstanceCount())) : 0.f};
            if (Combat && !Hierarchical)
            {
                const float Worst=PryorsSceneryRange::CombatScale(Original,Rule.Radius,Rule.CombatRadius,
                    Rule.Screen1,1.6f,Rule.Safe);
                const float Last=Data->ScreenSize[Data->LODResources.Num()-1].GetValue();
                if (PryorsSceneryRange::PinBatch(Last,Worst))
                {
                    // Submit just one LOD. HISM uses zero-based cluster traversal instead.
                    Part.SetForcedLodModel(1);
                    Props.Remove(&Part);
                    return;
                }
            }
            if (!Prior) Sweep.Add(&Part);
            Props.Add(&Part,Rule);
            Rule.Apply(Part,Q);
        }

        void Refresh()
        {
            if (!Previous) return;
            const FQuality Current;
            if (Current==Previous.GetValue()) return;
            const bool UpdatePlain=Previous->Active!=Current.Active || Previous->Preset!=Current.Preset || Previous->Lod!=Current.Lod;
            Previous=Current;
            if (UpdatePlain)
            {
                // Invalidate cached screen ranges in the normal end-of-frame batch.
                for (TObjectIterator<UPryorsSceneryMesh> It;It;++It)
                {
                    if (!It->IsRegistered() || !It->IsRenderStateCreated() || It->GetForcedLodModel()) continue;
                    auto* World=It->GetWorld();
                    auto* Mesh=It->GetStaticMesh().Get();
                    if (World && World->IsGameWorld() && World->GetNetMode()!=NM_DedicatedServer &&
                        Mesh && Mesh->GetRenderData() && Mesh->GetRenderData()->LODResources.Num()>1 && !Excluded(*Mesh))
                        It->MarkRenderStateDirty();
                }
            }
            for (auto It=Props.CreateIterator();It;++It)
            {
                if (auto* Part=It.Key().Get()) It.Value().Apply(*Part,Current);
                else It.RemoveCurrent();
            }
            for (auto It=Culls.CreateIterator();It;++It)
            {
                if (auto* Part=It.Key().Get()) It.Value().Apply(*Part,Current);
                else It.RemoveCurrent();
            }
        }
        FAutoConsoleVariableSink Sink(FConsoleCommandDelegate::CreateStatic(&Refresh));

    }

    void UpgradeTrees(AActor& Owner)
    {
        if (Owner.GetNetMode()==NM_DedicatedServer || Owner.ActorHasTag(TEXT("Matine"))) return;
        static const TMap<FName,FString> Names={
            {TEXT("SM_LandPine"),TEXT("Pine")},{TEXT("SM_LandCork"),TEXT("Cork")},
            {TEXT("SM_LandRound"),TEXT("Oak")},{TEXT("SM_LotOlive"),TEXT("Olive")},
            {TEXT("SM_LandHeath"),TEXT("Rosemary")},{TEXT("SM_LotShrub"),TEXT("Shrub")},
            {TEXT("SM_Oak"),TEXT("Oak")},{TEXT("SM_Herbarium_1_L1"),TEXT("Oak")},
            {TEXT("SM_Herbarium_2_L1"),TEXT("Birch")},{TEXT("SM_Herbarium_3_L1"),TEXT("Pine")},
            {TEXT("SM_Herbarium_4_L1"),TEXT("Cork")},{TEXT("SM_Herbarium_5_L1"),TEXT("Olive")}};
        TInlineComponentArray<UInstancedStaticMeshComponent*> Parts(&Owner);
        int32 Count=0;
        for (auto* Part : Parts)
        {
            const UStaticMesh* Old=Part->GetStaticMesh();
            if (!Old || !Part->IsVisible() || !Part->GetInstanceCount()) continue;
            const auto* Species=Names.Find(Old->GetFName());
            if (!Species) continue;
            const FString Path=Old->GetOutermost()->GetName();
            const bool Street=Path.Contains(TEXT("/Herbarium/"));
            if (!Street && !Path.Contains(TEXT("/Plants/")) && !Path.Contains(TEXT("/Pipas/Trees/"))) continue;
#if WITH_EDITOR
            if (FParse::Param(FCommandLine::Get(),TEXT("WorldTreesOriginal")))
            {
                Part->ComponentTags.AddUnique(TEXT("WorldTreeControl"));
                Count+=Part->GetInstanceCount();
                continue;
            }
#endif
            const FString Asset=TEXT("/Game/Pryors/Environments/Pipas/TreesV2/SM_")+*Species;
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Asset);
            if (!Mesh) continue;
            // Keep the component, including cover material callbacks, collision profile and culling.
            Part->UnregisterComponent();
            Part->SetStaticMesh(Mesh);
            if (Street)
            {
                // Street planting uses independent crown width and root-to-tip height.
                const FBox From=Old->GetBoundingBox(),To=Mesh->GetBoundingBox();
                const double Width=FMath::Max(From.GetSize().X,From.GetSize().Y)/FMath::Max(To.GetSize().X,To.GetSize().Y);
                const FVector Ratio(Width,Width,From.Max.Z/To.Max.Z);
                TArray<FTransform> Local;
                Local.SetNum(Part->GetInstanceCount());
                for (int32 I=0;I<Local.Num();++I)
                {
                    Part->GetInstanceTransform(I,Local[I]);
                    Local[I].SetScale3D(Local[I].GetScale3D()*Ratio);
                }
                Part->BatchUpdateInstancesTransforms(0,Local,false,true,true);
            }
            Part->RegisterComponent();
            Count+=Part->GetInstanceCount();
        }
        if (Count) UE_LOG(LogTemp,Display,TEXT("WORLD_TREES owner=%s instances=%d"),*Owner.GetName(),Count);
    }

    void Register(AActor& Owner)
    {
        AActor* Single[]={&Owner};
        Register(MakeArrayView(Single));
    }

    void Register(TConstArrayView<AActor*> Owners)
    {
        if (Owners.IsEmpty() || Owners[0]->GetNetMode()==NM_DedicatedServer) return;
        const FQuality Quality;
        if (!Previous) Previous=Quality;
        for (auto* Owner : Owners)
        {
            UpgradeTrees(*Owner);
            TInlineComponentArray<UInstancedStaticMeshComponent*> Parts(Owner);
            for (auto* Part : Parts)
                if (Part->IsVisible() && Part->GetInstanceCount()) Track(*Part,Quality);
        }
    }
}

namespace PryorsSceneryDetail
{
    void RegisterGrowingBatch(UInstancedStaticMeshComponent& Part,float MinimumScale)
    {
        if (Part.GetOwner()->GetNetMode()!=NM_DedicatedServer) Track(Part,FQuality{},MinimumScale);
    }

    void TrackPlain(UStaticMeshComponent* Part,const FQuality& Quality)
    {
        if (!Part->GetOwner()) return;
        const bool Native=Part->GetOwner()->IsA<AStaticMeshActor>() || Part->GetOwner()->IsA<APryorsFunicular>();
        if (!Native && !Part->IsA<UPryorsSceneryMesh>()) return;
        auto* Mesh=Part->GetStaticMesh().Get();
        const auto* Data=Mesh ? Mesh->GetRenderData() : nullptr;
        if (!Data || Data->LODResources.IsEmpty() || Excluded(*Mesh) || Culls.Contains(Part)) return;
        const bool Assembly=Mesh->GetOutermost()==GetTransientPackage();
        float Distance=Cover(*Part,Part->GetComponentTransform(),Data->LODResources[0].GetNumTriangles(),Assembly,true);
        if (!Distance) return;
        if (Assembly && Part->GetComponentTransform().GetScale3D().Equals(FVector::OneVector,1.e-5))
            if (const auto* Row=ParkedBand(*Mesh);Row && !Row->Outline) Distance=PryorsSceneryRange::Parked;
        Protect(*Part,float(Mesh->GetBounds().SphereRadius*Part->GetComponentTransform().GetMaximumAxisScale()*.01),Distance,Quality);
        if (Native && !Part->GetForcedLodModel() && Data->LODResources.Num()>1) Part->SetForcedLodModel(1);
    }

    void Collect(TConstArrayView<TWeakObjectPtr<AActor>> Owners)
    {
        const FQuality Quality;
        if (!Previous) Previous=Quality;
        for (const auto& Weak:Owners)
        {
            auto* Owner=Weak.Get();
            if (!Owner || Owner->IsA<APawn>() || Owner->IsA<APryorsCar>()) continue;
            TInlineComponentArray<UStaticMeshComponent*> Parts(Owner);
            for (auto* Part:Parts)
            {
                if (auto* Batch=Cast<UInstancedStaticMeshComponent>(Part))
                {
                    if (!Props.Contains(Batch) && !Culls.Contains(Batch)) Track(*Batch,Quality);
                    continue;
                }
                TrackPlain(Part,Quality);
            }
        }
    }
}

void UPryorsSceneryDetail::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!World.IsGameWorld() || World.GetNetMode()==NM_DedicatedServer) return;
    Spawned=World.AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateUObject(this,&UPryorsSceneryDetail::Queue));
    FWorldDelegates::LevelAddedToWorld.AddUObject(this,&UPryorsSceneryDetail::Added);
    for (TActorIterator<AActor> It(&World);It;++It) Queue(*It);
}

void UPryorsSceneryDetail::Added(ULevel* Level,UWorld* World)
{
    if (Level && World==GetWorld())
        for (AActor* Owner:Level->Actors) Queue(Owner);
}

void UPryorsSceneryDetail::Queue(AActor* Owner)
{
    if (!Owner) return;
    if (Pending.IsEmpty() && Late.IsEmpty() && Plain.IsEmpty()) GetWorld()->GetTimerManager().SetTimerForNextTick(this,&UPryorsSceneryDetail::Flush);
    Pending.Add(Owner);
}

void UPryorsSceneryDetail::Flush()
{
    PryorsSceneryDetail::Collect(Pending);
    const PryorsSceneryDetail::FQuality Quality;
    for (const auto& Weak:Plain)
        if (auto* Part=Weak.Get()) PryorsSceneryDetail::TrackPlain(Part,Quality);
    Plain.Reset();
    for (const auto& Weak:Late)
        if (auto* Part=Weak.Get(); Part && !PryorsSceneryDetail::Props.Contains(Part))
            PryorsSceneryDetail::Track(*Part,Quality);
    PryorsSceneryDetail::Prune(16+Pending.Num()+Late.Num());
    Late.Reset();
    Pending.Reset();
}

void UPryorsSceneryDetail::Deinitialize()
{
    if (Spawned.IsValid()) GetWorld()->RemoveOnActorSpawnedHandler(Spawned);
    FWorldDelegates::LevelAddedToWorld.RemoveAll(this);
    for (auto It=PryorsSceneryDetail::Props.CreateIterator();It;++It)
        if (!It.Key().IsValid() || It.Key()->GetWorld()==GetWorld()) It.RemoveCurrent();
    for (auto It=PryorsSceneryDetail::Culls.CreateIterator();It;++It)
        if (!It.Key().IsValid() || It.Key()->GetWorld()==GetWorld()) It.RemoveCurrent();
    PryorsSceneryDetail::Prune(FMath::Max(PryorsSceneryDetail::Sweep.Num(),PryorsSceneryDetail::CullSweep.Num()));
    Super::Deinitialize();
}

void UPryorsSceneryMesh::OnRegister()
{
    Super::OnRegister();
    // Display builders can assign their distance after registration.
    auto* World=GetWorld();
    if (!World || !World->IsGameWorld() || World->GetNetMode()==NM_DedicatedServer) return;
    if (auto* System=World->GetSubsystem<UPryorsSceneryDetail>())
        System->QueuePlain(*this);
}

void UPryorsSceneryDetail::QueuePlain(UPryorsSceneryMesh& Part)
{
    if (Pending.IsEmpty() && Late.IsEmpty() && Plain.IsEmpty())
        GetWorld()->GetTimerManager().SetTimerForNextTick(this,&UPryorsSceneryDetail::Flush);
    Plain.Add(&Part);
}

void UPryorsSceneryDetail::QueueBatch(UInstancedStaticMeshComponent& Part)
{
    auto* World=Part.GetWorld();
    if (!World || !World->IsGameWorld() || World->GetNetMode()==NM_DedicatedServer) return;
    if (auto* System=World->GetSubsystem<UPryorsSceneryDetail>())
    {
        if (System->Pending.IsEmpty() && System->Late.IsEmpty() && System->Plain.IsEmpty())
            World->GetTimerManager().SetTimerForNextTick(System,&UPryorsSceneryDetail::Flush);
        System->Late.Add(&Part);
    }
}

namespace
{
    // One immutable multiplier for both cached draw commands and dynamic views.
    class FPryorsSceneryProxy final : public FStaticMeshSceneProxy
    {
        const float ScreenScale;
    public:
        FPryorsSceneryProxy(UStaticMeshComponent* Component,float Scale)
            : FStaticMeshSceneProxy(Component,false), ScreenScale(1.f/Scale)
        {
        }
        float GetLodScreenSizeScale() const override { return ScreenScale; }
    };
}

FPrimitiveSceneProxy* UPryorsSceneryMesh::CreateStaticMeshSceneProxy(Nanite::FMaterialAudit& Materials,bool bCreateNanite)
{
    const auto* World=GetWorld();
    auto* Mesh=GetStaticMesh().Get();
    const auto* Data=Mesh ? Mesh->GetRenderData() : nullptr;
    if (!bCreateNanite && !GetForcedLodModel() && World && World->IsGameWorld() &&
        World->GetNetMode()!=NM_DedicatedServer && Data && Data->LODResources.Num()>1 &&
        !PryorsSceneryDetail::Excluded(*Mesh))
    {
        const PryorsSceneryDetail::FQuality Quality;
        const float Radius=float(Mesh->GetBounds().TransformBy(GetComponentTransform()).SphereRadius*.01);
        float Scale=PryorsSceneryRange::Scale(1.f,Radius,Data->ScreenSize[1].GetValue(),
            Data->LODResources.Num()>2 ? Data->ScreenSize[2].GetValue() : 0.f,
            Data->LODResources[0].GetNumTriangles(),Quality.Preset,Quality.Lod,Quality.Foliage,false,
            Mesh->GetOutermost()==GetTransientPackage());
        if (!Quality.Active) Scale=1.f;
        const int32 Triangles=Data->LODResources[0].GetNumTriangles();
        const float Distance=PryorsSceneryDetail::Cover(*this,GetComponentTransform(),Triangles,
            Mesh->GetOutermost()==GetTransientPackage());
        if (Distance>0)
            Scale=PryorsSceneryRange::CombatScale(Scale,Radius,Radius,Data->ScreenSize[1].GetValue(),Quality.Lod,
                PryorsSceneryDetail::LeafCards(*this) ? PryorsSceneryRange::Vegetation : PryorsSceneryDetail::ShapeDistance(*Mesh,Triangles,GetComponentTransform().GetScale3D().Equals(FVector::OneVector,1.e-5) &&
                    GetComponentTransform().GetUnitAxis(EAxis::Z).Z>.99999,1));
        if (Scale>1.f)
        {
            auto* Proxy=::new FPryorsSceneryProxy(this,Scale);
#if STATICMESH_ENABLE_DEBUG_RENDERING
            SendRenderDebugPhysics(Proxy);
#endif
            return Proxy;
        }
    }
    return Super::CreateStaticMeshSceneProxy(Materials,bCreateNanite);
}
