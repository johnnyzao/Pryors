#include "PryorsGameState.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace PryorsMist
{
    // Stamp the approved splash and soft mist once, sharing both masks across the pool.
    UTexture2D* Mask(bool Soft)
    {
        constexpr int N=192;
        TArray<FColor> Pixels;
        Pixels.Init(FColor(255,255,255,0),N*N);
        FRandomStream Rand(Soft ? 73 : 23);
        for (int I=0;I<(Soft ? 1250 : 125);++I)
        {
            const float A=Rand.FRand()*2*PI,R=FMath::Pow(Rand.FRand(),1.7f)*74;
            const float C=FMath::Cos(A),S=FMath::Sin(A);
            const float X=96+C*R,Y=96+S*R*(.58f+.18f*FMath::Sin(3*A));
            const float W=Soft ? Rand.FRandRange(2,18) : Rand.FRandRange(1.5f,13.5f);
            const float H=Soft ? W : .5f+Rand.FRand()*FMath::Max(.5f,6.5f-R*.092f);
            const float Alpha=Soft ? .08f : Rand.FRandRange(.35f,1);
            const int Extent=FMath::CeilToInt(FMath::Max(W,H))+1;
            for (int V=int(Y)-Extent;V<=int(Y)+Extent;++V)
            for (int U=int(X)-Extent;U<=int(X)+Extent;++U)
            {
                if (U<0 || U>=N || V<0 || V>=N) continue;
                const float D=FMath::Square(((U-X)*C+(V-Y)*S)/W)+FMath::Square(((V-Y)*C-(U-X)*S)/H);
                if (D>=1) continue;
                auto& Opacity=Pixels[V*N+U].A;
                Opacity+=uint8(FMath::RoundToInt((255-Opacity)*Alpha*(Soft ? 1-FMath::Sqrt(D) : 1)));
            }
        }
        const TConstArrayView64<uint8> Bytes(reinterpret_cast<const uint8*>(Pixels.GetData()),Pixels.Num()*sizeof(FColor));
        auto* Texture=UTexture2D::CreateTransient(N,N,PF_B8G8R8A8,NAME_None,Bytes);
        if (Texture) Texture->UpdateResource();
        return Texture;
    }

    struct FBurst
    {
        UStaticMeshComponent* Layers[2]{};
        FVector Origin,Out;
        float Age=1,Scale=1,Spin=0;
        int32 Seed=0;
    };

    APlayerCameraManager* Camera(UWorld* World)
    {
        auto* PC=World->GetFirstPlayerController();
        return PC ? PC->PlayerCameraManager.Get() : nullptr;
    }
}

struct FPryorsMistPool
{
    PryorsMist::FBurst Bursts[12];
    UInstancedStaticMeshComponent* Drops=nullptr;
    TArray<FTransform> Transforms;
    int32 Next=0;

    // Registered components belong to the game state and retain their materials and textures.
    bool Prepare(APryorsGameState* Owner)
    {
        auto* Plane=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane"));
        auto* Bead=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Clay/SM_Soap"));
        auto* Red=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Caldera/M_Gloss"));
        auto* Pass=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineMaterials/Widget3DPassThrough_Translucent"));
        UTexture2D* Masks[]={PryorsMist::Mask(false),PryorsMist::Mask(true)};
        if (!Plane || !Bead || !Red || !Pass || !Masks[0] || !Masks[1]) return false;
        auto Configure=[](UStaticMeshComponent* Part,UStaticMesh* Mesh)
        {
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(false);
            Part->SetStaticMesh(Mesh);
            Part->SetVisibility(false);
        };
        Drops=NewObject<UInstancedStaticMeshComponent>(Owner);
        Configure(Drops,Bead);
        auto* BeadPaint=Drops->CreateDynamicMaterialInstance(0,Red);
        BeadPaint->SetVectorParameterValue(TEXT("Tint"),FLinearColor::FromSRGBColor(FColor(112,4,8)));
        Drops->RegisterComponent();
        for (auto& Burst:Bursts)
        for (int I=0;I<2;++I)
        {
            auto* Layer=NewObject<UStaticMeshComponent>(Owner);
            Configure(Layer,Plane);
            auto* Mat=Layer->CreateDynamicMaterialInstance(0,Pass);
            Mat->SetTextureParameterValue(TEXT("SlateUI"),Masks[I]);
            Mat->SetScalarParameterValue(TEXT("OpacityFromTexture"),1.f);
            Mat->SetVectorParameterValue(TEXT("BackColor"),FLinearColor::Transparent);
            Layer->SetTranslucentSortPriority(2-I);
            Layer->RegisterComponent();
            Burst.Layers[I]=Layer;
        }
        return true;
    }

