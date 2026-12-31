#include "PryorsHomeRooms.h"
#include "PryorsSceneryDetail.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"

namespace
{
    enum EMesh : uint8 { MDoorFrame, MHomeCalendar, MHomeClock, MHomeDrumLamp, MHomeFloorLamp, MHomePendant, MHomePictureBay,
        MHomePictureBoat, MHomePictureBottle, MHomePlant, MHomeSocket, MHomeSwitch, MHomeTelevision, MHomeWindow, MKitchenChair,
        MKitchenDoor, MKitchenDrawers, MKitchenFood, MKitchenHood, MKitchenIslandStone, MKitchenIslandWood, MKitchenLarder,
        MKitchenOven, MKitchenPots, MKitchenRoom, MKitchenRunStone, MKitchenRunWood, MKitchenShelf, MKitchenStool, MKitchenTable,
        MKitchenThings, MKitchenWallCabinet, MLivingArmchair, MLivingCabinet, MLivingDining, MLivingFloor, MLivingLowTable,
        MLivingRug, MLivingShelfThings, MLivingSideboard, MLivingThings, MLivingWalls, Meshes };
    constexpr const TCHAR* Names[Meshes]={TEXT("DoorFrame"),TEXT("HomeCalendar"),TEXT("HomeClock"),TEXT("HomeDrumLamp"),
        TEXT("HomeFloorLamp"),TEXT("HomePendant"),TEXT("HomePictureBay"),TEXT("HomePictureBoat"),TEXT("HomePictureBottle"),
        TEXT("HomePlant"),TEXT("HomeSocket"),TEXT("HomeSwitch"),TEXT("HomeTelevision"),TEXT("HomeWindow"),TEXT("KitchenChair"),
        TEXT("KitchenDoor"),TEXT("KitchenDrawers"),TEXT("KitchenFood"),TEXT("KitchenHood"),TEXT("KitchenIslandStone"),
        TEXT("KitchenIslandWood"),TEXT("KitchenLarder"),TEXT("KitchenOven"),TEXT("KitchenPots"),TEXT("KitchenRoom"),
        TEXT("KitchenRunStone"),TEXT("KitchenRunWood"),TEXT("KitchenShelf"),TEXT("KitchenStool"),TEXT("KitchenTable"),
        TEXT("KitchenThings"),TEXT("KitchenWallCabinet"),TEXT("LivingArmchair"),TEXT("LivingCabinet"),TEXT("LivingDining"),
        TEXT("LivingFloor"),TEXT("LivingLowTable"),TEXT("LivingRug"),TEXT("LivingShelfThings"),TEXT("LivingSideboard"),
        TEXT("LivingThings"),TEXT("LivingWalls")};

