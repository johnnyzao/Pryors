#pragma once

#include "Camera/PlayerCameraManager.h"
#include "Components/DynamicMeshComponent.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "GameFramework/PlayerController.h"

// A single translucent batch per world. The atlas has a soft dust tile and a solid swatch.
// Fragments move in world space. Only their projected faces follow the viewer.
struct FNaturalImpact
{
    enum EFinish : uint8 { Wall, Rock, Timber, Steel, Pane, Panel, Window, Tyre, Lamp, Unknown };
    struct FRecipe
    {
        int32 Count, Sparks, Clouds;
        float Speed, Life, Width, Length, Hang, Spread, Opacity;
        uint32 Tint;
    };
    static EFinish Finish(uint8 Surface,bool Bodywork,bool Rubber,bool Light)
    {
        using namespace PryorsContact;
        if (Rubber) return Tyre;
        if (Light) return Lamp;
        if (Look(Surface)==Glass) return Bodywork ? Window : Pane;
        if (Bodywork) return Panel;
        switch (Surface)
        {
        case Brick: return Wall;
        case Stone: return Rock;
        case Metal: return Steel;
        case Wood: return Timber;
        default: return Unknown;
        }
    }

    struct FParticle
    {
        FVector Origin,Velocity;
        FVector3f Tint;
        float Age=0,Life=0,Radius=0,Aspect=0,Angle=0,Spin=0,Opacity=0;
        bool Hot=false;
    };
    static constexpr int32 Clouds=72, Pieces=384;
    FParticle Slots[Clouds+Pieces];
    int32 NextCloud=0,NextPiece=0,Serial=0,Visible=0;
    bool Pending=false;
    TWeakObjectPtr<UDynamicMeshComponent> Batch;

    void Start(AActor& Owner)
    {
        using namespace UE::Geometry;
        auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Effects/Drift/M_DriftSurfaces.M_DriftSurfaces"));
        if (!ensure(Material)) return;
        auto* C=NewObject<UDynamicMeshComponent>(&Owner);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetDeferredCollisionUpdatesEnabled(true,false);
        C->SetGenerateOverlapEvents(false);
        C->SetCanEverAffectNavigation(false);
        C->SetCastShadow(false);
        C->SetMaterial(0,Material);
        FDynamicMesh3 Mesh;
        Mesh.EnableAttributes();
        Mesh.Attributes()->EnablePrimaryColors();
        auto* UV=Mesh.Attributes()->PrimaryUV();
        auto* Colors=Mesh.Attributes()->PrimaryColors();
        for (int32 I=0;I<Clouds+Pieces;++I)
        {
            for (int32 J=0;J<4;++J)
            {
                Mesh.AppendVertex(FVector::ZeroVector);
                UV->AppendElement(I<Clouds ? FVector2f(J&1 ? .749f : .626f,J<2 ? .002f : .998f) : FVector2f(.8125f,.5f));
                Colors->AppendElement(FVector4f(0,0,0,0));
            }
            const int32 K=I*4;
            for (FIndex3i Tri : {FIndex3i(K,K+1,K+2),FIndex3i(K+2,K+1,K+3)})
            {
                const int32 Id=Mesh.AppendTriangle(Tri);
                UV->SetTriangle(Id,Tri);
                Colors->SetTriangle(Id,Tri);
            }
        }
        C->SetMesh(MoveTemp(Mesh));
        C->SetVisibility(false);
        C->RegisterComponent();
        Batch=C;
    }

