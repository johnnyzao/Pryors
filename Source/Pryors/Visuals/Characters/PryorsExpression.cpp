#include "PryorsExpression.h"

#include "PryorsSkinSample.h"
#include "Components/ExternalMorphSet.h"
#include "Components/DynamicMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "StaticMeshResources.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RenderingThread.h"
#include "RHI.h"

namespace PryorsExpression
{
    namespace
    {
        constexpr int32 SetId=0x50525946;
        enum EChannel : int32 { Wary, Contempt, Smirk, Flinch, Blink, Right, Left, Up, Down, Count };

        // One local morph bank for the face selected in the Wardrobe. It lives with
        // this component, never with the shared skeletal mesh or another player.
        // Whiskers are static cards in the Wardrobe. Only while the lower
        // face moves, draw a local copy with the same UVs, tint and skin motion.
        struct FHairPoint
        {
            FVector3f Rest;
            FVector3f Delta[4];
        };

        struct FBank : FExternalMorphSet
        {
            TWeakObjectPtr<UStaticMeshComponent> Original;
            TWeakObjectPtr<UDynamicMeshComponent> Moving;
            TArray<FHairPoint> Hair;
            TArray<TWeakObjectPtr<UMaterialInstanceDynamic>> PortraitSkin;
            float LastFurrow=-1.f;

            void Attach(USkeletalMeshComponent& Rig,const TArray<FHairPoint>& Skin)
            {
                for (int32 Slot=0;Slot<Rig.GetNumMaterials();++Slot)
                {
                    auto* Layer=Cast<UMaterialInstanceDynamic>(Rig.GetMaterial(Slot));
                    if (!Layer || Layer->GetOuter()!=&Rig || !Layer->Parent) continue;
                    const FString LayerName=Layer->Parent->GetName();
                    if (LayerName==TEXT("M_Raven_Skin_Portrait") || LayerName==TEXT("M_Raven_SkinLayers_Portrait") ||
                        LayerName==TEXT("M_Hush_Skin_Portrait") || LayerName==TEXT("M_Hush_SkinInk_Portrait"))
                        PortraitSkin.Emplace(Layer);
                }
                if (!Skin.Num()) return;
                UStaticMeshComponent* Cards=nullptr;
                for (USceneComponent* Part : Rig.GetAttachChildren())
                    if (Part && Part->ComponentHasTag(TEXT("HushBeard"))) Cards=Cast<UStaticMeshComponent>(Part);
                if (!Cards || !Cards->GetStaticMesh() || !Cards->GetMaterial(0)) return;
                const auto* Render=Cards->GetStaticMesh()->GetRenderData();
                if (!Render || !Render->LODResources.Num()) return;
                const auto& Lod=Render->LODResources[0];
                const auto& Buffers=Lod.VertexBuffers;
                const auto& Positions=Buffers.PositionVertexBuffer;
                const auto& Attributes=Buffers.StaticMeshVertexBuffer;
                if (!Lod.IndexBuffer.GetIndexDataSize() || !Positions.GetVertexData() ||
                    !Attributes.GetTexCoordData() || !Attributes.GetTangentData() || !Attributes.GetNumTexCoords()) return;
                const auto Indices=Lod.IndexBuffer.GetArrayView();
                if (Indices.Num()<15 || Indices.Num()%3) return;
                UE::Geometry::FDynamicMesh3 Mesh;
                Mesh.EnableAttributes();
                auto* UV=Mesh.Attributes()->PrimaryUV();
                auto* Normals=Mesh.Attributes()->PrimaryNormals();
                Hair.Reserve(Positions.GetNumVertices());
                for (uint32 V=0;V<Positions.GetNumVertices();++V)
                {
                    const FVector3f P=Positions.VertexPosition(V);
                    Mesh.AppendVertex(FVector(P));
                    UV->AppendElement(Attributes.GetVertexUV(V,0));
                    Normals->AppendElement(FVector3f(Attributes.VertexTangentZ(V)));
                    FHairPoint& H=Hair.AddDefaulted_GetRef();
                    H.Rest=P;
                    for (auto& D : H.Delta) D=FVector3f::ZeroVector;
                    float Total=0.f;
                    for (const FHairPoint& Sample : Skin)
                    {
                        const float D2=(Sample.Rest-P).SizeSquared();
                        if (D2>4.f) continue;
                        const float Influence=FMath::Square((4.f-D2)/(.16f+D2));
                        for (int32 I=0;I<4;++I) H.Delta[I]+=Sample.Delta[I]*Influence;
                        Total+=Influence;
                    }
                    if (Total>0.f)
                        for (auto& D : H.Delta) D/=Total;
                }
                for (int32 I=0;I<Indices.Num();I+=3)
                {
                    const UE::Geometry::FIndex3i Tri(Indices[I],Indices[I+1],Indices[I+2]);
                    const int32 T=Mesh.AppendTriangle(Tri);
                    if (T<0) return;
                    UV->SetTriangle(T,Tri);
                    Normals->SetTriangle(T,Tri);
                }
                auto* Copy=NewObject<UDynamicMeshComponent>(Rig.GetOwner());
                Copy->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Copy->SetDeferredCollisionUpdatesEnabled(true,false);
                Copy->SetGenerateOverlapEvents(false);
                Copy->SetCanEverAffectNavigation(false);
                Copy->SetMaterial(0,Cards->GetMaterial(0));
                Copy->SetMesh(MoveTemp(Mesh));
                Copy->SetupAttachment(&Rig,Cards->GetAttachSocketName());
                Copy->SetRelativeTransform(Cards->GetRelativeTransform());
                Copy->SetVisibility(false);
                Copy->RegisterComponent();
                Original=Cards;
                Moving=Copy;
            }