    void Draw(PryorsMist::FBurst& Burst,FVector Eye)
    {
        const float Age=Burst.Age,Size=Burst.Scale;
        const FVector Side=FVector::CrossProduct(Burst.Out,FVector::UpVector).GetSafeNormal();
        for (int I=0;I<2;++I)
        {
            auto* Layer=Burst.Layers[I];
            const float F=Age/(I ? .31f : .116f);
            Layer->SetVisibility(F<1);
            if (F>=1) continue;
            const float Width=(I ? 48.f : 30.f)*(1-.6f*FMath::Pow(1-F,3.f))*Size;
            const FVector P=Burst.Origin+Burst.Out*(1+7*F)+Side*(2.24*F)+FVector(0,0,2*F);
            const FQuat Face=FRotationMatrix::MakeFromZX(Eye-P,Side).ToQuat();
            Layer->SetWorldTransform(FTransform(Face*FQuat(FVector::UpVector,Burst.Spin),P,FVector(Width*.01,Width*.01,1)));
            FLinearColor Tint=FLinearColor::FromSRGBColor(I ? FColor(139,22,23) : FColor(115,7,9));
            Tint.A=FMath::Min(1.f,FMath::Pow(1-F,1.35f)*(I ? 1.242f : 1.f));
            CastChecked<UMaterialInstanceDynamic>(Layer->GetMaterial(0))->SetVectorParameterValue(TEXT("TintColorAndOpacity"),Tint);
        }
        const float Drag=FMath::Exp(-5*Age);
        const FVector Unit=Drops->GetStaticMesh()->GetBounds().BoxExtent;
        FRandomStream Rand(Burst.Seed);
        for (int I=0;I<61;++I)
        {
            const bool Streak=I<8;
            const float X=Rand.FRandRange(-1,1),Y=Rand.FRandRange(-1,1),Z=Rand.FRand();
            const float D=Rand.FRand(),L=Rand.FRand(),Q=Rand.FRand();
            const float F=Age/(.61f*(Streak ? .13f+.16f*L : .32f+.68f*L));
            if (F>=1) continue;
            const FVector V=(Side*(X+.16)+FVector::UpVector*(Y*.83+.19)+Burst.Out*(.18+Z*.66))*
                ((Streak ? 155 : 52)*(1+Q*1.5)*Size);
            const float G=Streak ? 120 : 230;
            const FVector P=Burst.Origin+V*((1-Drag)/5)-FVector(0,0,G*Age*Age);
            const float Radius=(.09f+D*D*.42f)*(1-F*F)*Size;
            const float Length=Radius*(Streak ? 8+10*L : 1.15f+1.6f*(1-F));
            Transforms.Emplace((V*Drag-FVector(0,0,2*G*Age)).Rotation(),P,FVector(Length,Radius,Radius)/Unit);
        }
    }
};

void APryorsGameState::ShowBloodMist(FVector Point,FVector Outward,bool bHead)
{
    auto* View=PryorsMist::Camera(GetWorld());
    if (!View || FVector::DistSquared(View->GetCameraLocation(),Point)>FMath::Square(5400.)) return;
    if (!MistPool)
    {
        MistPool=MakeShared<FPryorsMistPool>();
        if (!MistPool->Prepare(this)) { MistPool.Reset(); return; }
    }
    auto& Pool=*MistPool;
    auto& Burst=Pool.Bursts[Pool.Next];
    Pool.Next=(Pool.Next+1)%UE_ARRAY_COUNT(Pool.Bursts);
    Burst.Origin=Point;
    Burst.Out=Outward.GetSafeNormal2D(UE_SMALL_NUMBER,FVector::ForwardVector);
    Burst.Scale=1.18f*(bHead ? .74f : 1.f);
    for (const auto& Other:Pool.Bursts)
        if (Other.Age<.15f && FVector::DistSquared(Point,Other.Origin)<6400.) { Burst.Scale*=.84f; break; }
    Burst.Seed=GetTypeHash(Point)^int32(GFrameCounter);
    Burst.Spin=FRandomStream(Burst.Seed).FRandRange(-.48f,.48f);
    Burst.Age=0;
    SetActorTickEnabled(true);
}

bool APryorsGameState::UpdateBloodMist(float Dt)
{
    if (!MistPool) return false;
    auto& Pool=*MistPool;
    auto* View=PryorsMist::Camera(GetWorld());
    Pool.Transforms.Reset();
    bool Active=false;
    for (auto& Burst:Pool.Bursts)
    {
        if (Burst.Age>=.61f) continue;
        if (!View) Burst.Age=.61f;
        // Preserve the contact on the first rendered frame even after a loading hitch.
        else Burst.Age+=Burst.Age==0 ? FMath::Min(Dt,1.f/60.f) : Dt;
        if (Burst.Age<.61f)
        {
            Pool.Draw(Burst,View->GetCameraLocation());
            Active=true;
        }
        else for (auto* Layer:Burst.Layers) Layer->SetVisibility(false);
    }
    auto* Drops=Pool.Drops;
    const int32 Count=Pool.Transforms.Num();
    if (Count)
    {
        while (Drops->GetInstanceCount()<Count) Drops->AddInstance(FTransform::Identity);
        Pool.Transforms.SetNum(Drops->GetInstanceCount(),EAllowShrinking::No);
        for (int I=Count;I<Pool.Transforms.Num();++I) Pool.Transforms[I]=FTransform(FQuat::Identity,Pool.Transforms[0].GetLocation(),FVector::ZeroVector);
        Drops->BatchUpdateInstancesTransforms(0,Pool.Transforms,true,true,true);
    }
    Drops->SetVisibility(Count>0);
    return Active;
}
