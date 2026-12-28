#include "PryorsCave.h"
#include "PryorsLobbyMedia.h"
#include "PryorsBodyMesh.h"
#include "PryorsFpsRules.h"
#include "PryorsKeys.h"
#include "PryorsMenuScene.h"
#include "PryorsPerspective.h"
#include "PryorsSettings.h"
#include "PryorsStreet.h"
#include "PryorsText.h"
#include "Animation/AnimSequence.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetMathLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace CaveRoom
{
    // Same axes as MenuBasement: X goes to the wall with the benches, Y to the right of the seated picture.
    // These faces lie behind every camera of the pages. The left and back walls are the ones the level does not have.
    constexpr double Left=-535,Back=-575,Right=450,Front=410,High=330;
    // The way out, in the right wall. The steps go up behind it.
    constexpr double DoorFrom=-549,DoorTo=-425,DoorHigh=215,StairEnd=740;
    const FVector Start(40,-70,0);
    constexpr double EyeHeight=68,Half=92,Reach=190,Narrow=.80;
    // In the order of APryorsCave::ESpot. Tests/cave_page.py compares them with the pages.
    const FVector Places[APryorsCave::Spots]={{336,3,90},{346,-172,84},{400,-121,163},{405,-400,150},{-250,440,135},{-60,410,86},
        {215,427,95},{235,-468,125},{-487,425,120},{-115,410,80}};
    const TCHAR* const Iron=TEXT("/Game/Pryors/Environments/Farm/Farm_Iron");
    const FLinearColor Warm(1,.66f,.36f),Cool(.55f,.76f,1);
    // The approved pictures against the lamp over the money: one unit of their light is this part of its candelas.
    constexpr float Unit=.019f;
    struct FPlace { const TCHAR* Name; double X,Y,Z,Yaw; bool bAside=false; };
    // Approved on 2026-12-25 with the models of Assets/Environments/Cave. The front of every model is its X and its zero is the floor.
    // Aside: it would stand in the picture of a page approved before it, so it leaves while a page is open.
    const FPlace Models[]={
        {TEXT("CaveDoor"),-425,444,0,208},
        // To live in.
        {TEXT("CaveBed"),-572,-140,0,0},{TEXT("CaveNight"),-570,-274,0,0},{TEXT("CaveSafe"),-571,15,0,0},{TEXT("CaveCrate"),-508,262,0,14},
        {TEXT("CaveBoard"),-574.5,-26,158,0},{TEXT("CaveCoat"),-574.5,-176,172,0},{TEXT("CaveBucket"),-553,178,0,25},{TEXT("CaveHose"),-572,92,0,0},
        {TEXT("CaveMat"),-487,398,0,90},{TEXT("CaveBoots"),-392,425,0,-80},{TEXT("CaveFridge"),-570,-485,0,0},{TEXT("CaveSofa"),-48,-531,0,90},
        {TEXT("CavePallets"),-48,-362,0,90},{TEXT("CaveTable"),-48,-362,33,90},{TEXT("CaveRug"),-40,-222,0,0},{TEXT("CaveLockers"),108,-532,0,90},
        {TEXT("CaveWardrobe"),236,-532,0,90},{TEXT("CaveMap"),-48,-534,176,90},{TEXT("CaveClock"),86,-534,238,90},{TEXT("CaveFloorLamp"),-186,-505,0,40},
        {TEXT("CaveRadiator"),-290,-535,0,90},
        // To work at. The tops stay at 78, so the phone, the chart and the money do not move.
        {TEXT("CaveBench"),345,-170,0,180},{TEXT("CaveBench"),345,-14,0,180},{TEXT("CaveBench"),215,414,0,-90},{TEXT("CaveBench"),-60,414,0,-90},
        {TEXT("CaveBenchLow"),135,168,0,180},{TEXT("CaveVice"),336,-232,78,180,true},{TEXT("CavePencils"),352,34,78,180,true},
        {TEXT("CaveTools"),409.5,-20,152,180,true},{TEXT("CaveShelf"),409,230,0,180},{TEXT("CaveStool"),283,-140,0,25,true},{TEXT("CaveBin"),345,-272,0,0},
        {TEXT("CaveReel"),345,86,0,200},{TEXT("CaveTrolley"),-425,-498,0,90}};
    // The lamp of each page as an object, approved on 2026-12-25. From, To and the tone are those of APryorsMenuScene::Lamps and LightShelf,
    // so opening a page only narrows the light. Their light on the walls is already in T_CaveRoomLight. The phone and the chart have their green shades.
    struct FPageLamp { FVector From,To; float Part,Cone,Reach; bool bWall=false; };
    const FPageLamp PageLamps[]={
        {{-138,436,194},{-60,410,78},.26f,40,330,true}, // police file
        {{153,312,234},{213,406,91},.40f,23,400},       // store case
        {{-100,213,255},{-244,438,117},1.1f,24,520},    // shelf
        {{262,-236,263},{400.5,-121,163},.42f,19,420},  // settings panel
        {{175,-462,250},{405,-400,152.5},.56f,17,480}}; // key cabinet
}