            void Follow(const TArray<float>& W)
            {
                // Use the final attenuated weight for both skin relief and the brow shape.
                if (LastFurrow!=W[Contempt])
                {
                    static const FName Furrow(TEXT("PortraitFurrow"));
                    LastFurrow=W[Contempt];
                    for (const auto& Skin : PortraitSkin)
                        if (auto* Layer=Skin.Get()) Layer->SetScalarParameterValue(Furrow,LastFurrow);
                }
                auto* Copy=Moving.Get();
                auto* Cards=Original.Get();
                if (!Copy || !Cards) return;
                const bool Active=W[Wary]+W[Contempt]+W[Smirk]+W[Flinch]>.001f;
                if (Active)
                {
                    auto* Mesh=Copy->GetMesh();
                    for (int32 V=0;V<Hair.Num();++V)
                    {
                        FVector3f P=Hair[V].Rest;
                        for (int32 I=0;I<4;++I) P+=Hair[V].Delta[I]*W[I];
                        Mesh->SetVertex(V,FVector(P));
                    }
                    Copy->FastNotifyPositionsUpdated();
                }
                Copy->SetVisibility(Active);
                Cards->SetVisibility(!Active);
            }
        };

        void Retire(FBank* Bank)
        {
            ENQUEUE_RENDER_COMMAND(ReleaseBookingExpressions)([Bank](FRHICommandListImmediate&)
            {
                if (Bank->MorphBuffers.IsInitialized()) Bank->MorphBuffers.ReleaseResource();
                delete Bank;
            });
        }

        FString File(const USkeletalMeshComponent& Rig)
        {
            const USkeletalMesh* Body=Rig.GetSkeletalMeshAsset();
            if (!Body) return {};
            const FString Mesh=Body->GetName();
            if (Mesh!=TEXT("SK_Model_F") && Mesh!=TEXT("SK_Model_M") &&
                Mesh!=TEXT("SK_Rider_F") && Mesh!=TEXT("SK_Rider_M")) return {};
            const TCHAR* Prefix=Mesh.EndsWith(TEXT("_F")) ? TEXT("RavenFace") : TEXT("HushFace");
            int32 Type=0;
            for (int32 I=1;I<=7;++I)
            {
                if (Rig.GetMorphTarget(FName(*FString::Printf(TEXT("%s%02d"),Prefix,I)))>.5f)
                {
                    Type=I;
                    break;
                }
            }
            return FPaths::ProjectContentDir()/TEXT("Pryors/Art/Booking/Faces")/
                FString::Printf(TEXT("%s_%02d.bin"),*Mesh,Type);
        }

