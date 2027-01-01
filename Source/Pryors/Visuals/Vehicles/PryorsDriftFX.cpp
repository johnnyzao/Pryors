#include "PryorsCar.h"
#include "PryorsSight.h"
#include "PryorsDriftSurface.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DynamicMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "UnrealClient.h"

// One world-space batch per sliding car. Only visible motion feeds it, never prediction replay.
struct FPryorsDriftFX
{
    using EFloor=PryorsDrift::EFloor;
    struct FProfile
    {
        float Ink, Density, Life, Spread, Rise, HalfWidth;
        FVector3f Rubber, Dust;
    };
    static FVector3f Tint(uint32 RGB)
    {
        const auto Color=FLinearColor::FromSRGBColor(FColor(uint8(RGB>>16),uint8(RGB>>8),uint8(RGB)));
        return FVector3f(Color.R,Color.G,Color.B);
    }
    static const FProfile& Profile(EFloor Floor)
    {
        // Natural: seconds, centimetres and linear tints. Tile order matches EFloor.
        static const FProfile Profiles[]={
            {.66f,.230f,1.12f, .95f,42,10.30f,Tint(0x100f0e),Tint(0xe6e5e1)},
            {.47f,.113f, .72f, .68f,28,10.15f,Tint(0x29251f),Tint(0xddd9d2)},
            {.78f,.320f,1.52f,1.12f,61,13.75f,Tint(0x382316),Tint(0xc69b6b)},
            {.71f,.390f,1.13f,1.19f,32,16.75f,Tint(0x80613d),Tint(0xe4c795)},
            // Grass keeps its crushed track and clumps, with the same tyre smoke as asphalt.
            {.90f,.230f,1.12f, .95f,42,14.75f,Tint(0x352911),Tint(0xe6e5e1)}
        };
        return Profiles[int32(Floor)];
    }
    static constexpr int32 Tracks=480, Clouds=112, Pieces=260;
    // The smoke tile borders opaque debris. Coarse mip filtering can sample
    // that neighbour. Fade the outer strip independently of texture residency.
    static constexpr float CloudAxis[]={0.f,.125f,.875f,1.f};
    static constexpr int32 CloudSide=UE_ARRAY_COUNT(CloudAxis);
    static constexpr int32 CloudStride=CloudSide*CloudSide;
    static constexpr int32 DebrisStart=4*Tracks+CloudStride*Clouds;
    struct FContact
    {
        FVector Point, Edge;
        float Time=0, Alpha=0, NextPuff=0, NextPiece=0;
        EFloor Floor=EFloor::Asphalt;
        bool Valid=false;
    };
    struct FMark { float End=0, StartAlpha=0, EndAlpha=0; EFloor Floor; };
    struct FPuff { FVector Point; float End=0, Heat=0, U=0, V=0, Angle=0; EFloor Floor; };
    struct FPiece
    {
        FVector Point, Velocity, Size, Spin;
        FVector3f Color;
        float Birth=-1;
    };
    FContact Rear[2];
    FMark Marks[Tracks];
    FPuff Smoke[Clouds];
    FPiece Spray[Pieces];
    int32 MarkIndex=0, PuffIndex=0, PieceIndex=0;
    float Time=0, LastEmission=0;
    TWeakObjectPtr<UDynamicMeshComponent> Batch;
    FRandomStream Noise{561};
#if !UE_BUILD_SHIPPING
    int32 Floors[2]={}, MixedFrames=0;
    bool Reported=false;
#endif

    void Start(APryorsCar& Car)
    {
        using namespace UE::Geometry;
        auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Effects/Drift/M_DriftSurfaces.M_DriftSurfaces"));
        if (!Material) return;
        auto* C=NewObject<UDynamicMeshComponent>(&Car);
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
        for (int32 I=0;I<Tracks+Clouds+Pieces;++I)
        {
            const bool Solid=I>=Tracks+Clouds;
            const bool Cloud=I>=Tracks && !Solid;
            const int32 Side=Cloud ? CloudSide : 2;
            const int32 K=Mesh.VertexCount();
            for (int32 J=0;J<Side*Side;++J)
            {
                Mesh.AppendVertex(Car.GetActorLocation());
                const FVector2f Tile=Cloud ?
                    FVector2f(.626f+.123f*CloudAxis[J%Side],.002f+.996f*CloudAxis[J/Side]) :
                    FVector2f(.8125f,.5f);
                UV->AppendElement(Tile);
                Colors->AppendElement(FVector4f(0,0,0,0));
            }
            auto Face=[&](FIndex3i Tri)
            {
                const int32 Id=Mesh.AppendTriangle(Tri);
                UV->SetTriangle(Id,Tri);
                Colors->SetTriangle(Id,Tri);
            };
            for (int32 Row=0;Row<Side-1;++Row)
                for (int32 Col=0;Col<Side-1;++Col)
                {
                    const int32 V=K+Row*Side+Col;
                    Face({V,V+1,V+Side});
                    Face({V+Side,V+1,V+Side+1});
                }
            if (Solid)
            {
                Face({K,K+2,K+3});
                Face({K,K+3,K+1});
            }
        }
        C->SetMesh(MoveTemp(Mesh));
        C->RegisterComponent();
        Batch=C;
    }