APryorsCaveWalker::APryorsCaveWalker(const FObjectInitializer& ObjectInitializer) : Super(ObjectInitializer)
{
    bUseControllerRotationYaw=false;
    auto* Move=GetCharacterMovement();
    Move->bRunPhysicsWithNoController=true;
    Move->bOrientRotationToMovement=true;
}

void APryorsCaveWalker::BeginPlay()
{
    // The runner of a match loads every weapon and its sounds here. Nobody needs them in the basement.
    ACharacter::BeginPlay();
    auto* Body=GetMesh();
    Body->PrimaryComponentTick.AddPrerequisite(this,PrimaryActorTick);
    Body->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    USkeletalMesh* Shape=PryorsStreet::Available() ? LoadObject<USkeletalMesh>(nullptr,PryorsStreet::Driver) : nullptr;
    const bool bStreet=Shape!=nullptr;
    if (!Shape) Shape=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple"));
    Body->SetSkeletalMesh(Shape);
    if (bStreet) PryorsStreet::Hide(*Body);
    if (auto* Idle=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"))) Body->PlayAnimation(Idle,true);
    Dress();
}

void APryorsCaveWalker::Dress()
{
    if (!PryorsStreet::Available()) return;
    const PryorsStreet::FLook Now=PryorsStreet::Read();
    TArray<uint8> Wanted=PryorsStreet::Pack(Now);
    if (Wanted==Worn) return;
    Worn=MoveTemp(Wanted);
    PryorsStreet::Wear(*GetMesh(),Now);
    if (auto* Body=Cast<UPryorsBodyMesh>(GetMesh()))
    {
        const bool bHush=PryorsStreet::HushAvailable() && (PryorsStreet::IsHush(Now) || !PryorsStreet::RavenAvailable());
        Body->Throw.bHush=bHush;
        Body->bRavenHands=!bHush;
    }
}

void APryorsCaveWalker::Rest(bool bRest)
{
    SetActorHiddenInGame(bRest);
    SetActorTickEnabled(!bRest);
    GetCharacterMovement()->SetComponentTickEnabled(!bRest);
    GetMesh()->SetComponentTickEnabled(!bRest);
    if (bRest) GetCharacterMovement()->StopMovementImmediately();
}

void APryorsCaveWalker::Tick(float Dt)
{
    ACharacter::Tick(Dt);
    // Empty hands: the gait of the match moves the whole body.
    if (auto* Body=Cast<UPryorsBodyMesh>(GetMesh()))
    {
        Body->bMotionFree=true;
        Body->SetCarry(true,false,Dt);
    }
    UpdateLowPose(Dt);
    const FVector Pace=GetVelocity();
    Steps.Update(this,Dt,Pace.Size2D(),Pace.Z,GetCharacterMovement()->IsMovingOnGround(),false,EPryorsFloor::Hard,GetMesh());
}

APryorsCave::APryorsCave()
{
    PrimaryActorTick.bCanEverTick=false;
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Room"));
    RootComponent->SetMobility(EComponentMobility::Movable);
}

void APryorsCave::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Walker) Walker->Destroy();
    Walker=nullptr;
    Super::EndPlay(Reason);
}

FVector APryorsCave::At(int32 Spot) { return CaveRoom::Places[Spot]; }

UStaticMeshComponent* APryorsCave::Piece(UStaticMesh* Mesh,const FTransform& Place,UMaterialInterface* Material)
{
    if (!Mesh) return nullptr;
    auto* Part=NewObject<UStaticMeshComponent>(this);
    Part->SetMobility(EComponentMobility::Movable);
    Part->SetupAttachment(RootComponent);
    Part->SetStaticMesh(Mesh);
    if (Material) for (int32 I=0;I<Part->GetNumMaterials();++I) Part->SetMaterial(I,Material);
    Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Part->SetGenerateOverlapEvents(false);
    // The lamps of this side cast no shadows and the ones of the level do not reach it.
    Part->SetCastShadow(false);
    Part->SetRelativeTransform(Place);
    Part->RegisterComponent();
    return Part;
}

