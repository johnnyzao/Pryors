#include "PryorsFunicular.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "Net/UnrealNetwork.h"
#include "Misc/CommandLine.h"

#if !UE_BUILD_SHIPPING
namespace GuindaisTest { void Start(APryorsFunicular& Line); }
#endif

namespace Guindais
{
    constexpr double Dwell=10., Slide=1.1, Travel=13., Leg=Dwell+Travel;
    double Ease(double T)
    {
        T=FMath::Clamp(T,0.,1.);
        return T*T*(3.-2.*T);
    }
}

APryorsFunicular::APryorsFunicular()
{
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.TickGroup=TG_PrePhysics;
    bReplicates=true;
    bAlwaysRelevant=true;
    SetReplicateMovement(false);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Route")));
    auto Box=[this](USceneComponent* Parent,FVector Centre,FVector Half,FName Name)
    {
        auto* Part=CreateDefaultSubobject<UBoxComponent>(Name);
        Part->SetupAttachment(Parent);
        Part->InitBoxExtent(Half);
        Part->SetRelativeLocation(Centre);
        Part->SetCollisionProfileName(TEXT("BlockAllDynamic"));
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        return Part;
    };
    auto Skin=[this](USceneComponent* Parent,FVector Offset,FName Name)
    {
        auto* Part=CreateDefaultSubobject<UStaticMeshComponent>(Name);
        Part->SetupAttachment(Parent);
        Part->SetRelativeLocation(Offset);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        return Part;
    };
    for(int32 I=0;I<2;++I)
    {
        auto Name=[I](const TCHAR* Stem){return FName(*FString::Printf(TEXT("Car%d_%s"),I,Stem));};
        auto* Deck=Box(RootComponent,FVector(0,0,-8),FVector(240,140,8),Name(TEXT("Deck")));
        Decks.Add(Deck);
        for(const TCHAR* Part:{TEXT("Body"),TEXT("Bellows"),TEXT("Chassis"),TEXT("AxleDown"),TEXT("AxleUp")})
            Bodies.Add(Skin(Deck,FVector(0,0,8),Name(Part)));
        Box(Deck,{0,-136,130},{240,4,122},Name(TEXT("Back")));
        Box(Deck,{0,0,259},{240,140,7},Name(TEXT("Roof")));
        Box(Deck,{0,135,242},{80,5,9},Name(TEXT("Lintel")));
        for(int32 Sign:{-1,1})
        {
            Box(Deck,{236.*Sign,0,130},{4,140,122},Name(Sign<0?TEXT("Down"):TEXT("Up")));
            Box(Deck,{160.*Sign,136,130},{80,4,122},Name(Sign<0?TEXT("West"):TEXT("East")));
        }
    }
    // The second pair at each end protects the empty platform while the cars travel.
    for(int32 I=0;I<4;++I)
        for(int32 S:{-1,1})
        {
            auto* Door=Box(I<2?static_cast<USceneComponent*>(Decks[I].Get()):GetRootComponent(),
                FVector::ZeroVector,{40,3,112.5},FName(*FString::Printf(TEXT("Leaf%d_%d"),I,S)));
            Doors.Add(Door);
            Panels.Add(Skin(Door,{-40.*S,-135,-112.5},FName(*FString::Printf(TEXT("Panel%d_%d"),I,S))));
        }
}

void APryorsFunicular::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsFunicular,Epoch);
}

void APryorsFunicular::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    for(int32 I=0;I<2;++I)
    {
        Bodies[5*I]->SetStaticMesh(BodyMesh);
        Bodies[5*I+1]->SetStaticMesh(BellowsMesh);
        Bodies[5*I+2]->SetStaticMesh(ChassisMesh);
        Bodies[5*I+3]->SetStaticMesh(DownMesh);
        Bodies[5*I+4]->SetStaticMesh(UpMesh);
    }
    for(int32 I=0;I<Panels.Num();++I) Panels[I]->SetStaticMesh(I%2?RightMesh:LeftMesh);
    Pose(0.);
}

void APryorsFunicular::BeginPlay()
{
    Super::BeginPlay();
    if(HasAuthority()) Epoch=GetWorld()->GetTimeSeconds();
    Pose(0.);
#if !UE_BUILD_SHIPPING
    if(FParse::Param(FCommandLine::Get(),TEXT("PryorsGuindaisTest")))
        GuindaisTest::Start(*this);
#endif
}

bool APryorsFunicular::Obstructed() const
{
    const FCollisionQueryParams Query(SCENE_QUERY_STAT(GuindaisThreshold),false,this);
    for(const FVector& Stop:{FVector::ZeroVector,UpperLanding})
        if(GetWorld()->OverlapAnyTestByObjectType(GetActorTransform().TransformPosition(Stop+FVector(0,142,113)),
            GetActorQuat(),FCollisionObjectQueryParams(ECC_Pawn),FCollisionShape::MakeBox(FVector(83,14,112)),Query))
            return true;
    return false;
}

void APryorsFunicular::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const auto* State=GetWorld()->GetGameState();
    if(!State || Epoch<0.) return;
    const double Now=State->GetServerWorldTimeSeconds();
    double Time=FMath::Max(0.,Now-Epoch);
    const double Phase=FMath::Fmod(Time,Guindais::Leg);
    if(HasAuthority() && Phase>=Guindais::Dwell-Guindais::Slide &&
        Phase<Guindais::Dwell && Obstructed())
    {
        // Reopen both stations together. A delayed departure never changes the cable length.
        Epoch+=Phase-(Guindais::Dwell-Guindais::Slide-2.);
        Time=Now-Epoch;
        ForceNetUpdate();
    }
    Pose(Time);
}

void APryorsFunicular::Pose(double Time)
{
    using namespace Guindais;
    const double Phase=FMath::Fmod(Time,Leg);
    const double Travelled=Ease((Phase-Dwell)/Travel);
    const bool Return=FMath::Fmod(Time,2.*Leg)>=Leg;
    const double Open=Ease(FMath::Min(Phase,Dwell-Phase)/Slide);
    for(int32 I=0;I<2;++I)
    {
        const double T=(Return!=(I!=0))?1.-Travelled:Travelled;
        const auto Track=[I](double U){return (I?-85.:260.)*Ease((FMath::Min(U,1.-U)-.25)/.14);};
        const double Offset=Track(T);
        Decks[I]->SetRelativeLocation(UpperLanding*T+FVector(0,Offset,-8));
        for(int32 J=0;J<2;++J)
            Bodies[5*I+3+J]->SetRelativeLocation(FVector(0,Track(T+(J?160.:-160.)/UpperLanding.X)-Offset,8));
    }
    for(int32 I=0;I<Doors.Num();++I)
    {
        const bool Landing=I>=4;
        const FVector Origin=I>=6?UpperLanding:FVector::ZeroVector;
        Doors[I]->SetRelativeLocation(Origin+FVector((I%2?1.:-1.)*(40.+83.*Open),
            Landing?149:135,Landing?112.5:120.5));
    }
}