    void Segment(FVector From,FVector To,FVector First,FVector Last,float A,float B,float Start,float End,EFloor Floor)
    {
        auto* Mesh=Batch->GetMesh();
        auto* UV=Mesh->Attributes()->PrimaryUV();
        const int32 K=4*MarkIndex;
        const float V=FMath::Frac(Start*3.f);
        for (int32 J=0;J<4;++J)
        {
            const float X=(float(Floor)+(J&1 ? .992f : .008f))*.125f;
            UV->SetElement(K+J,FVector2f(X,J<2 ? V : V+(End-Start)*3.f));
        }
        Mesh->SetVertex(K,From-First);
        Mesh->SetVertex(K+1,From+First);
        Mesh->SetVertex(K+2,To-Last);
        Mesh->SetVertex(K+3,To+Last);
        Marks[MarkIndex]={Time+8.f,A,B,Floor};
        MarkIndex=(MarkIndex+1)%Tracks;
    }

    void Scatter(EFloor Floor,int32 Side,FVector Point,FVector Right,float Birth,float Heat)
    {
        if (Floor<EFloor::Dirt) return;
        const float U=Noise.FRand(), V=Noise.FRand(), W=Noise.FRand();
        if (Heat<U*.92f+.08f || (Floor==EFloor::Dirt && W<.46f)) return;
        const bool Grass=Floor==EFloor::Grass, Sand=Floor==EFloor::Sand;
        const float Lift=(Sand ? 165.f : Grass ? 245.f : 205.f)*(.37f+V)*Heat;
        const FVector Velocity=Right.Cross(FVector::UpVector)*(-130.-270.*U)
            +Right*((Side ? 1. : -1.)*(W-.2)*200.)+FVector(0,0,Lift);
        const double Radius=(Sand ? 1.5 : Grass ? 3.3 : 2.6)*(.38+W);
        const auto Color=Tint(Sand ? 0xcba977 : !Grass ? 0x694730 : W>.32f ? 0x738142 : 0x45381d);
        Spray[PieceIndex]={Point,Velocity,FVector(Grass ? 1.95 : 1.,.69,Grass ? .3 : .73)*Radius,
            FVector(5*U,4*V,5*W),Color*(.64f+.6f*V),Birth};
        PieceIndex=(PieceIndex+1)%Pieces;
    }

    void Emit(int32 Side,FVector Point,FVector Normal,FVector Right,float Heat,float Dt,EFloor Floor)
    {
        auto& Prev=Rear[Side];
        const FVector Delta=Prev.Valid ? Point-Prev.Point : FVector::ZeroVector;
        const double Distance=Delta.Size();
        const auto& Spec=Profile(Floor);
        if (!Prev.Valid || Distance>FMath::Max(150.f,Dt*5500.f) || FMath::Abs(Delta.Z)>Distance*.65)
        {
            Prev={Point,Right*Spec.HalfWidth,Time,0,Time,Time,Floor,true};
            return;
        }
        if (Distance<10.) return;
        const float Width=Spec.HalfWidth*(Floor>=EFloor::Dirt ? .92f+.19f*Noise.FRand() : 1.f);
        FVector Edge=Normal.Cross(Delta).GetSafeNormal()*Width;
        if (Edge.Dot(Prev.Edge)<0) Edge=-Edge;
        if (!Prev.Alpha) Prev.Edge=Edge;
        const float Alpha=Spec.Ink*Heat*(.64f+.36f*Noise.FRand());
        // Split a boundary between samples. Never change the colour of the previous trail.
        if (Floor!=Prev.Floor)
        {
            const FVector Mid=(Prev.Point+Point)*.5;
            const float Half=(Time+Prev.Time)*.5f;
            Segment(Prev.Point,Mid,Prev.Edge,Prev.Edge,Prev.Alpha,Prev.Alpha,Prev.Time,Half,Prev.Floor);
            Segment(Mid,Point,Edge,Edge,Alpha,Alpha,Half,Time,Floor);
        }
        else Segment(Prev.Point,Point,Prev.Edge,Edge,Prev.Alpha,Alpha,Prev.Time,Time,Floor);
        const float Step=FMath::Max(.001f,Time-Prev.Time);
        Prev.NextPuff=FMath::Max(Prev.NextPuff,Time-.1f);
        while (Prev.NextPuff<=Time)
        {
            const float T=FMath::Clamp((Prev.NextPuff-Prev.Time)/Step,0.f,1.f);
            const auto Ground=T<.5f ? Prev.Floor : Floor;
            Smoke[PuffIndex]={FMath::Lerp(Prev.Point,Point,T),Prev.NextPuff+Profile(Ground).Life,Heat,
                Noise.FRand()*2.f-1.f,Noise.FRand()*2.f-1.f,Noise.FRand()*UE_PI,Ground};
            PuffIndex=(PuffIndex+1)%Clouds;
            Prev.NextPuff+=1.f/36.f;
        }
        Prev.NextPiece=FMath::Max(Prev.NextPiece,Time-.1f);
        while (Prev.NextPiece<=Time)
        {
            const float T=FMath::Clamp((Prev.NextPiece-Prev.Time)/Step,0.f,1.f);
            Scatter(T<.5f ? Prev.Floor : Floor,Side,FMath::Lerp(Prev.Point,Point,T),Right,Prev.NextPiece,Heat);
            Prev.NextPiece+=1.f/146.f;
        }
        Prev={Point,Edge,Time,Alpha,Prev.NextPuff,Prev.NextPiece,Floor,true};
        LastEmission=Time;
    }

