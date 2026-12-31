#include "PryorsPortoD2.h"
#include "PryorsSceneryDetail.h"
#include "PryorsMaps.h"
#include "PryorsScenery.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#if !UE_BUILD_SHIPPING
#include "PryorsPerspective.h"
#include "Misc/CommandLine.h"
#include "TimerManager.h"
namespace PortoD2Pair { void Start(UWorld& World,const FTransform& Site); }
#endif

namespace PortoD2
{
    // River index 402. The imported building uses centimetres with Blender Y reflected.
    static FTransform Site()
    {
        return FTransform(FRotator(0,-139.3298131655,0),FVector(10549.1,35876.95,4197));
    }

    static bool IsPlaceholder(const FVector& P,const FVector& S)
    {
        if (P.Equals(FVector(0,0,121.6),.5) && S.Equals(FVector(35,18,11.94),.005)) return true;
        if (FMath::Abs(P.X)<.5 && FMath::Abs(FMath::Abs(P.Y)-450)<.5 &&
            FMath::Abs(P.Z-783.6)<.5 && S.Equals(FVector(9.394,35.35,.24),.005)) return true;
        if (!S.Equals(FVector(1.2,.12,1.85),.005) || FMath::Abs(FMath::Abs(P.Y)-901.8)>.5) return false;
        if (FMath::Abs(P.Z-178.6)>.5 && FMath::Abs(P.Z-513.6)>.5) return false;
        for (int32 I=0;I<10;++I)
            if (FMath::Abs(P.X-350*(I-4.5))<.5) return true;
        return false;
    }

    static int32 Clear(UWorld& World,const FTransform& Frame)
    {
        int32 Removed=0;
        for (TActorIterator<APryorsScenery> It(&World);It;++It)
        {
            auto* Parts=It->Pieces.Get();
            if (!Parts || !Parts->GetStaticMesh() ||
                Parts->GetStaticMesh()->GetPathName()!=TEXT("/Engine/BasicShapes/Cube.Cube")) continue;
            TArray<int32> Matches;
            for (int32 I=Parts->GetInstanceCount()-1;I>=0;--I)
            {
                FTransform T;
                if (Parts->GetInstanceTransform(I,T,true) &&
                    IsPlaceholder(Frame.InverseTransformPosition(T.GetLocation()),T.GetScale3D()))
                    Matches.Add(I);
            }
            if (!Matches.IsEmpty() && Parts->RemoveInstances(Matches)) Removed+=Matches.Num();
        }
        return Removed;
    }

#if !UE_BUILD_SHIPPING
    static void Check(UWorld& World)
    {
        const FTransform Frame=Site();
        int32 Failures=0,Views=0,Steps=0;
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(PortoD2Route),false);
        const auto Capsule=FCollisionShape::MakeCapsule(40.f,92.f);
        auto Lane=[&](FVector A,FVector B)
        {
            const FRotator Look=Frame.TransformVector(B-A).Rotation();
            const int32 N=FMath::CeilToInt(FVector::Distance(A,B)/10.);
            FVector Last=FVector::ZeroVector;
            for (int32 I=0;I<=N;++I)
            {
                const FVector Local=FMath::Lerp(A,B,double(I)/N);
                const FVector At=Frame.TransformPosition(Local);
                FHitResult Ground;
                const bool Hit=World.LineTraceSingleByChannel(Ground,At+FVector(0,0,45),At-FVector(0,0,55),ECC_Pawn,Query);
                if (!Hit || Ground.ImpactNormal.Z<.85 || FMath::Abs(Ground.ImpactPoint.Z-At.Z)>30)
                {
                    if (++Failures<=4) UE_LOG(LogTemp,Warning,TEXT("D2 floor %s"),*Local.ToString());
                    Last=FVector::ZeroVector;
                    continue;
                }
                const FVector Centre=Ground.ImpactPoint+FVector(0,0,96);
                if (!Last.IsZero() && World.SweepTestByChannel(Last,Centre,FQuat::Identity,ECC_Pawn,Capsule,Query))
                {
                    if (++Failures<=4) UE_LOG(LogTemp,Warning,TEXT("D2 blocked %s"),*Local.ToString());
                }
                Last=Centre;
                ++Steps;
                const FVector Eye=Centre+FVector(0,0,65);
                for (float Side : {-1.f,1.f}) for (float Aim : {0.f,1.f})
                {
                    FRotator Actual;
                    const FVector Lens=PryorsPerspective::Place(World,nullptr,Eye,Look,Aim,Actual,0.f,Side);
                    if (Lens.ContainsNaN() || World.LineTraceTestByChannel(Eye,Lens,ECC_Camera,Query)) ++Failures;
                    ++Views;
                }
            }
        };
        auto Both=[&](FVector A,FVector B){ Lane(A,B); Lane(B,A); };
        for (int32 Side : {-1,1})
        {
            const double X=-1440+Side*65;
            Both(FVector(X,1000,-244),FVector(X,900,-229));
            Both(FVector(X,900,-229),FVector(X,100,0));
            Both(FVector(X,100,0),FVector(X,-550,0));
            Both(FVector(-1440,-240+Side*55,0),FVector(1520,-240+Side*55,0));
            Both(FVector(-950,470+Side*55,0),FVector(1520,470+Side*55,0));
            Both(FVector(-665,-670+Side*50,0),FVector(650,-670+Side*50,0));
            Both(FVector(-70+Side*60,-250,0),FVector(-70+Side*60,510,0));
        }
        UE_LOG(LogTemp,Display,TEXT("D2_RESULT steps=%d views=%d failures=%d"),Steps,Views,Failures);
    }
