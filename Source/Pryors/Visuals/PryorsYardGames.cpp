#include "PryorsYardGames.h"
#include "PryorsBodyMesh.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsLobbyMedia.h"
#include "PryorsMatine.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace PipasGames
{
    using namespace PryorsMatinePlan;
    UInstancedStaticMeshComponent* Batch(AActor& Owner,const TCHAR* Mesh,FLinearColor Tint)
    {
        auto* Part=NewObject<UInstancedStaticMeshComponent>(&Owner);
        Part->SetMobility(EComponentMobility::Movable);
        Part->SetupAttachment(Owner.GetRootComponent());
        Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCastShadow(false);
        if (auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Pipas/M_Popcorn.M_Popcorn")))
        {
            auto* Look=UMaterialInstanceDynamic::Create(Base,&Owner);
            Look->SetVectorParameterValue(TEXT("Tint"),Tint);
            Part->SetMaterial(0,Look);
        }
        Part->RegisterComponent();
        return Part;
    }

    void Upload(UInstancedStaticMeshComponent& Mesh,const TArray<FTransform>& Parts)
    {
        const int32 Old=Mesh.GetInstanceCount(),Count=Parts.Num();
        if (!Count) { if (Old) Mesh.ClearInstances(); return; }
        if (Old>Count)
        {
            TArray<int32> Tail;
            Tail.Reserve(Old-Count);
            for (int32 I=Old-1;I>=Count;--I) Tail.Add(I);
            Mesh.RemoveInstances(Tail,true);
        }
        if (Count>Old)
        {
            TArray<FTransform> Extra(Parts.GetData()+Old,Count-Old);
            Mesh.AddInstances(Extra,false,true,false);
        }
        const int32 Shared=FMath::Min(Old,Count);
        if (Shared) Mesh.BatchUpdateInstancesTransforms(0,MakeArrayView(Parts.GetData(),Shared),true,true,true);
    }
}

using namespace PryorsMatinePlan;

void FPryorsYardGames::Start(UWorld& World)
{
    for (TActorIterator<AActor> It(&World);It;++It)
    {
        if (!It->ActorHasTag(TEXT("Matine"))) continue;
        It->ForEachComponent<UPryorsBodyMesh>(false,[&](UPryorsBodyMesh* B)
        {
            if (B->ComponentHasTag(TEXT("PipasAda"))) Ada=B;
        });
        if (FApp::CanEverRender())
        {
            const TCHAR* Piece=TEXT("/Game/Pryors/Art/Clay/SM_Pebble.SM_Pebble");
            Corn=PipasGames::Batch(**It,Piece,FLinearColor(.91f,.83f,.65f));
            Hulls=PipasGames::Batch(**It,Piece,FLinearColor(.33f,.115f,.028f));
            if (const UStaticMesh* Mesh=Corn->GetStaticMesh())
                MeshWidth=FMath::Max(1.,Mesh->GetBounds().BoxExtent.X*2.);
            Random.GenerateNewSeed();
        }
        break;
    }
}

FString FPryorsYardGames::Caption(int32 Id) const
{
    switch (Id)
    {
    case Shop: return TEXT("Talk to Ada");
    case Popcorn: return Loads>2 ? TEXT("Add even more kernels") : Loads ? TEXT("Add kernels") : TEXT("Make popcorn");
    default: return FString();
    }
}

void FPryorsYardGames::Play(APryorsPlayerController& PC,int32 Id)
{
    switch (Id)
    {
    case Popcorn:
        Loads=FMath::Min(6,Loads+1);
        Heat=FMath::Clamp(Heat+2.,8.,16.);
        if (Loads==4)
        {
            PC.CityNotice(TEXT("Ada / Enough. Enough!"));
            if (auto* A=Ada.Get())
            {
                const FSpot CornSpot=PryorsMatinePlan::At(Bar,-4.5,-2.7);
                const FVector CornPos=PryorsMatine::Point(CornSpot.X,CornSpot.Y,1.55);
                const FTransform Xf=A->GetComponentTransform();
                A->NpcPose.Trigger(EPryorsNpcReaction::Warn,2.6f,&CornPos,&Xf);
            }
        }
        break;
    }
}

void FPryorsYardGames::Pop(float Dt)
{
    if (!Corn.IsValid() || !Hulls.IsValid() || (Heat<=0 && Kernels.IsEmpty())) return;
    if (Heat>0)
    {
        // Keep the rate per load, but release small clusters between pauses.
        Spawn+=Dt*(6+Loads*Loads*7);
        while (Spawn>=Burst)
        {
            Spawn-=Burst;
            for (int32 J=0;J<Burst;++J)
            {
                const double Power=Loads>2 ? 1.+Loads*.34 : .55;
                const double Side=Random.FRandRange(-1.f,1.f);
                const auto Mouth=At(Bar,-4.5+.09*Side,-2.945);
                const double Out=Random.FRand()<.16f ? Random.FRandRange(.015f,.085f) : Power*Random.FRandRange(.12f,1.15f);
                const auto Aim=At(Bar,-4.5+.09*Side+Side*Power,-2.945-Out);
                if (Kernels.Num()>=900) Kernels.RemoveAtSwap(0,1,EAllowShrinking::No);
                auto& K=Kernels.AddDefaulted_GetRef();
                K.Pos=PryorsMatine::Point(Mouth.X,Mouth.Y,1.79);
                K.Speed=PryorsMatine::Point(Aim.X-Mouth.X,Aim.Y-Mouth.Y,Random.FRandRange(.95f,1.8f)+Loads*.14);
                K.Size=Random.FRandRange(2.f,3.f);
                K.Axis=Random.VRand();
                K.Spin=Random.FRandRange(7.f,21.f);
                K.Yaw=Random.FRand()*2*PI;
                K.Shape=Random.RandRange(0,2);
            }
            Burst=Random.RandRange(1,2+Loads);
        }
        Heat-=Dt;
        if (Heat<=0) { Loads=0; Spawn=0; Burst=1; }
    }

    // Offsets and diameters are fractions of a flake's width. The last part is the split hull.
    struct FPart { FVector Centre,Diameter; double Tilt; };
    static const FPart Shapes[3][5]={
        {{{-.21,-.08,.04},{.62,.49,.59},-.38},{{.22,-.13,.02},{.55,.47,.54},.52},
         {{.04,.21,.08},{.63,.52,.52},-.22},{{-.07,.01,.28},{.43,.34,.36},.48},{{.02,-.26,-.06},{.28,.19,.26},.3}},
        {{{-.23,.06,0},{.58,.53,.49},.38},{{.18,.15,.06},{.64,.42,.53},-.6},
         {{.04,-.17,.09},{.55,.55,.69},-.44},{{0,0,0},{0,0,0},0},{{-.09,.26,-.04},{.26,.22,.21},-.4}},
        {{{-.22,.06,.02},{.59,.48,.54},-.28},{{.19,-.02,.04},{.62,.49,.59},.36},
         {{-.08,-.2,.03},{.43,.43,.48},-.54},{{.07,.23,.14},{.5,.4,.48},.66},{{.13,-.25,0},{.21,.23,.22},.5}}
    };
    // Once the last flake rests, only age the pile until the first one fades.
    if (!Kernels.ContainsByPredicate([Dt](const FKernel& K){ return K.Hits<2 || K.Age+Dt>=21; }))
    {
        for (auto& K:Kernels) K.Age+=Dt;
        return;
    }
    White.Reset(Kernels.Num()*4);
    Brown.Reset(Kernels.Num());
    for (int32 I=Kernels.Num()-1;I>=0;--I)
    {
        auto& K=Kernels[I];
        K.Age+=Dt;
        if (K.Age>=22) { Kernels.RemoveAtSwap(I,1,EAllowShrinking::No); continue; }
        const double Size=K.Size*FMath::Min(1.f,22-K.Age);
        if (K.Hits<2)
        {
            K.Angle+=K.Spin*Dt;
            K.Pos+=K.Speed*Dt;
            K.Pos.Z-=490.5*Dt*Dt;
            K.Speed.Z-=981.*Dt;
            const double X=K.Pos.Y/100.-Bar.X,Y=K.Pos.X/100.-Bar.Y;
            const double Along=X*std::cos(Bar.Turn)+Y*std::sin(Bar.Turn);
            const double Across=Y*std::cos(Bar.Turn)-X*std::sin(Bar.Turn);
            const bool Counter=Along>-5.5 && Along<.5 && Across>=-3.03 && Across<=-2.41;
            const double Floor=Counter ? 124. : FMath::Abs(Along)<7.4 && FMath::Abs(Across)<4. ? 19. : 0.;
            if (K.Pos.Z<=Floor+.28*Size && K.Speed.Z<0)
            {
                K.Pos.Z=Floor+.28*Size;
                K.Speed*=.23;
                K.Speed.Z*=-1;
                K.Spin*=.31;
                if (++K.Hits==2 || K.Speed.Z<24)
                {
                    K.Hits=2;
                    K.Surface=Floor;
                    K.Yaw+=K.Angle;
                    K.Angle=0;
                }
            }
        }
        if (K.Hits==2) K.Pos.Z=K.Surface+.28*Size;
        const FQuat Turn=FQuat(K.Axis,K.Angle)*FQuat(FVector::UpVector,K.Yaw);
        for (int32 J=0;J<5;++J)
        {
            const auto& Part=Shapes[K.Shape][J];
            if (Part.Diameter.X==0) continue;
            auto& Batch=J==4 ? Brown : White;
            Batch.Emplace(Turn*FQuat(FVector::YAxisVector,Part.Tilt),
                K.Pos+Turn.RotateVector(Part.Centre*Size),Part.Diameter*(Size/MeshWidth));
        }
    }
    PipasGames::Upload(*Corn.Get(),White);
    PipasGames::Upload(*Hulls.Get(),Brown);
}

void FPryorsYardGames::Tick(APryorsPlayerController& PC,float Dt,bool Modal)
{
    auto* P=Cast<APryorsCharacter>(PC.GetPawn());
    if (!P) return;
    PryorsLobbyMedia::Tick(PC,Dt);
    Pop(FMath::Min(Dt,.06f));
    if (auto* A=Ada.Get())
    {
        const FVector Eye=P->GetActorLocation()+FVector(0.,0.,62.);
        A->NpcPose.Update(Dt,Eye,A->GetComponentTransform(),!Modal);
    }
}

void FPryorsYardGames::Quit()
{
    PryorsLobbyMedia::Stop();
}