void APryorsCave::Box(const FVector& Low,const FVector& High,UMaterialInterface* Material)
{
    Piece(Cube,FTransform(FQuat::Identity,(Low+High)*.5,(High-Low)*.01),Material);
}

UStaticMeshComponent* APryorsCave::Model(const TCHAR* Name,const FTransform& Place,UMaterialInterface* Material)
{
    const FString Path=FString::Printf(TEXT("/Game/Pryors/Environments/Cave/SM_%s"),Name);
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
    if (!Mesh) UE_LOG(LogTemp,Warning,TEXT("PRYORS_CAVE missing %s"),*Path);
    auto* Part=Piece(Mesh,Place,Material);
    if (Part) Part->bForceMipStreaming=true;
    return Part;
}

void APryorsCave::Furniture(const TCHAR* Path,double X,double Y,double Yaw,double Z,const FVector& Size)
{
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,Path);
    if (!Mesh)
    {
        UE_LOG(LogTemp,Warning,TEXT("PRYORS_CAVE missing %s"),Path);
        return;
    }
    const FBox Bounds=Mesh->GetBoundingBox();
    const FQuat Turn(FVector::ZAxisVector,FMath::DegreesToRadians(Yaw));
    const FVector Foot=FVector(Bounds.GetCenter().X,Bounds.GetCenter().Y,Bounds.Min.Z)*Size;
    Piece(Mesh,FTransform(Turn,FVector(X,Y,Z)-Turn.RotateVector(Foot),Size));
}

UBoxComponent* APryorsCave::Block(const FVector& Low,const FVector& High,bool bCamera)
{
    auto* Solid=NewObject<UBoxComponent>(this);
    Solid->SetMobility(EComponentMobility::Movable);
    Solid->SetupAttachment(RootComponent);
    Solid->SetBoxExtent((High-Low)*.5,false);
    Solid->SetRelativeLocation((Low+High)*.5);
    Solid->SetCollisionObjectType(ECC_WorldStatic);
    Solid->SetCollisionResponseToAllChannels(ECR_Block);
    if (!bCamera) Solid->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
    Solid->SetGenerateOverlapEvents(false);
    // Nobody climbs on a bench.
    Solid->CanCharacterStepUpOn=ECB_No;
    Solid->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Solid->RegisterComponent();
    return Solid;
}

UMaterialInterface* APryorsCave::Glow(const FLinearColor& Tone)
{
    if (!White)
    {
        White=UTexture2D::CreateTransient(1,1,PF_B8G8R8A8);
        auto& Mip=White->GetPlatformData()->Mips[0];
        *static_cast<FColor*>(Mip.BulkData.Lock(LOCK_READ_WRITE))=FColor::White;
        Mip.BulkData.Unlock();
        White->UpdateResource();
    }
    auto* Made=UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr,
        TEXT("/Engine/EngineMaterials/Widget3DPassThrough_Opaque.Widget3DPassThrough_Opaque")),this);
    Made->SetTextureParameterValue(TEXT("SlateUI"),White);
    Made->SetVectorParameterValue(TEXT("BackColor"),FLinearColor::Transparent);
    Made->SetVectorParameterValue(TEXT("TintColorAndOpacity"),Tone);
    Made->SetScalarParameterValue(TEXT("OpacityFromTexture"),1);
    return Made;
}

// Cone is half the angle of the beam.
void APryorsCave::Lamp(const FVector& From,const FVector& To,const FLinearColor& Tone,float Candelas,float Cone,float Reach)
{
    auto* Light=NewObject<USpotLightComponent>(this);
    Light->SetOuterConeAngle(Cone);
    Light->SetInnerConeAngle(Cone*.35f);
    Light->SetMobility(EComponentMobility::Movable);
    Light->SetupAttachment(RootComponent);
    Light->SetRelativeLocationAndRotation(From,UKismetMathLibrary::FindLookAtRotation(From,To));
    Light->SetIntensityUnits(ELightUnits::Candelas);
    Light->SetIntensity(Candelas);
    Light->SetLightColor(Tone);
    Light->SetAttenuationRadius(Reach);
    Light->SetCastShadows(false);
    Light->SetVisibility(false);
    Light->RegisterComponent();
    Lamps.Add({Light,Candelas});
}