    void Draw(const FRotator& View,int32 Model)
    {
        auto* Mesh=Batch->GetMesh();
        auto* Colors=Mesh->Attributes()->PrimaryColors();
        int32 Lines=0, Puffs=0;
        for (int32 I=0;I<Tracks;++I)
        {
            auto& M=Marks[I];
            if (!M.End) continue;
            const float Fade=FMath::SmoothStep(0.f,.55f,M.End-Time);
            if (Fade>0) ++Lines;
            else M.End=0;
            for (int32 J=0;J<4;++J)
                Colors->SetElement(4*I+J,FVector4f(Profile(M.Floor).Rubber,Fade*(J<2 ? M.StartAlpha : M.EndAlpha)));
        }
        const FRotationMatrix Axes(View);
        const FVector Right=Axes.GetUnitAxis(EAxis::Y), Up=Axes.GetUnitAxis(EAxis::Z);
        for (int32 I=0;I<Clouds;++I)
        {
            auto& P=Smoke[I];
            if (!P.End) continue;
            const auto& Spec=Profile(P.Floor);
            const float Age=Spec.Life+Time-P.End;
            const float D=(39.f+175.f*Spec.Spread*FMath::Sqrt(FMath::Max(Age,0.f)))*(.94f+.21f*P.U);
            const FVector Centre=P.Point+FVector((58+49*P.U)*Age,(22+55*P.V)*Age,11.5+Age*(Spec.Rise+18*P.V)+D*.075);
            float S,C;
            FMath::SinCos(&S,&C,P.Angle+Age*P.U*.57f);
            const FVector A=(Right*C+Up*S)*(.61*D), B=(Up*C-Right*S)*(.5*D);
            const float Alpha=2.85f*Spec.Density*P.Heat*FMath::Pow(FMath::Max(0.f,1-Age/Spec.Life),1.05f)*(.84f+.24f*P.V);
            if (Alpha>0)
            {
                ++Puffs;
                PryorsSight::Puff(Batch->GetWorld(),Centre,D*.5,Alpha);
            }
            else P.End=0;
            for (int32 J=0;J<CloudStride;++J)
            {
                const int32 K=4*Tracks+CloudStride*I+J;
                const float U=CloudAxis[J%CloudSide], V=CloudAxis[J/CloudSide];
                const bool Border=U==0 || U==1 || V==0 || V==1;
                Mesh->SetVertex(K,Centre+A*(2*U-1)+B*(1-2*V));
                Colors->SetElement(K,FVector4f(Spec.Dust,Border ? 0.f : Alpha));
            }
        }
        for (int32 I=0;I<Pieces;++I)
        {
            auto& P=Spray[I];
            if (P.Birth<0) continue;
            const float Age=Time-P.Birth;
            const FVector Travel=P.Velocity*Age+FVector(0,0,2.5-490.5*Age*Age);
            const FVector Centre=P.Point+Travel;
            const int32 K=DebrisStart+4*I;
            if (Travel.Z<0)
            {
                P.Birth=-1;
                for (int32 J=0;J<4;++J) Mesh->SetVertex(K,Centre);
                continue;
            }
            const FVector Spin=P.Spin+FVector(12,9,7)*Age;
            const FQuat Rotation=FQuat::MakeFromEuler(Spin*(180./UE_DOUBLE_PI));
            const FVector Corners[]={{1,1,1},{-1,-1,1},{-1,1,-1},{1,-1,-1}};
            for (int32 J=0;J<4;++J)
            {
                Mesh->SetVertex(K+J,Centre+Rotation.RotateVector(Corners[J]*P.Size*.57735));
                Colors->SetElement(K+J,FVector4f(P.Color,1.f));
            }
        }
        Batch->FastNotifyPositionsUpdated(false,true,true);
#if !UE_BUILD_SHIPPING
        if (!Reported && Lines && Puffs && Time>.76f && FParse::Param(FCommandLine::Get(),TEXT("CurveDrift")))
        {
            Reported=true;
            UE_LOG(LogTemp,Display,TEXT("DRIFT_FX model=%d marks=%d smoke=%d"),Model,Lines,Puffs);
            UE_LOG(LogTemp,Display,TEXT("DRIFT_SURFACES model=%d left=%d right=%d mixed=%d"),Model,Floors[0],Floors[1],MixedFrames);
            FString File;
            if (FParse::Value(FCommandLine::Get(),TEXT("DriftFXCapture="),File))
                FScreenshotRequest::RequestScreenshot(File,false,false);
        }
#endif
    }
};