    void Emit(EFinish Type,FVector Point,FVector Normal)
    {
        static constexpr FRecipe Recipes[]={
            // Chips, sparks, puffs, cm/s, life, half width, aspect, dust life, radius, alpha, tint.
            {43,0,7,310,.42f,1.35f,1.3f,1.24f,23,.46f,0xdbcab0},
            {32,0,5,275,.44f,2.25f,1.35f,.83f,19,.36f,0xb5afa3},
            {44,0,5,305,.40f,.69f,4.2f,.77f,16,.34f,0xd4ac70},
            {13,9,0,280,.26f,.74f,1.4f,0,0,0,0x999e9e},
            {21,0,1,345,.38f,1.32f,1.9f,.24f,10,.17f,0xc3dce2},
            {19,5,0,255,.26f,.87f,1.5f,0,0,0,0x849292},
            {32,0,1,350,.35f,.86f,1.17f,.25f,12,.18f,0xb5d0d5},
            {8,0,0,125,.18f,.76f,1.8f,0,0,0,0x343333},
            {17,0,0,330,.32f,1.15f,1.6f,0,0,0,0xe3e6e2},
            {9,0,1,180,.25f,.73f,1.4f,.33f,9,.2f,0x9b9589}
        };
        Pending=true;
        const auto& R=Recipes[Type];
        FRandomStream Dice(HashCombineFast(GetTypeHash(Point),uint32(++Serial)));
        FVector Side,Up;
        Normal.FindBestAxisVectors(Up,Side);
        if (FMath::Abs(Normal.Z)<.95)
        {
            Side=FVector::CrossProduct(FVector::UpVector,Normal).GetSafeNormal();
            Up=FVector::CrossProduct(Normal,Side);
        }
        const float Fan=Dice.FRand()<.5f ? -1.f : 1.f;
        const FLinearColor Color=FLinearColor::FromSRGBColor(FColor(uint8(R.Tint>>16),uint8(R.Tint>>8),uint8(R.Tint)));
        const FVector3f Tint(Color.R,Color.G,Color.B);
        for (int32 I=0;I<R.Clouds+R.Count;++I)
        {
            const bool Dust=I<R.Clouds;
            const int32 N=I-R.Clouds;
            const bool Fine=(Type==Timber && N>10)||(Type==Wall && N>12)||(Type==Rock && N>15);
            auto& P=Slots[Dust ? NextCloud : Clouds+NextPiece];
            if (Dust) NextCloud=(NextCloud+1)%Clouds;
            else NextPiece=(NextPiece+1)%Pieces;
            P.Hot=!Dust && N<R.Sparks;
            P.Origin=Point+Normal*1.6;
            P.Age=-(Type==Rock && N>=0 && N%3==0 ? Dice.FRand()*.08f : 0.f);
            P.Life=(Dust ? R.Hang : P.Hot ? .165f : R.Life)*Dice.FRandRange(.74f,1.21f);
            P.Angle=Dice.FRand()*2*PI;
            P.Spin=Dice.FRandRange(-15.f,15.f)*(Dust ? .04f : 1.f);
            P.Opacity=Dust ? R.Opacity : 1.f;
            P.Tint=Tint*Dice.FRandRange(.54f,1.25f);
            if (Type==Panel && !P.Hot && N%2) P.Tint=FVector3f(.03f,.085f,.1f);
            const float A=P.Hot ? Dice.FRandRange(-.48f,.65f) : P.Angle;
            FVector Radial=Side*(FMath::Cos(A)*(P.Hot ? Fan : 1.f))+Up*FMath::Sin(A);
            if (Type==Timber && !Fine) Radial=Up*(I%2 ? 1. : -1.)+Side*Dice.FRandRange(-.52f,.52f);
            if (Dust)
            {
                P.Velocity=(Radial*Dice.FRandRange(.12f,.86f)+Normal*.58)*R.Spread;
                P.Radius=R.Spread*Dice.FRandRange(.5f,1.18f);
                P.Aspect=Type==Timber ? 1.42f : 1.1f;
            }
            else
            {
                P.Velocity=(Radial+Normal*Dice.FRandRange(.32f,.92f)+FVector::UpVector*.28).GetSafeNormal()
                    *Dice.FRandRange(.49f,1.46f)*(P.Hot ? 760.f : R.Speed);
                P.Radius=P.Hot ? .24f : (Fine ? .32f : R.Width)*Dice.FRandRange(.42f,1.24f);
                P.Aspect=Fine ? 1.f : R.Length;
            }
        }
    }

    void Clear()
    {
        for (auto& P:Slots) P.Life=0;
        if (Batch.IsValid())
        {
            auto* Mesh=Batch->GetMesh();
            for (int32 I=0;I<Mesh->VertexCount();++I) Mesh->SetVertex(I,FVector::ZeroVector);
        }
        Pending=false;
        Visible=0;
        if (Batch.IsValid()) Batch->SetVisibility(false);
    }

    bool Draw(float Dt,const FRotator& View)
    {
        if (!Pending || !Batch.IsValid()) return false;
        auto* Mesh=Batch->GetMesh();
        auto* Colors=Mesh->Attributes()->PrimaryColors();
        const FVector Right=View.RotateVector(FVector::RightVector),Up=View.RotateVector(FVector::UpVector);
        Visible=0;
        bool Active=false;
        for (int32 I=0;I<Clouds+Pieces;++I)
        {
            auto& P=Slots[I];
            const int32 K=4*I;
            if (P.Life<=0) continue;
            const float T=P.Age;
            P.Age+=Dt;
            if (T<0 || T>=P.Life)
            {
                for (int32 J=0;J<4;++J) Mesh->SetVertex(K+J,P.Origin);
                if (T>=0) P.Life=0;
                else Active=true;
                continue;
            }
            ++Visible;
            Active=true;
            const float Q=T/P.Life;
            const bool Dust=I<Clouds;
            const float Fade=Dust ? FMath::Square(1-Q) : FMath::Min(1.f,(1-Q)*3.2f);
            const float Angle=P.Angle+T*P.Spin;
            const float Size=P.Radius*(Dust ? .34f+1.25f*Q : 1.f);
            FVector A=(Right*FMath::Cos(Angle)+Up*FMath::Sin(Angle))*Size*P.Aspect;
            FVector B=(Up*FMath::Cos(Angle)-Right*FMath::Sin(Angle))*Size;
            const FVector Centre=P.Origin+(Dust ? P.Velocity*(1-FMath::Exp(-5*Q))+FVector::UpVector*Q*14 :
                P.Velocity*T-FVector::UpVector*(490*T*T));
            if (P.Hot)
            {
                A=(P.Velocity-FVector::UpVector*(980*T))*.008;
                B=FVector::CrossProduct(View.Vector(),A).GetSafeNormal()*Size;
            }
            for (int32 J=0;J<4;++J)
            {
                const bool Tip=J&1;
                const double Width=Tip || Dust ? 1. : P.Hot ? .09 : .35;
                Mesh->SetVertex(K+J,Centre+(Tip ? A : -A)+(J<2 ? B : -B)*Width);
                const FVector3f Color=P.Hot ? (Tip ? FVector3f(1,.83f,.47f) : FVector3f(.93f,.21f,.02f)) :
                    P.Tint*(Tip || Dust ? 1.f : .53f);
                Colors->SetElement(K+J,FVector4f(Color,P.Opacity*Fade));
            }
        }
        Batch->SetVisibility(Visible>0);
        if (Visible) Batch->FastNotifyPositionsUpdated(false,true,false);
        Pending=Active;
        return Active;
    }
};