        // Source points are in unmodified bind space. Match by position so every
        // corner split by the importer gets the same displacement on UV seams.
        FIntVector Cell(FVector3f P)
        {
            return FIntVector(FMath::RoundToInt(100.f*P.X),FMath::RoundToInt(100.f*P.Y),FMath::RoundToInt(100.f*P.Z));
        }

        bool Install(USkeletalMeshComponent& Rig)
        {
            const auto* Data=PryorsSkinSample::Lod(Rig);
            const FString Path=File(Rig);
            TArray<uint8> Bytes;
            if (!Data || Path.IsEmpty() || !FFileHelper::LoadFileToArray(Bytes,*Path,FILEREAD_Silent)) return false;
            constexpr int32 Stride=12+Count*9;
            if (Bytes.Num()<8 || FMemory::Memcmp(Bytes.GetData(),"PRYFACE1",8)!=0 ||
                (Bytes.Num()-8)%Stride!=0 || Bytes.Num()>1024*1024) return false;

            TMultiMap<FIntVector,int32> Points;
            for (int32 Offset=8;Offset<Bytes.Num();Offset+=Stride)
            {
                FVector3f P;
                FMemory::Memcpy(&P,Bytes.GetData()+Offset,12);
                if (P.ContainsNaN() || P.GetAbsMax()>300.f) return false;
                Points.Add(Cell(P),Offset);
            }

            FMorphTargetLODModel Models[Count];
            const FMorphTargetLODModel* Targets[Count];
            const auto& Buffer=Data->StaticVertexBuffers.PositionVertexBuffer;
            TSet<int32> Found;
            TArray<FHairPoint> Skin;
            TArray<FVector3f> Bind;
            if (Path.Contains(TEXT("_M_"))) PryorsSkinSample::Bind(Rig,Bind);
            for (uint32 V=0;V<Buffer.GetNumVertices();++V)
            {
                const FVector3f P=Buffer.VertexPosition(V);
                if (P.Z<150.f) continue;
                const FIntVector Key=Cell(P);
                float Best=.002f*.002f;
                int32 Match=INDEX_NONE;
                auto Try=[&](FIntVector Bucket)
                {
                    for (auto It=Points.CreateConstKeyIterator(Bucket);It;++It)
                    {
                        FVector3f Q;
                        FMemory::Memcpy(&Q,Bytes.GetData()+It.Value(),12);
                        const float Error=(P-Q).SizeSquared();
                        if (Error<Best) { Best=Error; Match=It.Value(); }
                    }
                };
                Try(Key);
                if (Match==INDEX_NONE)
                    for (int32 X=-1;X<=1;++X)
                        for (int32 Y=-1;Y<=1;++Y)
                            for (int32 Z=-1;Z<=1;++Z)
                                Try(Key+FIntVector(X,Y,Z));
                if (Match==INDEX_NONE) continue;
                FHairPoint* HairPoint=nullptr;
                if (Bind.IsValidIndex(V) && !Found.Contains(Match) && P.Z<168.f && P.Y>5.f)
                {
                    HairPoint=&Skin.AddDefaulted_GetRef();
                    HairPoint->Rest=Bind[V];
                    for (auto& D : HairPoint->Delta) D=FVector3f::ZeroVector;
                }
                Found.Add(Match);
                for (int32 I=0;I<Count;++I)
                {
                    const uint8* Entry=Bytes.GetData()+Match+12+9*I;
                    int16 D[3];
                    int8 N[3];
                    FMemory::Memcpy(D,Entry,6);
                    FMemory::Memcpy(N,Entry+6,3);
                    if (!(D[0] || D[1] || D[2] || N[0] || N[1] || N[2])) continue;
                    auto& Delta=Models[I].Vertices.AddDefaulted_GetRef();
                    Delta.SourceIdx=V;
                    Delta.PositionDelta=FVector3f(D[0],D[1],D[2])*.0001f;
                    if (HairPoint && I<4) HairPoint->Delta[I]=Delta.PositionDelta;
                    Delta.TangentZDelta=FVector3f(N[0],N[1],N[2])/63.f;
                }
            }
            if (!Points.Num() || Found.Num()!=Points.Num())
            {
                UE_LOG(LogTemp,Warning,TEXT("Booking face mismatch %d/%d in %s"),Found.Num(),Points.Num(),*Path);
                return false;
            }
            for (int32 I=0;I<Count;++I)
            {
                Models[I].NumVertices=Models[I].Vertices.Num();
                Models[I].NumBaseMeshVerts=Buffer.GetNumVertices();
                Targets[I]=&Models[I];
            }

            TSharedPtr<FBank> Bank=MakeShareable(new FBank,&Retire);
            Bank->Name=TEXT("BookingFace");
            auto& GPU=Bank->MorphBuffers;
            GPU.InitMorphResourcesStreaming(GMaxRHIShaderPlatform,Data->RenderSections,TConstArrayView<const FMorphTargetLODModel*>(Targets,Count),Buffer.GetNumVertices(),.01f);
            if (!GPU.IsMorphCPUDataValid() || GPU.GetNumMorphs()!=Count || !GPU.GetNumBatches()) return false;
            UE_LOG(LogTemp,Display,TEXT("Booking expressions %s points=%d GPU=%llu bytes"),*Path,Found.Num(),
                static_cast<unsigned long long>(GPU.GetMorphDataSizeInBytes()));
            Bank->Attach(Rig,Skin);
            BeginInitResource(&GPU);
            Rig.AddExternalMorphSet(0,SetId,Bank);
            Rig.RefreshExternalMorphTargetWeights(false);
            return Rig.HasExternalMorphSet(0,SetId);
        }
    }

