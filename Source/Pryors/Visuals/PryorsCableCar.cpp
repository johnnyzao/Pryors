#include "PryorsCableCar.h"
#include "PryorsSceneryDetail.h"
#include "PryorsCablePath.h"
#include "PryorsMaps.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "GameFramework/GameStateBase.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "CollisionShape.h"

namespace GaiaLine
{
    static FVector Point(double D,double L,double Z)
    {
        return FVector(-124+(D-Length)*std::cos(Heading)-L*std::sin(Heading),
                       326+(D-Length)*std::sin(Heading)+L*std::cos(Heading),Z)*100.;
    }

    static FTransform CarAt(double Seconds,int Index)
    {
        const auto P=Pose(Seconds,Index);
        return FTransform(FRotator(0,FMath::RadiansToDegrees(Heading+P.Yaw),0),
                          Point(P.D,P.Lane,Height(P.D)+4));
    }

    static UStaticMesh* LoadPart(const TCHAR* Part)
    {
        const FString Path=FString::Printf(TEXT("/Game/Pryors/Environments/Porto07/SM_%s.SM_%s"),Part,Part);
        return LoadObject<UStaticMesh>(nullptr,*Path);
    }

#if WITH_EDITOR
    // Test the whole swept body against the loaded city, including late route changes.
    static void CheckClearance(UWorld& World,const AActor& Owner)
    {
        FCollisionQueryParams Query(NAME_None,false,&Owner);
        const auto Body=FCollisionShape::MakeBox(FVector(116,109,119));
        int32 Blocked=0;
        FVector Previous=CarAt(0,0).GetLocation()-FVector(0,0,269);
        for (int I=1;I<=int(Cycle*2);++I)
        {
            const FTransform At=CarAt(I*.5,0);
            const FVector Next=At.GetLocation()-FVector(0,0,269);
            FHitResult Hit;
            if (World.SweepSingleByChannel(Hit,Previous,Next,At.GetRotation(),ECC_WorldStatic,Body,Query))
            {
                if (++Blocked<=4)
                    UE_LOG(LogTemp,Warning,TEXT("PRYORS_GAIA_OBSTACLE t=%.1f actor=%s at=%s"),
                        I*.5,*GetNameSafe(Hit.GetActor()),*Next.ToString());
            }
            Previous=Next;
        }
        UE_LOG(LogTemp,Display,TEXT("PRYORS_GAIA_CLEARANCE blocked=%d"),Blocked);
    }
#endif