// Green shade on its cord. The pool of light falls under it.
void APryorsCave::Hang(double X,double Y,double Z,float Candelas)
{
    Model(TEXT("CavePendant"),FTransform(FVector(X,Y,Z)),Bulbs);
    Lamp(FVector(X,Y,Z-6),FVector(X+.01,Y,0),CaveRoom::Warm,Candelas,62,520);
}

// The bulb is at From. The wall arm looks along the right wall, the one on the ceiling turns to what it lights.
void APryorsCave::Fixture(const FVector& From,const FVector& To,bool bWall)
{
    if (bWall) Model(TEXT("CaveWallLamp"),FTransform(FRotator(0,-90,0),FVector(From.X,CaveRoom::Right,From.Z)),Bulbs);
    else Model(TEXT("CaveSpot"),FTransform(FRotator(0,(To-From).Rotation().Yaw,0),From),Bulbs);
}

// Walls, floor, ceiling, pipes and the stairs behind the door: one mesh that carries its own light.
void APryorsCave::Shell(float Lead)
{
    using namespace CaveRoom;
    const auto Own=[this](const TCHAR* Path)->UMaterialInstanceDynamic*
    {
        auto* Parent=LoadObject<UMaterialInterface>(nullptr,Path);
        return Parent ? UMaterialInstanceDynamic::Create(Parent,this) : nullptr;
    };
    Skin=Own(TEXT("/Game/Pryors/Environments/Cave/M_CaveRoom"));
    Bulbs=Own(TEXT("/Game/Pryors/Environments/Cave/M_CaveHome"));
    Shining=Unit*Lead;
    if (auto* Room=Model(TEXT("CaveRoom"),FTransform::Identity,Skin))
    {
        // The lamps of the room are already in its picture. Only the two lamps of the pages reach it.
        Room->SetLightingChannels(false,true,false);
        Room->SetForcedLodModel(1);
    }
    // Lit sign over the door.
    auto* Steel=LoadObject<UMaterialInterface>(nullptr,Iron);
    const double Middle=(DoorFrom+DoorTo)*.5;
    Box(FVector(Middle-35,Right-9,DoorHigh+17),FVector(Middle+35,Right,DoorHigh+45),Steel);
    Box(FVector(Middle-32,Right-10,DoorHigh+20),FVector(Middle+32,Right-8.5,DoorHigh+42),Glow(FLinearColor(1.1f,.36f,.08f)));
    auto* Sign=NewObject<UTextRenderComponent>(this);
    Sign->SetMobility(EComponentMobility::Movable);
    Sign->SetupAttachment(RootComponent);
    Sign->SetHorizontalAlignment(EHTA_Center);
    Sign->SetVerticalAlignment(EVRTA_TextCenter);
    Sign->SetWorldSize(17);
    Sign->SetTextRenderColor(FColor(12,6,3));
    Sign->SetRelativeLocationAndRotation(FVector(Middle,Right-10.6,DoorHigh+31),FRotator(0,-90,0));
    Sign->SetCastShadow(false);
    Sign->RegisterComponent();
    PryorsText::Sign(*Sign,TEXT("EXIT"));
    Lamp(FVector(Middle,Right+185,300),FVector(Middle,Right-110,20),FLinearColor(1,.62f,.32f),.42f*Lead,58,620);
}