    bool Available(const USkeletalMeshComponent& Rig)
    {
        if (Rig.HasExternalMorphSet(0,SetId)) return true;
        if (Rig.ComponentHasTag(TEXT("BookingFaceUnavailable"))) return false;
        const FString Path=File(Rig);
        return !Path.IsEmpty() && FPaths::FileExists(Path);
    }

    void Apply(USkeletalMeshComponent& Rig,const TMap<EPryorsMood,float>& Weights,float Closure,FVector2f Gaze)
    {
        static const FName Missing(TEXT("BookingFaceUnavailable"));
        if (!Rig.HasExternalMorphSet(0,SetId))
        {
            if (Rig.ComponentHasTag(Missing)) return;
            if (!Install(Rig)) { Rig.ComponentTags.AddUnique(Missing); return; }
        }
        if (!Rig.IsValidExternalMorphSetLODIndex(0)) return;
        auto& External=Rig.GetExternalMorphWeights(0);
        auto* Set=External.MorphSets.Find(SetId);
        if (!Set || Set->Weights.Num()!=Count) return;
        auto& W=Set->Weights;
        auto Unit=[](float X){ return FMath::IsFinite(X) ? FMath::Clamp(X,0.f,1.f) : 0.f; };
        W[Flinch]=Unit(Weights.FindRef(EPryorsMood::Flinch));
        W[Blink]=FMath::Max(0.f,Unit(Closure)-W[Flinch]);
        const float Open=1.f-W[Blink]-W[Flinch];
        W[Wary]=Unit(Weights.FindRef(EPryorsMood::Wary));
        W[Contempt]=Unit(Weights.FindRef(EPryorsMood::Contempt));
        W[Smirk]=Unit(Weights.FindRef(EPryorsMood::Smirk));
        const float Scale=Open/FMath::Max(1.f,W[Wary]+W[Contempt]+W[Smirk]);
        W[Wary]*=Scale;
        W[Contempt]*=Scale;
        W[Smirk]*=Scale;
        W[Right]=Open*Unit(Gaze.X/10.f);
        W[Left]=Open*Unit(-Gaze.X/10.f);
        W[Up]=Open*Unit(Gaze.Y/7.f);
        W[Down]=Open*Unit(-Gaze.Y/7.f);
        static_cast<FBank*>(Rig.GetExternalMorphSets(0).FindChecked(SetId).Get())->Follow(W);
        External.UpdateNumActiveMorphTargets();
        Rig.MarkRenderDynamicDataDirty();
    }
}
