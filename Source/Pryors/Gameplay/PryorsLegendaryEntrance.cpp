#include "PryorsLegendaryEntrance.h"
#include "PryorsSceneryMesh.h"
#include "PryorsPortoJ1.h"

#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsHomeDoors.h"
#include "PryorsInteraction.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

APryorsLegendaryEntrance::APryorsLegendaryEntrance()
{
    bReplicates=true;
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.bStartWithTickEnabled=false;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Threshold")));
    Hinge=CreateDefaultSubobject<USceneComponent>(TEXT("Hinge"));
    Hinge->SetupAttachment(GetRootComponent());
    Leaf=CreateDefaultSubobject<UBoxComponent>(TEXT("Leaf"));
    Leaf->SetupAttachment(Hinge);
    Leaf->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Leaf->SetGenerateOverlapEvents(false);
    Leaf->SetCanEverAffectNavigation(false);
    Model=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("Model"));
    Model->SetupAttachment(Hinge);
    Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Model->SetGenerateOverlapEvents(false);
    Model->SetCanEverAffectNavigation(false);
}

void APryorsLegendaryEntrance::Create(UWorld& World,FVector Front,FVector Rear,FVector Key,float FrontOutYaw,float Width,float Height,bool bRear,uint8 RequiredKey)
{
    if (World.GetNetMode()==NM_Client ||
        (!World.GetMapName().EndsWith(TEXT("TestZone")) && !PortoJ1::Near(&World,Front))) return;
    const auto Place=[&](EPart Which,FVector Point,float Yaw)
    {
        const FTransform At(FRotator(0,Yaw,0),Point);
        auto* Target=World.SpawnActorDeferred<APryorsLegendaryEntrance>(StaticClass(),At,nullptr,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (Target)
        {
            Target->Part=Which;
            Target->KeyKind=RequiredKey;
            Target->Opening=FVector2D(Width,Height);
            Target->FinishSpawning(At);
        }
    };
    Place(FrontDoor,Front,FrontOutYaw);
    if (bRear) Place(RearDoor,Rear,FrontOutYaw+180);
    Place(KeyOnStand,Key,FrontOutYaw);
}

void APryorsLegendaryEntrance::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsLegendaryEntrance,KeyKind,COND_InitialOnly);
    DOREPLIFETIME_CONDITION(APryorsLegendaryEntrance,Part,COND_InitialOnly);
    DOREPLIFETIME_CONDITION(APryorsLegendaryEntrance,Opening,COND_InitialOnly);
    DOREPLIFETIME(APryorsLegendaryEntrance,UsedAt);
}

void APryorsLegendaryEntrance::BeginPlay()
{
    Super::BeginPlay();
    const bool bPurple=KeyKind==PryorsFieldGrid::PurpleHouseKey;
    if (Part==KeyOnStand && bPurple)
    {
        Model->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,
            TEXT("/Game/Pryors/Environments/PurpleHouse/SM_PurpleKey.SM_PurpleKey")));
        Model->SetRelativeRotation(FRotator(0,90,0));
    }
    else if (Part==KeyOnStand)
    {
        auto* Brass=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Menu/Basement/SM_GuildKey3.SM_GuildKey3"));
        if (!Brass) return;
        // The original hangs from its bow. Lay its thin face on the stand, centred on the pickup.
        const FBox Bounds=Brass->GetBoundingBox();
        const double Scale=11./Bounds.GetSize().Z;
        const FQuat Flat=FRotator(0,18,90).Quaternion();
        const FVector Centre(0,0,Bounds.GetExtent().Y*Scale+.06);
        Model->SetStaticMesh(Brass);
        Model->SetRelativeTransform(FTransform(Flat,Centre-Flat.RotateVector(Bounds.GetCenter()*Scale),FVector(Scale)));
    }
    else
    {
        // HomeDoor_Panels is 160 x 240 cm, with the pivot at the jamb and its +Y face outside.
        const bool bGallery=PryorsMaps::IsTwin(GetWorld());
        Hinge->SetRelativeLocation(FVector(0,Opening.X*.5,0));
        if (bPurple)
        {
            Model->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,
                TEXT("/Game/Pryors/Environments/PurpleHouse/SM_Door.SM_Door")));
            Model->SetRelativeRotation(FRotator(0,90,0));
        }
        else
        {
            Model->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,
                TEXT("/Game/Pryors/Environments/Homes/Exterior/SM_HomeDoor_Panels.SM_HomeDoor_Panels")));
            Model->SetRelativeTransform(FTransform(FRotator(0,-90,0),FVector(-2.5,0,bGallery ? -3.6655 : -2.),
                FVector(Opening.X/160.,1,bGallery ? 286.4/235. : Opening.Y/236.)));
        }
        Leaf->SetRelativeLocation(FVector(0,-Opening.X*.5,Opening.Y*.5));
        Leaf->SetBoxExtent(FVector(3,Opening.X*.5,Opening.Y*.5));
        Leaf->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    }
    OnRep_Used();
}

