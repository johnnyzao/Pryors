#include "PryorsRecords.h"
#include "PryorsSceneryMesh.h"

#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsGameState.h"
#include "PryorsHouse.h"
#include "PryorsInteraction.h"
#include "PryorsPlayerState.h"
#include "PryorsProgress.h"
#include "PryorsRoles.h"
#include "PryorsText.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

namespace
{
    // Approved preview of 24 December 2026, in seconds from the end of the wait.
    constexpr double Slide=.55, Rise=.5, TurnAfter=Slide+Rise*.7, Turn=.4, Show=.75, TakeAfter=Slide+Rise+Show, Take=.45;
    constexpr double Finished=TakeAfter+Take, Shut=.35;
    constexpr double Travel=46;
    // Middle of the file inside the shut drawer, which is also its pivot (Interiors/RecordsCabinet/final/prop.json).
    const FVector FileAt(4.1,-22.8,85.75), LabelAt(31.2,-22.8,93), DrawerAt(31,-22.8,86);
    // Middle of the first line of the stamp on the file, and the size of the PRYORS letters in it.
    const FVector StampTop(1.25,-7.1,0);
    const FQuat Lying(FVector(1,0,0),UE_HALF_PI);
    constexpr double NameHigh=2.4, NameWide=NameHigh*1572/672, NameGap=.35;
    // Body of the piece, for the hands and the crosshair.
    const FVector Middle(-.7,0,67), Half(30.3,46,67);

    double Ease(double T,double From,double Long) { return FMath::SmoothStep(0.,1.,(T-From)/Long); }

    UStaticMesh* Piece(const TCHAR* Suffix)
    {
        return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Environments/Interiors/SM_RecordsCabinet%s.SM_RecordsCabinet%s"),Suffix,Suffix));
    }
}

APryorsRecords::APryorsRecords()
{
    bReplicates=true;
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.bStartWithTickEnabled=false;
    SetNetCullDistanceSquared(FMath::Square(6000.f));
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Origin")));
    const auto Part=[this](const TCHAR* Name)
    {
        auto* Mesh=CreateDefaultSubobject<UPryorsSceneryMesh>(Name);
        Mesh->SetupAttachment(GetRootComponent());
        Mesh->SetCanEverAffectNavigation(false);
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        return Mesh;
    };
    Case=Part(TEXT("Case"));
    Drawer=Part(TEXT("Drawer"));
    File=Part(TEXT("File"));
    // Furniture blocks people only, never bullets.
    Case->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Case->SetCollisionResponseToAllChannels(ECR_Ignore);
    Case->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
}

APryorsRecords* APryorsRecords::Create(UWorld& World,const FTransform& At,AActor* Owner,bool bTrial)
{
    auto* Result=World.SpawnActorDeferred<APryorsRecords>(StaticClass(),At,Owner,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
    if (!Result) return nullptr;
    Result->bTrial=bTrial;
    Result->FinishSpawning(At);
    Result->SetNetDormancy(DORM_DormantAll);
    return Result;
}

void APryorsRecords::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(APryorsRecords,Opener);
    DOREPLIFETIME(APryorsRecords,OpeningUntil);
    DOREPLIFETIME(APryorsRecords,Theft);
    DOREPLIFETIME_CONDITION(APryorsRecords,bTrial,COND_InitialOnly);
}

