#include "PryorsLift.h"
#include "PryorsSceneryMesh.h"

#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"

namespace
{
    struct FLiftLeaf { const TCHAR* Name; double Slide; };
    constexpr FLiftLeaf LiftLeaves[]={{TEXT("LeftIn"),99.4},{TEXT("LeftOut"),49.9},{TEXT("RightIn"),-99.4},{TEXT("RightOut"),-49.9}};
    // The doors of the cabin are the same panels, just behind the ones of the landing.
    constexpr double CabinDoorsBack=-14;
    constexpr float LiftSeen=6000;
}

APryorsLift::APryorsLift()
{
    PrimaryActorTick.bCanEverTick=false;
    auto* Root=CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    SetRootComponent(Root);
    Cabin=CreateDefaultSubobject<USceneComponent>(TEXT("Cabin"));
    Cabin->SetupAttachment(Root);
}

UStaticMeshComponent* APryorsLift::Part(const TCHAR* Name,USceneComponent* Under,bool bSolid)
{
    const FString Path=FString(TEXT("/Game/Pryors/Environments/Interiors/SM_Lift_"))+Name;
    auto* Piece=NewObject<UPryorsSceneryMesh>(this);
    Piece->SetMobility(EComponentMobility::Movable);
    Piece->SetupAttachment(Under);
    if (FPackageName::DoesPackageExist(Path)) Piece->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*Path));
    else UE_LOG(LogTemp,Warning,TEXT("PRYORS_LIFT missing %s"),*Path);
    Piece->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
    Piece->SetGenerateOverlapEvents(false);
    Piece->SetCanEverAffectNavigation(false);
    Piece->SetCastShadow(bSolid);
    Piece->SetCullDistance(LiftSeen);
    Piece->RegisterComponent();
    return Piece;
}

// The way down: worked walls in pieces of 90 cm with a line in the middle of each, and plain boxes behind them against the sun.
// The lines keep their step across both ends.
void APryorsLift::Shaft(bool bUnder)
{
    const auto Batch=[this](const TCHAR* Mesh,UMaterialInterface* Look,bool bShade)
    {
        auto* Boxes=NewObject<UInstancedStaticMeshComponent>(this);
        Boxes->SetMobility(EComponentMobility::Movable);
        Boxes->SetupAttachment(GetRootComponent());
        Boxes->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));
        if (Look) Boxes->SetMaterial(0,Look);
        Boxes->SetCollisionProfileName(TEXT("NoCollision"));
        Boxes->SetGenerateOverlapEvents(false);
        Boxes->SetCanEverAffectNavigation(false);
        Boxes->SetCastShadow(bShade);
        Boxes->SetCullDistances(int32(LiftSeen*.85f),int32(LiftSeen));
        Boxes->RegisterComponent();
        return Boxes;
    };
    auto* Walls=Batch(TEXT("/Engine/BasicShapes/Cube.Cube"),LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Studies/KnollPolyHaven/M_Knoll_Concrete_PH")),true);
    auto* Sides=Batch(TEXT("/Game/Pryors/Environments/Interiors/SM_LiftShaft_Walls.SM_LiftShaft_Walls"),nullptr,false);
    auto* Lines=Batch(TEXT("/Game/Pryors/Environments/Interiors/SM_LiftShaft_Line.SM_LiftShaft_Line"),nullptr,false);
    auto* Fronts=Batch(TEXT("/Game/Pryors/Environments/Interiors/SM_LiftShaft_Front.SM_LiftShaft_Front"),nullptr,false);
    const auto Box=[](UInstancedStaticMeshComponent* To,double X0,double X1,double Y0,double Y1,double Z0,double Z1)
    {
        To->AddInstance(FTransform(FQuat::Identity,FVector(X0+X1,Y0+Y1,Z0+Z1)/2,FVector(X1-X0,Y1-Y0,Z1-Z0)/100));
    };
    const double Low=bUnder ? -13 : -260,High=bUnder ? 500 : -1;
    Box(Walls,-340,-330,-170,170,Low,High);
    if (bUnder)
    {
        // Thin beside the machine of the front, with a dark room around it, and shut above for the sun.
        for (double Hand : {-1.,1.})
        {
            Box(Walls,-330,-20,Hand<0 ? -162 : 160,Hand<0 ? -160 : 162,Low,High);
            Box(Walls,-340,-30,Hand<0 ? -260 : 240,Hand<0 ? -240 : 260,Low,High);
            Box(Walls,-340,-30,Hand<0 ? -240 : 162,Hand<0 ? -162 : 240,Low,0);
            Box(Walls,-350,-340,Hand<0 ? -260 : 170,Hand<0 ? -170 : 260,Low,High);
        }
        Box(Walls,-20,-9,-170,170,221,262);
        Box(Walls,-20,0,-260,260,350,High);
        Box(Walls,-350,0,-260,260,High,High+20);
        Box(Walls,-350,-30,-260,260,Low-20,Low);
    }
    else
    {
        for (double Hand : {-1.,1.}) Box(Walls,-330,-20,Hand<0 ? -170 : 160,Hand<0 ? -160 : 170,Low,High);
        Box(Walls,-20,-10,-170,170,Low,High);
        Box(Walls,-340,-10,-170,170,Low-10,Low);
    }
    // A little inside the plain boxes. The front leaves the landing below free.
    const auto Piece=[](UInstancedStaticMeshComponent* To,double Bottom,double Tall)
    {
        To->AddInstance(FTransform(FQuat::Identity,FVector(-1,0,Bottom),FVector(.996,.996,Tall/90)));
    };
    for (int32 I=bUnder ? 0 : -3;I<=(bUnder ? 5 : -1);++I)
    {
        Piece(Sides,I*90-45,90);
        if (I) Piece(Lines,I*90-45,90);
        if (!bUnder || I>2) Piece(Fronts,I*90-45,90);
    }
    // What is left, without a line: up to the floor of the container, which is only a surface.
    if (!bUnder) for (auto* Part : {Sides,Fronts}) Piece(Part,-45,44);
}

