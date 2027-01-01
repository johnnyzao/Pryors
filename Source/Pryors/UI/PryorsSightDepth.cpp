#include "PryorsSight.h"
#include "PryorsCharacter.h"
#include "EngineModule.h"
#include "GlobalShader.h"
#include "Misc/App.h"
#include "Misc/CoreDelegates.h"
#include "RendererInterface.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RHIGPUReadback.h"
#include "RenderingThread.h"
#include "UObject/ObjectKey.h"

namespace
{
    // FRHIGPUTextureReadback reuses the first staging extent for every copy.
    constexpr int32 MaxSamples=192;
    // One small asynchronous readback for all potential tags. Masked leaves and
    // opaque props write scene depth even when they have no physics collision.
    struct FProbe
    {
        FObjectKey Target;
        int32 Sample;
        FVector Eye,Point;
        uint64 Frame;
        double MinDepth=0,MaxDepth=0;
        bool bVisible=false;
    };
    struct FDepthBatch
    {
        FCriticalSection Mutex;
        TArray<FProbe> Requests,Results,Pending;
        TUniquePtr<FRHIGPUTextureReadback> Readback;
        FDelegateHandle Handle;
        uint32 Submitted=0;

        void Render(FPostOpaqueRenderParameters& Params)
        {
            if (!Params.DepthTexture || Params.DepthTexture->Desc.NumSamples!=1) return;
            if (!Pending.IsEmpty())
            {
                if (Submitted==GFrameNumberRenderThread || !Readback->IsReady()) return;
                int32 Pitch=0;
                const float* Data=static_cast<const float*>(Readback->Lock(Pitch));
                if (Data)
                {
                    for (int32 I=0;I<Pending.Num();++I)
                    {
                        FProbe& P=Pending[I];
                        int32 Matches=0;
                        for (int32 Y=0;Y<3;++Y)
                            for (int32 X=0;X<3;++X)
                            {
                                const float Z=Data[Y*Pitch+I*3+X];
                                Matches+=Z>=P.MinDepth && Z<=P.MaxDepth;
                            }
                        P.bVisible=Matches>=3;
                    }
                    Readback->Unlock();
                }
                FScopeLock Lock(&Mutex);
                Results=MoveTemp(Pending);
            }

            TArray<FProbe> Work;
            {
                FScopeLock Lock(&Mutex);
                if (Requests.IsEmpty()) return;
                const FVector Camera=Params.ViewMatrix.InverseTransformPosition(FVector::ZeroVector);
                if (FVector::DistSquared(Camera,Requests.Last().Eye)>FMath::Square(80.)) return;
                Work=MoveTemp(Requests);
            }
            const FIntRect Rect=Params.ViewportRect;
            const FMatrix VP=Params.ViewMatrix*Params.ProjMatrix;
            FRDGBuilder& Graph=*Params.GraphBuilder;
            FRDGTextureRef Strip=nullptr;
            for (FProbe& P:Work)
            {
                const FVector4 Clip=VP.TransformPosition(P.Point);
                if (Clip.W<=1.) continue;
                const int32 X=Rect.Min.X+FMath::FloorToInt((.5+.5*Clip.X/Clip.W)*Rect.Width());
                const int32 Y=Rect.Min.Y+FMath::FloorToInt((.5-.5*Clip.Y/Clip.W)*Rect.Height());
                if (X<=Rect.Min.X || Y<=Rect.Min.Y || X>=Rect.Max.X-1 || Y>=Rect.Max.Y-1) continue;
                // Body samples lie inside the pose. Reject nearer cover and empty background.
                const auto Depth=[&](double Distance)
                {
                    return Params.ProjMatrix.M[2][2]+Params.ProjMatrix.M[3][2]/FMath::Max(1.,Distance);
                };
                P.MinDepth=Depth(Clip.W+22.);
                P.MaxDepth=Depth(Clip.W+(P.Sample==3 ? -18. : -32.));
                if (!Strip)
                {
                    Strip=Graph.CreateTexture(FRDGTextureDesc::Create2D(FIntPoint(MaxSamples*3,3),PF_R32_FLOAT,
                        FClearValueBinding::Black,TexCreate_RenderTargetable|TexCreate_ShaderResource),TEXT("Pryors.Sight"));
                    AddClearRenderTargetPass(Graph,Strip);
                }
                FRDGDrawTextureInfo Info;
                Info.DestPosition=FIntPoint(Pending.Num()*3,0);
                // DrawTexturePS adds the offset to absolute SV_Position in the strip.
                Info.SourcePosition=FIntPoint(X-1,Y-1)-Info.DestPosition;
                Info.Size=FIntPoint(3,3);
                AddDrawTexturePass(Graph,GetGlobalShaderMap(GMaxRHIFeatureLevel),Params.DepthTexture,Strip,Info);
                Pending.Add(P);
            }
            if (!Strip) return;
            if (!Readback) Readback=MakeUnique<FRHIGPUTextureReadback>(TEXT("Pryors.Sight"));
            Submitted=GFrameNumberRenderThread;
            AddEnqueueCopyPass(Graph,Readback.Get(),Strip);
        }
    };
}

bool PryorsSight::OnScreen(const APryorsCharacter& Target,FVector Eye,FVector Point,int32 Sample)
{
    if (!FApp::CanEverRender() || GUsingNullRHI) return true;
    static FDepthBatch Batch;
    if (!Batch.Handle.IsValid())
    {
        Batch.Handle=GetRendererModule().RegisterPostOpaqueRenderDelegate(
            FPostOpaqueRenderDelegate::CreateRaw(&Batch,&FDepthBatch::Render));
        FCoreDelegates::OnEnginePreExit.AddLambda([]()
        {
            GetRendererModule().RemovePostOpaqueRenderDelegate(Batch.Handle);
            FlushRenderingCommands();
            Batch.Readback.Reset();
        });
    }
    const FObjectKey Key(&Target);
    const auto Same=[&](const FProbe& P){return P.Target==Key && P.Sample==Sample;};
    FScopeLock Lock(&Batch.Mutex);
    if (!Batch.Requests.IsEmpty() && Batch.Requests.Last().Frame!=GFrameCounter) Batch.Requests.Reset();
    if (Batch.Requests.Num()<MaxSamples && !Batch.Requests.ContainsByPredicate(Same))
        Batch.Requests.Add({Key,Sample,Eye,Point,GFrameCounter});
    const FProbe* Previous=Batch.Results.FindByPredicate(Same);
    return Previous && Previous->bVisible && Previous->Frame+6>=GFrameCounter &&
        FVector::DistSquared(Eye,Previous->Eye)<FMath::Square(100.) &&
        FVector::DistSquared(Point,Previous->Point)<FMath::Square(100.);
}