void APryorsRecords::BeginPlay()
{
    Super::BeginPlay();
    Case->SetStaticMesh(Piece(TEXT("")));
    Drawer->SetStaticMesh(Piece(TEXT("_Drawer")));
    File->SetStaticMesh(Piece(TEXT("_File")));
    if (GetNetMode()!=NM_DedicatedServer)
    {
        const auto Write=[this](USceneComponent* On,const FVector& At,const FQuat& Turned,double Size)
        {
            auto* Text=NewObject<UTextRenderComponent>(this);
            Text->SetupAttachment(On);
            Text->SetRelativeLocationAndRotation(At,Turned);
            Text->SetHorizontalAlignment(EHTA_Center);
            Text->SetVerticalAlignment(EVRTA_TextCenter);
            Text->SetTextRenderColor(FColor(38,38,42));
            Text->SetWorldSize(Size);
            Text->SetCastShadow(false);
            Text->SetCullDistance(1200);
            Text->ComponentTags.Add(PryorsText::Written);
            Text->RegisterComponent();
            return Text;
        };
        Label=Write(Drawer,LabelAt,FQuat::Identity,3);
        // Read from top to bottom once the file has turned upright.
        for (const double Up : {3.1,-.5,-3.35}) Stamp.Add(Write(File,FVector(1.25,-4-Up,0),Lying,Up==-.5 ? 3 : 1.7));
        StampName=NewObject<UStaticMeshComponent>(this);
        StampName->SetupAttachment(File);
        StampName->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));
        StampName->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Equipment/PoliceFile/M_PoliceStampName.M_PoliceStampName")));
        // The plane is seen from above with X to the right. Text reads towards -Y and faces +X.
        StampName->SetRelativeRotation(Lying*FQuat(FMatrix(-FVector::YAxisVector,-FVector::ZAxisVector,FVector::XAxisVector,FVector::ZeroVector)));
        StampName->SetRelativeScale3D(FVector(NameWide,NameHigh,1)/100.);
        StampName->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        StampName->SetCanEverAffectNavigation(false);
        StampName->SetCastShadow(false);
        StampName->SetCullDistance(1200);
        StampName->RegisterComponent();
        Frame=NewObject<UInstancedStaticMeshComponent>(this);
        Frame->SetupAttachment(File);
        Frame->SetRelativeLocationAndRotation(FVector(1.2,-4,0),Lying);
        Frame->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        Frame->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Art/Palette/M_road.M_road")));
        Frame->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Frame->SetCanEverAffectNavigation(false);
        Frame->SetCastShadow(false);
        const auto Line=[this](double Y,double Z,double Wide,double High)
        {
            Frame->AddInstance(FTransform(FQuat::Identity,FVector(0,Y,Z),FVector(.05,Wide,High)/100.));
        };
        for (const double Side : {-1.,1.})
        {
            Line(0,Side*4.55,15,.22);
            Line(Side*7.4,0,.22,9.1);
        }
        Line(0,1.85,14.8,.2);
        Frame->RegisterComponent();
    }
    OnRep_Theft();
    // The name follows the owner's file, which can come back while they stand here.
    if (GetNetMode()!=NM_DedicatedServer) GetWorldTimerManager().SetTimerForNextTick(this,&APryorsRecords::ShowName);
}

double APryorsRecords::Clock() const
{
    const auto* State=GetWorld()->GetGameState();
    return State ? State->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

double APryorsRecords::Since() const { return Theft.At>0 ? FMath::Max(0.,Clock()-Theft.At) : -1.; }

FVector APryorsRecords::Handle() const { return GetActorTransform().TransformPosition(DrawerAt); }

bool APryorsRecords::Serves(const APryorsCharacter& Runner) const
{
    const auto* Player=Cast<APryorsPlayerController>(Runner.GetController());
    if (!Player || !Runner.OnFootNow() || Runner.Downed()) return false;
    // While the file of the last theft is still in the air the drawer is taken.
    if (Theft.At>0 && Since()<Finished) return false;
    return bTrial || (Player->bFileWaiting && PryorsRoles::CanRob(Runner));
}

bool APryorsRecords::Reaches(const APryorsCharacter& Runner) const
{
    const FTransform Place=GetActorTransform();
    const FVector Here=Runner.GetActorLocation();
    const FVector Near=Place.TransformPosition(FBox(Middle-Half,Middle+Half).GetClosestPointTo(Place.InverseTransformPosition(Here)));
    if (FVector::DistSquared(Here,Near)>FMath::Square(180.)) return false;
    // Only from the side of the drawers, and never through a wall.
    if (Place.InverseTransformPosition(Here).X<Half.X) return false;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(RecordsReach),false,&Runner);
    Params.AddIgnoredActor(this);
    return !GetWorld()->LineTraceTestByChannel(Runner.GetPawnViewLocation(),Handle(),ECC_Visibility,Params);
}