void APryorsCave::Corner(float Lead)
{
    using namespace CaveRoom;
    // The last print from the drive-in hangs on the back wall beside the board.
    if (auto* Photo=PryorsLobbyMedia::WallPhoto())
    {
        const FQuat Facing=FRotationMatrix::MakeFromXY(-FVector::RightVector,-FVector::UpVector).ToQuat();
        auto* Ink=CastChecked<UMaterialInstanceDynamic>(Glow(FLinearColor(.76f,.72f,.66f)));
        Ink->SetTextureParameterValue(TEXT("SlateUI"),Photo);
        Box(FVector(Back+.3,181,125),FVector(Back+.6,247,177),Glow(FLinearColor(.65f,.59f,.48f)));
        Piece(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")),
            FTransform(Facing,FVector(Back+.75,214,152),FVector(.62,.465,1)),Ink);
        UE_LOG(LogTemp,Display,TEXT("PIPAS_MEDIA wall=1"));
    }
    for (const FPlace& Item : Models)
    {
        auto* Part=Model(Item.Name,FTransform(FRotator(0,Item.Yaw,0),FVector(Item.X,Item.Y,Item.Z)),FCString::Strcmp(Item.Name,TEXT("CaveNight")) &&
            FCString::Strcmp(Item.Name,TEXT("CaveFloorLamp")) ? nullptr : Bulbs.Get());
        if (Part && Item.bAside) Aside.Add(Part);
    }
    // The bag between the safe and the crate, from the first version.
    Furniture(TEXT("/Game/Pryors/Equipment/Duffel/SM_Duffel_Drop"),Back+50,92,20);
    // Pools of light where there is something to do, and darkness between them.
    Hang(330,15,235,.36f*Lead);
    Hang(330,-160,235,.32f*Lead);
    Hang(90,195,205,.32f*Lead);
    Hang(-48,-365,210,.34f*Lead);
    const FLinearColor Page(1,.80f,.58f);
    for (const FPageLamp& Item : PageLamps)
    {
        Fixture(Item.From,Item.To,Item.bWall);
        Lamp(Item.From+(Item.To-Item.From).GetSafeNormal()*6,Item.To,Page,Item.Part*Lead,Item.Cone,Item.Reach);
    }
    // Over the lockers and the wardrobe.
    const FVector Over(120,-265,312),Clothes(185,-505,100);
    Fixture(Over,Clothes,false);
    Lamp(Over,Clothes,FLinearColor(1,.70f,.42f),.40f*Lead,31,560);
    // The two cold lamps in their cages, on the ceiling.
    Lamp(FVector(-420,250,300),FVector(-419.9,250,0),Cool,.40f*Lead,76,620);
    Lamp(FVector(-400,-330,300),FVector(-399.9,-330,0),Cool,.40f*Lead,76,620);
    // Beside the sofa and on the night table.
    Lamp(FVector(-164,-488,138),FVector(-100,-460,20),Warm,.040f*Lead,65,260);
    Lamp(FVector(-550,-254,80),FVector(-562,-200,50),Warm,.021f*Lead,70,200);
}

// Everything the feet and the camera can touch, in plain boxes.
void APryorsCave::Solids()
{
    using namespace CaveRoom;
    auto* Floor=Block(FVector(-620,-580,-40),FVector(460,500,0));
    Floor->CanCharacterStepUpOn=ECB_Yes;
    Block(FVector(-620,-580,High),FVector(460,500,High+40));
    Block(FVector(Front,-580,0),FVector(Front+50,500,High));
    Block(FVector(-620,Left-50,0),FVector(460,Left,High));
    Block(FVector(Back-50,-580,0),FVector(Back,500,High));
    // The door is part of the wall: nobody walks up the steps.
    Block(FVector(-620,Right,0),FVector(460,Right+50,High));
    Block(FVector(DoorFrom,Right-60,0),FVector(-434,Right,DoorHigh));
    // The leaf, open into the room.
    Block(FVector(-434,418,0),FVector(-404,Right,208));
    Block(FVector(-419,392,0),FVector(-391,418,208));
    Block(FVector(-405,366,0),FVector(-377,392,208));
    Block(FVector(-391,344,0),FVector(-365,366,208));
    for (const double Y : {-300.,84.,380.}) Block(FVector(387,Y-19,0),FVector(Front,Y+19,High));
    // Benches, the table with the money and the steel shelf of the level.
    Block(FVector(316,-91,0),FVector(374,63,84));
    Block(FVector(316,-247,0),FVector(374,-93,84));
    Block(FVector(106,91,0),FVector(164,245,112));
    Block(FVector(138,385,0),FVector(292,443,88));
    Block(FVector(-137,385,0),FVector(17,443,88));
    Block(FVector(358,120,0),FVector(Front,340,222));
    Block(FVector(-345,420,0),FVector(-155,Right,200));
    Block(FVector(276,38,0),FVector(370,116,60),false);
    Block(FVector(258,-163,0),FVector(308,-117,96),false);
    Block(FVector(321,-288,0),FVector(374,-248,60),false);
    // The corner to live in.
    Block(FVector(175,Left,0),FVector(297,Left+63,212));
    Block(FVector(61,Left,0),FVector(155,Left+55,190));
    Block(FVector(-150,Left,0),FVector(54,Left+97,85));
    Block(FVector(-96,-393,0),FVector(0,-331,60),false);
    Block(FVector(-198,Left,0),FVector(-152,-484,150),false);
    Block(FVector(-331,Left,0),FVector(-256,Left+20,72),false);
    Block(FVector(-468,Left,0),FVector(-389,-474,101),false);
    Block(FVector(Back,-516,0),FVector(Back+73,-454,158));
    Block(FVector(Back,-298,0),FVector(Back+50,-250,88),false);
    Block(FVector(Back,-242,0),FVector(Back+104,-38,60));
    Block(FVector(Back,-10,0),FVector(Back+58,40,60),false);
    Block(FVector(Back,60,0),FVector(Back+78,134,60),false);
    Block(FVector(Back,152,0),FVector(Back+49,203,60),false);
    // The crate stands turned. A little less on the right leaves room to pass beside the open door.
    Block(FVector(-544,200,0),FVector(-484,214,101));
    Block(FVector(-566,214,0),FVector(-456,248,101));
    Block(FVector(-566,248,0),FVector(-464,275,101));
    Block(FVector(-566,275,0),FVector(-471,301,101));
    Block(FVector(-566,301,0),FVector(-484,312,101));
    Block(FVector(-524,312,0),FVector(-484,324,101));
    // The big valve of the pipe on the back wall, over the bucket.
    Block(FVector(Back,140,0),FVector(Back+40,170,150),false);
    Chair=Block(FVector(-26,-26,0),FVector(26,26,60),false);
}