FVector APryorsLegendaryEntrance::Focus() const
{
    return GetActorLocation()+FVector(0,0,Part==KeyOnStand ? 3. : Opening.Y*.47);
}

bool APryorsLegendaryEntrance::CanReach(const APryorsCharacter& Runner) const
{
    if (UsedAt>0 || FVector::DistSquared(Runner.GetActorLocation(),Focus())>FMath::Square(180.) ||
        !Runner.OnFootNow() || Runner.HasCase() || Runner.Consuming || Runner.UseStart>0 || Runner.UnlockEnd>Runner.Clock()) return false;
    if (Part==KeyOnStand)
        if (const auto* Player=Cast<APryorsPlayerController>(Runner.GetController());
            Player && PryorsFieldGrid::Units(Player->SeizablePack(),KeyKind)>0) return false;
    FCollisionQueryParams Trace(SCENE_QUERY_STAT(LegendaryEntranceReach),false,&Runner);
    Trace.AddIgnoredActor(this);
    return !GetWorld()->LineTraceTestByChannel(Runner.GetPawnViewLocation(),Focus(),ECC_Visibility,Trace);
}

APryorsLegendaryEntrance* APryorsLegendaryEntrance::Nearby(const APryorsCharacter& Runner)
{
    const FPryorsInteractionRay Ray(Runner);
    for (TActorIterator<APryorsLegendaryEntrance> It(Runner.GetWorld());It;++It)
    {
        if (!It->CanReach(Runner)) continue;
        const bool bKey=It->Part==KeyOnStand;
        // Include the stand up to shoulder height so a level third-person view can select the key.
        const FVector Centre=It->Focus()+FVector(0,0,bKey ? 35. : 0.);
        const FVector Half=bKey ? FVector(23,31,60) : FVector(8,It->Opening.X*.5,It->Opening.Y*.5);
        if (Ray.Score(Centre,Half,It->GetActorQuat())<DBL_MAX) return *It;
    }
    return nullptr;
}

const TCHAR* APryorsLegendaryEntrance::Prompt(const APryorsCharacter& Runner,bool& bLocked) const
{
    bLocked=false;
    if (Part==KeyOnStand) return KeyKind==PryorsFieldGrid::PurpleHouseKey ? TEXT("Take purple key") : TEXT("Take legendary key");
    const auto* Player=Cast<APryorsPlayerController>(Runner.GetController());
    if (Part==FrontDoor && (!Player || !PryorsFieldGrid::Units(Player->SeizablePack(),KeyKind)))
    {
        bLocked=true;
        return KeyKind==PryorsFieldGrid::PurpleHouseKey ? TEXT("Purple key required") : TEXT("Legendary key required");
    }
    if (Part==RearDoor && FVector::DotProduct(Runner.GetActorLocation()-GetActorLocation(),GetActorForwardVector())>=0)
    {
        bLocked=true;
        return TEXT("Opens from inside");
    }
    return TEXT("Open door");
}

void APryorsLegendaryEntrance::Use(APryorsPlayerController& Player)
{
    auto* Runner=Cast<APryorsCharacter>(Player.GetPawn());
    if (!HasAuthority() || !Runner || !Player.FieldReady() || !CanReach(*Runner)) return;
    bool bLocked=false;
    const TCHAR* Reason=Prompt(*Runner,bLocked);
    if (bLocked)
    {
        Player.CityNotice(Reason,true);
        return;
    }
    if (Part==KeyOnStand)
    {
        if (!Player.GrantHeistItem(KeyKind))
        {
            Player.CityNotice(TEXT("Backpack full"),true);
            return;
        }
        Holder=&Player;
        GetWorldTimerManager().SetTimer(Recovery,this,&APryorsLegendaryEntrance::CheckKey,1.f,true);
    }
    UsedAt=FMath::Max(.001,GetWorld()->GetTimeSeconds());
    OnRep_Used();
    ForceNetUpdate();
}

void APryorsLegendaryEntrance::CheckKey()
{
    // The test sites keep their keys. Keep it available for a lost pack or a disconnected visitor.
    if (Holder.IsValid() && Holder->FieldCarries(KeyKind)) return;
    UsedAt=0;
    OnRep_Used();
    ForceNetUpdate();
    GetWorldTimerManager().ClearTimer(Recovery);
}

void APryorsLegendaryEntrance::OnRep_Used()
{
    if (Part==KeyOnStand) Model->SetVisibility(UsedAt==0);
    else if (UsedAt>0) Swing();
}

void APryorsLegendaryEntrance::Swing()
{
    const auto* State=GetWorld()->GetGameState();
    const double Now=State ? State->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
    const double T=FMath::Clamp((Now-UsedAt)/FPryorsHomeDoors::OpenSeconds,0.,1.);
    // Both leaves swing away from the visitor. The visible panel and collision share one pivot.
    Hinge->SetRelativeRotation(FRotator(0,(Part==FrontDoor ? -90. : 90.)*T*T*(3.-2.*T),0));
    SetActorTickEnabled(T<1.);
}

void APryorsLegendaryEntrance::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Swing();
}