APryorsLift* APryorsLift::Build(UWorld& World,const FTransform& Frame,bool bUnder,const TArray<FName>& Tags)
{
    auto* Lift=World.SpawnActor<APryorsLift>(APryorsLift::StaticClass(),Frame);
    if (!Lift) return nullptr;
    Lift->Tags=Tags;
    auto* Root=Lift->GetRootComponent();
    // The street draws the front of its own end together with the container.
    if (bUnder)
    {
        Lift->Part(TEXT("Body"),Root,true);
        Lift->Part(TEXT("Glow"),Root,false);
    }
    Lift->Deck=Lift->Part(TEXT("Cabin"),Lift->Cabin,true);
    Lift->Part(TEXT("CabinGlass"),Lift->Cabin,false);
    Lift->Part(TEXT("CabinGlow"),Lift->Cabin,false);
    for (auto* Sign : {Lift->Part(TEXT("Sign"),Root,false),Lift->Part(TEXT("CabinSign"),Lift->Cabin,false)})
        // Its own material can move along the sheet to the next number.
        if (auto* Look=Sign->CreateDynamicMaterialInstance(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/M_LiftNumber.M_LiftNumber")))) Lift->Numbers.Add(Look);
    for (const bool bCabin : {false,true})
    {
        USceneComponent* Under=bCabin ? Lift->Cabin.Get() : Root;
        for (const auto& Leaf : LiftLeaves)
        {
            auto* Panel=Lift->Part(Leaf.Name,Under,false);
            Lift->Part(*(FString(Leaf.Name)+TEXT("Glass")),Panel,false);
            Lift->Leaves.Add(Panel);
        }
        // Shut doors stop people, bullets and the camera. The panels themselves only move.
        auto* Stop=NewObject<UBoxComponent>(Lift);
        Stop->SetMobility(EComponentMobility::Movable);
        Stop->SetupAttachment(Under);
        Stop->SetRelativeLocation(FVector(bCabin ? -29 : -15,0,110));
        Stop->SetBoxExtent(FVector(4,100,110));
        Stop->SetGenerateOverlapEvents(false);
        Stop->SetCanEverAffectNavigation(false);
        Stop->SetCollisionProfileName(TEXT("BlockAll"));
        Stop->RegisterComponent();
        Lift->Stops.Add(Stop);
    }
    auto* Lamp=NewObject<UPointLightComponent>(Lift);
    Lamp->SetMobility(EComponentMobility::Movable);
    Lamp->SetupAttachment(Lift->Cabin);
    // Only for people and weapons: the light of the cabin itself is in its material.
    Lamp->SetRelativeLocation(FVector(-176,0,165));
    Lamp->SetCastShadows(false);
    Lamp->SetIntensityUnits(ELightUnits::Candelas);
    Lamp->SetIntensity(2.5f);
    Lamp->SetLightColor(FLinearColor(1.f,.93f,.82f));
    Lamp->SetAttenuationRadius(400);
    Lamp->SetSourceRadius(12);
    Lamp->SetSpecularScale(.25f);
    Lamp->MaxDrawDistance=3500;
    Lamp->MaxDistanceFadeRange=800;
    Lamp->RegisterComponent();
    Lift->Shaft(bUnder);
    Lift->ShowFloor(bUnder);
    Lift->Place(0,1);
    return Lift;
}

APryorsLift* APryorsLift::Find(UWorld& World,const FTransform& Frame)
{
    for (TActorIterator<APryorsLift> It(&World);It;++It)
        if (IsValid(*It) && It->GetActorLocation().Equals(Frame.GetLocation(),5)) return *It;
    return nullptr;
}

bool APryorsLift::Aboard(const FTransform& Cabin,const FVector& Position)
{
    const FVector P=Cabin.InverseTransformPosition(Position);
    return P.X>-318 && P.X<-68 && FMath::Abs(P.Y)<146 && P.Z>0 && P.Z<230;
}

void APryorsLift::Place(double Up,double Open)
{
    Cabin->SetRelativeLocation(FVector(0,0,Up));
    const bool bHere=FMath::Abs(Up)<.5;
    for (int32 I=0;I<Leaves.Num();++I)
    {
        const bool bCabin=I>=UE_ARRAY_COUNT(LiftLeaves);
        const double Way=bCabin || bHere ? Open : 0;
        Leaves[I]->SetRelativeLocation(FVector(bCabin ? CabinDoorsBack : 0,LiftLeaves[I%UE_ARRAY_COUNT(LiftLeaves)].Slide*Way,0));
    }
    const auto Shut=Open<.98 ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision;
    for (auto& Stop : Stops) if (Stop->GetCollisionEnabled()!=Shut) Stop->SetCollisionEnabled(Shut);
}

void APryorsLift::ShowFloor(bool bBelow)
{
    // The sheet has -1 beside 0.
    for (auto& Number : Numbers) Number->SetScalarParameterValue(TEXT("Shift"),bBelow ? 158.f/1024 : 0.f);
}