void APryorsCave::Build(APryorsMenuScene& Scene)
{
    if (bBuilt) return;
    bBuilt=true;
    Home=&Scene;
    SetActorLocation(Scene.GetActorLocation());
    Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    // Everything is measured against the lamp over the money, so the two halves of the room share one exposure.
    const float Lead=Scene.Lead();
    Shell(Lead);
    Corner(Lead);
    Solids();
    Scene.Clear();
    Walker=GetWorld()->SpawnActor<APryorsCaveWalker>(GetActorLocation()+CaveRoom::Start+FVector(0,0,CaveRoom::Half+2),FRotator::ZeroRotator);
    Scene.Stroll=this;
    if (Walker)
    {
        // Keys, then the body, then the camera: all in the same frame.
        if (auto* Player=GetWorld()->GetFirstPlayerController()) Walker->GetCharacterMovement()->AddTickPrerequisiteActor(Player);
        Scene.AddTickPrerequisiteComponent(Walker->GetCharacterMovement());
        Walker->Rest(true);
    }
    UE_LOG(LogTemp,Display,TEXT("PRYORS_CAVE built parts=%d lamps=%d walker=%d lead=%.1f"),GetComponents().Num(),Lamps.Num(),int32(Walker!=nullptr),Lead);
}

void APryorsCave::Stand(APryorsMenuScene& Scene)
{
    Build(Scene);
    Look=FRotator(-4,0,0);
    Near=INDEX_NONE;
    if (!Walker) return;
    Walker->SetActorLocationAndRotation(GetActorLocation()+CaveRoom::Start+FVector(0,0,CaveRoom::Half+2),FRotator::ZeroRotator,false,nullptr,ETeleportType::TeleportPhysics);
    // The chair or the bag of this scene.
    FVector Seat;
    const bool bSeat=Scene.Chair(Seat);
    Chair->SetRelativeLocation(Seat+FVector(0,0,30));
    Chair->SetCollisionEnabled(bSeat ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
}

void APryorsCave::Present(bool bShow)
{
    bShow&=bBuilt;
    if (bShow==bOn) return;
    bOn=bShow;
    SetActorHiddenInGame(!bShow);
    if (Home.IsValid()) Home->Strip(bShow);
    Tidy(false);
    // The scene and the wardrobe put out every light that is visible, so these must really be off.
    for (const FLamp& Item : Lamps) if (Item.Light.IsValid()) Item.Light->SetVisibility(bShow);
    Lit=-1;
    if (!Walker) return;
    if (bShow) Walker->Dress();
    bResting=!bShow;
    Walker->Rest(bResting);
}

void APryorsCave::Shine(float Part)
{
    if (Part==Lit || (Part>0 && Part<1 && FMath::IsNearlyEqual(Part,Lit,.001f))) return;
    Lit=Part;
    for (const FLamp& Item : Lamps) if (Item.Light.IsValid()) Item.Light->SetIntensity(Item.Power*Part);
    // A page keeps a faint rest of the room around its own lamp.
    for (UMaterialInstanceDynamic* Made : {Skin.Get(),Bulbs.Get()}) if (Made) Made->SetScalarParameterValue(TEXT("Glow"),Shining*FMath::Lerp(.12f,1.f,Part));
}

// The new things on the benches leave the pictures of the pages as they were approved.
void APryorsCave::Tidy(bool bPage)
{
    if (bPage==bTidy) return;
    bTidy=bPage;
    for (const auto& Part : Aside) if (Part.IsValid()) Part->SetVisibility(!bPage);
}

void APryorsCave::Drive(APlayerController& Player,float Dt,bool bFree,const FKey& Held)
{
    Near=INDEX_NONE;
    const bool bBack=bFree && !bWasFree;
    bWasFree=bFree;
    if (!Walker || !bOn || !bFree) return;
    if (bBack)
    {
        // The Settings page may have changed it.
        PryorsSettings::FValues Values;
        Values.Load();
        Sensitivity=Values.Sensitivity;
    }
    else
    {
        float X=0,Y=0;
        Player.GetInputMouseDelta(X,Y);
        Look.Pitch=FMath::ClampAngle(Look.Pitch+Y*Sensitivity,-84.,84.);
        Look.Yaw=FRotator::NormalizeAxis(Look.Yaw+X*Sensitivity);
    }
    const auto Down=[&](EPryorsAction Action) { return PryorsKeys::Down(&Player,Action) || (Held.IsValid() && PryorsKeys::Is(Action,Held)); };
    const FVector Way=FRotator(0,Look.Yaw,0).RotateVector(FVector(Down(EPryorsAction::Forward)-Down(EPryorsAction::Backward),
        Down(EPryorsAction::Right)-Down(EPryorsAction::Left),0)).GetSafeNormal();
    Walker->GetCharacterMovement()->MaxWalkSpeed=PryorsFps::Pace(Down(EPryorsAction::Slow) ? 3 : Down(EPryorsAction::Run) ? 1 : 0);
    if (!Way.IsZero()) Walker->AddMovementInput(Way);

    const FVector Feet=Walker->GetActorLocation()-GetActorLocation();
    FVector Eye;
    FRotator Turn;
    View(Eye,Turn);
    double Best=CaveRoom::Narrow;
    for (int32 I=0;I<Spots;++I)
    {
        const FVector Place=At(I);
        if (FVector::Dist2D(Place,Feet)>CaveRoom::Reach) continue;
        const double Ahead=FVector::DotProduct((Place-Eye).GetSafeNormal(),Turn.Vector());
        if (Ahead>Best) { Best=Ahead; Near=I; }
    }
}

void APryorsCave::View(FVector& Eye,FRotator& Turn)
{
    Turn=Look;
    if (!Walker) return;
    const FVector Head=Walker->GetActorLocation()+FVector(0,0,CaveRoom::EyeHeight);
    Eye=PryorsPerspective::Place(*GetWorld(),Walker,Head,Look,0,Turn)-GetActorLocation();
}

void APryorsCave::Yield(double Page,const FVector& Eye)
{
    if (!bOn) return;
    Shine(1.f-FMath::SmoothStep(.45f,1.f,float(Page)));
    Tidy(Page>.4);
    if (!Walker) return;
    // Over a page nobody sees the body: it rests and costs nothing.
    if (const bool bRest=Page>=1;bRest!=bResting)
    {
        bResting=bRest;
        Walker->Rest(bRest);
    }
    // A body in front of the lens would fill the picture.
    const FVector Head=Walker->GetActorLocation()+FVector(0,0,CaveRoom::EyeHeight)-GetActorLocation();
    const bool bHide=Page>.5 || (Page>0 ? FVector::Dist2D(Eye,Head)<80 : FVector::Dist(Eye,Head)<55);
    if (Walker->IsHidden()!=bHide) Walker->SetActorHiddenInGame(bHide);
    // No lamp reaches the floor, so the material draws the shadow under the body.
    if (Skin)
    {
        Skin->SetVectorParameterValue(TEXT("Feet"),FLinearColor(Walker->GetActorLocation()-FVector(0,0,Walker->GetSimpleCollisionHalfHeight())));
        Skin->SetScalarParameterValue(TEXT("Shade"),bHide ? 0.f : .62f);
    }
}