APryorsRecords* APryorsRecords::Nearby(const APryorsCharacter& Runner)
{
    const FPryorsInteractionRay Ray(Runner);
    for (TActorIterator<APryorsRecords> It(Runner.GetWorld());It;++It)
    {
        if (!It->Serves(Runner) || !It->Reaches(Runner)) continue;
        // Up to head height, because the camera behind the player looks over the piece.
        const FVector Tall(Half.X,Half.Y,110);
        if (Ray.Score(It->GetActorTransform().TransformPosition(FVector(Middle.X,0,Tall.Z)),Tall,It->GetActorQuat())<Ray.Depth) return *It;
    }
    return nullptr;
}

void APryorsRecords::Publish()
{
    FlushNetDormancy();
    OnRep_Theft();
    ForceNetUpdate();
}

void APryorsRecords::Release()
{
    GetWorldTimerManager().ClearTimer(Timer);
    if (Opener) Opener->EndUnlock();
    if (auto* Player=Holding.Get()) Player->RecordsOpening.Reset();
    Holding.Reset();
    Opener=nullptr;
    OpeningUntil=0;
}

void APryorsRecords::Hold(APryorsPlayerController& Player,bool bDown)
{
    if (!HasAuthority()) return;
    if (!bDown)
    {
        if (Holding.Get()!=&Player) return;
        Release();
        Publish();
        return;
    }
    auto* Runner=Cast<APryorsCharacter>(Player.GetPawn());
    auto* Home=Cast<APryorsHouse>(GetOwner());
    if (Holding.IsValid() || !Runner || !Serves(*Runner) || !Reaches(*Runner)) return;
    if (!bTrial && (!Home || !Home->Permitted(*Runner) || Player.bVaultRejected)) return;
    if (Home) Home->Crime(*Runner);
    Holding=&Player;
    Player.RecordsOpening=this;
    Opener=Runner;
    Health=Runner->HP+Runner->Armor;
    // Whoever came before left the drawer open.
    Theft.At=0;
    OpeningUntil=Clock()+Seconds;
    Runner->BeginUnlock(Handle(),Seconds);
    GetWorldTimerManager().SetTimer(Timer,this,&APryorsRecords::Advance,.05f,true);
    Publish();
}

void APryorsRecords::Advance()
{
    auto* Player=Holding.Get();
    auto* Runner=Opener.Get();
    const auto* Home=Cast<APryorsHouse>(GetOwner());
    if (!Player || !Runner || Player->GetPawn()!=Runner || Runner->HP+Runner->Armor<Health || !Serves(*Runner) || !Reaches(*Runner) ||
        (!bTrial && (!Home || !Home->Permitted(*Runner))))
    {
        Release();
        Publish();
        return;
    }
    if (Clock()<OpeningUntil) return;
    int32 Number=1;
    auto* Online=UPryorsProgress::Of(GetWorld());
    const bool bTaken=bTrial || (Online && Online->TakeFile(*Player,Number));
    Release();
    if (bTaken)
    {
        const auto* State=Player->GetPlayerState<APryorsPlayerState>();
        Theft={Runner,State ? State->GetPlayerName() : FString(),Number,Clock()};
    }
    Publish();
}