    // As in cena.json and cena_sala.json: room, cm from its corner, quarter of the turn in degrees, phases as bits.
    // The approved fridge and sofa are not here: the house keeps drawing its own, in the same place.
    struct FRow { EMesh Mesh; uint8 Room; double X,Y,Z; int16 Turn; uint8 Phases; };
    constexpr FRow Rows[]={
        {MKitchenRoom,0,0,0,0,0,7}, {MDoorFrame,0,320,-10,0,90,7}, {MDoorFrame,0,920,970,0,-90,7}, {MDoorFrame,0,1390,790,0,180,7}, {MHomeWindow,0,0,480,100,0,7},
        {MHomePendant,0,795,380,360,0,7}, {MHomePendant,0,965,380,360,0,7}, {MHomePendant,0,380,600,360,0,7}, {MKitchenRunWood,0,830,0,0,90,3}, {MKitchenDoor,0,551,0,0,90,7},
        {MKitchenOven,0,613,0,0,90,7}, {MKitchenDrawers,0,675,0,0,90,7}, {MKitchenDoor,0,737,0,0,90,7}, {MKitchenDrawers,0,799,0,0,90,7}, {MKitchenDoor,0,861,0,0,90,7},
        {MKitchenDoor,0,923,0,0,90,7}, {MKitchenDoor,0,985,0,0,90,7}, {MKitchenDoor,0,1047,0,0,90,7}, {MKitchenDrawers,0,1109,0,0,90,7}, {MKitchenLarder,0,1280,2,0,90,7},
        {MKitchenIslandWood,0,880,380,0,90,3}, {MKitchenTable,0,380,600,0,90,7}, {MKitchenPots,0,613,31,96.6,90,7}, {MKitchenFood,0,850,380,105,90,7}, {MHomeCalendar,0,760,960,138,-90,7},
        {MHomeSwitch,0,1032,960,104,-90,7}, {MHomeSwitch,0,432,0,104,90,7}, {MHomeSwitch,0,1380,690,104,180,7}, {MHomeSocket,0,700,0,112,90,7}, {MHomeSocket,0,905,0,112,90,7},
        {MKitchenLarder,0,560,958,0,-90,7}, {MKitchenShelf,0,400,960,0,-90,7}, {MKitchenChair,0,320,686,0,-90,1}, {MKitchenChair,0,440,686,0,-90,1}, {MKitchenChair,0,320,514,0,90,1},
        {MKitchenChair,0,440,514,0,90,1}, {MKitchenShelf,0,775,0,0,90,1}, {MKitchenShelf,0,1010,0,0,90,1}, {MKitchenChair,0,290,686,0,-90,6}, {MKitchenChair,0,380,686,0,-90,6},
        {MKitchenChair,0,470,686,0,-90,6}, {MKitchenChair,0,290,514,0,90,6}, {MKitchenChair,0,380,514,0,90,6}, {MKitchenChair,0,470,514,0,90,6}, {MKitchenHood,0,613,0,0,90,6},
        {MKitchenThings,0,800,16,95,90,6}, {MHomeClock,0,520,960,215,-90,6}, {MKitchenStool,0,775,448,0,-90,6}, {MKitchenStool,0,880,448,0,-90,6}, {MKitchenStool,0,985,448,0,-90,6},
        {MKitchenShelf,0,765,0,0,90,2}, {MKitchenWallCabinet,0,893,0,0,90,6}, {MKitchenWallCabinet,0,1022,0,0,90,6}, {MKitchenRunStone,0,830,0,0,90,4}, {MKitchenIslandStone,0,880,380,0,90,4},
        {MKitchenChair,0,234,600,0,0,4}, {MKitchenChair,0,526,600,0,180,4}, {MKitchenWallCabinet,0,764,0,0,90,4},
        {MLivingWalls,1,0,0,0,0,7}, {MLivingFloor,1,0,0,0,0,7}, {MDoorFrame,1,440,-10,0,90,7}, {MDoorFrame,1,690,970,0,-90,7}, {MDoorFrame,1,-10,240,0,0,7},
        {MDoorFrame,1,1290,700,0,180,7}, {MHomeWindow,1,390,960,100,-90,7}, {MHomeDrumLamp,1,870,390,360,0,7}, {MHomeDrumLamp,1,235,370,360,0,7}, {MHomeFloorLamp,1,412,548,0,0,7},
        {MLivingCabinet,1,170,1,0,90,7}, {MHomeTelevision,1,170,25,50,90,7}, {MLivingRug,1,240,360,0,90,7}, {MLivingLowTable,1,240,372,0,90,7}, {MLivingThings,1,240,372,42,90,7},
        {MLivingArmchair,1,455,335,0,168,7}, {MLivingDining,1,870,390,0,90,7}, {MLivingSideboard,1,1040,959,0,-90,7}, {MHomePlant,1,545,905,0,20,7}, {MHomePictureBay,1,1280,390,140,180,7},
        {MHomeSwitch,1,548,0,106,90,7}, {MHomeSwitch,1,582,960,106,-90,7}, {MHomeSwitch,1,1280,592,106,180,7}, {MHomeSocket,1,310,1.6,30,90,7}, {MHomeSocket,1,1200,958.4,30,-90,7},
        {MKitchenChair,1,810,466,0,-90,1}, {MKitchenChair,1,930,466,0,-90,1}, {MKitchenChair,1,810,314,0,90,1}, {MKitchenChair,1,930,314,0,90,1}, {MKitchenChair,1,780,466,0,-90,6},
        {MKitchenChair,1,870,466,0,-90,6}, {MKitchenChair,1,960,466,0,-90,6}, {MKitchenChair,1,780,314,0,90,6}, {MKitchenChair,1,870,314,0,90,6}, {MKitchenChair,1,960,314,0,90,6},
        {MLivingShelfThings,1,1040,932,95,-90,6}, {MLivingArmchair,1,105,850,0,-38,6}, {MHomeFloorLamp,1,196,905,0,0,6}, {MHomePictureBottle,1,0,655,135,0,6}, {MHomePictureBoat,1,0,725,135,0,6},
        {MHomePlant,1,1222,62,0,200,6}, {MKitchenChair,1,714,390,0,0,4}, {MKitchenChair,1,1026,390,0,180,4},
    };