    static bool Build(AActor& Owner,bool Visual)
    {
        auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
        auto* Wire=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Clay/M_ink.M_ink"));
        auto* Stone=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Town/MI_Town_Stone_granite.MI_Town_Stone_granite"));
        auto* Lower=LoadPart(TEXT("Lower"));
        auto* Upper=LoadPart(TEXT("Upper"));
        auto* Shaft=LoadPart(TEXT("Shaft"));
        auto* Head=LoadPart(TEXT("Crosshead"));
        if (!Cube || !Wire || !Stone || !Lower || !Upper || !Shaft || !Head) return false;
        const FRotator Along(0,FMath::RadiansToDegrees(Heading),0);
        auto Batch=[&](UStaticMesh* Mesh,bool Solid)
        {
            auto* Parts=NewObject<UInstancedStaticMeshComponent>(&Owner);
            Parts->SetMobility(EComponentMobility::Static);
            Parts->SetStaticMesh(Mesh);
            Parts->SetCollisionProfileName(Solid ? TEXT("BlockAll") : TEXT("NoCollision"));
            Parts->SetGenerateOverlapEvents(false);
            Parts->SetCanEverAffectNavigation(false);
            return Parts;
        };
        auto* Footings=Batch(Cube,true);
        Footings->SetMaterial(0,Stone);
        auto Ground=[&](double D,double L,double Top,double Bottom,double X,double Y)
        {
            Footings->AddInstance(FTransform(Along,Point(D,L,(Top+Bottom)*.5),FVector(X,Y,Top-Bottom)));
        };
        for (int Sign : {-1,1})
        {
            const double D=Sign<0 ? 0. : Length, H=Height(D);
            auto* Station=Batch(Sign<0 ? Lower : Upper,true);
            const FRotator Facing(0,Along.Yaw+(Sign>0 ? 180. : 0.),0);
            Station->AddInstance(FTransform(Facing,Point(D,0,H-4)));
            Station->RegisterComponent();
            UPryorsSceneryDetail::QueueBatch(*Station);
            if (Sign<0)
            {
                Ground(0,0,H-4,3.55,18,12);
                // The pier meets the existing waterfront at four metres.
                Ground(0,11,4,3.55,5,10);
                for (int Side : {-1,1})
                    for (int End : {-1,1}) Ground(End*8,Side*5.7,3.55,-1,.55,.55);
            }
            else Ground(D,0,H-4,32,18,12);
        }
        Footings->RegisterComponent();
        auto* Towers=Batch(Shaft,true);
        auto* Heads=Batch(Head,false);
        for (int I=2;I<=4;++I)
        {
            const double D=Spans[I].End,H=Spans[I].Level+4;
            FHitResult Hit;
            const bool Found=Owner.GetWorld()->LineTraceSingleByChannel(Hit,Point(D,0,H-1),
                Point(D,0,-10),ECC_Visibility,FCollisionQueryParams(NAME_None,false,&Owner));
            const double Base=Found ? Hit.ImpactPoint.Z*.01-.1 : -1.;
            Towers->AddInstance(FTransform(Along,Point(D,0,Base),FVector(1,1,(H-Base)/10.)));
            Heads->AddInstance(FTransform(Along,Point(D,0,H)));
            UE_LOG(LogTemp,Display,TEXT("PRYORS_GAIA_SUPPORT index=%d base=%.2f cable=%.2f hit=%d"),I-1,Base,H,Found);
        }
        Towers->RegisterComponent();
        UPryorsSceneryDetail::QueueBatch(*Towers);
        Heads->RegisterComponent();
        UPryorsSceneryDetail::QueueBatch(*Heads);
        if (!Visual) return true;
        auto* Cables=Batch(Cube,false);
        Cables->SetMaterial(0,Wire);
        auto Beam=[&](FVector A,FVector B)
        {
            Cables->AddInstance(FTransform((B-A).Rotation(),(A+B)*.5,FVector((B-A).Size()*.01+.005,.057,.057)));
        };
        for (double L : {-Radius,Radius})
        {
            for (int I=1;I<7;++I)
            {
                const auto A=Spans[I-1],B=Spans[I];
                const int N=FMath::CeilToInt((B.End-A.End)/3.);
                FVector Prev=Point(A.End,L,A.Level+4);
                for (int K=1;K<=N;++K)
                {
                    const double X=A.End+(B.End-A.End)*K/N;
                    const FVector Next=Point(X,L,Height(X)+4);
                    Beam(Prev,Next);
                    Prev=Next;
                }
            }
        }
        for (int S : {-1,1})
        {
            const double D=S<0 ? 0. : Length;
            FVector Prev=Point(D,-S*Radius,Height(D)+4);
            for (int I=1;I<=32;++I)
            {
                const double A=Pi*I/32;
                const FVector Next=Point(D+S*Radius*std::sin(A),-S*Radius*std::cos(A),Height(D)+4);
                Beam(Prev,Next);
                Prev=Next;
            }
        }
        Cables->RegisterComponent();
        UPryorsSceneryDetail::QueueBatch(*Cables);
        return true;
    }
}

void UPryorsCableCar::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!World.IsGameWorld() || !PryorsMaps::IsTwin(&World)) return;
    // Older maps still have a four-storey frontage across the upper approach.
    bool Enabled=false;
#if WITH_EDITOR
    Enabled=FParse::Param(FCommandLine::Get(),TEXT("GaiaCableTest"));
#endif
    for (TActorIterator<AActor> It(&World);!Enabled && It;++It)
        Enabled=It->ActorHasTag(TEXT("GaiaCableReady"));
    if (!Enabled) return;
    auto* Owner=World.SpawnActor<AActor>();
    if (!Owner) return;
    const bool Visual=World.GetNetMode()!=NM_DedicatedServer;
    auto* Mesh=Visual ? GaiaLine::LoadPart(TEXT("Cabin")) : nullptr;
    if ((Visual && !Mesh) || !GaiaLine::Build(*Owner,Visual))
    {
        UE_LOG(LogTemp,Error,TEXT("Incomplete Porto07 cable car assets"));
        Owner->Destroy();
        return;
    }
    if (!Visual) return;
    Cars=NewObject<UInstancedStaticMeshComponent>(Owner);
    Cars->SetStaticMesh(Mesh);
    Cars->SetMobility(EComponentMobility::Movable);
    Cars->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Cars->SetCanEverAffectNavigation(false);
    for (int I=0;I<GaiaLine::Count;++I) Poses.Add(GaiaLine::CarAt(0,I));
    Cars->AddInstances(Poses,false,false,false);
    Cars->RegisterComponent();
    UPryorsSceneryDetail::QueueBatch(*Cars);
#if WITH_EDITOR
    if (FParse::Param(FCommandLine::Get(),TEXT("GaiaCableTest")))
        GaiaLine::CheckClearance(World,*Owner);
#endif
    UE_LOG(LogTemp,Display,TEXT("PRYORS_GAIA_LINE cars=%d stations=2"),Cars->GetInstanceCount());
}

void UPryorsCableCar::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    const auto* State=GetWorld()->GetGameState();
    const double Seconds=State ? State->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
    for (int I=0;I<Poses.Num();++I) Poses[I]=GaiaLine::CarAt(Seconds,I);
    Cars->BatchUpdateInstancesTransforms(0,Poses,false,true,false);
}

TStatId UPryorsCableCar::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(UPryorsCableCar,STATGROUP_Tickables);
}
