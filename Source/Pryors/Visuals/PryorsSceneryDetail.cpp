#include "PryorsSceneryDetail.h"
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
        constexpr float Range=7500.f;
        TAutoConsoleVariable<int32> Enabled(TEXT("pryors.Scenery75"),1,
            TEXT("Keep tree and building detail through 75 metres."),ECVF_Cheat);

        struct FQuality
        {
            bool Active=Enabled.GetValueOnGameThread()!=0;
            float Lod=IConsoleManager::Get().FindConsoleVariable(TEXT("r.StaticMeshLODDistanceScale"))->GetFloat();
            float View=IConsoleManager::Get().FindConsoleVariable(TEXT("r.ViewDistanceScale"))->GetFloat();
            float Foliage=IConsoleManager::Get().FindConsoleVariable(TEXT("foliage.LODDistanceScale"))->GetFloat();
            bool operator==(const FQuality&) const = default;
        };

        struct FBatch
        {
            TWeakObjectPtr<UInstancedStaticMeshComponent> Part;
            float OriginalScale=1, RequiredScale=0;
            int32 Start=0,End=0;

            void Apply(UInstancedStaticMeshComponent& Mesh,const FQuality& Q) const
            {
                const float Factor=Mesh.IsA<UHierarchicalInstancedStaticMeshComponent>() ? 1.f/FMath::Max(.01f,Q.Foliage) : Q.Lod;
                Mesh.SetLODDistanceScale(Q.Active ? FMath::Max(OriginalScale,RequiredScale*Factor) : OriginalScale);
                if (!End) return;
                const int32 Minimum=FMath::CeilToInt(Range/FMath::Max(.01f,Q.View));
                const int32 Shift=Q.Active ? FMath::Max(0,Minimum-(Start>0 ? Start : End)) : 0;
                int32 OldStart,OldEnd;
                Mesh.GetCullDistances(OldStart,OldEnd);
                const int32 NewStart=Start>0 ? Start+Shift : 0;
                if (OldStart!=NewStart || OldEnd!=End+Shift)
                    Mesh.SetCullDistances(NewStart,End+Shift);
            }
        };
        TArray<FBatch> Batches;
        TOptional<FQuality> Previous;

        void Refresh()
        {
            if (Batches.IsEmpty()) return;
            const FQuality Current;
            if (Previous && Current==Previous.GetValue()) return;
            Previous=Current;
            for (const FBatch& Batch : Batches)
                if (auto* Part=Batch.Part.Get()) Batch.Apply(*Part,Current);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_SCENERY75 active=%d batches=%d"),Current.Active,Batches.Num());
        }
        FAutoConsoleVariableSink Sink(FConsoleCommandDelegate::CreateStatic(&Refresh));

        bool Target(const UStaticMesh& Mesh,const UInstancedStaticMeshComponent& Part)
        {
            const FString Path=Mesh.GetOutermost()->GetName();
            // Porto's river district uses uncapped solid shells and separate
            // 120 x 12 x 185 cm window instances grouped by material and cell.
            if (Path==TEXT("/Engine/BasicShapes/Cube") && Part.GetOwner()->IsA<APryorsScenery>())
            {
                FTransform Window;
                return Part.GetInstanceTransform(0,Window) &&
                    Window.GetScale3D().Equals(FVector(1.2,.12,1.85),.001);
            }
            if (Path.Contains(TEXT("/Pipas/TreesV2/")) && !Part.GetOwner()->ActorHasTag(TEXT("Matine")))
                return Mesh.GetFName()!=TEXT("SM_Rosemary") && Mesh.GetFName()!=TEXT("SM_Shrub");
            if (Path.Contains(TEXT("/Pipas/Trees/")))
                return Mesh.GetFName()==TEXT("SM_Oak") || Mesh.GetFName()==TEXT("SM_Birch");
            if (Path.Contains(TEXT("/Herbarium/SM_Herbarium_"))) return true;
            if (Path.StartsWith(TEXT("/Game/Pryors/Art/Foz/SM_Street_")))
                return !Path.EndsWith(TEXT("_Mailbox")) && !Path.EndsWith(TEXT("_Post"));
            if (!Path.StartsWith(TEXT("/Game/Pryors/Environments/"))) return false;
            if (Path.Contains(TEXT("/Plants/")))
            {
                static const TSet<FName> Trees={TEXT("SM_Tree"),TEXT("SM_Cypress"),TEXT("SM_LandPine"),
                    TEXT("SM_LandCork"),TEXT("SM_LandRound"),TEXT("SM_LotCypress"),TEXT("SM_LotOrange"),TEXT("SM_LotOlive")};
                return Trees.Contains(Mesh.GetFName());
            }
            const FVector Size=Mesh.GetBoundingBox().GetSize();
            return FMath::Max(Size.X,Size.Y)>=800 && (Size.Z>=250 || Path.Contains(TEXT("Roof")))
                && !Path.Contains(TEXT("Miradouro")) && !Path.Contains(TEXT("/Furniture/"));
        }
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
        Batches.RemoveAllSwap([](const FBatch& B){return !B.Part.IsValid();});
        const FQuality Quality;
        if (!Previous) Previous=Quality;
        int32 Changed=0,Instances=0,Extended=0;
        TArray<UInstancedStaticMeshComponent*> Parts;
        for (auto* Owner : Owners)
        {
            UpgradeTrees(*Owner);
            TInlineComponentArray<UInstancedStaticMeshComponent*> Local(Owner);
            Parts.Append(Local);
        }
        for (auto* Part : Parts)
        {
            const UStaticMesh* Mesh=Part->GetStaticMesh();
            if (!Mesh || !Part->IsVisible() || !Part->GetInstanceCount() || !Target(*Mesh,*Part)) continue;
            FBatch B;
            B.Part=Part;
            B.OriginalScale=Part->GetLODDistanceScale();
            Part->GetCullDistances(B.Start,B.End);
            const FStaticMeshRenderData* Data=Mesh->GetRenderData();
            if (!Part->GetForcedLodModel() && Data && Data->LODResources.Num()>1)
            {
                // Invert the projected sphere diameter at the widest gameplay FOV.
                // The smallest instance sets the floor for this shared draw batch.
                double Radius=DBL_MAX;
                for (int32 I=0;I<Part->GetInstanceCount();++I)
                {
                    FTransform At;
                    if (Part->GetInstanceTransform(I,At,true))
                        Radius=FMath::Min(Radius,Mesh->GetBounds().SphereRadius*At.GetMaximumAxisScale());
                }
                if (Radius>0)
                    B.RequiredScale=float(Range*FMath::Tan(FMath::DegreesToRadians(47.))*Data->ScreenSize[1].GetValue()/Radius);
            }
            if (!B.End && !B.RequiredScale) continue;
            B.Apply(*Part,Quality);
            int32 Start,End;
            Part->GetCullDistances(Start,End);
            if (Part->GetLODDistanceScale()>B.OriginalScale || End>B.End) Extended+=Part->GetInstanceCount();
            UE_LOG(LogTemp,Verbose,TEXT("PRYORS_SCENERY75 mesh=%s count=%d scale=%.3f original=%.3f"),
                *Mesh->GetName(),Part->GetInstanceCount(),Part->GetLODDistanceScale(),B.OriginalScale);
            Batches.Add(B);
            ++Changed;
            Instances+=Part->GetInstanceCount();
        }
        UE_LOG(LogTemp,Display,TEXT("PRYORS_SCENERY75 active=%d batches=%d instances=%d extended=%d"),Quality.Active,Changed,Instances,Extended);
    }
}