#endif

    static UInstancedStaticMeshComponent* Batch(AActor& Owner,UStaticMesh* Mesh,bool Solid)
    {
        auto* C=NewObject<UInstancedStaticMeshComponent>(&Owner);
        Owner.AddInstanceComponent(C);
        C->SetupAttachment(Owner.GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);
        C->SetStaticMesh(Mesh);
        C->SetCollisionProfileName(Solid ? TEXT("BlockAll") : TEXT("NoCollision"));
        if (!Solid)
        {
            C->SetCullDistances(2800,3700);
            C->SetCastShadow(false);
        }
        C->RegisterComponent();
        UPryorsSceneryDetail::QueueBatch(*C);
        return C;
    }
}

void UPryorsPortoD2::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!PryorsMaps::IsTwin(&World)) return;
    const bool Visual=World.GetNetMode()!=NM_DedicatedServer;
    const FTransform Frame=PortoD2::Site();
    const TCHAR* Names[]={TEXT("Interiors/PortoD2/SM_D2_Shell"),TEXT("Interiors/SM_ShopShelf"),
        TEXT("Interiors/SM_Counter"),TEXT("Interiors/SM_CashRegister"),TEXT("Interiors/SM_Locker"),
        TEXT("Interiors/PortoD2/SM_D2_torch"),TEXT("Interiors/PortoD2/SM_D2_aid"),TEXT("Interiors/PortoD2/SM_D2_jack"),TEXT("Interiors/PortoD2/SM_D2_workshop")};
    UStaticMesh* Models[UE_ARRAY_COUNT(Names)]={};
    const int32 Count=Visual ? 9 : 5;
    for (int32 I=0;I<Count;++I)
    {
        const FString Path=FString(TEXT("/Game/Pryors/Environments/"))+Names[I];
        Models[I]=LoadObject<UStaticMesh>(nullptr,*Path);
        if (!Models[I])
        {
            UE_LOG(LogTemp,Error,TEXT("PORTO_D2 missing %s"),*Path);
            return;
        }
    }
    // Both peers construct the same floor locally. Give movement corrections a stable base.
    FActorSpawnParameters Params;
    Params.Name=TEXT("PryorsPortoD2Floor");
    Params.bDeferConstruction=true;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Hall=World.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Frame,Params);
    if (!Hall) return;
    Hall->SetNetAddressable();
    auto* Shell=Hall->GetStaticMeshComponent();
    Shell->SetNetAddressable();
    Shell->SetMobility(EComponentMobility::Movable);
    Shell->SetStaticMesh(Models[0]);
    Shell->SetCollisionProfileName(TEXT("BlockAll"));
    Hall->Tags.Add(TEXT("PortoD2"));
    Hall->FinishSpawning(Frame);
    Shell->SetMobility(EComponentMobility::Static);
    const int32 Removed=PortoD2::Clear(World,Frame);
    UInstancedStaticMeshComponent* Batches[UE_ARRAY_COUNT(Names)]={};
    for (int32 I=1;I<Count;++I) Batches[I]=PortoD2::Batch(*Hall,Models[I],I<5);
    auto Put=[&](int32 Id,double X,double Y,double Z,double Yaw)
    {
        Batches[Id]->AddInstance(FTransform(FRotator(0,Yaw,0),FVector(X,Y,Z)));
    };
    auto Row=[&](double X,double Y,int32 N,double Yaw)
    {
        constexpr double Heights[]={38,74.3,110.7,147.1};
        for (int32 I=0;I<N;++I)
        {
            const double A=X+(I-(N-1)*.5)*112;
            Put(1,A,Y,0,Yaw);
            if (Visual)
                for (int32 J=0;J<4;++J)
                    for (int32 Side : {-1,1}) Put(5+(I+J)%4,A+Side*21,Y,Heights[J],0);
        }
    };
    for (int32 X : {-540,400,1270})
    {
        Row(X,25,4,90);
        Row(X,-25,4,-90);
    }
    for (int32 X : {-1290,1250}) Row(X,-836,6,90);
    for (int32 I=0;I<6;++I) Put(2,(I-2.5)*181,-500,0,90);
    for (int32 X : {-450,450}) Put(3,X,-500,105,-90);
    for (int32 I=0;I<20;++I) Put(4,(I-9.5)*46,-834,0,90);
    if (Visual)
        for (int32 X : {-1160,-400,400,1160})
            for (int32 Y : {400,-360})
            {
                auto* Light=NewObject<UPointLightComponent>(Hall);
                Light->SetupAttachment(Shell);
                Light->SetMobility(EComponentMobility::Movable);
                Light->SetRelativeLocation(FVector(X,Y,365));
                Light->SetCastShadows(false);
                Light->SetIntensityUnits(ELightUnits::Candelas);
                Light->SetIntensity(85);
                Light->SetLightColor(FLinearColor(1.f,.91f,.79f));
                Light->SetAttenuationRadius(600);
                Light->MaxDrawDistance=3900;
                Light->RegisterComponent();
            }
#if !UE_BUILD_SHIPPING
    if ((World.GetNetMode()==NM_ListenServer || World.GetNetMode()==NM_Client) && FParse::Param(FCommandLine::Get(),TEXT("PryorsD2Pair"))) PortoD2Pair::Start(World,Frame);
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsD2Check")))
    {
        FTimerHandle Handle;
        World.GetTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(this,[this]()
        {
            if (UWorld* Scene=GetWorld()) PortoD2::Check(*Scene);
        }),2.f,false);
    }
#endif
    UE_LOG(LogTemp,Display,TEXT("PORTO_D2 at %s removed=%d shelves=%d"),
        *Hall->GetActorLocation().ToString(),Removed,Batches[1]->GetInstanceCount());
}