    constexpr double High=360;
    // The house has a concrete slab 3.5 cm high under its roof and a coat 1.5 cm thick on the inner face of outer walls:
    // the room stands just inside both.
    constexpr double Lift=4.2, Inset=2;

    const FName RoomsTag(TEXT("HomeRooms"));

    // Approved colours of each phase: fronts, boarding and textiles; then the painted tiles of the kitchen.
    constexpr uint32 Fronts[3]={0xc3b896,0x437a84,0x456f5b}, Accents[3]={0x4d6d94,0x33788a,0x3c7360};

    // The lamps of the page, in cm of the room: where their shine comes from, and the height they light up to.
    const FVector LampAt[2][3]={{{795,380,245},{965,380,245},{380,600,245}},{{870,390,257},{235,370,257},{412,548,146}}};
    constexpr float LampTop[2]={238,240};

    bool Blocks(const FRow& Row)
    {
        switch (Row.Mesh)
        {
        case MKitchenRunStone: case MKitchenRunWood: case MKitchenIslandStone: case MKitchenIslandWood: case MKitchenTable:
        case MLivingCabinet: case MLivingDining: case MLivingSideboard: return true;
        // Only the one that takes the place of the second fridge.
        case MKitchenLarder: return Row.Y<480;
        default: return false;
        }
    }

    FString AssetPath(const TCHAR* Name) { return FString::Printf(TEXT("/Game/Pryors/Environments/Homes/%s"),Name); }
    template<class T> T* Load(const FString& Path) { return FPackageName::DoesPackageExist(Path) ? LoadObject<T>(nullptr,*Path) : nullptr; }

    bool Inside(const PryorsHomeRooms::FRect& R,double X,double Y) { return X>R.X && X<R.X+R.Wide && Y>R.Y && Y<R.Y+R.Deep; }
}

TArray<PryorsHomeRooms::FPiece> PryorsHomeRooms::Layout(int32 Kind)
{
    TArray<FPiece> List;
    if (Kind<PryorsNeighbourhoodPlan::Phase1 || Kind>PryorsNeighbourhoodPlan::Phase3) return List;
    for (const FRow& Row : Rows)
    {
        if (!(Row.Phases>>Kind&1)) continue;
        const FRect& R=Rect[Row.Room];
        const double Wide=R.Wide*100, Deep=R.Deep*100;
        const bool bShell=Row.Mesh==MKitchenRoom || Row.Mesh==MLivingWalls || Row.Mesh==MLivingFloor;
        const bool bInWall=Row.Mesh==MDoorFrame || Row.Mesh==MHomeWindow;
        FVector At(Row.X,Row.Y,Row.Z), Scale=FVector::OneVector;
        if (bShell)
        {
            At=FVector(Inset,Inset,Lift);
            Scale=FVector((Wide-2*Inset)/Wide,(Deep-2*Inset)/Deep,(High-Lift-.5)/High);
        }
        else if (!bInWall)
        {
            // Everything moves in with the walls, and up with the floor but never into the ceiling: the hood already reaches it.
            At=FVector(Inset+Row.X*(Wide-2*Inset)/Wide,Inset+Row.Y*(Deep-2*Inset)/Deep,Row.Mesh==MKitchenHood ? Row.Z : FMath::Min(Row.Z+Lift,High-.5));
        }
        At+=FVector(R.X,R.Y,0)*100;
        List.Add({Names[Row.Mesh],Row.Room,FTransform(FRotator(0,Row.Turn,0),At,Scale),Blocks(Row),bInWall});
    }
    return List;
}