void APryorsRecords::OnRep_Theft()
{
    if (Stamp.Num()==3)
    {
        const auto Set=[this](int32 Row,const FString& Words) { Stamp[Row]->SetText(FText::FromString(Words)); };
        Set(0,PryorsText::Show(TEXT("Police")).ToUpper());
        // The name and the word share the line, centred together.
        const double Word=Stamp[0]->GetTextLocalSize().Y, Left=(NameWide+NameGap+Word)*.5;
        const auto Along=[](double Right) { return StampTop+Lying.RotateVector(FVector(0,-Right,0)); };
        StampName->SetRelativeLocation(Along(NameWide*.5-Left));
        Stamp[0]->SetRelativeLocation(Along(Left-Word*.5));
        Set(1,Theft.Name.ToUpper());
        Set(2,(PryorsText::Show(TEXT("File no."))+FString::Printf(TEXT(" %d"),Theft.Number)).ToUpper());
        // Long names stay inside the stamp.
        Stamp[1]->SetWorldSize(FMath::Min(3.,30./FMath::Max(1,Theft.Name.Len())));
    }
    if (Heard!=Theft.At)
    {
        Heard=Theft.At;
        // Drawer and file in one take. Silent for whoever only arrives once the drawer is out.
        if (Heard>0 && Since()<Slide && GetNetMode()!=NM_DedicatedServer)
            APryorsFieldCache::PlayDrawer(*this,TEXT("Drawer_Records"),Handle());
    }
    if (HasActorBegunPlay()) SetActorTickEnabled(true);
    LayOut();
}

void APryorsRecords::Tick(float Delta)
{
    Super::Tick(Delta);
    if (Theft.At<=0) Out=FMath::Max(0.,Out-Delta/Shut);
    LayOut();
    if (Theft.At>0 ? Since()>Finished : Out<=0) SetActorTickEnabled(false);
}

void APryorsRecords::LayOut()
{
    const double T=Since();
    if (T>=0) Out=Ease(T,0,Slide);
    const bool bOpen=Out>0;
    if (auto* Shape=Piece(bOpen ? TEXT("_Body") : TEXT("")); Case->GetStaticMesh()!=Shape) Case->SetStaticMesh(Shape);
    Drawer->SetVisibility(bOpen);
    const FVector Pulled(Travel*Out,0,0);
    Drawer->SetRelativeLocation(Pulled);
    // Gone once stolen, and back in its place with the drawer shut.
    const bool bFile=bOpen && T>=0 && T<Finished;
    File->SetVisibility(bFile);
    if (Frame) Frame->SetVisibility(bFile);
    for (const auto& Line : Stamp) Line->SetVisibility(bFile);
    if (StampName) StampName->SetVisibility(bFile);
    if (!bFile) return;
    const double Up=Ease(T,Slide,Rise), Turned=Ease(T,TurnAfter,Turn), Gone=Ease(T,TakeAfter,Take);
    FVector At=GetActorTransform().TransformPosition(FileAt+Pulled+FVector(4*Turned,0,36*Up));
    if (const auto* Runner=Theft.Runner.Get(); Runner && Gone>0)
        At=FMath::Lerp(At,Runner->GetMesh()->GetSocketLocation(Runner->LeftHold() ? TEXT("hand_r") : TEXT("hand_l")),Gone);
    File->SetWorldLocationAndRotation(At,GetActorQuat()*FQuat(FVector::XAxisVector,-UE_HALF_PI*Turned));
    File->SetRelativeScale3D(FVector(1.-.92*Gone));
}

void APryorsRecords::ShowName()
{
    const auto* Player=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController());
    const auto* State=Player && Player->IsLocalController() ? Player->GetPlayerState<APryorsPlayerState>() : nullptr;
    const FString Name=State && (bTrial || Player->bFileWaiting) ? State->GetPlayerName().ToUpper() : FString();
    if (Label && Label->Text.ToString()!=Name)
    {
        Label->SetText(FText::FromString(Name));
        Label->SetWorldSize(FMath::Min(3.,19./FMath::Max(1,Name.Len())));
    }
    GetWorldTimerManager().SetTimer(NameTimer,this,&APryorsRecords::ShowName,1.f,false);
}