void APryorsCar::UpdateDriftFX(float Dt)
{
    const float Angle=FMath::Abs(Predicting ? Forecast.Slip : Slip);
    const float SpeedCm=DriverSpeed();
    const float Pace=FMath::Abs(SpeedCm);
    const bool LocalInput=Predicting && !PendingRoad.IsEmpty();
    const bool Locked=LocalInput ? PendingRoad.Last().Brake && !Forecast.Wheels.Burnout : bRearLocked;
    const float Pedal=LocalInput ? PendingRoad.Last().Pedal : Gas;
    // Both the predicted driver and observers use the same rear lock as the
    // visible wheels. Opposing the travel direction is service braking.
    const float Slide=FMath::SmoothStep(7.f,26.f,Angle)*FMath::SmoothStep(150.f,750.f,Pace);
    const float Braking=Locked ? FMath::SmoothStep(250.f,1100.f,Pace) :
        Pedal*SpeedCm<0.f ? .65f*FMath::SmoothStep(850.f,2100.f,Pace) : 0.f;
    const float Heat=FMath::Max(Slide,Braking);
    if (!DriftFX && Heat<=0) return;
    auto* PC=GetWorld()->GetFirstPlayerController();
    auto* Camera=PC ? PC->PlayerCameraManager.Get() : nullptr;
    if (!Camera) return;
    const bool Active=Heat>0 && IsFourWheeled(FleetVariant) && !bAirborne && !bTumbling && !bOnRoof &&
        FVector::DistSquared(Camera->GetCameraLocation(),GetActorLocation())<FMath::Square(10000.);
    if (!DriftFX)
    {
        if (!Active) return;
        DriftFX=MakeShared<FPryorsDriftFX>();
        DriftFX->Start(*this);
    }
    auto& FX=*DriftFX;
    if (!FX.Batch.IsValid()) return;
    FX.Time+=Dt;
    bool Found[2]={};
    if (Active)
    {
        FCollisionQueryParams Query(SCENE_QUERY_STAT(DriftTyre),false,this);
        for (int32 I=0;I<FleetWheels.Num();++I)
        {
            const FVector Hub=WheelHub(I);
            const int32 Side=Hub.Y>0;
            if (Hub.X>=0 || Found[Side] || !FleetWheels[I] || TyreState(I)==PryorsTyres::State::Rim) continue;
            const FVector Centre=FleetWheels[I]->GetComponentLocation();
            const double Radius=Hub.Z+14.-(TyreSink.IsValidIndex(I) ? TyreSink[I] : 0.f);
            FHitResult Hit;
            if (!GetWorld()->LineTraceSingleByChannel(Hit,Centre,Centre-FVector(0,0,Radius+9.),ECC_WorldStatic,Query) ||
                Hit.ImpactNormal.Z<.65 || Hit.Distance<Radius-12.) continue;
            Found[Side]=true;
            const auto Floor=PryorsDrift::Resolve(Hit);
            FX.Emit(Side,Hit.ImpactPoint+Hit.ImpactNormal*.65,Hit.ImpactNormal,GetActorRightVector(),Heat,Dt,Floor);
#if !UE_BUILD_SHIPPING
            FX.Floors[Side]|=1<<int32(Floor);
#endif
        }
    }
#if !UE_BUILD_SHIPPING
    if (Found[0] && Found[1] && FX.Rear[0].Floor!=FX.Rear[1].Floor) ++FX.MixedFrames;
#endif
    for (int32 I=0;I<2;++I) if (!Found[I]) FX.Rear[I].Valid=false;
    if (FX.Time-FX.LastEmission>8.f)
    {
        FX.Batch->DestroyComponent();
        DriftFX.Reset();
        return;
    }
    // After the smoke clears the rubber stays still until it starts fading.
    if (FX.Time-FX.LastEmission<1.52f+Dt || FX.Time>7.45f)
        FX.Draw(Camera->GetCameraRotation(),FleetVariant);
}