bool PryorsHomeRooms::Furnish(AActor& Owner,const FTransform& Frame,int32 Kind)
{
    const TArray<FPiece> List=Layout(Kind);
    if (List.IsEmpty()) return false;
    // Everything first: a missing asset leaves the plain furniture, never half a room.
    TMap<FString,UStaticMesh*> Models;
    for (const FPiece& Piece : List)
    {
        if (Models.Contains(Piece.Name)) continue;
        auto* Mesh=Load<UStaticMesh>(AssetPath(*(FString(TEXT("SM_"))+Piece.Name)));
        if (!Mesh || !Mesh->GetMaterial(0)) return false;
        Models.Add(Piece.Name,Mesh);
    }
    UTexture2D* Light[2][2];
    constexpr const TCHAR* RoomNames[2]={TEXT("kitchen"),TEXT("living")};
    for (int32 Room=0;Room<2;++Room) for (int32 I=0;I<2;++I)
    {
        Light[Room][I]=Load<UTexture2D>(AssetPath(*FString::Printf(TEXT("T_Home_%s_%s_%d"),RoomNames[Room],I ? TEXT("air") : TEXT("walls"),Kind+1)));
        if (!Light[Room][I]) return false;
    }

    const FTransform World=Frame*Owner.GetActorTransform();
    const auto Colour=[](uint32 Hex) { return FLinearColor::FromSRGBColor(FColor(Hex>>16,(Hex>>8)&255,Hex&255)); };
    const auto Vector=[](const FVector& V) { return FLinearColor(V.X,V.Y,V.Z,0); };
    // One material for each sheet in each room: it carries the frame of the room and its light.
    TMap<TPair<int32,UMaterialInterface*>,UMaterialInstanceDynamic*> Looks;
    const auto Look=[&](int32 Room,UMaterialInterface* Sheet)
    {
        auto*& Made=Looks.FindOrAdd({Room,Sheet});
        if (Made) return Made;
        const FRect& R=Rect[Room];
        Made=UMaterialInstanceDynamic::Create(Sheet,&Owner);
        Made->SetVectorParameterValue(TEXT("Origin"),Vector(World.TransformPosition(FVector(R.X,R.Y,0)*100)));
        Made->SetVectorParameterValue(TEXT("AxisX"),Vector(World.TransformVectorNoScale(FVector::XAxisVector)));
        Made->SetVectorParameterValue(TEXT("AxisY"),Vector(World.TransformVectorNoScale(FVector::YAxisVector)));
        Made->SetVectorParameterValue(TEXT("AxisZ"),Vector(World.TransformVectorNoScale(FVector::ZAxisVector)));
        Made->SetVectorParameterValue(TEXT("Size"),Vector(FVector(R.Wide*100,R.Deep*100,High)));
        const bool bShell=Sheet->GetName().EndsWith(TEXT("Shell")) || Sheet->GetName().EndsWith(TEXT("Frame"));
        Made->SetVectorParameterValue(TEXT("Tint"),Colour(bShell ? Accents[Kind] : Fronts[Kind]));
        Made->SetTextureParameterValue(TEXT("Walls"),Light[Room][0]);
        Made->SetTextureParameterValue(TEXT("Air"),Light[Room][1]);
        for (int32 I=0;I<3;++I) Made->SetVectorParameterValue(*FString::Printf(TEXT("Lamp%d"),I),Vector(LampAt[Room][I]));
        Made->SetScalarParameterValue(TEXT("LampTop"),LampTop[Room]);
        Made->SetScalarParameterValue(TEXT("Lamps"),1);
        return Made;
    };

    TMap<FString,UInstancedStaticMeshComponent*> Batches;
    for (const FPiece& Piece : List)
    {
        auto*& Parts=Batches.FindOrAdd(FString::Printf(TEXT("%s %d %d"),Piece.Name,Piece.Room,Piece.bBlocks));
        if (!Parts)
        {
            UStaticMesh* Mesh=Models[Piece.Name];
            Parts=NewObject<UInstancedStaticMeshComponent>(&Owner);
            Parts->SetMobility(EComponentMobility::Static);
            Parts->SetupAttachment(Owner.GetRootComponent());
            Parts->SetStaticMesh(Mesh);
            Parts->SetMaterial(0,Look(Piece.Room,Mesh->GetMaterial(0)));
            Parts->SetCollisionProfileName(Piece.bBlocks ? TEXT("BlockAll") : TEXT("NoCollision"));
            // Their shadows are already in the light calculated beforehand.
            Parts->SetCastShadow(false);
            Parts->SetGenerateOverlapEvents(false);
            Parts->SetCanEverAffectNavigation(false);
            Parts->SetCullDistances(5100,6000);
            Parts->ComponentTags.Add(RoomsTag);
            Parts->RegisterComponent();
            UPryorsSceneryDetail::QueueBatch(*Parts);
        }
        Parts->AddInstance(Piece.Local*Frame);
    }
    // One weak lamp a room for people and weapons, switched like the other lamps inside.
    for (const FRect& R : Rect)
    {
        auto* Glow=NewObject<UPointLightComponent>(&Owner);
        Glow->SetMobility(EComponentMobility::Movable);
        Glow->SetupAttachment(Owner.GetRootComponent());
        Glow->SetRelativeLocation(Frame.TransformPosition(FVector(R.X+R.Wide/2,R.Y+R.Deep/2,2.6)*100));
        Glow->SetCastShadows(false);
        Glow->SetIntensityUnits(ELightUnits::Candelas);
        Glow->SetIntensity(8);
        Glow->SetLightColor(FLinearColor(1.f,.8f,.55f));
        Glow->SetAttenuationRadius(900);
        Glow->SetSourceRadius(12.f);
        Glow->SetSpecularScale(.25f);
        Glow->MaxDrawDistance=3500.f;
        Glow->MaxDistanceFadeRange=800.f;
        Glow->ComponentTags.Add(TEXT("InsideLamp"));
        Glow->ComponentTags.Add(RoomsTag);
        Glow->RegisterComponent();
    }
    return true;
}

bool PryorsHomeRooms::Covers(int32 Kind,double X,double Y)
{
    return Kind>=PryorsNeighbourhoodPlan::Phase1 && Kind<=PryorsNeighbourhoodPlan::Phase3 && (Inside(Rect[0],X,Y) || Inside(Rect[1],X,Y));
}

bool PryorsHomeRooms::Covers(int32 Kind,const PryorsNeighbourhoodPlan::FPlaced& Piece)
{
    using namespace PryorsNeighbourhoodPlan;
    // The sofa and the first fridge are approved models that stay where they are.
    if (Piece.Model==Sofa || (Piece.Model==Fridge && Piece.X<-37.4)) return false;
    return Covers(Kind,Piece.X,Piece.Y);
}

bool PryorsHomeRooms::Covers(int32 Kind,const PryorsNeighbourhoodPlan::FThing& Piece)
{
    return Covers(Kind,(Piece.X0+Piece.X1)/2,(Piece.Y0+Piece.Y1)/2);
}

bool PryorsHomeRooms::Covers(int32 Kind,const PryorsNeighbourhoodPlan::FRoom& Room)
{
    return Covers(Kind,(Room.X0+Room.X1)/2,(Room.Y0+Room.Y1)/2);
}

bool PryorsHomeRooms::Covers(int32 Kind,const PryorsNeighbourhoodPlan::FWall& Wall,const PryorsNeighbourhoodPlan::FOpening& Hole)
{
    if (!Hole.bShutter) return false;
    const bool bAlongX=Wall.X1-Wall.X0>Wall.Y1-Wall.Y0;
    // Just inside the room on either side of the wall.
    for (const double Side : {Wall.Out>0 ? -.1 : .1})
        if (Covers(Kind,bAlongX ? Hole.At : (Side<0 ? Wall.X0 : Wall.X1)+Side,bAlongX ? (Side<0 ? Wall.Y0 : Wall.Y1)+Side : Hole.At)) return true;
    return false;
}

void PryorsHomeRooms::SetLamps(UWorld& World,FName PlotTag,bool bLit)
{
    for (TActorIterator<AActor> It(&World);It;++It)
    {
        if (!It->ActorHasTag(PlotTag)) continue;
        It->ForEachComponent<USceneComponent>(false,[bLit](USceneComponent* Part)
        {
            if (!Part->ComponentHasTag(RoomsTag)) return;
            if (auto* Parts=Cast<UInstancedStaticMeshComponent>(Part))
            {
                if (auto* Look=Cast<UMaterialInstanceDynamic>(Parts->GetMaterial(0))) Look->SetScalarParameterValue(TEXT("Lamps"),bLit);
            }
            else Part->SetVisibility(bLit);
        });
    }
}
