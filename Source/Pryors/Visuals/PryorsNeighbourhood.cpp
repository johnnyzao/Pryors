#include "PryorsNeighbourhood.h"
#include "PryorsSceneryMesh.h"
#include "PryorsSceneryDetail.h"
#include "PryorsNeighbourhoodLand.h"
#include "PryorsHomeRooms.h"
#include "PryorsHomeKitchen.h"
#include "PryorsHomeSecrets.h"
#include "PryorsHomeKeyRack.h"
#include "PryorsHomeMode.h"
#include "PryorsPortoItems.h"
#include "PryorsNeighbourhoodSpots.h"

#include "CollisionQueryParams.h"
#include "Components/BoxComponent.h"
#include "PryorsMeadowComponent.h"
#include "Hash/Blake3.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/TextRenderComponent.h"
#include "DynamicMesh/DynamicMesh3.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/PackageName.h"
#include "PryorsSettings.h"
#include "PryorsCar.h"
#include "PryorsCity.h"
#include "PryorsHouseRules.h"
#include "PryorsOnline.h"
#include "PryorsContact.h"
#include "PryorsHomeDoors.h"
#include "PryorsFleetMeshes.h"
#include "PryorsGateBox.h"
#include "PryorsHomeSecurity.h"
#include "PryorsLift.h"
#include "PryorsRaidRules.h"
#include "PryorsOwnerDrive.h"
#include "PryorsStreetName.h"
#include "PryorsText.h"
#include "EngineUtils.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#endif

// Kept out of the global names, where the engine's own templates would trip over them.
namespace PryorsNeighbourhoodPlan::Built
{
    // The resident plot is the origin of the entire private street.
    int32 Own=0;
    bool bLetting=false,bRentalStreet=false,bShowHome=false,bStreetOwner=false;
    int32 PracticePlot=INDEX_NONE;
    constexpr double BoardX=-2.45,BoardOut=-.32,BoardHigh=1.48;
    // The home of this visit, chosen before the street is built.
    int32 Living=Phase1;
    const FHome& Mine() { return Home[Living]; }
    FSpot MyPlot() { return Living==Owner ? OwnerAt() : PlotAt(Own); }
    // The own yard is the zero of the world: hatch and basement count from it.
    double MyHigh() { return Living==Owner ? EndHigh() : PlotHigh[Own]; }

    // Finishes: town surface, the plain colour used while it has not been imported, and the colour of the approved
    // drawing laid on the grain of that surface.
    // Own is a whole material made for one use, which comes first when it is imported.
    struct FFinish { const TCHAR* Rich; const TCHAR* Plain; uint32 Tint=0; double Size=0; const TCHAR* Own=nullptr; };
    constexpr const TCHAR *Grain=TEXT("Wall_oat"), *Rough=TEXT("Stone_garage");
    constexpr FFinish Asphalt{TEXT("Asphalt_shale"),TEXT("shale"),0,0,TEXT("/Game/Pryors/Environments/Ground/M_Ground_Road")}, Paving{TEXT("Paving_biscuit"),TEXT("biscuit")},
        Brick{TEXT("Brick_shade"),TEXT("shade"),0xa5745a}, Stone{TEXT("Stone_granite"),TEXT("shade")}, Concrete{Rough,TEXT("garage"),0x8f8b84},
        Tile{TEXT("Roof_terracotta"),TEXT("terracotta"),0xa5583c}, Render{Grain,TEXT("oat"),0xb3aca0}, Pale{TEXT("Wall_ivory"),TEXT("ivory")},
        Casing{Rough,TEXT("garage"),0xa39d92}, Earth{Grain,TEXT("sand"),0x8f8a62,600}, Track{Rough,TEXT("biscuit"),0x93836a,500},
        Grass{Grain,TEXT("leaf"),0x8f9468,900,TEXT("/Game/Pryors/Environments/Ground/M_Ground_Pad")}, Wood{Grain,TEXT("bark"),0x6b4e36}, Boards{Grain,TEXT("bark"),0x9a7550}, Shutter{Grain,TEXT("bark"),0x6a5138},
        Sheet{Grain,TEXT("bark"),0x7a5f48}, Leaf{Grain,TEXT("leaf"),0x5f7b41}, Hedging{Grain,TEXT("leaf"),0x5f7f4c}, Pine{Grain,TEXT("pine"),0x3f5a35},
        Iron{Grain,TEXT("garage"),0x6d7880}, Zinc{Grain,TEXT("garage"),0x8c8f8e}, Rust{Grain,TEXT("bark"),0x8a7a6a}, Sand{Grain,TEXT("sand"),0xc9b07c},
        Canvas{Grain,TEXT("leaf"),0x6d7350}, Ink{Grain,TEXT("ink"),0x2b2f33}, Blue{Grain,TEXT("blue"),0x4d7ba0}, Salt{Grain,TEXT("ivory"),0xe4ddcf},
        Cement{Rough,TEXT("garage"),0x9c968b}, Cream{Grain,TEXT("ivory"),0xe9e4d8}, Lime{Grain,TEXT("ivory"),0xece7dc}, Chalk{Grain,TEXT("ivory"),0xf1ede3},
        Petrol{Grain,TEXT("ink"),0x2f6571}, Bottle{Grain,TEXT("ink"),0x2c5a49}, Dusk{Grain,TEXT("ink"),0x25343b}, Coal{Grain,TEXT("ink"),0x14191c}, Steel{Grain,TEXT("garage"),0x8c9a9c};
    // Colour of the render of each plot in phase 2.
    constexpr uint32 Coats[Plots]={0xe6dcc4,0xc9a27c,0x9fb0ac,0xd9c08a,0xdcd8cc,0xb98a78,0xa9b59a};

    // How each home shows from the street: outer wall, its cap and piers, gate, house, frames and shutters.
    struct FStyle { FFinish Body,Cap,Gate,House,Trim,Wood; double Pier; int32 Ribs; double Rib; int32 Lamps; bool bCanopy,bPlinth; };
    FStyle Style(int32 Kind,int32 Plot)
    {
        const FFinish Coat{Grain,TEXT("oat"),Coats[FMath::Clamp(Plot,0,Plots-1)]};
        switch (Kind)
        {
        case Phase2: return {Coat,Stone,Petrol,Coat,Stone,Petrol,3.3,10,.09,1,false,false};
        case Phase3: return {Cream,Stone,Dusk,Lime,Stone,Bottle,3.6,6,.12,2,true,true};
        case Owner: return {Cream,Stone,Coal,Chalk,Stone,Dusk,3.8,6,.12,2,true,true};
        default: return {Brick,Concrete,Sheet,Render,Casing,Shutter,3.2,22,.1,1,false,false};
        }
    }

    // Lights that change by night.
    const FName InsideLamp(TEXT("InsideLamp")), StreetLamp(TEXT("StreetLamp"));
    constexpr float LampCandelas=60, LanternCandelas=14, InsideDay=8, InsideNight=11, MoonShare=.07f, SkyShare=1;

    enum EUse : uint8 { Paint=0, Solid=1, Shade=2, Wall=Solid|Shade, Unseen=4 };

    // Measured once: the devices are drawn again without the land.
    TAutoConsoleVariable<int32> NewHomes(TEXT("Pryors.NewHomes"),1,TEXT("1: the new houses. 0: the homes from before. Read when My Base is built."));
    TUniquePtr<FLand> MeasuredLand;
    const FLand& Measured() { if (!MeasuredLand) MeasuredLand=MakeUnique<FLand>(); return *MeasuredLand; }
    void ReadHomes(int32 Choice) { PryorsNeighbourhoodPlan::UseNewHomes(NewHomes.GetValueOnGameThread()!=0,Living,Choice,Own); MeasuredLand.Reset(); }

    struct FSite
    {
        AActor& Owner;
        const FLand& Land=Measured();
        TMap<FString,UMaterialInterface*> Looks;
        const FSpot Base=MyPlot();
        const double BaseHigh=MyHigh();
        // The place being drawn, in the axes of the own plot.
        FTransform Frame;
        TMap<FString,UInstancedStaticMeshComponent*> Batches;
        int32 Pieces=0;
        // Trees of the yard so far: every fifth is a cypress, as drawn.
        int32 Planted=0;
        // While true only what stops things is made, and nobody sees it: a model is drawn there.
        bool bVeil=false;
        // Long planters and lift posts so far.
        int32 Planters=0,Posts=0;

        // Height in metres, and how much it rises per metre along X and Y.
        void Go(const FSpot& Place,double High=0,double AlongX=0,double AlongY=0)
        {
            const FSpot S=Seen(Base,Place);
            const FQuat Tilt=FRotationMatrix::MakeFromXY(FVector(1,0,AlongX),FVector(0,1,AlongY)).ToQuat();
            Frame=FTransform(FQuat(FVector::ZAxisVector,S.A)*Tilt,FVector(S.X,S.Y,High-BaseHigh)*100);
        }
        // Upright on the open land.
        void Stand(const FSpot& Place) { Go(Place,Land.Ground(Place.X,Place.Y)-.06); }
        static FString Name(const FFinish& Finish)
        {
            return FString::Printf(TEXT("%s %06x %d %s"),Finish.Rich ? Finish.Rich : Finish.Plain ? Finish.Plain : TEXT(""),Finish.Tint,int32(Finish.Size),Finish.Own ? Finish.Own : TEXT(""));
        }
        // Whether the material made for it is imported. Asked for every piece, so the answer is kept.
        static bool Has(const FFinish& Finish)
        {
            if (!Finish.Own) return false;
            static TMap<FString,bool> Known;
            if (const bool* Old=Known.Find(Finish.Own)) return *Old;
            return Known.Add(Finish.Own,FPackageName::DoesPackageExist(Finish.Own));
        }
        UMaterialInterface* Material(const FFinish& Finish)
        {
            auto*& Look=Looks.FindOrAdd(Name(Finish));
            if (Look) return Look;
            if (Has(Finish)) return Look=LoadObject<UMaterialInterface>(nullptr,Finish.Own);
            const FString Rich=FString(TEXT("/Game/Pryors/Art/Town/MI_Town_"))+(Finish.Rich ? Finish.Rich : TEXT(""));
            if (!Finish.Rich || !FPackageName::DoesPackageExist(Rich))
                return Look=LoadObject<UMaterialInterface>(nullptr,*(FString(TEXT("/Game/Pryors/Art/Clay/M_"))+Finish.Plain));
            Look=LoadObject<UMaterialInterface>(nullptr,*Rich);
            if (!Finish.Tint) return Look;
            auto* Painted=UMaterialInstanceDynamic::Create(Look,&Owner);
            Painted->SetVectorParameterValue(TEXT("Tint"),FLinearColor::FromSRGBColor(FColor(Finish.Tint>>16,(Finish.Tint>>8)&255,Finish.Tint&255)));
            if (Finish.Size>0) Painted->SetScalarParameterValue(TEXT("Size"),float(Finish.Size));
            return Look=Painted;
        }
        UInstancedStaticMeshComponent* Batch(const FString& Key,const TCHAR* Mesh)
        {
            auto*& Parts=Batches.FindOrAdd(Key);
            if (Parts) return Parts;
            Parts=NewObject<UInstancedStaticMeshComponent>(&Owner);
            Parts->SetMobility(EComponentMobility::Static);
            Parts->SetupAttachment(Owner.GetRootComponent());
            Parts->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Mesh));
            Parts->SetGenerateOverlapEvents(false);
            Parts->SetCanEverAffectNavigation(false);
            return Parts;
        }
        // Metres. Base height, then width along X, depth along Y and height. Reach hides small things from afar.
        void Put(const TCHAR* Mesh,const FFinish& Finish,const FTransform& Local,uint8 Use,double Reach)
        {
            if (bVeil)
            {
                if (!(Use&Solid)) return;
                Use=Solid|Unseen;
            }
            constexpr double District=16000;
            const FTransform Where=Local*Frame;
            const FVector At=Where.GetLocation();
            const FString Key=FString::Printf(TEXT("%s %s %d %d %d %d"),Mesh,*Name(Finish),Use,int32(Reach),
                FMath::FloorToInt32(At.X/District),FMath::FloorToInt32(At.Y/District));
            const bool bNew=!Batches.Contains(Key);
            auto* Parts=Batch(Key,Mesh);
            if (bNew)
            {
                if (auto* Look=Material(Finish)) Parts->SetMaterial(0,Look);
                Parts->SetCollisionProfileName(Use&Solid ? TEXT("BlockAll") : TEXT("NoCollision"));
                Parts->SetCastShadow((Use&Shade)!=0);
                if (Use&Unseen) Parts->SetVisibility(false);
                if (Reach>0) Parts->SetCullDistances(int32(Reach*85),int32(Reach*100));
                Parts->RegisterComponent();
            }
            Parts->AddInstance(Where);
            ++Pieces;
        }
        void Box(const FFinish& Finish,double X,double Y,double Z,double W,double D,double H,uint8 Use=Wall,double Reach=0,const FQuat& Turn=FQuat::Identity)
        {
            Put(TEXT("/Engine/BasicShapes/Cube.Cube"),Finish,FTransform(Turn,FVector(X,Y,Z+H/2)*100,FVector(W,D,H)),Use,Reach);
        }
        // A flat piece that tells its material where it is and at which sides the ground beside creeps in: low X, low Y, high X, high Y, in metres.
        // Place is its middle on the picture, when it is not the one of the plot.
        void Floor(const FFinish& Finish,double X,double Y,double Z,double W,double D,double H,const FVector4& Creep,bool bJoined,uint8 Use,double Reach=0,
            const FQuat& Turn=FQuat::Identity,TOptional<FVector2D> Place={})
        {
            if (!Has(Finish)) { if (Finish.Plain) Box(Finish,X,Y,Z,W,D,H,Use,Reach,Turn); return; }
            constexpr double District=16000;
            const FTransform Where=FTransform(Turn,FVector(X,Y,Z+H/2)*100,FVector(W,D,H))*Frame;
            const FString Key=FString::Printf(TEXT("floor %s %d %d %d %d"),*Name(Finish),Use,int32(Reach),
                FMath::FloorToInt32(Where.GetLocation().X/District),FMath::FloorToInt32(Where.GetLocation().Y/District));
            const bool bNew=!Batches.Contains(Key);
            auto* Parts=Batch(Key,TEXT("/Engine/BasicShapes/Cube.Cube"));
            if (bNew)
            {
                Parts->SetNumCustomDataFloats(9);
                Parts->SetMaterial(0,Material(Finish));
                Parts->SetCollisionProfileName(Use&Solid ? TEXT("BlockAll") : TEXT("NoCollision"));
                Parts->SetCastShadow((Use&Shade)!=0);
                if (Reach>0) Parts->SetCullDistances(int32(Reach*85),int32(Reach*100));
                Parts->RegisterComponent();
            }
            const FVector2D Middle=Place.Get(FVector2D(X,Y));
            const float Data[]={float(Middle.X),float(Middle.Y),float(W),float(D),float(Creep.X),float(Creep.Y),float(Creep.Z),float(Creep.W),bJoined ? 1.f : 0.f};
            Parts->SetCustomData(Parts->AddInstance(Where),MakeArrayView(Data));
            ++Pieces;
        }
        // Standing on Z, or lying along X when it is given a length.
        void Round(const FFinish& Finish,double X,double Y,double Z,double Wide,double High,uint8 Use=Wall,double Reach=0)
        {
            Put(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),Finish,FTransform(FQuat::Identity,FVector(X,Y,Z+High/2)*100,FVector(Wide,Wide,High)),Use,Reach);
        }
        void Rod(const FFinish& Finish,double X,double Y,double Z,double Wide,double Long,bool bAlongX,double Reach)
        {
            const FQuat Turn=bAlongX ? FQuat(FVector::YAxisVector,PI/2) : FQuat(FVector::XAxisVector,PI/2);
            Put(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),Finish,FTransform(Turn,FVector(X,Y,Z)*100,FVector(Wide,Wide,Long)),Wall,Reach);
        }
        // An approved model of the world, or a block of its size while it is missing.
        void Model(EModel Which,double X,double Y,int32 Turn,double Up=0,const FVector& Scale=FVector::OneVector,double Reach=0,bool bRanch=false)
        {
            const FModel& M=Models[Which];
            const FString Path=FString(TEXT("/Game/Pryors/Environments/Interiors/SM_"))+ANSI_TO_TCHAR(M.Name);
            const FTransform Local(FQuat(FVector::ZAxisVector,Turn*PI/2),FVector(X,Y,Up)*100,Scale);
            auto* Mesh=FPackageName::DoesPackageExist(Path) ? LoadObject<UStaticMesh>(nullptr,*Path) : nullptr;
            if (!Mesh)
            {
                const bool bTurned=Turn%2!=0;
                const double W=M.Wide*Scale.Y, D=M.Deep*Scale.X;
                Box(Wood,X,Y,Up,bTurned ? W : D,bTurned ? D : W,M.High*Scale.Z,Wall,Reach);
                return;
            }
            auto* Part=NewObject<UPryorsSceneryMesh>(&Owner);
            Part->SetMobility(EComponentMobility::Static);
            Part->SetupAttachment(Owner.GetRootComponent());
            Part->SetStaticMesh(Mesh);
            if (bRanch && Which!=Locker && Which!=SmallSafe && Which!=Fridge && Mesh->GetMaterial(0))
            {
                const FString Family=Mesh->GetMaterial(0)->GetName();
                if (Family==TEXT("M_HouseFurniture") || Family==TEXT("M_HouseSoft") || Family==TEXT("M_YardProps") ||
                    Family==TEXT("M_SteelProps") || Family==TEXT("M_ShopFurniture"))
                {
                    const FString Finish=TEXT("/Game/Pryors/Environments/Homes/Ranch/M_Ranch_")+Family.Mid(2);
                    if (auto* Timber=LoadObject<UMaterialInterface>(nullptr,*Finish)) Part->SetMaterial(0,Timber);
                }
            }
            Part->SetRelativeTransform(Local*Frame);
            Part->SetCollisionProfileName(TEXT("BlockAll"));
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            if (Reach>0) Part->SetCullDistance(Reach*100);
            Part->RegisterComponent();
            ++Pieces;
        }
        // Stops people, never the camera, bullets or grenades.
        void Barrier(double X,double Y,double Z,double W,double D,double H)
        {
            const bool bNew=!Batches.Contains(TEXT("barrier"));
            auto* Parts=Batch(TEXT("barrier"),TEXT("/Engine/BasicShapes/Cube.Cube"));
            if (bNew)
            {
                Parts->SetVisibility(false);
                Parts->SetCastShadow(false);
                Parts->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
                Parts->SetCollisionObjectType(ECC_WorldStatic);
                Parts->SetCollisionResponseToAllChannels(ECR_Ignore);
                Parts->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
                Parts->RegisterComponent();
            }
            Parts->AddInstance(FTransform(FQuat::Identity,FVector(X,Y,Z+H/2)*100,FVector(W,D,H))*Frame);
        }
        // The bars of an open wall: one flat box that stops people, the camera and thrown objects, never sight or bullets.
        void Openwork(double X,double Y,double Z,double W,double D,double H)
        {
            const bool bNew=!Batches.Contains(TEXT("openwork"));
            auto* Parts=Batch(TEXT("openwork"),TEXT("/Engine/BasicShapes/Cube.Cube"));
            if (bNew)
            {
                Parts->SetVisibility(false);
                Parts->SetCastShadow(false);
                Parts->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
                Parts->SetCollisionObjectType(ECC_WorldStatic);
                Parts->SetCollisionResponseToAllChannels(ECR_Ignore);
                for (const auto Channel : {ECC_Pawn,ECC_Camera,PryorsThrown}) Parts->SetCollisionResponseToChannel(Channel,ECR_Block);
                Parts->RegisterComponent();
            }
            Parts->AddInstance(FTransform(FQuat::Identity,FVector(X,Y,Z+H/2)*100,FVector(W,D,H))*Frame);
        }
        void Number(const TCHAR* Value,double X,double Y,double Z,bool bRental=false)
        {
            if (bRental)
            {
                // A freestanding enamel board set back from the lane.
                for (double DX : {-.74,.74}) Box(Wood,X+DX,Y-.105,-.05,.10,.10,Z+.33,Wall,90);
                Box(Zinc,X,Y-.026,Z-.33,1.88,.055,.66,Wall,90);
                Box(Ink,X,Y,Z-.30,1.82,.02,.60,Paint,90);
                for (double DX : {-.85,.85}) for (double DZ : {-.24,.24})
                    Box(Steel,X+DX,Y+.016,Z+DZ-.017,.034,.018,.034,Paint,32);
                // A short hood over the board. The same beam reaches the number on the post.
                Box(Ink,X,Y+.35,Z+.30,.045,.75,.035,Paint,45);
                Box(Ink,X,Y+.72,Z+.26,.32,.11,.07,Paint,45);
                auto* Beam=NewObject<USpotLightComponent>(&Owner);
                Beam->SetMobility(EComponentMobility::Movable);
                Beam->SetupAttachment(Owner.GetRootComponent());
                Beam->SetRelativeTransform(FTransform(FRotator(-26,-90,0),FVector(X,Y+.72,Z+.25)*100)*Frame);
                Beam->SetCastShadows(false);
                Beam->SetIntensityUnits(ELightUnits::Candelas);
                Beam->SetIntensity(6.f);
                Beam->SetLightColor(FLinearColor(1.f,.94f,.84f));
                Beam->SetAttenuationRadius(180);
                Beam->SetInnerConeAngle(53);
                Beam->SetOuterConeAngle(62);
                Beam->SetSpecularScale(0);
                Beam->SetVolumetricScatteringIntensity(0);
                Beam->SetIndirectLightingIntensity(0);
                Beam->MaxDrawDistance=4500;
                Beam->MaxDistanceFadeRange=800;
                Beam->SetVisibility(false);
                Beam->ComponentTags.Add(StreetLamp);
                Beam->RegisterComponent();
            }
            else Box(Blue,X,Y,Z-.21,.42,.03,.42,Paint,90);
            auto* Text=NewObject<UTextRenderComponent>(&Owner);
            Text->SetMobility(EComponentMobility::Static);
            Text->SetupAttachment(Owner.GetRootComponent());
            Text->SetRelativeTransform(FTransform(FRotator(0,90,0),FVector(X,Y+.02,Z)*100)*Frame);
            Text->SetHorizontalAlignment(EHTA_Center);
            Text->SetVerticalAlignment(EVRTA_TextCenter);
            Text->SetTextRenderColor(bRental ? FColor(226,220,208) : FColor::White);
            Text->SetWorldSize(bRental ? 24 : 32);
            Text->ComponentTags.Add(TEXT("PlotBoardText"));
            Text->SetCullDistance(9000);
            Text->RegisterComponent();
            PryorsText::Sign(*Text,Value);
        }
        // Discs that shine by themselves.
        UInstancedStaticMeshComponent* Bright(const TCHAR* Key,const FLinearColor& Tone,bool bSeen,FName Tag)
        {
            const bool bNew=!Batches.Contains(Key);
            auto* Discs=Batch(Key,TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
            if (!bNew) return Discs;
            if (auto* Plain=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Caldera/M_Gloss.M_Gloss")))
            {
                auto* Look=UMaterialInstanceDynamic::Create(Plain,&Owner);
                Look->SetVectorParameterValue(TEXT("Tint"),Tone);
                Discs->SetMaterial(0,Look);
            }
            Discs->SetCollisionProfileName(TEXT("NoCollision"));
            Discs->SetCastShadow(false);
            Discs->SetVisibility(bSeen);
            if (!Tag.IsNone()) Discs->ComponentTags.Add(Tag);
            Discs->RegisterComponent();
            return Discs;
        }
        // Which way the pieces of the workshop look.
        double ShopTurn=180;
        void Light(double X,double Y,double Z,float Reach,float Candelas,double Under=Ceiling,bool bDisc=true)
        {
            auto* Glow=NewObject<UPointLightComponent>(&Owner);
            Glow->SetMobility(EComponentMobility::Movable);
            Glow->SetupAttachment(Owner.GetRootComponent());
            Glow->SetRelativeLocation(Frame.TransformPosition(FVector(X,Y,Z)*100));
            // The lamp itself, flat on the ceiling. Zero is a model that brings its own lamps and light.
            if (Under>0 && bDisc)
            {
                const FTransform Lamp(FQuat::Identity,FVector(X,Y,Under-.03)*100,FVector(.42,.42,.06));
                Bright(TEXT("bulb"),FLinearColor(2.6f,2.1f,1.4f),true,NAME_None)->AddInstance(Lamp*Frame);
            }
            Glow->SetCastShadows(false);
            Glow->SetIntensityUnits(ELightUnits::Candelas);
            Glow->SetIntensity(Candelas);
            if (Under>0) Glow->ComponentTags.Add(InsideLamp);
            Glow->SetLightColor(Under>0 ? FLinearColor(1.f,.8f,.55f) : FLinearColor(1.f,.94f,.86f));
            Glow->SetAttenuationRadius(Reach*100);
            Glow->SetSourceRadius(12.f);
            Glow->SetSpecularScale(.25f);
            Glow->MaxDrawDistance=3500.f;
            Glow->MaxDistanceFadeRange=800.f;
            Glow->RegisterComponent();
        }
        // Round crown of plain shapes until the light tree is made.
        // Tree, cypress or hedge of the street, with its own materials and far levels. False while it is not imported.
        bool Plant(const TCHAR* Name,const FTransform& Local,uint8 Use)
        {
            return Prop(FString(TEXT("/Game/Pryors/Environments/Plants/"))+Name,Local,Use,0);
        }
        // An approved model with its own material, repeated ones in one batch. False while it is not imported.
        bool Prop(const FString& Path,const FTransform& Local,uint8 Use,double Reach)
        {
            constexpr double District=16000;
            const FTransform Where=Local*Frame;
            const FString Key=FString::Printf(TEXT("%s %d %d %d"),*Path,Use,
                FMath::FloorToInt32(Where.GetLocation().X/District),FMath::FloorToInt32(Where.GetLocation().Y/District));
            const bool bNew=!Batches.Contains(Key);
            if (bNew && !FPackageName::DoesPackageExist(Path)) return false;
            auto* Parts=Batch(Key,*Path);
            if (bNew)
            {
                Parts->SetCollisionProfileName(Use&Solid ? TEXT("BlockAll") : TEXT("NoCollision"));
                Parts->SetCastShadow((Use&Shade)!=0);
                if (Reach>0) Parts->SetCullDistances(int32(Reach*85),int32(Reach*100));
                Parts->RegisterComponent();
            }
            Parts->AddInstance(Where);
            ++Pieces;
            return true;
        }
        // A model of the outside of a home in its own colour. Mirrored ones go in a batch of their own, turned over as a whole.
        bool Painted(const FString& Path,int32 Colour,FTransform Local,uint8 Use,double Reach,bool bMirrored=false)
        {
            constexpr double District=16000;
            FTransform Where=Local*Frame;
            const FString Key=FString::Printf(TEXT("%s %06x %d %d %d %d"),*Path,Colour,bMirrored,Use,
                FMath::FloorToInt32(Where.GetLocation().X/District),FMath::FloorToInt32(Where.GetLocation().Y/District));
            const bool bNew=!Batches.Contains(Key);
            if (bNew && !FPackageName::DoesPackageExist(Path)) return false;
            auto* Parts=Batch(Key,*Path);
            if (bNew)
            {
                if (bMirrored) Parts->SetRelativeScale3D(FVector(1,-1,1));
                if (auto* Look=PaintOf(*Parts->GetStaticMesh(),Colour,Owner)) Parts->SetMaterial(0,Look);
                Parts->SetCollisionProfileName(TEXT("NoCollision"));
                Parts->SetCastShadow((Use&Shade)!=0);
                if (Reach>0) Parts->SetCullDistances(int32(Reach*85),int32(Reach*100));
                Parts->RegisterComponent();
            }
            if (bMirrored) Where=FTransform(Where.GetRotation().Inverse(),Where.GetLocation()*FVector(1,-1,1),Where.GetScale3D());
            Parts->AddInstance(Where);
            ++Pieces;
            return true;
        }
        static UMaterialInterface* PaintOf(const UStaticMesh& Mesh,int32 Colour,UObject& Outer)
        {
            if (Colour<0 || !Mesh.GetMaterial(0)) return nullptr;
            auto* Look=UMaterialInstanceDynamic::Create(Mesh.GetMaterial(0),&Outer);
            Look->SetVectorParameterValue(TEXT("Tint"),FLinearColor::FromSRGBColor(FColor((Colour>>16)&255,(Colour>>8)&255,Colour&255)));
            return Look;
        }
        // The hedge is 8 x 0.8 x 2.1 m. Wide ones are rows side by side, so the leaves keep their size.
        void Hedge(double X,double Y,double W,double D,double H)
        {
            const bool bAlongX=W>=D;
            const double Long=FMath::Max(W,D), Short=FMath::Min(W,D);
            const int32 Rows=FMath::Max(1,FMath::RoundToInt32(Short/.8));
            for (int32 I=0;I<Rows;++I)
            {
                const double Off=((I+.5)/Rows-.5)*Short;
                const FTransform Local(FRotator(0,(bAlongX ? 0 : 90)+(I%2 ? 180 : 0),0),
                    FVector(bAlongX ? X : X+Off,bAlongX ? Y+Off : Y,0)*100,FVector(Long/8,Short/Rows/.8,H/2.1));
                if (!Plant(TEXT("SM_Hedge"),Local,Wall)) { Box(Hedging,X,Y,0,W,D,H); return; }
            }
        }
        void Tree(double X,double Y,double S,bool bTall=false,bool bFar=false)
        {
            // A turn of its own, so neighbours do not look like copies.
            const FVector Where=Frame.TransformPosition(FVector(X,Y,0)*100);
            const double Yaw=FMath::Fmod(FMath::Abs(Where.X*.37+Where.Y*.61),360.);
            if (Plant(bTall ? TEXT("SM_Cypress") : TEXT("SM_Tree"),FTransform(FRotator(0,Yaw,0),FVector(X,Y,0)*100,FVector(S)),bFar ? Paint : Wall)) return;
            const TCHAR* Crown=TEXT("/Game/Pryors/Art/Clay/SM_Pebble.SM_Pebble");
            Box(Wood,X,Y,0,.26*S,.26*S,2.2*S,bFar ? Paint : Wall);
            const uint8 Use=bFar ? Paint : Shade;
            if (bTall) Put(Crown,Pine,FTransform(FQuat::Identity,FVector(X,Y,3.9*S)*100,FVector(1.6,1.6,6)*S),Use,0);
            else
            {
                Put(Crown,Leaf,FTransform(FQuat::Identity,FVector(X,Y,3.1*S)*100,FVector(3,3,2.6)*S),Use,0);
                if (!bFar) for (const FVector& At : {FVector(.85,.35,2.45),FVector(-.75,-.45,2.55)})
                    Put(Crown,Leaf,FTransform(FQuat::Identity,(FVector(X,Y,0)+At*S)*100,FVector(1.9,1.9,1.7)*S),Use,0);
            }
        }
        void Lamp(double X,double Y,double Yaw)
        {
            const TCHAR* Mesh=TEXT("/Game/Pryors/Environments/Interiors/SM_StreetLamp");
            if (!FPackageName::DoesPackageExist(Mesh)) { Box(Iron,X,Y,0,.16,.16,5.2); return; }
            const FTransform Where=FTransform(FRotator(0,Yaw,0),FVector(X,Y,0)*100)*Frame;
            const bool bNew=!Batches.Contains(TEXT("lamp"));
            auto* Parts=Batch(TEXT("lamp"),TEXT("/Game/Pryors/Environments/Interiors/SM_StreetLamp.SM_StreetLamp"));
            if (bNew) { Parts->SetCollisionProfileName(TEXT("BlockAll")); Parts->RegisterComponent(); }
            Parts->AddInstance(Where);
            Shine(Where,Parts->GetStaticMesh());
        }
        // Lantern on a pier of the gate: glass by day, lit by night.
        void Lantern(double X,double Y,double Z)
        {
            for (double Up : {0.,.32}) Box(Dusk,X,Y,Z+Up,.34,.34,.06,Paint,120);
            {
                // Guard the diffuser with the same dark steel used on the pier bands.
                Box(Dusk,X,Y-.15,Z+.035,.24,.055,.31,Paint,90);
                Round(Salt,X,Y,Z+.06,.224,.26,Paint,120);
                for (double Side : {-1.,1.}) for (double Face : {-1.,1.})
                    Box(Dusk,X+Side*.118,Y+Face*.118,Z+.06,.022,.022,.26,Paint,65);
                for (double Level : {.065,.19,.305}) Round(Dusk,X,Y,Z+Level-.008,.284,.016,Paint,65);
                Box(Petrol,X,Y,Z+.38,.285,.285,.024,Paint,75);
                for (double Side : {-1.,1.}) Box(Zinc,X+Side*.119,Y+.171,Z+.34,.018,.009,.018,Paint,35);
            }

            Bright(TEXT("glow"),FLinearColor(9.f,5.6f,2.4f),false,StreetLamp)->AddInstance(
                FTransform(FQuat::Identity,FVector(X,Y,Z+.19)*100,FVector(.23,.23,.26))*Frame);
            auto* Glow=NewObject<UPointLightComponent>(&Owner);
            Glow->SetMobility(EComponentMobility::Movable);
            Glow->SetupAttachment(Owner.GetRootComponent());
            Glow->SetRelativeLocation(Frame.TransformPosition(FVector(X,Y+.14,Z+.19)*100));
            Glow->SetCastShadows(false);
            Glow->SetIntensityUnits(ELightUnits::Candelas);
            Glow->SetIntensity(LanternCandelas);
            Glow->SetLightColor(FLinearColor(1.f,.72f,.42f));
            Glow->SetAttenuationRadius(900);
            Glow->SetSourceRadius(10);
            Glow->SetSpecularScale(.3f);
            Glow->MaxDrawDistance=9000;
            Glow->MaxDistanceFadeRange=2000;
            Glow->SetVisibility(false);
            Glow->ComponentTags.Add(StreetLamp);
            Glow->RegisterComponent();
        }
        // The lamp by night: a bright disc under the shade and one cone on the ground, without shadows. Dark by day.
        void Shine(const FTransform& Where,const UStaticMesh* Mesh)
        {
            // The shade, 60 cm wide, is the far end of the arm.
            const FVector Head(Mesh ? Mesh->GetBoundingBox().Max.X-30 : 68,0,452.5);
            auto* Discs=Bright(TEXT("glow"),FLinearColor(9.f,5.6f,2.4f),false,StreetLamp);
            Discs->AddInstance(FTransform(FQuat::Identity,Head,FVector(.34,.34,.02))*Where);
            auto* Cone=NewObject<USpotLightComponent>(&Owner);
            Cone->SetMobility(EComponentMobility::Movable);
            Cone->SetupAttachment(Owner.GetRootComponent());
            Cone->SetRelativeLocationAndRotation(Where.TransformPosition(Head-FVector(0,0,4)),FRotator(-90,0,0));
            Cone->SetCastShadows(false);
            Cone->SetIntensityUnits(ELightUnits::Candelas);
            Cone->SetIntensity(LampCandelas);
            Cone->SetLightColor(FLinearColor(1.f,.72f,.42f));
            Cone->SetAttenuationRadius(1700);
            Cone->SetInnerConeAngle(20);
            Cone->SetOuterConeAngle(72);
            Cone->SetSourceRadius(15);
            Cone->SetSpecularScale(.3f);
            Cone->MaxDrawDistance=14000;
            Cone->MaxDistanceFadeRange=3000;
            Cone->SetVisibility(false);
            Cone->ComponentTags.Add(StreetLamp);
            Cone->RegisterComponent();
        }
    };

    // Metres of the plot: the ground that is missing under the lift, with the walls of its shaft.
    FArea PitOf(const FHome& H)
    {
        const double X=(H.Container.X0+H.Container.X1)/2, Y=(H.Container.Y0+H.Container.Y1)/2-2.65;
        return {X-1.7,Y-3.4,X+1.7,Y-.1};
    }
    // A flat piece of ground around that hole.
    void Pierced(FSite& Site,const FFinish& Look,const FArea& All,const FArea& Pit,double Z,double High,uint8 Use,double Reach=0)
    {
        const double X0=FMath::Clamp(Pit.X0,All.X0,All.X1),X1=FMath::Clamp(Pit.X1,All.X0,All.X1),Y0=FMath::Clamp(Pit.Y0,All.Y0,All.Y1),Y1=FMath::Clamp(Pit.Y1,All.Y0,All.Y1);
        const FArea Parts[]={{All.X0,All.Y0,X1>X0 && Y1>Y0 ? X0 : All.X1,All.Y1},{X1,All.Y0,All.X1,All.Y1},{X0,All.Y0,X1,Y0},{X0,Y1,X1,All.Y1}};
        const int32 Count=X1>X0 && Y1>Y0 ? 4 : 1;
        for (int32 I=0;I<Count;++I)
        {
            const FArea& P=Parts[I];
            if (P.X1-P.X0>.001 && P.Y1-P.Y0>.001) Site.Box(Look,(P.X0+P.X1)/2,(P.Y0+P.Y1)/2,Z,P.X1-P.X0,P.Y1-P.Y0,High,Use,Reach);
        }
    }

#include "PryorsNeighbourhoodHouse.inl"
#include "PryorsNeighbourhoodWorks.inl"

    // One mesh for all the open land, the same triangles for the eye and for the feet.
    int32 Meadows(FSite& Site,int32 VacantPlot=INDEX_NONE)
    {
        using namespace UE::Geometry;
        const FLand& Land=Site.Land;
        FDynamicMesh3 Mesh;
        Mesh.EnableAttributes();
        auto* Normals=Mesh.Attributes()->PrimaryNormals();
        auto* Maps=Mesh.Attributes()->PrimaryUV();
        const double Turn=-Site.Base.A;
        const auto Point=[&](double X,double Y,double Z,double RiseX,double RiseY)
        {
            const FSpot S=Seen(Site.Base,{X,Y});
            const FVector Up=FVector(-RiseX,-RiseY,1).GetSafeNormal().RotateAngleAxisRad(Turn,FVector::ZAxisVector);
            Normals->AppendElement(FVector3f(Up));
            // Fold at grid lines inside the painted land mask. Clamping its last texel
            // across the outer slopes would stretch the dry grass into long stripes.
            const auto Fold=[](double P,const std::vector<double>& Axis)
            {
                const double Low=Axis[6],High=Axis[Axis.size()-7];
                return 2*std::clamp(P,Low,High)-P;
            };
            Maps->AppendElement(FVector2f(Fold(X,Land.X),Fold(Y,Land.Y)));
            return Mesh.AppendVertex(FVector3d(S.X,S.Y,Z-Site.BaseHigh)*100);
        };
        const auto Face=[&](int32 A,int32 B,int32 C)
        {
            const FVector3d P=Mesh.GetVertex(A), Q=Mesh.GetVertex(B), R=Mesh.GetVertex(C);
            const double Up=(R.X-P.X)*(Q.Y-P.Y)-(R.Y-P.Y)*(Q.X-P.X);
            if (FMath::Abs(Up)<1.) return;
            const FIndex3i Corners=Up>0 ? FIndex3i(A,B,C) : FIndex3i(A,C,B);
            const int32 Id=Mesh.AppendTriangle(Corners);
            if (Id<0) return;
            Normals->SetTriangle(Id,Corners);
            Maps->SetTriangle(Id,Corners);
        };
        const auto FinishGround=[&]()
        {
            const int32 Count=Mesh.TriangleCount();
            auto* Ground=NewObject<UPryorsMeadowComponent>(&Site.Owner);
            Ground->ComponentTags.Add(TEXT("NeighbourhoodTerrain"));
            Ground->SetupAttachment(Site.Owner.GetRootComponent());
            Ground->SetCastShadow(false);
            Ground->SetGenerateOverlapEvents(false);
            Ground->SetCanEverAffectNavigation(false);
            Ground->SetCollisionProfileName(TEXT("BlockAll"));
            Ground->SetComplexAsSimpleCollisionEnabled(true,false);
            Ground->SetMesh(MoveTemp(Mesh));
            Ground->ConfigureMaterialSet({Site.Material(FSite::Has(Field) ? Field : Grass)});
            Ground->RegisterComponent();
            Ground->UpdateCollision(false);
            return Count;
        };
        if (VacantPlot!=INDEX_NONE)
        {
            // Match the inside of Land.Rims in height and field UVs. Keep this cap
            // on the plot actor so a practice raid can uncover the shaft again.
            const double D=Land.Deep(VacantPlot)/2;
            for (double X : {Land.Left(VacantPlot),Land.Right(VacantPlot)})
                for (double Y : {-D,D})
                {
                    const FSpot P=From(Land.Yards[VacantPlot],X,Y);
                    Point(P.X,P.Y,Land.Yard(VacantPlot)-.01,0,0);
                }
            Face(0,1,3);
            Face(0,3,2);
            return FinishGround();
        }
        const int32 N=int32(Land.X.size()), M=int32(Land.Y.size());
        for (int32 J=0;J<M;++J) for (int32 I=0;I<N;++I)
        {
            const int32 A=FMath::Max(0,I-1), B=FMath::Min(N-1,I+1), C=FMath::Max(0,J-1), D=FMath::Min(M-1,J+1);
            Point(Land.X[I],Land.Y[J],Land.Sheet[J*N+I],(Land.High[J*N+B]-Land.High[J*N+A])/(Land.X[B]-Land.X[A]),
                (Land.High[D*N+I]-Land.High[C*N+I])/(Land.Y[D]-Land.Y[C]));
        }
        // The sheet runs under the plots, so each shaft needs its hole: what is outside of one side after the other is kept.
        // Most field triangles never reach a foundation. Bound each cut once
        // before transforming triangles into the local frame of the shaft.
        FArea Pits[Plots+1];
        FBox2D Bounds[Plots+1];
        for (int32 Plot=0;Plot<=Plots;++Plot)
        {
            const int32 YardKind=Plot==Plots ? int32(Owner) : Plot==Own && Living!=Owner ? Living : int32(Drawn[Plot]);
            const FHome& PlotHome=Home[YardKind];
            FArea& Pit=Pits[Plot];
            Pit=PitOf(PlotHome);
            if (PlotHome.Data) for (const FArea& Cut : PlotHome.Data->FloorCuts)
            {
                Pit.X0=FMath::Min(Pit.X0,Cut.X0); Pit.Y0=FMath::Min(Pit.Y0,Cut.Y0);
                Pit.X1=FMath::Max(Pit.X1,Cut.X1); Pit.Y1=FMath::Max(Pit.Y1,Cut.Y1);
            }
            Bounds[Plot]=FBox2D(ForceInit);
            for (double X : {Pit.X0,Pit.X1}) for (double Y : {Pit.Y0,Pit.Y1})
            {
                const FSpot P=From(Land.Yards[Plot],X,Y);
                Bounds[Plot]+=FVector2D(P.X,P.Y);
            }
        }
        const auto Open=[&](int32 A,int32 B,int32 C)
        {
            const FBox2D Cell(FVector2D(Land.X[A%N],Land.Y[A/N]),FVector2D(Land.X[C%N],Land.Y[C/N]));
            for (int32 Plot=0;Plot<=Plots;++Plot)
            {
                if (!Cell.Intersect(Bounds[Plot])) continue;
                const FSpot& Yard=Land.Yards[Plot];
                const FArea& Pit=Pits[Plot];
                TArray<FVector> Left;
                FBox2D Reach(ForceInit);
                for (const int32 Id : {A,B,C})
                {
                    const double Z=Land.Sheet[Id];
                    const FSpot P=Seen(Yard,{Land.X[Id%N],Land.Y[Id/N]});
                    Left.Add(FVector(P.X,P.Y,Z));
                    Reach+=FVector2D(P.X,P.Y);
                }
                if (!Reach.Intersect(FBox2D(FVector2D(Pit.X0,Pit.Y0),FVector2D(Pit.X1,Pit.Y1)))) continue;
                const FVector Sides[]={{-1,0,-Pit.X0},{1,0,Pit.X1},{0,-1,-Pit.Y0},{0,1,Pit.Y1}};
                for (const FVector& Edge : Sides)
                {
                    TArray<FVector> Out,In;
                    for (int32 K=0;K<Left.Num();++K)
                    {
                        const FVector& P=Left[K]; const FVector& Q=Left[(K+1)%Left.Num()];
                        const double From0=P.X*Edge.X+P.Y*Edge.Y-Edge.Z, To=Q.X*Edge.X+Q.Y*Edge.Y-Edge.Z;
                        (From0>0 ? Out : In).Add(P);
                        if (From0>0!=To>0) { const FVector Mid=FMath::Lerp(P,Q,From0/(From0-To)); Out.Add(Mid); In.Add(Mid); }
                    }
                    TArray<int32> Ids;
                    if (Out.Num()>2) for (const FVector& P : Out) { const FSpot S=From(Yard,P.X,P.Y); Ids.Add(Point(S.X,S.Y,P.Z,0,0)); }
                    for (int32 K=2;K<Ids.Num();++K) Face(Ids[0],Ids[K-1],Ids[K]);
                    Left=MoveTemp(In);
                    if (Left.Num()<3) break;
                }
                return;
            }
            Face(A,B,C);
        };
        for (int32 J=1;J<M;++J) for (int32 I=1;I<N;++I)
        {
            const int32 A=(J-1)*N+I-1;
            Open(A,A+1,A+N+1);
            Open(A,A+N,A+N+1);
        }
        for (const auto& Rim : Land.Rims())
        {
            int32 Before=-1;
            for (const auto& Each : Rim)
            {
                const int32 In=Point(Each.In.X,Each.In.Y,Each.Up,0,0);
                Point(Each.Out.X,Each.Out.Y,Each.Down,0,0);
                if (Before>=0) { Face(Before,Before+1,In+1); Face(Before,In,In+1); }
                Before=In;
            }
        }
        return FinishGround();
    }

    void PlotWall(FSite& Site,const FFinish& Body,const FFinish& Cap,double X,double Y,double W,double D,bool bPlinth=false)
    {
        Site.Box(Body,X,Y,0,W,D,WallHigh-.1);
        const bool bAlongX=W>D;
        Site.Box(Cap,X,Y,WallHigh-.1,bAlongX ? W : W+.12,bAlongX ? D+.12 : D,.1,Shade,160);
        if (bPlinth) Site.Box(Cap,X,Y,0,bAlongX ? W : W+.1,bAlongX ? D+.1 : D,.8,Paint,200);
        Site.Barrier(X,Y,WallHigh,W,D,BarrierHigh-WallHigh);
    }

    // The approved low wall with bars, between two pillar centres. Turn is where the street is: 0 is +X, 90 is +Y.
    // Every run takes a whole number of bays, so there is no odd piece. False while the model is not imported.
    bool OpenWall(FSite& Site,double X,double Y,double Long,double Turn)
    {
        constexpr double Bay=5.32, Low=1.2;
        const FString Path(TEXT("/Game/Pryors/Environments/Neighbourhood/SM_PlotWall_"));
        const int32 Bays=FMath::Max(1,FMath::RoundToInt32(Long/Bay));
        const double Each=Long/Bays;
        const FQuat Way(FRotator(0,Turn,0));
        const auto At=[&](double Along,double Flip=0,double Size=1)
        {
            return FTransform(Way*FQuat(FRotator(0,Flip,0)),FVector(X,Y,0)*100+Way.RotateVector(FVector(0,Along*100,0)),FVector(1,Size,1));
        };
        for (int32 I=0;I<Bays;++I)
        {
            const double Middle=(I+.5)*Each-Long/2;
            if (!Site.Prop(Path+TEXT("Base"),At(Middle,0,Each/Bay),Wall,0)) return false;
            Site.Prop(Path+TEXT("Bars"),At(Middle,0,Each/Bay),Shade,0);
            Site.Prop(Path+TEXT("Post"),At(Middle),Wall,0);
            // Every second one turned, so the marks do not repeat.
            if (I) Site.Prop(Path+TEXT("Pillar"),At(I*Each-Long/2,I%2 ? 180 : 0),Wall,0);
        }
        const bool bAlongX=FMath::Abs(FMath::Sin(FMath::DegreesToRadians(Turn)))>.5;
        // Continue the rendered footing below the lawn at the cut edge of the hillside.
        Site.Box(Concrete,X,Y,-.45,bAlongX ? Long : .236,bAlongX ? .236 : Long,.46,Shade);
        Site.Openwork(X,Y,Low,bAlongX ? Long : .34,bAlongX ? .34 : Long,WallHigh-Low);
        Site.Barrier(X,Y,WallHigh,bAlongX ? Long : .3,bAlongX ? .3 : Long,BarrierHigh-WallHigh);
        return true;
    }

    void Gable(FSite& Site,const FFinish& Body,double X,double Y,double Z,double W,double D,double H);

    // One leaf that slides behind the wall, so nothing swings into a car. It goes to the side away from the cabinet of the firewalls.
    void GateLeaf(FSite& Site,double Deep,const FStyle& Look,bool bOpen)
    {
        if (HasGate() && Site.Prop(FString(Works)+TEXT("PlotGate_Leaf"),FTransform(FVector(0,bOpen ? LeafWay : 0,0))*GateAt(Deep),Wall,0)) return;
        const double At=bOpen ? -5.4 : 0, Line=Deep/2-.62;
        Site.Box(Look.Gate,At,Line,.08,5.3,.08,2.72);
        for (int32 I=0;I<Look.Ribs;++I) for (double Face : {-1.,1.})
            Site.Box(Look.Gate,At-2.55+5.1*I/(Look.Ribs-1),Line+Face*.06,.08,Look.Rib,.05,2.72,Paint,90);
        for (double Z : {.3,2.45}) Site.Box(Look.Gate,At,Line-.09,Z,5.3,.05,.12,Paint,90);
    }

    // Four walls, the place of the gate in the middle of the +Y side, and the invisible barrier above all of it.
    void Enclosure(FSite& Site,double X0,double X1,double Deep,const FStyle& Look,bool bOwn,bool bRaided)
    {
        const bool bGate=GatePosts(Site,Deep,bOwn && !bRaided,bRaided);
        // The approved pillars have one height for every home.
        const double Pier=bGate ? GateHigh : Look.Pier;
        const double D=Deep/2, T=.3;
        const FString Corner(TEXT("/Game/Pryors/Environments/Neighbourhood/SM_PlotWall_Corner"));
        const bool bOpen=OpenWall(Site,(X0+X1)/2,-D+T/2,X1-X0-T,-90);
        if (!bOpen) PlotWall(Site,Look.Body,Look.Cap,(X0+X1)/2,-D+T/2,X1-X0,T,Look.bPlinth);
        for (double Hand : {-1.,1.})
        {
            const double Side=Hand<0 ? -X0 : X1, Run=Side-2.8;
            if (bOpen)
            {
                OpenWall(Site,Hand*(Side-T/2),0,Deep-T,Hand<0 ? 180 : 0);
                // From the middle of the pier of the gate.
                OpenWall(Site,Hand*(2.8+(Run-T/2)/2),D-T/2,Run-T/2,90);
                for (double End : {-1.,1.}) Site.Prop(Corner,FTransform(FRotator(0,End*Hand*90,0),FVector(Hand*(Side-T/2),End*(D-T/2),0)*100),Wall,0);
            }
            else
            {
                PlotWall(Site,Look.Body,Look.Cap,Hand*(Side-T/2),0,T,Deep-2*T,Look.bPlinth);
                PlotWall(Site,Look.Body,Look.Cap,Hand*(2.8+Run/2),D-T/2,Run,T,Look.bPlinth);
            }
            if (!bGate)
            {
                Site.Box(Look.Cap,Hand*2.8,D-T/2,0,.6,.6,Pier);
                Site.Box(Look.Cap,Hand*2.8,D-T/2,Pier,.74,.74,.1,Shade,160);
            }
            // Under the tiles there is no room on the pier, so the lantern hangs on its outer face.
            if (Look.Lamps==2 || (Look.Lamps==1 && Hand>0))
            {
                if (Look.bCanopy) Site.Box(Dusk,Hand*2.8,D+.14,2.58,.18,.12,.22,Paint,90);
                Site.Lantern(Hand*2.8,Look.bCanopy ? D+.36 : D-T/2,Look.bCanopy ? 2.5 : Pier+(bGate ? 0 : .1));
            }
        }
        if (Look.bCanopy)
        {
            Site.Box(Cream,0,D-T/2,Pier+(bGate ? 0 : .1),6.2,.3,.3);
            Gable(Site,Cream,0,D-T/2,Pier+(bGate ? .3 : .4),6.2,1,.5);
        }
        Site.Barrier(0,D-T/2,WallHigh,GateWide+1,T,BarrierHigh-WallHigh);
    }

    void HouseWall(FSite& Site,const FWall& W,const FFinish& Finish,const FFinish& Slats,int32 RoomKind=INDEX_NONE,double Tall=Ceiling);

    // Approved outside of the four homes: walls, roof and trim, each one mesh in the axes of the plot.
    const TCHAR* const Outside=TEXT("/Game/Pryors/Environments/Homes/Exterior/SM_Home");
    const TCHAR* const ShellName[]={TEXT("One"),TEXT("Two"),TEXT("Three"),TEXT("Owner")};
    bool HasShell() { static const bool bThere=FPackageName::DoesPackageExist(FString(Outside)+TEXT("Owner_Trim")) && FPackageName::DoesPackageExist(FString(Outside)+TEXT("Door_Boards")); return bThere; }
    int32 TrimPaint(int32 Kind) { constexpr int32 Colours[]={-1,0x2f6b74,0x2c5f4c,0x26343e}; return Home[Kind].Data ? -1 : Colours[Kind]; }
    bool HasOutside(int32 Kind) { const auto* Data=Home[Kind].Data; return Data ? HasHouse(*Data) : HasShell(); }
    FString LeafPath(int32 Kind)
    {
        const auto* Data=Home[Kind].Data;
        if (Data && HasHouse(*Data)) return Data==&FirstData ? HousePath(*Data,"DoorFront") : Data==&BrickData ? HousePath(*Data,"_Door") : HousePath(RanchData,"Door");
        return FString(Outside)+(Kind==Phase1 ? TEXT("Door_Boards") : TEXT("Door_Panels"));
    }
    void Shell(FSite& Site,int32 Kind,const FStyle& Look)
    {
        const int32 Coat=Kind==Phase2 ? int32(Look.House.Tint) : Kind==Phase3 ? 0xf3efe3 : -1;
        const FString Name=FString(Outside)+ShellName[Kind];
        Site.Painted(Name+TEXT("_Walls"),Coat,FTransform::Identity,Shade,0);
        Site.Painted(Name+TEXT("_Roof"),Kind==Owner ? 0xdcd2cc : -1,FTransform::Identity,Shade,0);
        Site.Painted(Name+TEXT("_Trim"),TrimPaint(Kind),FTransform::Identity,Shade,0);
    }
    // The leaf in the axes of its hinge, whose X or Y runs along the wall. Its own X runs along the leaf and its Y out of the house.
    FTransform LeafIn(bool bAlongX,double Hand,double Wide)
    {
        return FTransform(FRotator(0,bAlongX ? 0 : 90,0),bAlongX ? FVector(0,Hand,0) : FVector(Hand,0,0),FVector(Wide/1.6,bAlongX ? Hand : -Hand,1));
    }
    // The dark stop a shut leaf closes against, with a dark lining from it to the front of the frame:
    // the lamp of the room has no shadows and would light the sides of the opening like a bright line. Face is the outer side of the wall.
    void DoorStop(FSite& Site,bool bAlongX,double At,double Face,double Hand,double Wide,double High)
    {
        constexpr double Strip=.05, Thick=.02, Deep=.045, Lining=.008, Proud=.032;
        const double Off=Face-Hand*Deep;
        const auto Bar=[&](double Along,double Z,double Long,double Up)
        {
            Site.Box(Ink,bAlongX ? Along : Off,bAlongX ? Off : Along,Z,bAlongX ? Long : Thick,bAlongX ? Thick : Long,Up,Paint,60);
        };
        for (double Side : {-1.,1.}) Bar(At+Side*(Wide-Strip)/2,0,Strip,High);
        Bar(At,High-Strip,Wide-2*Strip,Strip);
        // Close the sightline above the panel from both sides of the lintel.
        Site.Box(Ink,bAlongX ? At : Face-Hand*.1,bAlongX ? Face-Hand*.1 : At,High-.035,
            bAlongX ? Wide+.02 : .196,bAlongX ? .196 : Wide+.02,.07,Paint);
        Bar(At,0,Wide-2*Strip,.045);
        const auto Line=[&](double Along,double Z,double Long,double Up)
        {
            const double Half=Face+Hand*(Proud-Deep)/2;
            Site.Box(Ink,bAlongX ? Along : Half,bAlongX ? Half : Along,Z,bAlongX ? Long : Deep+Proud,bAlongX ? Deep+Proud : Long,Up,Paint,60);
        };
        for (double Side : {-1.,1.}) Line(At+Side*(Wide-Lining)/2,0,Lining,High);
        Line(At,High-Lining,Wide-2*Lining,Lining);
    }
    // What is seen of an outer wall from the rooms, over its unseen boxes: a thin coat, and the backs of the shutters.
    void InnerCoat(FSite& Site,const FHome& H,const FWall& W,const FFinish& Slats,int32 RoomKind)
    {
        const bool bAlongX=W.X1-W.X0>W.Y1-W.Y0;
        FWall Skin=W;
        double& Near=bAlongX ? Skin.Y0 : Skin.X0; double& Far=bAlongX ? Skin.Y1 : Skin.X1;
        if (W.Out>0) { Far=Near+.005; Near-=.015; } else { Near=Far-.005; Far+=.015; }
        // At the outer corners it would show through the wall of the model.
        const auto Meets=[&](double X,double Y)
        {
            for (const auto& Each : H.Walls) if (Each.Out && X>Each.X0-.001 && X<Each.X1+.001 && Y>Each.Y0-.001 && Y<Each.Y1+.001) return true;
            return false;
        };
        const double MidX=(W.X0+W.X1)/2, MidY=(W.Y0+W.Y1)/2;
        if (bAlongX) { if (!Meets(W.X0-.05,MidY)) Skin.X0+=.012; if (!Meets(W.X1+.05,MidY)) Skin.X1-=.012; }
        else { if (!Meets(MidX,W.Y0-.05)) Skin.Y0+=.012; if (!Meets(MidX,W.Y1+.05)) Skin.Y1-=.012; }
        for (auto& O : Skin.Holes) O.bShutter=false;
        HouseWall(Site,Skin,Render,Slats);
        for (int32 I=0;I<W.Count;++I)
        {
            const auto& O=W.Holes[I];
            if (!O.bShutter) continue;
            const bool bRoom=PryorsHomeRooms::Covers(RoomKind,W,O);
            const double Off=W.Out*(bRoom ? .02 : -.06), Thick=bRoom ? .02 : .04;
            Site.Box(Slats,bAlongX ? O.At : MidX+Off,bAlongX ? MidY+Off : O.At,O.Low,bAlongX ? O.Wide : Thick,bAlongX ? Thick : O.Wide,O.High-O.Low,Paint);
        }
    }

    // Wall cut around its openings. Closed shutters fill the windows, so nothing shows from outside.
    void HouseWall(FSite& Site,const FWall& W,const FFinish& Finish,const FFinish& Slats,int32 RoomKind,double Tall)
    {
        const bool bAlongX=W.X1-W.X0>W.Y1-W.Y0;
        double Done=bAlongX ? W.X0 : W.Y0;
        const double Last=bAlongX ? W.X1 : W.Y1;
        const auto Part=[&](double A,double B,double Low,double High,const FFinish& Look,double Thick)
        {
            if (B-A<.001 || High-Low<.001) return;
            const double X=bAlongX ? (A+B)/2 : (W.X0+W.X1)/2, Y=bAlongX ? (W.Y0+W.Y1)/2 : (A+B)/2;
            Site.Box(Look,X,Y,Low,bAlongX ? B-A : Thick,bAlongX ? Thick : B-A,High-Low);
        };
        const double Thick=bAlongX ? W.Y1-W.Y0 : W.X1-W.X0;
        for (int32 I=0;I<W.Count;++I)
        {
            const auto& O=W.Holes[I];
            const double A=O.At-O.Wide/2, B=O.At+O.Wide/2;
            Part(Done,A,0,Tall,Finish,Thick);
            Part(A,B,0,O.Low,Finish,Thick);
            Part(A,B,O.High,Tall,Finish,Thick);
            if (O.bShutter && !PryorsHomeRooms::Covers(RoomKind,W,O)) Part(A,B,O.Low,O.High,Slats,.1);
            else if (O.bShutter)
            {
                // The room draws this window: its wooden back moves out of the way.
                const double X=bAlongX ? O.At : (W.X0+W.X1)/2+W.Out*.035, Y=bAlongX ? (W.Y0+W.Y1)/2+W.Out*.035 : O.At;
                Site.Box(Slats,X,Y,O.Low,bAlongX ? O.Wide : .03,bAlongX ? .03 : O.Wide,O.High-O.Low);
            }
            Done=B;
        }
        Part(Done,Last,0,Tall,Finish,Thick);
    }

    // The rolling panels sit 11 cm behind the wall centre. Return the jambs to
    // the track so a grazing view cannot see between the reveal and the leaf.
    void GarageSeal(FSite& Site,bool bAlongX,double X,double Y,int Out,double Wide)
    {
        const auto Strip=[&](double Along,double Z,double Span,double Height)
        {
            const double Across=-Out*.075;
            Site.Box(Ink,X+(bAlongX ? Along : Across),Y+(bAlongX ? Across : Along),Z,
                bAlongX ? Span : .14,bAlongX ? .14 : Span,Height,Shade);
        };
        for (double Side : {-1.,1.}) Strip(Side*Wide/2,0,.07,2.62);
        Strip(0,2.56,Wide-.07,.07);
    }

    // Frames, sills and slats on the outside of a wall, its doors, or both. Open has one bit for each door,
    // in the order of Doorways; Next counts them.
    enum EPart : uint8 { Frames=1, Leaves=2 };
    void Openings(FSite& Site,int32 Kind,const FWall& W,const FStyle& Look,uint8 What,uint32 Open,int32& Next)
    {
        const bool bAlongX=W.X1-W.X0>W.Y1-W.Y0;
        const double Hand=W.Out;
        const double Face=bAlongX ? (Hand<0 ? W.Y0 : W.Y1) : (Hand<0 ? W.X0 : W.X1);
        // Along the wall, out of its face, base height; then the size in the same order.
        const auto Bit=[&](const FFinish& Finish,double Along,double Out,double Z,double Wide,double Deep,double High,double Reach,uint8 Use=Paint)
        {
            const double Off=Face+Hand*Out;
            Site.Box(Finish,bAlongX ? Along : Off,bAlongX ? Off : Along,Z,bAlongX ? Wide : Deep,bAlongX ? Deep : Wide,High,Use,Reach);
        };
        double Done=bAlongX ? W.X0 : W.Y0;
        const auto Plinth=[&](double Until)
        {
            if ((What&Frames) && Look.bPlinth && Until-Done>.05) Bit(Stone,(Done+Until)/2,.025,0,Until-Done,.05,.6,200);
        };
        for (int32 I=0;I<W.Count;++I)
        {
            const auto& O=W.Holes[I];
            const double High=O.High-O.Low;
            if (!O.bShutter) { Plinth(O.At-O.Wide/2-.16); Done=O.At+O.Wide/2+.16; }
            if (What&Frames)
            {
                for (double Side : {-1.,1.}) Bit(Look.Trim,O.At+Side*(O.Wide/2+.08),.03,O.Low,.16,.08,High,200);
                Bit(Look.Trim,O.At,.03,O.High,O.Wide+.4,.1,.18,200);
            }
            if (O.bShutter)
            {
                if (!(What&Frames)) continue;
                Bit(Look.Trim,O.At,.07,O.Low-.12,O.Wide+.4,.2,.12,200);
                for (double Side : {-1.,1.}) for (int32 K=1;K<6;++K) Bit(Look.Wood,O.At+Side*O.Wide/4,-.035,O.Low+High*K/6,O.Wide/2-.12,.03,.03,45);
                continue;
            }
            const bool bOpen=(Open>>Next++&1)!=0;
            if (!(What&Leaves)) continue;
            const auto* Data=Home[Kind].Data;
            if (O.bGate && Data)
            {
                const double Mid=bAlongX ? (W.Y0+W.Y1)/2 : (W.X0+W.X1)/2;
                const FTransform Place(GarageFacing(bAlongX,W.Out),FVector(bAlongX ? O.At : Mid,bAlongX ? Mid : O.At,0)*100);
                GarageSeal(Site,bAlongX,bAlongX ? O.At : Mid,bAlongX ? Mid : O.At,W.Out,O.Wide);
                bool bDrawn=HasHouse(*Data) && !bOpen;
                for (int32 K=0;K<4 && bDrawn;++K) bDrawn=Site.Prop(GateSectionPath(*Data,K),GateSection(K,0)*Place,Shade,0);
                if (HasHouse(*Data)) Site.Prop(HousePath(RanchData,"Gate_Rails"),Place,Paint,60);
                Site.bVeil=bDrawn;
                if (!bOpen) Bit(Zinc,O.At,Hand*(Mid-Face)-.11,0,O.Wide,.08,O.High,0,Wall);
                Site.bVeil=false;
                continue;
            }
            if (HasOutside(Kind))
            {
                const double Swing=O.bFarHinge ? -1. : 1.;
                const double Along=O.At-Swing*O.Wide/2, Pin=Face-Hand*.12;
                DoorStop(Site,bAlongX,O.At,Face,Hand,O.Wide,O.High);
                const FTransform Hinge(FRotator(0,(O.bFarHinge ? 180. : 0.)+(bOpen ? Swing*92*(bAlongX ? -Hand : Hand) : 0),0),(bAlongX ? FVector(Along,Pin,0) : FVector(Pin,Along,0))*100);
                FTransform Panel=Data==&FirstData ? FTransform(FRotator(0,180,0),FVector::ZeroVector) : LeafIn(bAlongX,Hand*Swing,O.Wide);
                const bool bMirrored=Panel.GetScale3D().Y<0;
                Panel.SetScale3D(FVector(O.Wide/1.6,1,1));
                Site.Painted(LeafPath(Kind),TrimPaint(Kind),Panel*Hinge,Shade,0,bMirrored);
                if (!bOpen) { Site.bVeil=true; Bit(Look.Wood,O.At,-.08,0,O.Wide,.08,O.High,0,Wall); Site.bVeil=false; }
                continue;
            }
            if (!bOpen)
            {
                Bit(Look.Wood,O.At,-.08,0,O.Wide,.08,O.High,0,Wall);
                Bit(Zinc,O.At+O.Wide*.36,-.02,1,.05,.05,.18,30);
                continue;
            }
            const double Edge=O.At-O.Wide/2+.04;
            Bit(Look.Wood,Edge,-.2-O.Wide/2,.05,.06,O.Wide,O.High-.08,200);
            Bit(Zinc,Edge+.05,-.2-O.Wide+.12,1,.05,.05,.18,30);
        }
        Plinth(bAlongX ? W.X1 : W.Y1);
    }

    // The triangle over each end wall, 18 cm thick, seen from both sides. The slopes hide its edges.
    void GableEnds(FSite& Site,const FFinish& Body,double X,double Y,double Z,double W,double D,double H)
    {
        using namespace UE::Geometry;
        FDynamicMesh3 Mesh;
        Mesh.EnableAttributes();
        auto* Normals=Mesh.Attributes()->PrimaryNormals();
        auto* Maps=Mesh.Attributes()->PrimaryUV();
        for (double End : {-1.,1.}) for (double Side : {-1.,1.})
        {
            const double At=X+End*(Side*End>0 ? W/2 : W/2-.18);
            const FVector Out=Site.Frame.TransformVectorNoScale(FVector(Side,0,0));
            const FVector Local[]={FVector(At,Y-D/2,Z),FVector(At,Y+D/2,Z),FVector(At,Y,Z+H)};
            FIndex3i Corners;
            for (int32 I=0;I<3;++I)
            {
                Corners[I]=Mesh.AppendVertex(FVector3d(Site.Frame.TransformPosition(Local[I]*100)));
                Normals->AppendElement(FVector3f(Out));
                Maps->AppendElement(FVector2f(Local[I].Y,Local[I].Z));
            }
            // Same winding as the open land: clockwise seen from the front.
            if (Side>0) Swap(Corners[1],Corners[2]);
            const int32 Id=Mesh.AppendTriangle(Corners);
            Normals->SetTriangle(Id,Corners);
            Maps->SetTriangle(Id,Corners);
        }
        auto* Part=NewObject<UDynamicMeshComponent>(&Site.Owner);
        Part->SetupAttachment(Site.Owner.GetRootComponent());
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCollisionProfileName(TEXT("NoCollision"));
        Part->SetMesh(MoveTemp(Mesh));
        Part->ConfigureMaterialSet({Site.Material(Body)});
        Part->RegisterComponent();
    }

    // Two slopes with the ridge along X.
    void Gable(FSite& Site,const FFinish& Body,double X,double Y,double Z,double W,double D,double H)
    {
        constexpr double Eave=.45, Thick=.14;
        const double Angle=FMath::Atan2(H,D/2), Sine=FMath::Sin(Angle), Cosine=FMath::Cos(Angle);
        for (double Hand : {-1.,1.})
        {
            const FQuat Turn(FVector::XAxisVector,-Hand*Angle);
            const FVector Out(0,Hand*Sine,Cosine);
            const auto Slab=[&](double Run,double Deep,double Up,double AtX,double Wide,const FFinish& Look,uint8 Use)
            {
                const FVector Middle=FVector(AtX,Y+Hand*Run/2,Z+H-FMath::Tan(Angle)*Run/2)+Out*Up;
                Site.Put(TEXT("/Engine/BasicShapes/Cube.Cube"),Look,FTransform(Turn,Middle*100,FVector(Wide,Run/Cosine,Deep)),Use,0);
            };
            Slab(D/2+Eave,Thick,Thick/2,X,W+.6,Tile,Wall);
            Site.Box(Zinc,X,Y+Hand*(D/2+Eave+.05),Z-Eave*FMath::Tan(Angle)-.04,W+.6,.12,.12,Paint,220);
        }
        if (!Site.bVeil) GableEnds(Site,Body,X,Y,Z,W,D,H);
        Site.Box(Tile,X,Y,Z+H+.06,W+.6,.3,.16,Shade);
    }

    // The same drawing with its long axis along Y: along it, then across it.
    void Across(FSite& Site,TFunctionRef<void()> Draw)
    {
        const FTransform Before=Site.Frame;
        Site.Frame=FTransform(FQuat(FVector::ZAxisVector,PI/2))*Before;
        Draw();
        Site.Frame=Before;
    }

    const TCHAR* const Indoor=TEXT("/Game/Pryors/Environments/Interiors/SM_");
    // The approved container looks along its own X. Here it looks to +Y.
    FTransform ContainerAt(const FHome& H)
    {
        const FArea& C=H.Container;
        return FTransform(FQuat(FVector::ZAxisVector,PI/2),FVector((C.X0+C.X1)/2,(C.Y0+C.Y1)/2,0)*100);
    }

    // The lift at the back of the container, in the axes of its own model.
    FTransform LiftAt(const FHome& H) { return FTransform(FVector(-265,0,ContainerFloor*100))*ContainerAt(H); }

    // The two doors of the container, hinged on its outer corners.
    void ContainerDoors(FSite& Site,const FHome& H,bool bOpen)
    {
        const auto Hang=[&](const TCHAR* Name,double Hand)
        {
            const FTransform Hinge(FRotator(0,bOpen ? Hand*98. : 0.,0),FVector(608.5,Hand*229.,0));
            return Site.Prop(FString(Indoor)+Name,Hinge*ContainerAt(H),Wall,0);
        };
        if (Hang(TEXT("LargeContainer_Left"),1) && Hang(TEXT("LargeContainer_Right"),-1))
        {
            // Back the hinge seam at every detail level, behind the swing of the doors.
            for (double Side : {-1.,1.})
            {
                const FVector Seal=ContainerAt(H).TransformPosition(FVector(601,Side*229,0))*.01;
                Site.Box(Dusk,Seal.X,Seal.Y,.15,.08,.05,2.62,Shade);
            }
            return;
        }
        const FArea& C=H.Container;
        const double Panel=(C.X1-C.X0)/2-.02, Angle=bOpen ? FMath::DegreesToRadians(98.) : 0, High=ContainerHigh-.3;
        for (double Hand : {-1.,1.})
        {
            // From its hinge, a shut leaf points at the other one.
            const FQuat Turn(FVector::ZAxisVector,-Hand*Angle);
            const FVector Along=Turn.RotateVector(FVector(-Hand,0,0)), Out=Turn.RotateVector(FVector(0,1,0));
            const FVector Hinge(Hand<0 ? C.X0 : C.X1,C.Y1+.03,0);
            const FVector Middle=Hinge+Along*Panel/2;
            Site.Box(Blue,Middle.X,Middle.Y,.16,Panel,.06,High,Wall,0,Turn);
            for (double Off : {.62,.86})
            {
                const FVector Bar=Hinge+Along*Panel*Off+Out*.05;
                Site.Box(Zinc,Bar.X,Bar.Y,.2,.04,.04,High-.08,Paint,60,Turn);
            }
        }
    }

    // Steel box over the way down. Closed ones are only a shell. The lift waits at the back, open towards the doors.
    void ContainerBox(FSite& Site,const FHome& H,bool bInside)
    {
        if (Site.Prop(FString(Indoor)+TEXT("LargeContainer_Body"),ContainerAt(H),Wall,0))
        {
            // The mirrored sheet ends 10 cm short of the rear casting.
            const FVector Corner=ContainerAt(H).TransformPosition(FVector(-589,-240,0))*.01;
            Site.Box(Petrol,Corner.X,Corner.Y,.12,.046,.16,2.66,Shade);
            if (!bInside) return;
            // Walls, ceiling and floor are their own piece: a shut container has none.
            Site.Prop(FString(Indoor)+TEXT("LargeContainerInside"),ContainerAt(H),Paint,60);
            // Rack and crates along the walls. Only scenery, with collision.
            Site.Prop(FString(Indoor)+TEXT("ContainerGoods"),ContainerAt(H),Solid,60);
            const FTransform Lift=LiftAt(H);
            for (const TCHAR* Part : {TEXT("Body"),TEXT("Glow")}) Site.Prop(FString(Indoor)+TEXT("Lift_")+Part,Lift,Solid,60);
            // Everything that moves, and the shaft.
            APryorsLift::Build(*Site.Owner.GetWorld(),Lift*Site.Frame,false,Site.Owner.Tags);
            // Its material has the light of its own lamps. This one is for people and weapons, the same at night.
            Site.Light(H.Hatch.X,H.Hatch.Y+4.6,1.75,8,2.5f,0);
            return;
        }
        const FArea& C=H.Container;
        const double X=(C.X0+C.X1)/2, Y=(C.Y0+C.Y1)/2, W=C.X1-C.X0, D=C.Y1-C.Y0, T=.08, High=ContainerHigh;
        for (double Hand : {-1.,1.})
        {
            const double Side=Hand<0 ? C.X0 : C.X1;
            Site.Box(Blue,Side-Hand*T/2,Y,0,T,D,High);
            for (int32 I=0,N=FMath::RoundToInt32(D);I<N;++I) Site.Box(Blue,Side+Hand*.02,C.Y0+D*(I+.5)/N,.16,.04,.4,High-.32,Paint,90);
        }
        Site.Box(Blue,X,C.Y0+T/2,0,W-2*T,T,High);
        Site.Box(Blue,X,Y,High,W+.04,D+.04,.08);
        Site.Box(Blue,X,C.Y1-T/2,High-.14,W-2*T,T,.14);
        Site.Box(Boards,X,Y,0,W-2*T,D-2*T,ContainerFloor,Solid,120);
        if (!bInside) return;
        // Cabin of the lift: three walls, a roof with a lamp and a plate for the floor.
        constexpr double Half=1.6, Deep=1.55, Tall=2.5;
        const double LX=H.Hatch.X, LY=H.Hatch.Y;
        for (double Hand : {-1.,1.}) Site.Box(Iron,LX+Hand*(Half-.03),LY,ContainerFloor,.06,2*Deep,Tall-ContainerFloor,Wall,60);
        Site.Box(Iron,LX,LY-Deep+.03,ContainerFloor,2*Half-.12,.06,Tall-ContainerFloor,Wall,60);
        Site.Box(Iron,LX,LY,Tall,2*Half,2*Deep,.08,Wall,60);
        Site.Box(Zinc,LX,LY,ContainerFloor,2*Half-.14,2*Deep-.1,.015,Paint,40);
        Site.Box(Ink,LX+Half-.08,LY+.7,1.2,.04,.2,.34,Paint,30);
        Site.Light(LX,LY+2.4,2.5,7,InsideDay,ContainerHigh);
    }

    // Eight posts and a tarp with its ridge along the plot. No walls, so cars come in from the side of the drive.
    void WorkshopRoof(FSite& Site,const FHome& H)
    {
        if (Tarp(Site,H)) return;
        const FArea& G=H.Workshop;
        constexpr double Low=3.1, High=4.5, Over=.35;
        for (double X : {G.X0,G.X1}) for (int32 I=0;I<4;++I) Site.Box(Wood,X,G.Y0+(G.Y1-G.Y0)*I/3,0,.12,.12,Low);
        const double Half=(G.X1-G.X0)/2, Middle=(G.X0+G.X1)/2, Long=G.Y1-G.Y0, Lift=FMath::Atan2(High-Low,Half);
        for (double Hand : {-1.,1.})
        {
            const double Run=Half+Over;
            const FVector At(Middle+Hand*Run/2,(G.Y0+G.Y1)/2,High-FMath::Tan(Lift)*Run/2);
            Site.Put(TEXT("/Engine/BasicShapes/Cube.Cube"),Canvas,FTransform(FQuat(FVector::YAxisVector,Hand*Lift),At*100,FVector(Run/FMath::Cos(Lift),Long+2*Over,.04)),Wall,0);
            Site.Box(Wood,Middle+Hand*Half,(G.Y0+G.Y1)/2,Low-.1,.1,Long,.1,Paint,120);
        }
        Site.Box(Wood,Middle,(G.Y0+G.Y1)/2,High-.14,.1,Long,.1,Paint,120);
    }

    void Shelter(FSite& Site,double X,double Y,double Size)
    {
        const double Post=Size/2-.06;
        for (double A : {-1.,1.}) for (double B : {-1.,1.}) Site.Box(Wood,X+A*Post,Y+B*Post,0,.12,.12,2.6);
        Site.Box(Rust,X,Y,2.6,Size,Size,.08);
    }

    // Cover of the yard in simple shapes, each inside the box of the approved plan.
    void Thing(FSite& Site,const FThing& T,double Far=250)
    {
        const double X=(T.X0+T.X1)/2, Y=(T.Y0+T.Y1)/2, W=T.X1-T.X0, D=T.Y1-T.Y0, H=T.High;
        const bool bAlongX=W>=D;
        const double Long=FMath::Max(W,D), Short=FMath::Min(W,D);
        // A point given along the long side and across it.
        const auto At=[&](double Along,double Across) { return bAlongX ? FVector2D(X+Along,Y+Across) : FVector2D(X+Across,Y+Along); };
        // Round things standing in rows that fill the box.
        const auto Rows=[&](double Wide,TFunctionRef<void(const FVector2D&,int32)> Make)
        {
            const int32 N=FMath::Max(1,int32(Long/Wide)), M=FMath::Max(1,int32(Short/Wide));
            for (int32 I=0;I<N;++I) for (int32 K=0;K<M;++K) Make(At((I+.5)*Long/N-Long/2,(K+.5)*Short/M-Short/2),I+K*N);
        };
        // Lying one on top of the other.
        const auto Pile=[&](const FFinish& Look,double Wide)
        {
            const int32 N=FMath::Max(1,int32(Short/Wide)), Layers=FMath::Max(1,FMath::RoundToInt32(H/Wide));
            for (int32 L=0;L<Layers;++L) for (int32 I=0;I<N;++I)
            {
                const FVector2D P=At((I+L)%2 ? .06 : -.06,(I+.5)*Short/N-Short/2);
                Site.Rod(Look,P.X,P.Y,Wide*(L+.5),Wide,Long-.12,bAlongX,Far);
            }
        };
        if (LotPlant(Site,T)) return;
        switch (T.Kind)
        {
        case EThing::Tree: Site.Tree(X,Y,1.2,++Site.Planted%5==0); break;
        case EThing::Hedge: Site.Hedge(X,Y,W,D,H); break;
        case EThing::Tank:
            Site.Round(Iron,X,Y,.15,Short,H-.25);
            Site.Round(Zinc,X,Y,H-.1,Short+.1,.1,Shade);
            Site.Box(Concrete,X,Y,0,Short*.8,Short*.8,.15); break;
        case EThing::Wall:
            Site.Box(Brick,X,Y,0,W,D,H-.1);
            Site.Box(Concrete,X,Y,H-.1,W+.08,D+.08,.1); break;
        case EThing::Planter:
            Site.Box(Concrete,X,Y,0,W,D,.5);
            Site.Box(Hedging,X,Y,.5,W-.16,D-.16,H-.5); break;
        case EThing::Bench: Site.Model(BenchSeat,X,Y,bAlongX ? 1 : 0,0,FVector(1,Long/Models[BenchSeat].Wide,H/Models[BenchSeat].High),Far); break;
        case EThing::Well:
            Site.Round(Stone,X,Y,0,Short,H-.1);
            Site.Round(Ink,X,Y,H-.1,Short-.5,.02,Paint,120);
            for (double Side : {-1.,1.}) Site.Box(Wood,X+Side*(Short/2-.12),Y,H-.1,.14,.14,1.3);
            Site.Rod(Wood,X,Y,H+1.05,.14,Short-.1,true,Far); break;
        case EThing::Logs: Pile(Wood,H/3); break;
        case EThing::Pipes: Pile(Zinc,H/4); break;
        case EThing::Bricks:
            Site.Box(Wood,X,Y,0,W,D,.14);
            Site.Box(Brick,X,Y,.14,W-.08,D-.08,H-.14); break;
        case EThing::Drums:
            // Only the garage drums have a model; the ones of the yard are taller.
            if (H<1 && Workshop(Site,T,TEXT("Drums"),Far)) break;
            Rows(.64,[&](const FVector2D& P,int32 I) { Site.Round(I%3 ? Iron : Rust,P.X,P.Y,0,.6,I%4 ? H : H-.12,Wall,Far); }); break;
        case EThing::Sand:
            for (double Side : {-1.,1.}) Site.Box(Wood,X,Y+Side*(D/2-.05),0,W,.1,.5);
            for (double Side : {-1.,1.}) Site.Box(Wood,X+Side*(W/2-.05),Y,0,.1,D,.5);
            Site.Box(Sand,X,Y,0,W-.2,D-.2,.45);
            Site.Put(TEXT("/Engine/BasicShapes/Cone.Cone"),Sand,FTransform(FQuat::Identity,FVector(X,Y,(H+.4)/2)*100,FVector(W-.25,D-.25,H-.4)),Wall,Far); break;
        case EThing::Tyres:
            Rows(.72,[&](const FVector2D& P,int32 I) { for (int32 K=0;K<5-I%2;++K) Site.Round(Ink,P.X+.03*((K*2+I)%3-1),P.Y,K*.22,.7,.2,Wall,Far); }); break;
        case EThing::Rubble:
            Site.Box(Concrete,X,Y,0,W*.8,D*.7,H*.6);
            for (int32 I=0;I<6;++I)
            {
                const double A=I*2.4, Off=.28;
                const FQuat Lean=FQuat(FVector::ZAxisVector,A)*FQuat(FVector::XAxisVector,.35*((I%3)-1));
                Site.Box(I%3==0 ? Iron : I%3==1 ? Concrete : Rust,X+W*Off*FMath::Cos(A),Y+D*Off*FMath::Sin(A),H*(.15+.1*I)-.05,.75,.4,.25,Wall,Far,Lean);
            }
            break;
        case EThing::Patch:
            Site.Box(Wood,X,Y,0,W,D,.3);
            Site.Box(Track,X,Y,.3,W-.14,D-.14,.02,Paint);
            for (int32 I=0;I<3;++I)
            {
                const FVector2D P=At(0,(I-1)*Short/3.2);
                Site.Box(Hedging,P.X,P.Y,.3,bAlongX ? Long-.4 : .3,bAlongX ? .3 : Long-.4,H-.3);
            }
            break;
        case EThing::Washing:
            for (double Side : {-1.,1.}) { const FVector2D P=At(Side*Long/2,0); Site.Box(Wood,P.X,P.Y,0,.1,.1,1.9); }
            Site.Rod(Zinc,X,Y,1.86,.03,Long,bAlongX,90);
            for (int32 I=0;I<3;++I)
            {
                const FVector2D P=At((I-1)*Long*.31,0);
                Site.Box(I==1 ? Blue : Salt,P.X,P.Y,.35,bAlongX ? .8 : .03,bAlongX ? .03 : .8,1.5);
            }
            break;
        case EThing::Fountain:
            for (double Side : {-1.,1.}) { Site.Box(Stone,X,Y+Side*(D/2-.15),0,W,.3,.6); Site.Box(Stone,X+Side*(W/2-.15),Y,0,.3,D-.6,.6); }
            Site.Box(Blue,X,Y,0,W-.6,D-.6,.5,Solid);
            Site.Box(Stone,X,Y,.5,1,1,H-.5);
            Site.Box(Stone,X,Y,H-.7,2,2,.16); break;
        case EThing::Bunk:
            for (double Up : {0.,.98}) Site.Model(Bed,X,Y,0,Up,FVector(W/Models[Bed].Deep*.97,D/Models[Bed].Wide*.97,1),Far);
            for (double A : {-1.,1.}) for (double B : {-1.,1.}) Site.Box(Iron,X+A*(W/2-.04),Y+B*(D/2-.04),0,.06,.06,H,Paint,Far);
            break;
        case EThing::Worktop:
        {
            // Cupboards, top, hob and sink, with the wall behind them.
            const int32 N=FMath::Max(1,FMath::RoundToInt32(W/.625));
            Site.Box(Pale,X,Y-.03,0,W-.06,D-.08,H-.06);
            Site.Box(Shutter,X,Y,H-.06,W,D,.06);
            for (int32 I=0;I<N;++I) Site.Box(Salt,T.X0+W*(I+.5)/N,T.Y1-.06,.1,W/N-.04,.03,.74,Paint,40);
            Site.Box(Ink,T.X0+1,Y,H,.6,.52,.015,Paint,40);
            Site.Box(Zinc,T.X1-1.2,Y,H,.7,.45,.012,Paint,40);
            break;
        }
        case EThing::Basins:
            Site.Box(Shutter,X,Y,0,W,D-.04,H-.08,Wall,Far);
            Site.Box(Salt,X,Y,H-.08,W,D,.08,Wall,Far);
            Site.Box(Steel,X,T.Y0+.01,1.15,W-.3,.02,.85,Paint,40);
            for (double Off : {-.27,.27})
            {
                Site.Box(Steel,X+W*Off,Y,H,.5,.36,.012,Paint,40);
                Site.Box(Zinc,X+W*Off,T.Y0+.1,H,.04,.14,.16,Paint,30);
            }
            break;
        case EThing::Bath:
            Site.Box(Salt,X,Y,0,W,D,H-.04,Wall,Far);
            Site.Box(Steel,X,Y,H-.04,W-.16,D-.16,.012,Paint,40);
            for (double Side : {-1.,1.}) { Site.Box(Salt,X+Side*(W/2-.04),Y,H-.04,.08,D,.04,Paint,40); Site.Box(Salt,X,Y+Side*(D/2-.04),H-.04,W,.08,.04,Paint,40); }
            break;
        case EThing::Shower:
            // A tray, a glazed screen on the side of the room and the pipe on the wall.
            Site.Box(Salt,X,Y,0,W,D,.1,Wall,Far);
            Site.Box(Steel,T.X1-.03,Y,.1,.05,D,H-.1,Wall,Far);
            Site.Box(Zinc,T.X0+.05,Y,.9,.04,.04,H-.9,Paint,40);
            Site.Box(Zinc,T.X0+.16,Y,H-.04,.24,.24,.04,Paint,40); break;
        case EThing::Weights:
            for (double Z : {.35,.8}) Site.Box(Iron,X,Y,Z,Short,Long,.06,Wall,Far);
            for (double Side : {-1.,1.}) { const FVector2D P=At(Side*(Long/2-.05),0); Site.Box(Ink,P.X,P.Y,0,bAlongX ? .08 : Short,bAlongX ? Short : .08,H,Wall,Far); }
            for (double Z : {.52,.97}) for (int32 I=0;I<5;++I) { const FVector2D P=At((I-2)*Long*.18,0); Site.Rod(Ink,P.X,P.Y,Z,.2,Short*.7,!bAlongX,40); }
            break;
        case EThing::Press:
            Site.Box(Ink,X,Y,.32,bAlongX ? Long*.8 : .34,bAlongX ? .34 : Long*.8,.12,Wall,Far);
            Site.Box(Iron,X,Y,0,bAlongX ? Long*.6 : .1,bAlongX ? .1 : Long*.6,.32,Wall,Far);
            for (double Side : {-1.,1.})
            {
                const FVector2D P=At(-Long*.3,Side*.45), Disc=At(-Long*.3,Side*(Short/2-.08));
                Site.Box(Iron,P.X,P.Y,0,.08,.08,H-.05,Wall,Far);
                Site.Rod(Ink,Disc.X,Disc.Y,H-.02,.4,.08,!bAlongX,40);
            }
            { const FVector2D P=At(-Long*.3,0); Site.Rod(Zinc,P.X,P.Y,H-.02,.04,Short,!bAlongX,40); }
            break;
        case EThing::Treadmill:
            Site.Box(Ink,X,Y,0,W,D,.2,Wall,Far);
            for (double Side : {-1.,1.}) { const FVector2D P=At(Long/2-.15,Side*(Short/2-.06)); Site.Box(Iron,P.X,P.Y,.2,.07,.07,H-.3,Wall,Far); }
            { const FVector2D P=At(Long/2-.15,0); Site.Box(Ink,P.X,P.Y,H-.2,bAlongX ? .12 : Short,bAlongX ? Short : .12,.2,Wall,Far); }
            break;
        case EThing::Mats:
            for (int32 I=0;I<3;++I) Site.Box(I%2 ? Petrol : Blue,X,Y,H*I/3,W-.06*I,D-.06*I,H/3,Wall,Far);
            break;
        case EThing::PoolTable:
            for (double A : {-1.,1.}) for (double B : {-1.,1.}) Site.Box(Wood,X+A*(W/2-.18),Y+B*(D/2-.18),0,.16,.16,H-.2,Wall,Far);
            Site.Box(Wood,X,Y,H-.25,W,D,.23,Wall,Far);
            Site.Box(Bottle,X,Y,H-.02,W-.24,D-.24,.012,Paint,Far);
            for (double Side : {-1.,1.}) { Site.Box(Wood,X+Side*(W/2-.06),Y,H-.02,.12,D,.05,Paint,Far); Site.Box(Wood,X,Y+Side*(D/2-.06),H-.02,W,.12,.05,Paint,Far); }
            break;
        case EThing::Arcade:
            for (int32 I=0,N=FMath::Max(1,int32(W/.75));I<N;++I)
            {
                const double AX=T.X0+W*(I+.5)/N, Each=W/N-.06;
                Site.Box(I%2 ? Petrol : Ink,AX,Y-.12,0,Each,D-.24,H,Wall,Far);
                Site.Box(I%2 ? Petrol : Ink,AX,Y,0,Each,D,.95,Wall,Far);
                Site.Box(Steel,AX,T.Y1-.23,1.1,Each-.12,.02,.42,Paint,40);
                Site.Box(Rust,AX,T.Y1-.23,1.6,Each-.08,.02,.14,Paint,40);
            }
            break;
        case EThing::Board:
            Site.Box(Salt,X,Y,.8,W,.06,H-.8,Paint,Far);
            for (double Side : {-1.,1.}) Site.Box(Iron,X+Side*(W/2-.1),Y,0,.06,D,.8,Wall,Far);
            for (int32 I=0;I<4;++I) Site.Box(I%2 ? Blue : Sand,X+W*(.24*I-.36),Y+.035,1.05+.22*(I%3),.3,.01,.24,Paint,40);
            break;
        case EThing::CarPost:
            if (CarLift(Site,T)) break;
            Site.Box(Blue,X,Y,0,W,D,H,Wall,Far);
            Site.Box(Iron,X,Y,0,W+.3,D+.2,.03,Paint,Far); break;
        case EThing::ToolBench:
            if (Workshop(Site,T,TEXT("Workbench"),Far)) break;
            Site.Box(Wood,X,Y,H-.08,W,D,.08,Wall,Far);
            Site.Box(Iron,X+.06,Y,.1,W-.2,D-.12,H-.18,Wall,Far);
            Site.Box(Zinc,T.X0+.2,T.Y0+.35,H,.24,.18,.2,Paint,60); break;
        case EThing::ToolChest:
            if (Workshop(Site,T,TEXT("ToolChest"),Far)) break;
            Site.Box(Rust,X,Y,.1,W,D,H-.1,Wall,Far);
            for (int32 I=0;I<5;++I) Site.Box(Zinc,T.X0-.012,Y,.3+.23*I,.025,D-.2,.03,Paint,40);
            break;
        case EThing::TyreRack:
        {
            if (Workshop(Site,T,TEXT("TyreRack"),Far)) break;
            const int32 N=FMath::Max(1,int32(D/.3));
            for (double Side : {-1.,1.}) Site.Box(Iron,X,Y+Side*(D/2-.03),0,W,.06,H,Wall,Far);
            for (double Z : {.08,.92})
            {
                Site.Box(Iron,X,Y,Z,W,D-.1,.05,Wall,Far);
                for (int32 I=0;I<N;++I) Site.Rod(Ink,X,T.Y0+D*(I+.5)/N,Z+.4,.66,.22,false,Far);
            }
            break;
        }
        case EThing::Compressor:
            if (Workshop(Site,T,TEXT("Compressor"),Far)) break;
            Site.Rod(Rust,X,Y,.4,W-.04,D,false,Far);
            for (double Side : {-1.,1.}) Site.Box(Ink,X,Y+Side*D*.3,0,W-.1,.06,.2,Paint,60);
            Site.Box(Iron,X,Y,.62,W-.12,D*.5,H-.62,Wall,Far); break;
        case EThing::Hoist:
            if (Workshop(Site,T,TEXT("Hoist"),Far)) break;
            for (double Side : {-1.,1.}) Site.Box(Rust,X,Y+Side*(D/2-.06),0,W,.1,.12,Wall,Far);
            Site.Box(Rust,T.X1-.1,Y,0,.14,D-.1,.12,Wall,Far);
            Site.Box(Rust,T.X1-.1,Y,.12,.14,.14,H-.24,Wall,Far);
            Site.Box(Rust,X,Y,H-.12,W,.12,.12,Wall,Far);
            Site.Box(Zinc,T.X0+.1,Y,H-.6,.03,.03,.48,Paint,60); break;
        case EThing::Welder:
            if (Workshop(Site,T,TEXT("Welder"),Far)) break;
            Site.Box(Ink,X,Y,.08,W,D,.08,Wall,Far);
            Site.Box(Blue,X,Y+D*.16,.16,W-.06,D*.55,.6,Wall,Far);
            Site.Round(Iron,X,T.Y0+.15,.16,.22,H-.16,Wall,Far); break;
        case EThing::PaintShelf:
        {
            if (Workshop(Site,T,TEXT("PaintShelf"),Far)) break;
            constexpr FFinish Tins[]={Blue,Salt,Rust,Petrol,Sand};
            for (double Side : {-1.,1.}) Site.Box(Iron,X,Y+Side*(D/2-.03),0,W,.06,H,Wall,Far);
            for (int32 L=0;L<4;++L)
            {
                Site.Box(Iron,X,Y,.1+.45*L,W,D-.1,.04,Wall,Far);
                for (int32 I=0;I<5;++I) Site.Round(Tins[(I+2*L)%5],X,T.Y0+D*(I+.7)/6.4,.14+.45*L,.2,.24,Paint,40);
            }
            break;
        }
        case EThing::Screens:
            for (int32 I=0,N=FMath::Max(1,int32(Long/1.05));I<N;++I)
            {
                const FVector2D P=At((I+.5)*Long/N-Long/2,0);
                Site.Box(Ink,P.X,P.Y,H,bAlongX ? .92 : .06,bAlongX ? .06 : .92,.56,Paint,40);
            }
            break;
        case EThing::Crates:
        {
            const int32 N=Long>2.1 ? 2 : 1;
            const FModel& M=Models[WoodCrate];
            for (int32 I=0;I<N;++I)
            {
                const FVector2D P=At((I+.5)*Long/N-Long/2,0);
                Site.Model(WoodCrate,P.X,P.Y,bAlongX ? 1 : 0,0,FVector(Short*.95/M.Deep,Long*.95/N/M.Wide,H/M.High),Far);
            }
            break;
        }
        }
    }

    // Walls, roofs and yard of a home, and everything inside when somebody lives there.
    // A raided plot leaves its gate and its doors to RaidWork, which draws them again when one opens.
    // The doors of the own house move, so ShowDoors draws them apart.
#include "PryorsHomeYard.inl"

    void House(FSite& Site,int32 Kind,int32 Plot,bool bOwn,bool bRaided=false)
    {
        const FHome& H=Home[Kind];
        const FStyle Look=Style(Kind,Plot);
        const bool bOwner=Kind==Owner;
        Site.Go(bOwner ? OwnerAt() : PlotAt(Plot),bOwner ? EndHigh() : PlotHigh[Plot]);
        Site.Planted=Site.Planters=Site.Posts=0;
        if (PryorsNeighbourhood::Vacant(Plot))
        {
            // One continuous patch, including the future lift, staircase and grate.
            Meadows(Site,Plot);
            Site.Number(bOwner ? TEXT("For sale") : TEXT("For rent"),BoardX,H.Deep/2+BoardOut,BoardHigh,true);
            Site.Number(*FString::FromInt(Plot+1),BoardX+.74,H.Deep/2+BoardOut-.035,BoardHigh-.58);
            return;
        }
        const double HeightOfHouse=H.Data ? H.Data->Ceil : Ceiling;
        const int32 RoomKind=bOwn && !H.Data && PryorsHomeRooms::Furnish(Site.Owner,Site.Frame,Kind) ? Kind : INDEX_NONE;
        // Only a home that is drawn inside has a lift. An area without size makes no hole.
        const FArea Pit=bOwn ? PitOf(H) : FArea{};
        PiercedFloor(Site,H.Data ? Grass : LotGround[Kind],{H.X0,-H.Deep/2,H.X1,H.Deep/2},Pit,-.2,.2,FVector4(0,0,0,0),false,Solid,H.Data ? H.Data->FloorCuts : std::span<const FArea>{});
        // Cap the exposed edge of the lawn slab where the staircase cuts through it.
        if (H.Data) for (const FArea& Cut : H.Data->FloorCuts)
        {
            for (double X : {Cut.X0,Cut.X1}) Site.Box(Concrete,X,(Cut.Y0+Cut.Y1)/2,-.21,.012,Cut.Y1-Cut.Y0,.21,Paint);
            for (double Y : {Cut.Y0,Cut.Y1}) Site.Box(Concrete,(Cut.X0+Cut.X1)/2,Y,-.21,Cut.X1-Cut.X0,.012,.21,Paint);
        }
        Enclosure(Site,H.X0,H.X1,H.Deep,Look,bOwn,bRaided);
        if (!bRaided) GateLeaf(Site,H.Deep,Look,bOwn);
        int32 Door=0;
        Site.ShopTurn=H.ShopTurn;
        const bool bShell=HasOutside(Kind);
        // An approved house has both faces of every wall, the floors and the ceilings in its meshes.
        const bool bMeshes=H.Data && bShell;
        if (bMeshes)
        {
            HouseMeshes(Site,*H.Data);
            if ((!bOwn || bRaided) && H.Data==&FirstData)
            {
                // Same bathroom leaf as the resident's, held open for a raid.
                const auto& Partition=FirstWalls[std::size(FirstWalls)-1];
                const auto& Opening=Partition.Holes[0];
                const FVector Pivot((Partition.X0+Partition.X1)*.5-.02,Opening.At-Opening.Wide*.5,0);
                const FRotator Turn(0,bRaided ? 92. : 0.,0);
                const FVector DoorPanelAt=Pivot+Turn.RotateVector(FVector(.02,0,.025));
                HousePut(Site,FirstData,"DoorInner",DoorPanelAt.X,DoorPanelAt.Y,DoorPanelAt.Z,Turn.Yaw,Shade,50);
                const FVector Centre=Pivot+Turn.RotateVector(FVector(.04,Opening.Wide*.5,0));
                Site.Box(Look.Wood,Centre.X,Centre.Y,0,.08,Opening.Wide,Opening.High,Solid|Unseen,0,Turn.Quaternion());
            }
        }
        else if (bShell) Shell(Site,Kind,Look);
        if (!bOwner) Site.Number(*FString::FromInt(Plot+1),-2.8,H.Deep/2+.17,1.75);

        for (const auto& Each : H.Walls)
        {
            // Furnished neighbours show the same partitions as the resident's house.
            if (!Each.Out)
            {
                Site.bVeil=bMeshes;
                if (bOwn || bMeshes) HouseWall(Site,Each,Render,Look.Wood,INDEX_NONE,HeightOfHouse);
                Site.bVeil=false;
                continue;
            }
            if (bShell)
            {
                Site.bVeil=true;
                HouseWall(Site,Each,Look.House,Look.Wood,INDEX_NONE,HeightOfHouse);
                Site.bVeil=false;
                if (bOwn && !bMeshes) InnerCoat(Site,H,Each,Look.Wood,RoomKind);
                if (!bRaided && !bOwn) Openings(Site,Kind,Each,Look,Leaves,0,Door);
                continue;
            }
            HouseWall(Site,Each,Look.House,Look.Wood,RoomKind,HeightOfHouse);
            if (bOwn && Kind!=Phase1)
            {
                // The coat of the front stays outside: every room has the colour of the first house.
                FWall Skin=Each;
                const bool bAlongX=Each.X1-Each.X0>Each.Y1-Each.Y0;
                double& Near=bAlongX ? Skin.Y0 : Skin.X0; double& Far=bAlongX ? Skin.Y1 : Skin.X1;
                if (Each.Out>0) { Far=Near+.005; Near-=.015; } else { Near=Far-.005; Far+=.015; }
                for (auto& O : Skin.Holes) O.bShutter=false;
                HouseWall(Site,Skin,Render,Look.Wood,INDEX_NONE,HeightOfHouse);
            }
            Openings(Site,Kind,Each,Look,bRaided || bOwn ? Frames : Frames|Leaves,0,Door);
        }
        for (const auto& R : H.Roofs)
        {
            const double X=(R.X0+R.X1)/2, Y=(R.Y0+R.Y1)/2, W=R.X1-R.X0, D=R.Y1-R.Y0;
            if (!bMeshes) Site.Box(Concrete,X,Y,.005,W-.4,D-.4,.03,Paint,120);
            Site.bVeil=bShell;
            Site.Box(Look.House,X,Y,HeightOfHouse,W,D,.1);
            Site.bVeil=false;
            if (bShell && bOwn && !bMeshes) Site.Box(Look.House,X,Y,HeightOfHouse,W-.02,D-.02,.1,Paint,60);
            // The eaves of the house go into the rooms beside it, above this lower ceiling.
            if (bOwn && !H.Data && &R!=&H.Roofs.front()) Site.Box(Look.House,X,Y,HeightOfHouse-.16,W-.02,D-.02,.16,Shade,60);
            Site.bVeil=bShell;
            if (R.Ridge>0 && R.bAlongY) Across(Site,[&]() { Gable(Site,Look.House,Y-R.Join/2,-X,HeightOfHouse+.1,D+R.Join,W,R.Ridge); });
            else if (R.Ridge>0) Gable(Site,Look.House,X,Y,HeightOfHouse+.1,W,D,R.Ridge);
            else Site.Box(Concrete,X,Y,HeightOfHouse+.1,W+.4,D+.4,.16,Shade);
            Site.bVeil=false;
        }
        // The drive of an approved house is bare earth, and its own slabs come with its meshes.
        if (H.Data) for (int32 I=0;I<int32(H.Paths.size());++I)
        {
            const auto& P=H.Paths[I];
            if (bMeshes && I>=H.Data->Slab && I<H.Data->Slab+H.Data->Slabs) continue;
            if (I==H.Data->ShopPath && WorkshopFloor(Site,H)) continue;
            // Setts keep the size of their stones.
            if (P.Kind==EPath::Paving && FSite::Has(Setts)) PiercedFloor(Site,Setts,{P.X0,P.Y0,P.X1,P.Y1},Pit,0,.012+.001*I,FVector4(0,0,0,0),true,Paint);
            else Pierced(Site,P.Kind==EPath::Earth ? Track : Cement,{P.X0,P.Y0,P.X1,P.Y1},Pit,0,.012+.001*I,Paint);
        }
        else if (!LotPaths(Site,Kind,Pit)) for (int32 I=0;I<int32(H.Paths.size());++I)
        {
            const auto& P=H.Paths[I];
            if (I==8 && WorkshopFloor(Site,H)) continue;
            Pierced(Site,P.Kind==EPath::Earth ? Track : P.Kind==EPath::Paving ? Paving : Cement,{P.X0,P.Y0,P.X1,P.Y1},Pit,0,.02+.001*I,Paint);
        }
        const auto Chimney=[&](double X,double Y,double Low,double Top)
        {
            Site.Box(Look.House,X,Y,Low,.7,.55,Top-Low,Shade);
            Site.Box(Tile,X,Y,Top,.9,.75,.12,Shade);
        };
        if (!bShell)
        {
            if (H.Data) Chimney(H.Data->Chimney.X,H.Data->Chimney.Y,H.Data->Chimney.Z,6.6);
            else if (bOwner) { Chimney(-18,-20,6.4,8.7); Chimney(-46,-20,6.4,8.7); }
            else Chimney(-29,-17,5.6,7.8);
        }
        if (bOwner && !H.Data)
        {
            // The flag of the guild goes here: the only thing taller than the roofs.
            Site.Box(Stone,-9.5,17,0,1,1,.35);
            Site.Box(Salt,-9.5,17,.35,.14,.14,10.6);
        }

        ContainerBox(Site,H,bOwn);
        if (!bRaided) ContainerDoors(Site,H,bOwn);
        if (H.Workshop.X1>H.Workshop.X0) WorkshopRoof(Site,H);
        if (H.Data!=&SecondData) Shelter(Site,H.Grate.X,H.Grate.Y,2);
        DressHomeYard(Site,H);
        // Supply box of the house, on the back wall.
        const double PX=H.Power.X,PY=H.Power.Y;
        Site.Box(Dusk,PX,PY,.9,.6,.2,.9,Paint,60);
        Site.Box(Zinc,PX,PY-.107,.925,.55,.018,.85,Paint,60);
        Site.Box(Coal,PX,PY-.121,1.42,.39,.015,.22,Paint,45);
        Site.Box(Petrol,PX,PY-.132,1.46,.32,.01,.14,Paint,35);
        for (int I=0;I<5;++I) Site.Box(Dusk,PX-.07,PY-.12,1.05+.048*I,.25,.016,.018,Paint,35);
        for (double Z : {1.,1.62}) Site.Box(Iron,PX-.268,PY-.12,Z,.032,.04,.095,Paint,40);
        Site.Box(Coal,PX+.2,PY-.14,1.25,.04,.065,.16,Paint,40);
        for (double X : {PX-.14,PX+.14})
        {
            Site.Round(Iron,X,PY+.045,0,.044,.91,Paint,45);
            Site.Round(Dusk,X,PY+.045,.83,.07,.07,Paint,45);
        }
        for (const auto& Part : H.Yard) for (const auto& Each : Part) if (!H.Data || !HousePiece(Site,*H.Data,Each)) Thing(Site,Each);
        LotWeeds(Site,Kind,Plot);
        if (!bOwn)
        {
            Site.Box(Ink,H.Grate.X,H.Grate.Y,0,1.2,1.2,.08,Paint,80);
            if (!H.Data) return;
        }
        for (const auto& Set : H.Set) for (const auto& F : Set)
            if ((!bMeshes || H.Data==&RanchData || F.Model==SmallSafe) && !PryorsHomeRooms::Covers(RoomKind,F))
                Site.Model(F.Model,F.X,F.Y,F.Turn,F.Up,FVector(F.Deep,F.Wide,1),60,H.Data==&RanchData);
        for (const auto& Pieces : H.Pieces) for (const auto& Each : Pieces) if (!PryorsHomeRooms::Covers(RoomKind,Each) && (!H.Data || !HousePiece(Site,*H.Data,Each))) Thing(Site,Each,60);
        if (H.Data)
        {
            // Floors of the rooms, while the house meshes are missing.
            if (!bMeshes) for (const auto& R : H.Rooms) if (R.Floor!=EFloor::Concrete)
                Site.Box(R.Floor==EFloor::Tiles ? Paving : Boards,(R.X0+R.X1)/2,(R.Y0+R.Y1)/2,.03,R.X1-R.X0,R.Y1-R.Y0,.025,Paint,60);
            HouseLamps(Site,*H.Data);
            return;
        }
        // Computer and television, in rooms that never move.
        Site.Box(Ink,-35.55,-10.8-H.Back,.86,.05,.62,.36,Paint,40);
        Site.Box(Ink,-35.55,-10.8-H.Back,.76,.14,.2,.1,Paint,40);
        Site.Box(Ink,-35.2,-10.8-H.Back,.76,.16,.44,.03,Paint,30);
        if (!PryorsHomeRooms::Covers(RoomKind,-26.2,-15.6-H.Back)) Site.Box(Ink,-26.2,-15.6-H.Back,.95,1.3,.06,.75,Paint,40);
        // Floors of the rooms: boards, bare concrete and tiles.
        for (const auto& R : H.Rooms)
        {
            if (PryorsHomeRooms::Covers(RoomKind,R)) continue;
            const double W=R.X1-R.X0, Y=(R.Y0+R.Y1)/2;
            if (R.Floor!=EFloor::Concrete) Site.Box(R.Floor==EFloor::Tiles ? Paving : Boards,R.X0+W/2,Y,.03,W,R.Y1-R.Y0,.025,Paint,60);
            const int32 Lamps=W>14 ? 2 : 1;
            for (int32 I=0;I<Lamps;++I) Site.Light(R.X0+W*(I+.5)/Lamps,Y,2.9,9,InsideDay);
        }
    }

    void Carriageway(FSite& Site)
    {
        const double Total=Length();
        // Adjacent slabs share the same end height, including where the sampling
        // changes at an entrance. Long tangents otherwise cut across the gravel.
        const auto Sections=[&](double A,double B,auto Place)
        {
            const auto Ends=Slabs(A,B);
            for (size_t I=1;I<Ends.size();++I)
            {
                const double S=(Ends[I-1]+Ends[I])*.5, Step=Ends[I]-Ends[I-1];
                const double LowEnd=RoadHigh(Ends[I-1]), HighEnd=RoadHigh(Ends[I]);
                Site.Go(RoadAt(S),(LowEnd+HighEnd)*.5,(HighEnd-LowEnd)/Step);
                Place(S,Step+(Step<3 ? .055 : .22));
            }
        };
        const auto Band=[&](const FFinish& Look,double A,double B,double Y,double Wide,double Low,double High,uint8 Use,double Reach)
        {
            Sections(A,B,[&](double,double Span)
            {
                Site.Box(Look,0,Y,Low,Span,Wide,High-Low,Use,Reach);
            });
        };
        Band(Asphalt,-30,Total,0,9,-.2,0,Solid,0);
        for (double Hand : {-1.,1.})
        {
            const double Cut=Hand>0 ? Total-30.6 : Total;
            Sections(0,Cut,[&](double S,double Span)
            {
                Site.Floor(Verge,0,Hand*5.7,-.2,Span,2.4,.23,FVector4(0,Hand<0 ? .28 : 0,0,Hand>0 ? .28 : 0),false,Solid,0,FQuat::Identity,FVector2D(S,Hand*5.7));
            });
            if (!Kerb(Site,Hand,Cut)) Band(Stone,0,Cut,Hand*4.42,.16,-.2,.04,Paint,140);
            for (const auto& Each : Verges(Hand))
            {
                const double Span=Each.B-Each.A;
                const int32 Slots=FMath::Max(1,FMath::RoundToInt32(Span/55));
                if (Span<=30) continue;
                for (int32 I=0;I<Slots;++I)
                {
                    const double S=Each.A+Span*(I+.5)/Slots;
                    const FSpot Here=RoadAt(S);
                    Site.Go(Here,RoadHigh(S)-.1);
                    if (I%2==(Hand>0 ? 0 : 1)) Site.Lamp(0,Hand*7.6,-Hand*90);
                    if (HasField()) continue;
                    Site.Stand(From(Here,-9,Hand*(13+7*(I%3))));
                    Site.Tree(0,0,1.3+.1*(I%3));
                    if (!(I%2)) continue;
                    Site.Stand(From(Here,8,Hand*(32-5*(I%3))));
                    Site.Tree(0,0,1.5);
                }
            }
        }
        for (int32 I=0;I<Plots;++I)
        {
            const double Hand=Side(I);
            const FSpot Mouth=RoadAt(Lanes[I]);
            // Sample both edges of each cross-section. The last seven metres are
            // level with the plot. Carry gravel under its paving across the full width.
            constexpr int32 LaneSlabs=32;
            const bool bCrossing=FSite::Has(Lane) && FSite::Has(Spill);
            const double EdgeHeight=(RoadHigh(Lanes[I]-LaneWide/2)+RoadHigh(Lanes[I]+LaneWide/2))*.5;
            const double CrossingLift=.005+FMath::Max(0.,EdgeHeight-RoadHigh(Lanes[I]));
            for (int32 K=0;K<LaneSlabs;++K)
            {
                const double Start=Front+LaneLong*K/LaneSlabs;
                const double EndV=Front+LaneLong*(K+1)/LaneSlabs+(K==LaneSlabs-1 ? .18 : 0.);
                const double V=(Start+EndV)/2;
                // Meet the gravel over the pavement, then ease back to field height in the first slab.
                const double StartHigh=LaneHigh(I,0,Start)+(bCrossing && K==0 ? CrossingLift-.0006 : 0.);
                const double EndHighV=LaneHigh(I,0,EndV);
                const double RiseY=(EndHighV-StartHigh)/(EndV-Start);
                const double RiseX=(LaneHigh(I,LaneWide/2,V)-LaneHigh(I,-LaneWide/2,V))/LaneWide;
                Site.Go(From(Mouth,0,Hand*V),(StartHigh+EndHighV)/2,RiseX,Hand*RiseY);
                const double Span=(EndV-Start)*FMath::Sqrt(1.+RiseY*RiseY)+.04;
                Site.Floor(Lane,0,0,-.2,LaneWide,Span,.23,FVector4(.35,0,.35,0),false,Solid,0,FQuat::Identity,FVector2D(0,Hand*V));
            }
            if (bCrossing)
            {
                // The lane crosses the verge, and its loose stones lie on the asphalt.
                const double S=Lanes[I], Up=(LaneHigh(I,LaneWide/2,Front)-LaneHigh(I,-LaneWide/2,Front))/LaneWide;
                Site.Go(From(Mouth,0,Hand*5.7),RoadHigh(S),Up);
                // Stop the plain gravel at the footpath. The first slab blends into grass beyond it.
                Site.Floor(Lane,0,-Hand*.01,0,LaneWide,2.42,.03+CrossingLift,FVector4(0,0,0,0),false,Paint,0,FQuat::Identity,FVector2D(0,Hand*5.69));
                Site.Go(From(Mouth,0,Hand*3.8,Hand>0 ? Pi : 0.),RoadHigh(S),Hand>0 ? -Up : Up);
                Site.Floor(Spill,0,0,CrossingLift-.002,LaneWide,1.4,.004,FVector4(0,0,0,0),false,Paint,60,FQuat::Identity,FVector2D(0,.7));
            }
            for (double V : {7.7,LaneLong+2})
            {
                Site.Go(Mouth,LaneHigh(I,LaneWide/2,V)-.15);
                Site.Lamp(4.6,Hand*V,V<Front+LaneLong/2 ? -Hand*90 : Hand*90);
            }
            const double Trees[][3]={{-9,45,1.4},{10,68,1.5},{-21,96,1.4},{62,118,1.5}};
            if (!HasField()) for (const auto& T : Trees) { Site.Stand(From(Mouth,T[0],Hand*T[1])); Site.Tree(0,0,T[2]); }
        }
    }

    // Turning circle before the owner's gate.
    void Circle(FSite& Site)
    {
        const FSpot Here=End();
        Site.Go(Here,EndHigh());
        Site.Box(Grass,121,0,-.52,42,48,.5,Solid);
        Site.Put(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),Asphalt,
            FTransform(FQuat::Identity,FVector(TurnX,TurnY,-.095)*100,FVector(2*TurnRadius,2*TurnRadius,.2)),Solid,0);
        const double First=FMath::Asin((RoadHalf-TurnY)/TurnRadius), Span=PI-2*First;
        for (int32 I=0;I<28;++I)
        {
            const double A=First+Span*(I+.5)/28;
            const FQuat Turn(FVector::ZAxisVector,A);
            Site.Floor(Verge,TurnX+12.28*FMath::Cos(A),TurnY+12.28*FMath::Sin(A),-.2,2.24,Span/28*13.4+.05,.23,FVector4(0,0,.28,0),false,Solid,0,Turn,FVector2D(12.28,12.28*A));
        }
        Site.Floor(Verge,138,5.7,-.2,4,2.4,.23,FVector4(0,0,0,.28),false,Solid);
        PlotWall(Site,Pale,Stone,TurnX,20.6,36,.3);
        PlotWall(Site,Pale,Stone,104,13.75,.3,13.4);
        Site.Lamp(TurnX,20.2,-90);
        Site.Lamp(138.6,8.4,-90);
        const double Trees[][3]={{107.6,17.6,1.3},{136.6,17.6,1.3},{150,-71,1.4},{176,-72,1.6},{152,71,1.6},{122,31,1.5}};
        for (const auto& T : Trees)
        {
            if (T[1]>24 || T[1]<-24) { if (HasField()) continue; Site.Stand(From(Here,T[0],T[1])); Site.Tree(0,0,T[2]); }
            else { Site.Go(Here,EndHigh()-.05); Site.Tree(T[0],T[1],T[2]); }
        }
    }

    void Edge(FSite& Site)
    {
        const auto Posts=Fence();
        for (size_t I=1;I<Posts.size();++I)
        {
            const auto& A=Posts[I-1]; const auto& B=Posts[I];
            const double Span=std::hypot(B.X-A.X,B.Y-A.Y);
            const FSpot Middle{(A.X+B.X)/2,(A.Y+B.Y)/2,std::atan2(B.Y-A.Y,B.X-A.X)};
            const double High=Site.Land.Ground(A.X,A.Y), Next=Site.Land.Ground(B.X,B.Y);
            Site.Go(Middle,(High+Next)/2,(Next-High)/Span);
            for (double X : {-Span/2,0.}) Site.Box(Wood,X,0,-.4,.16,.16,FenceHigh+.4,Shade,220);
            for (double Z : {.35,.85,1.35}) Site.Box(Wood,0,0,Z,Span,.06,.12,Paint,260);
            Site.Go(Middle,std::min(High,Next)-1);
            Site.Barrier(0,0,0,Span+.2,.3,BarrierHigh+1+std::abs(Next-High));
            // The same scatter as the approved drawing.
            const auto Chance=[&](double N) { const double V=FMath::Sin(double(I)*N)*43758.5; return V-FMath::FloorToDouble(V); };
            const double X=(Chance(12.9)-.5)*5, Y=-(5+9*Chance(78.2));
            const FSpot Place=From(Middle,X,Y);
            if (!HasField() && (FMath::Abs(Place.Y)>24 || Place.X>0) && Chance(37.7)>.22)
            {
                Site.Stand(Place);
                Site.Tree(0,0,1.6+.7*Chance(4.1),Chance(9.3)>.72,true);
            }
        }
        Site.Go({0,0,0});
        Site.Box(Grass,-23,0,-.52,74,34,.5,Solid);
        for (double Hand : {-1.,1.})
        {
            PlotWall(Site,Pale,Stone,.15,Hand*11.1,.3,8.2);
            PlotWall(Site,Pale,Stone,6,Hand*7.05,12,.3);
            Site.Box(Stone,.15,Hand*7.1,0,.7,.7,3.7);
        }
        Site.Box(Blue,-.03,SignY,SignLow,.04,SignWide,SignHigh,Paint);
        // Letters: the word first, then the name. ShowName places them.
        for (const TCHAR* Part : {TEXT("StreetWord"),TEXT("StreetName")})
        {
            auto* Text=NewObject<UTextRenderComponent>(&Site.Owner,FName(Part));
            Text->SetMobility(EComponentMobility::Movable);
            Text->SetupAttachment(Site.Owner.GetRootComponent());
            Text->SetHorizontalAlignment(EHTA_Center);
            Text->SetVerticalAlignment(EVRTA_TextCenter);
            Text->SetTextRenderColor(FColor::White);
            Text->SetCastShadow(false);
            Text->SetCullDistance(16000);
            Text->ComponentTags.Add(FName(Part));
            Text->RegisterComponent();
        }
        // Nothing exists outside, so nobody leaves by the entrance on foot.
        Site.Barrier(-3,0,0,.3,32,BarrierHigh);
        for (double Hand : {-1.,1.}) Site.Barrier(-1.4,Hand*15.6,0,3.4,.3,BarrierHigh);
    }
}

namespace PryorsNeighbourhoodPlan::Built
{
    // One non-blocking skin per assembly. Pixel bounds are inset from PlotGate/regions.json.
    struct FEquipmentSkin
    {
        FSite& Site;
        UE::Geometry::FDynamicMesh3 Mesh;
        explicit FEquipmentSkin(FSite& InSite) : Site(InSite) { Mesh.EnableAttributes(); }

        void Quad(FVector A,FVector B,FVector C,FVector D,FVector4 AtlasRect)
        {
            using namespace UE::Geometry;
            const FVector Points[]={A,B,C,D};
            const FVector Normal=Site.Frame.TransformVectorNoScale(((B-A)^(D-A)).GetSafeNormal(1.e-16));
            auto* Normals=Mesh.Attributes()->PrimaryNormals();
            auto* UV=Mesh.Attributes()->PrimaryUV();
            const int32 Start=Mesh.VertexCount();
            for (int32 I=0;I<4;++I)
            {
                Mesh.AppendVertex(Site.Frame.TransformPosition(Points[I]*100));
                Normals->AppendElement(FVector3f(Normal));
                UV->AppendElement(FVector2f((I==1 || I==2 ? AtlasRect.Z : AtlasRect.X)/1024.,(I<2 ? AtlasRect.W : AtlasRect.Y)/2048.));
            }
            for (int32 I=1;I<=2;++I)
            {
                const FIndex3i Corners(Start,Start+I+1,Start+I);
                const int32 Id=Mesh.AppendTriangle(Corners);
                Normals->SetTriangle(Id,Corners);
                UV->SetTriangle(Id,Corners);
            }
        }

        void Box(const FFinish& Finish,double X,double Y,double Z,double W,double D,double H,uint8 Use,double Reach)
        {
            if (Use&Solid) Site.Box(Finish,X,Y,Z,W,D,H,Solid|Unseen,Reach);
            const FVector Centre(X,Y,Z+H/2), Half(W/2,D/2,H/2);
            const FVector Axes[]={FVector::XAxisVector,FVector::YAxisVector,FVector::ZAxisVector};
            for (int32 Axis=0;Axis<3;++Axis) for (double Sign : {-1.,1.})
            {
                const int32 U=Axis==0 ? 1 : 0, V=Axis==2 ? 1 : 2;
                const FVector Origin=Centre+Axes[Axis]*Half[Axis]*Sign;
                const FVector Right=Axes[U]*Half[U]*Sign*(Axis==1 ? -1 : 1), Up=Axes[V]*Half[V];
                const double Width=Half[U]*2, Height=Half[V]*2;
                const bool bTurn=Height>Width;
                const double Long=FMath::Max(Width,Height), Short=FMath::Min(Width,Height);
                const double Offset=FMath::Frac(FMath::Abs(X*13+Y*7+Z*17))*280;
                FVector4 AtlasRect(4+Offset,402,4+Offset+FMath::Min(730.,40*Long/Short),442);
                if (Finish.Tint==Zinc.Tint || Finish.Tint==Rust.Tint)
                    AtlasRect=FVector4(4+Offset,454,4+Offset+FMath::Min(730.,28*Long/Short),482);
                else if (Finish.Tint==Salt.Tint) AtlasRect=FVector4(674,1436,756,1500);
                else if (Finish.Tint==Ink.Tint) AtlasRect=FVector4(453,1300,632,1476);
                else if (Finish.Tint==Coal.Tint && Short>.09) AtlasRect=FVector4(430,1520,550,1612);
                else if (Finish.Tint==Petrol.Tint && Short>.2) AtlasRect=FVector4(4,528,756,788);
                else if (Finish.Tint==Iron.Tint || Finish.Tint==Petrol.Tint)
                {
                    if (Short>.3) AtlasRect=FVector4(119,1275,415,1557);
                    else if (Short>.12) AtlasRect=FVector4(5+Offset,798,375+Offset,941);
                    else AtlasRect=FVector4(668,1770,984,1843);
                }
                const FVector R=bTurn ? Up : Right, T=bTurn ? -Right : Up;
                Quad(Origin-R-T,Origin+R-T,Origin+R+T,Origin-R+T,AtlasRect);
            }
        }
        // A galvanised hex head with a recessed socket. The sheet closes the back.
        void Bolt(FVector Base,FVector Facing)
        {
            const FVector Side=FVector::ZAxisVector^Facing;
            const FVector4 SteelBand(302,455,350,480), Socket(676,1518,720,1564);
            const auto Rim=[&](int32 I,double RimRadius,double Depth)
            {
                const double Angle=I*UE_DOUBLE_PI/3;
                return Base+Facing*Depth+(Side*FMath::Cos(Angle)+FVector::ZAxisVector*FMath::Sin(Angle))*RimRadius;
            };
            for (int32 I=0;I<6;++I)
            {
                const int32 J=(I+1)%6;
                Quad(Rim(I,.009,0),Rim(J,.009,0),Rim(J,.008,.005),Rim(I,.008,.005),SteelBand);
                Quad(Rim(I,.008,.005),Rim(J,.008,.005),Rim(J,.0035,.005),Rim(I,.0035,.005),SteelBand);
                Quad(Rim(I,.0035,.005),Rim(J,.0035,.005),Rim(J,.0035,.001),Rim(I,.0035,.001),Socket);
            }
            for (int32 I : {0,3}) Quad(Rim(I,.0035,.001),Rim(I+1,.0035,.001),Rim(I+2,.0035,.001),Rim(I+3,.0035,.001),Socket);
        }

        void FinishAssembly(double Reach)
        {
            auto* Part=NewObject<UDynamicMeshComponent>(&Site.Owner);
            Part->SetupAttachment(Site.Owner.GetRootComponent());
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCollisionProfileName(TEXT("NoCollision"));
            Part->SetCullDistance(Reach*100);
            Part->SetTangentsType(EDynamicMeshComponentTangentsMode::AutoCalculated);
            Part->SetMesh(MoveTemp(Mesh));
            Part->ConfigureMaterialSet({LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Environments/Neighbourhood/M_GateProps.M_GateProps"))});
            Part->RegisterComponent();
        }
    };

    // Inside the wall, where the owner fills it: sixteen bays, and plates over the ones of later phases.
    // A bay holds five firewalls, one lamp each, or the alarm.
    void GateCabinet(FSite& Site,int32 Kind,const PryorsCity::FGateBox& Box)
    {
        FEquipmentSkin Skin(Site);
        constexpr double Wide=1.5, High=1, Deep=.16, Edge=.05, Far=60;
        constexpr int32 Columns=4, Rows=4;
        const FPoint P=CabinetAt(Kind);
        // Out of the wall is -Y.
        const double Face=P.Y-Deep, BayWide=(Wide-2*Edge)/Columns, BayHigh=(High-2*Edge)/Rows;
        Skin.Box(Ink,P.X,P.Y-.02,P.Z,Wide,.04,High,Solid,Far);
        for (double Hand : {-1.,1.})
        {
            Skin.Box(Iron,P.X+Hand*(Wide-Edge)/2,P.Y-Deep/2,P.Z,Edge,Deep,High,Solid,Far);
            // Rails bridge the stand-off to the fence. Hinges hold the folded covers.
            Skin.Box(Dusk,P.X+Hand*.62,P.Y+.05,P.Z,.075,.15,High,Paint,Far);
            Skin.Box(Coal,P.X+Hand*.75,P.Y-.075,P.Z,.035,.075,High,Paint,Far);
            for (double Up : {.08,.8}) Skin.Box(Zinc,P.X+Hand*.75,P.Y-.12,P.Z+Up,.05,.06,.12,Paint,35);
            for (int I=0;I<5;++I) Skin.Box(Dusk,P.X+Hand*.95,P.Y-.07,P.Z+.17+.05*I,.24,.02,.018,Paint,35);
            // Doors folded back against the wall.
            Skin.Box(Petrol,P.X+Hand*(Wide/2+.2),P.Y-.05,P.Z,.4,.03,High,Paint,Far);
        }
        for (double Z : {0.,High-Edge}) Skin.Box(Iron,P.X,P.Y-Deep/2,P.Z+Z,Wide-2*Edge,Deep,Edge,Solid,Far);
        for (int32 I=1;I<Rows;++I) Skin.Box(Iron,P.X,P.Y-Deep/2,P.Z+Edge+I*BayHigh-.008,Wide-2*Edge,Deep-.02,.016,Paint,Far);
        const int32 Spaces=PryorsGateBox::Spaces(Kind+1);
        const FString Places=PryorsGateBox::Arranged(Box) ? Box.Places : PryorsGateBox::Packed(Box,Spaces);
        for (int32 I=0;I<Rows*Columns;++I)
        {
            const double X=P.X+Wide/2-Edge-(I%Columns+.5)*BayWide, Z=P.Z+High-Edge-(I/Columns+1)*BayHigh+.02, Tall=BayHigh-.04;
            // Fasteners on the blanking plates, a folded handle above the grip recess.
            if (I>=Spaces)
            {
                Skin.Box(Iron,X,Face+.03,Z,BayWide-.02,.02,Tall,Paint,Far);
                Skin.Box(Coal,X,Face+.016,Z+Tall*.65,.095,.012,.02,Paint,35);
                Skin.Box(Zinc,X,Face+.012,Z+Tall*.65+.019,.105,.018,.006,Paint,35);
                for (double Side : {-.145,.145})
                    Skin.Bolt(FVector(X+Side,Face+.020,Z+Tall-.019),FVector(0,-1,0));
                continue;
            }
            // Each object in the space it has on the page of the box.
            const TCHAR Place=I<Places.Len() ? Places[I] : TCHAR('0');
            if (Place=='0') continue;
            const bool bAlarm=Place=='A';
            Skin.Box(bAlarm ? Salt : Coal,X,Face+.07,Z,BayWide-.07,.1,Tall-.03,Paint,Far);
            for (double Hand : {-1.,1.}) Skin.Box(bAlarm ? Iron : Rust,X+Hand*(BayWide/2-.03),Face+.07,Z,.03,.11,Tall-.02,Paint,Far);
            for (double Side : {-.144,.144}) for (double Up : {.018,.138})
                Skin.Bolt(FVector(X+Side,Face+.015,Z+Up+.007),FVector(0,-1,0));
            if (!bAlarm) for (int32 J=-3;J<=3;++J)
                Skin.Box(Ink,X+J*.028,Face+.019,Z+.123,.019,.005,.006,Paint,35);
            const auto Lamp=[&](const TCHAR* Key,const FLinearColor& Tone,double Off,double Size)
            {
                Site.Bright(Key,Tone,true,NAME_None)->AddInstance(FTransform(FQuat::Identity,FVector(X+Off,Face+.015,Z+Tall*.4)*100,FVector(Size))*Site.Frame);
            };
            if (bAlarm) { Lamp(TEXT("red"),FLinearColor(5.f,.15f,.1f),0,.07); continue; }
            const int32 Many=Place-'0';
            for (int32 K=0;K<Many;++K) Lamp(TEXT("green"),FLinearColor(.2f,4.f,.6f),(2-K)*.045,.026);
        }
        Skin.FinishAssembly(Far);
    }

    // The box outside, for whoever hacks. Green lamps while a firewall is left, a red light on top when it has an alarm.
    void GateBox(FSite& Site,int32 Kind,const PryorsCity::FGateBox& Box,bool bSiren,bool bRings=false)
    {
        GateCabinet(Site,Kind,Box);
        if (HasGate())
        {
            // The box itself comes with the gate. Its lights say nothing about what is inside.
            const FTransform At=GateBoxAt(Home[Kind].Deep);
            if (bSiren) Site.Prop(FString(Works)+TEXT("PlotGateBox_Siren"),FTransform(FVector(7,0,54))*At,Paint,120);
            if (bSiren && bRings) Site.Bright(TEXT("red"),FLinearColor(5.f,.15f,.1f),true,NAME_None)->AddInstance(FTransform(FQuat::Identity,FVector(7,0,63),FVector(.05))*At*Site.Frame);
            return;
        }
        const FPoint P=BoxAt(Kind);
        const auto Glow=[&](const TCHAR* Key,const FLinearColor& Tone,double X,double Y,double Z,double Size)
        {
            Site.Bright(Key,Tone,true,NAME_None)->AddInstance(FTransform(FQuat::Identity,FVector(X,Y,Z)*100,FVector(Size))*Site.Frame);
        };
        Site.Box(Iron,P.X,P.Y,P.Z,.5,.18,.62,Paint,90);
        Site.Box(Ink,P.X,P.Y+.095,P.Z+.06,.42,.02,.5,Paint,60);
        Site.Box(Zinc,P.X-.17,P.Y+.115,P.Z+.24,.025,.03,.12,Paint,45);
        // Cable down to the ground.
        Site.Box(Ink,P.X,P.Y-.04,0,.04,.04,P.Z,Paint,45);
        for (int32 I=0;I<3;++I)
        {
            if (Box.Firewalls) Glow(TEXT("green"),FLinearColor(.2f,4.f,.6f),P.X+.02+.06*I,P.Y+.11,P.Z+.48,.035);
            else Site.Box(Zinc,P.X+.02+.06*I,P.Y+.11,P.Z+.46,.03,.012,.03,Paint,30);
        }
        if (!Box.bAlarm) return;
        Site.Box(Salt,P.X+.12,P.Y,P.Z+.62,.16,.12,.05,Paint,90);
        Glow(TEXT("red"),FLinearColor(5.f,.15f,.1f),P.X+.12,P.Y,P.Z+.71,.09);
    }

    // Security devices, only to look at. Metres of the plot. Dark ones have no lamps.
    void Devices(FSite& Site,int32 Kind,const PryorsCity::FSecurity& Set,bool bLit=true,uint32 Broken=0,uint32 WatchBroken=0)
    {
        using namespace PryorsHomeSecurity;
        constexpr double Far=45;
        const double Gate=Home[Kind].Deep/2;
        const auto Glow=[&](const TCHAR* Key,const FLinearColor& Tone,double X,double Y,double Z,double Size=.03)
        {
            if (bLit) Site.Bright(Key,Tone,true,NAME_None)->AddInstance(FTransform(FQuat::Identity,FVector(X,Y,Z)*100,FVector(Size))*Site.Frame);
        };
        const auto Red=[&](double X,double Y,double Z) { Glow(TEXT("red"),FLinearColor(5.f,.15f,.1f),X,Y,Z); };
        const auto Green=[&](double X,double Y,double Z) { Glow(TEXT("green"),FLinearColor(.2f,4.f,.6f),X,Y,Z); };
        // A piece of a device: along its wall, out of it, and its base. Then the size in the same order.
        const auto Bit=[&](const FPoint& P,const FFinish& Finish,double Along,double Out,double Z,double Wide,double Deep,double High,double Reach)
        {
            if (P.bAlongX) Site.Box(Finish,P.X+P.Way*Out,P.Y+Along,P.Z+Z,Deep,Wide,High,Paint,Reach);
            else Site.Box(Finish,P.X+Along,P.Y+P.Way*Out,P.Z+Z,Wide,Deep,High,Paint,Reach);
        };
        const auto On=[](const FPoint& P,double Along,double Out,double Z)
        {
            return P.bAlongX ? FVector(P.X+P.Way*Out,P.Y+Along,P.Z+Z) : FVector(P.X+Along,P.Y+P.Way*Out,P.Z+Z);
        };
        // Under a ceiling, or on a wall behind it.
        const auto Sense=[&](const FPoint& P)
        {
            Bit(P,Salt,0,0,0,.18,.1,.14,Far);
            Bit(P,Ink,0,.052,.02,.13,.02,.1,Far);
            const FVector Lamp=On(P,0,.064,.07);
            Glow(TEXT("red"),FLinearColor(5.f,.15f,.1f),Lamp.X,Lamp.Y,Lamp.Z,.045);
        };
        // Eye on an arm. Way is where it looks, along one axis.
        const auto Lens=[&](bool bDead,double X,double Y,double Z,double WayX,double WayY)
        {
            // Shot down: a dark shell, without lens or light.
            static const bool bHasCamera=FPackageName::DoesPackageExist(TEXT("/Game/Pryors/Environments/Interiors/SM_Camera"));
            if (bHasCamera)
            {
                if (Site.bVeil) return;
                const FString Key=bDead ? TEXT("camera_dead") : TEXT("camera_live");
                const bool bNew=!Site.Batches.Contains(Key);
                auto* Parts=Site.Batch(Key,TEXT("/Game/Pryors/Environments/Interiors/SM_Camera.SM_Camera"));
                if (bNew)
                {
                    if (bDead) Parts->SetMaterial(0,Site.Material(Ink));
                    Parts->SetCollisionProfileName(TEXT("NoCollision"));
                    Parts->SetCastShadow(false);
                    Parts->SetCullDistances(int32(Far*2*85),int32(Far*2*100));
                    Parts->RegisterComponent();
                }
                const double Yaw=FMath::RadiansToDegrees(FMath::Atan2(WayY,WayX));
                Parts->AddInstance(FTransform(FRotator(0,Yaw,0),FVector(X+WayX*.185,Y+WayY*.185,Z-.03)*100)*Site.Frame);
                if (!bDead) Red(X+WayX*.36+(WayX ? 0 : .045),Y+WayY*.36+(WayX ? .045 : 0),Z+.125);
                return;
            }
            const double Wide=WayX ? .34 : .15, Deep=WayX ? .15 : .34;
            Site.Box(bDead ? Ink : Salt,X+WayX*.17,Y+WayY*.17,Z,Wide,Deep,.14,Paint,Far*2);
            if (bDead) return;
            Site.Box(Ink,X+WayX*.345,Y+WayY*.345,Z+.025,WayX ? .02 : .09,WayX ? .09 : .02,.09,Paint,Far*2);
            Red(X+WayX*.35+(WayX ? 0 : .055),Y+WayY*.35+(WayX ? .055 : 0),Z+.115);
        };
        const auto Eye=[&](int32 I,double X,double Y,double Z,double WayX,double WayY) { Lens((Broken>>I&1)!=0,X,Y,Z,WayX,WayY); };
        // Basic cameras, which come with the house.
        FWatch Basic[MostWatches];
        const int32 Watching=Watches(Kind,Basic);
        for (int32 I=0;I<Watching;++I)
        {
            const FPoint& P=Basic[I].At;
            if (Basic[I].Over==EWatch::Power && Home[Kind].Data)
                Site.Box(Dusk,P.X,P.Y,P.Z-.13,.15,.07,.19,Paint,Far*2);
            Lens((WatchBroken>>I&1)!=0,P.X,P.Y,P.Z,P.bAlongX ? P.Way : 0,P.bAlongX ? 0 : P.Way);
            if (Basic[I].Over==EWatch::Gate || Basic[I].Over==EWatch::Container) Site.Box(Iron,P.X,P.Y,0,.07,.07,P.Z+.14,Paint,Far*2);
        }
        // The same box for the real terminal and the fake one: only the cables tell them apart.
        const auto Terminal=[&](const FPoint& P,bool bCables,int32 Lamps)
        {
            FEquipmentSkin Skin(Site);
            const auto Panel=[&](const FFinish& Finish,double Along,double Out,double Z,double Wide,double Deep,double High,double Reach)
            {
                const FVector Base=On(P,Along,Out,Z);
                Skin.Box(Finish,Base.X,Base.Y,Base.Z,P.bAlongX ? Deep : Wide,P.bAlongX ? Wide : Deep,High,Paint,Reach);
            };
            Panel(Dusk,0,0,.14,.46,.14,.46,Far);
            // Bridge the actual cladding setback without moving the raid target.
            double Gap=.11;
            for (const auto& W : Home[Kind].Walls)
            {
                const double Along=P.bAlongX ? P.Y : P.X;
                if (Along<(P.bAlongX ? W.Y0 : W.X0) || Along>(P.bAlongX ? W.Y1 : W.X1)) continue;
                const double Face=P.bAlongX ? (P.Way>0 ? W.X1 : W.X0) : (P.Way>0 ? W.Y1 : W.Y0);
                const double Depth=((P.bAlongX ? P.X : P.Y)-Face)*P.Way;
                if (Depth>.11 && Depth<.65) { Gap=Depth+.015; break; }
            }
            Panel(Iron,0,-(Gap+.06)/2,.18,.36,Gap-.06,.38,Far);
            {
                Panel(Coal,0,.071,.155,.435,.008,.43,Far);
                Panel(Iron,0,.076,.163,.42,.008,.414,Far);
                Panel(Coal,0,.082,.304,.334,.012,.212,Far);
                for (double Side : {-.19,.19}) for (double Z : {.18,.55})
                    Skin.Bolt(On(P,Side,.080,Z+.007),P.bAlongX ? FVector(P.Way,0,0) : FVector(0,P.Way,0));
                for (int I=0;I<5;++I) Panel(Ink,.065+.023*I,.082,.203,.01,.006,.062,25);
                if (bCables)
                {
                    for (double Off : {-.12,-.04,.1}) Panel(Zinc,Off,0,.105,.044,.044,.04,25);
                    // The rear unit is freestanding, with its conduit entering the ground.
                    if (P.Z==0)
                    {
                        Panel(Coal,0,0,0,.39,.115,.035,Far);
                        for (double Side : {-.17,.17}) Panel(Iron,Side,-.04,.035,.038,.045,.112,Far);
                    }
                }
            }
            // Recessed display, rolled drip edge, vent lips and cable glands.
            Panel(Ink,0,.089,.32,.3,.006,.18,Far);
            Panel(Dusk,0,.082,.588,.468,.04,.012,Far);
            for (int32 I=0;I<5;++I) Panel(Zinc,.065+.023*I,.085,.265,.014,.009,.004,25);
            if (bCables) for (double Off : {-.12,-.04,.1})
                Panel(Coal,Off,0,.094,.035,.035,.012,25);
            for (int32 I=0;I<Lamps;++I) { const FVector Lamp=On(P,-.12+.08*I,.075,.23); Green(Lamp.X,Lamp.Y,Lamp.Z); }
            if (bCables) for (double Off : {-.12,-.04,.1}) Panel(Ink,Off,0,0,.025,.025,.15,Far);
            Skin.FinishAssembly(Far);
        };

        // Gate: the plate on the right pier is always there. Keys and the reader of the remote go on it.
        if (At(Set,Keypad,0))
        {
            for (int32 I=0;I<12;++I) Site.Box(Salt,2.745+.055*(I%3),Gate+.19,1.13+.055*(I/3),.04,.015,.04,Paint,25);
            Green(2.8,Gate+.19,1.385);
        }
        if (At(Set,Remote,0))
        {
            Site.Box(Ink,3.03,Gate+.18,1.95,.1,.07,.16,Paint,Far);
            Site.Box(Ink,3.03,Gate+.18,2.11,.018,.018,.6,Paint,Far);
            Green(3.03,Gate+.22,2.05);
        }
        if (At(Set,Camera,0))
        {
            // Its foot stands on the low wall, between the bars.
            Site.Box(Iron,4.2,Gate-.15,1.2,.07,.07,WallHigh-1.2+.75,Paint,Far*2);
            Eye(0,4.2,Gate-.15,WallHigh+.72,0,1);
        }
        // Inside the wall, over the front door, beside the container and in the middle of the plantation.
        for (int32 I=0;I<4;++I) if (At(Set,Sensor,I)) Sense(SensorAt(Kind,I));
        if (At(Set,Sensor,2)) { const FPoint P=SensorAt(Kind,2); Site.Box(Iron,P.X,P.Y-.08,0,.07,.07,P.Z+.14,Paint,Far*2); }
        if (At(Set,Camera,1)) { const FPoint P=CameraAt(Kind,1); Eye(1,P.X,P.Y,P.Z,0,1); }
        // It sees the way of the hatch, never the ladder behind it.
        if (At(Set,Camera,2)) { const FPoint P=CameraAt(Kind,2); Eye(2,P.X,P.Y,P.Z,-1,0); }

        // The central unit is always in the house, with the battery beside it. Separate networks show three lamps.
        const FPoint Nook=UnitAt(Kind,Set.Unit<UnitSpots(Kind+1) ? Set.Unit : 0);
        Terminal(Nook,true,At(Set,Split,0) ? 3 : 1);
        if (At(Set,Battery,0))
        {
            if (Nook.Z==0) Bit(Nook,Dusk,-.48,0,0,.34,.15,.025,Far);
            Bit(Nook,Ink,-.48,0,.02,.36,.16,.3,Far);
            Bit(Nook,Zinc,-.48,0,.32,.3,.1,.03,Far);
            const FVector Lamp=On(Nook,-.48,.085,.2);
            Green(Lamp.X,Lamp.Y,Lamp.Z);
        }
        for (int32 I=0;I<3;++I) if (At(Set,Decoy,I)) Terminal(DecoyAt(Kind,I),false,1);
    }
}

namespace PryorsNeighbourhoodPlan::Built
{
    AActor* Stage(UWorld& World,const TCHAR* Tag)
    {
        auto* Actor=World.SpawnActor<AActor>();
        if (!Actor) return nullptr;
        Actor->Tags.Add(FName(Tag));
        auto* Root=NewObject<USceneComponent>(Actor);
        Actor->SetRootComponent(Root);
        Root->SetMobility(EComponentMobility::Static);
        Root->RegisterComponent();
        return Actor;
    }
    void Clear(UWorld& World,const FName& Tag)
    {
        for (TActorIterator<AActor> It(&World);It;++It) if (It->ActorHasTag(Tag)) It->Destroy();
    }
    // Lamps of the street and of the houses, by night or by day.
    void Dress(AActor& Actor,bool bNight)
    {
        if (bNight) Actor.Tags.AddUnique(TEXT("Night")); else Actor.Tags.Remove(TEXT("Night"));
        Actor.ForEachComponent<USceneComponent>(false,[bNight](USceneComponent* Part)
        {
            if (Part->ComponentHasTag(StreetLamp)) Part->SetVisibility(bNight);
            if (Part->ComponentHasTag(InsideLamp)) if (auto* Lamp=Cast<UPointLightComponent>(Part)) Lamp->SetIntensity(bNight ? InsideNight : InsideDay);
        });
    }
    TWeakObjectPtr<AActor> RaidGate;
    // The leaf and the lights of the gate of a raided plot, which change without drawing the rest again.
    void RaisedGate(UWorld& World,int32 Plot)
    {
        Clear(World,TEXT("RaidGate"));
        if (!HasGate()) return;
        auto* Actor=Stage(World,TEXT("RaidGate"));
        if (!Actor) return;
        FSite Site{*Actor};
        Site.Go(PlotAt(Plot),PlotHigh[Plot]);
        const double Deep=Home[Drawn[Plot]].Deep;
        GatePart(*Actor,TEXT("PlotGate_Leaf"),GateAt(Deep)*Site.Frame,true);
        if (auto* Lights=GatePart(*Actor,TEXT("PlotGateBox_Lights"),GateBoxAt(Deep)*Site.Frame,false)) if (auto* Look=Lights->CreateDynamicMaterialInstance(0)) SetLamps(*Look,LampShut,0);
        RaidGate=Actor;
    }
    FNearGrass NearGrass;
    bool IsResidentPlot(int32 Plot) { return Plot==(Living==Owner ? Plots : Own); }

    int32 PlotKind(int32 Plot)
    {
        if (IsResidentPlot(Plot)) return Living;
        return Plot==Plots ? int32(Owner) : int32(Drawn[Plot]);
    }

    // Use the actual house on this plot, including the fourth and brick variants.
    void FurnishPlot(UWorld& World,int32 Plot)
    {
        if (PryorsNeighbourhood::Vacant(Plot)) return;
        const bool Resident=IsResidentPlot(Plot);
        const int32 Kind=PlotKind(Plot);
        const auto* Data=Home[Kind].Data;
        if (!Data) return;
        const int32 Choice=Data==&FourthData ? FourthChoice : Data==&BrickData ? BrickChoice : Kind;
        const FTransform Frame=PryorsNeighbourhood::PlotFrame(Plot);
        PryorsHomeKitchen::InstallPlot(&World,Plot,Choice,Frame,Resident);
        PryorsHomeSecrets::InstallPlot(&World,Plot,Choice,Frame,Resident);
    }

    bool OnTrial(int32 Plot)
    {
        for (const auto& Each : PryorsRaidRules::Trials) if (PryorsNeighbourhood::TrialIndex(Each.Plot)==Plot) return true;
        return false;
    }
    FString PlotTag(int32 Plot) { return FString::Printf(TEXT("TrialPlot%d"),Plot); }
    // The test plots stand apart from the street, so one can be opened without drawing the rest again.
    void TrialPlot(UWorld& World,int32 Plot,bool bRaided)
    {
        Clear(World,FName(*PlotTag(Plot)));
        auto* Actor=Stage(World,TEXT("Neighbourhood"));
        if (!Actor) return;
        Actor->Tags.Add(FName(*PlotTag(Plot)));
        FSite Site{*Actor};
        House(Site,PlotKind(Plot),Plot,bRaided,bRaided);
        PryorsSceneryDetail::Register(*Actor);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_NEIGHBOURHOOD trial=%d raided=%d pieces=%d"),Plot,bRaided,Site.Pieces);
    }
}

// Only for tests: a home chosen in the admin menu.
static constexpr const TCHAR* HomeKey=TEXT("Home");
// The preview of the editor asks for a home without saving it.
static int32 Asked=INDEX_NONE;

int32 PryorsNeighbourhood::ResidenceChoice()
{
#if WITH_EDITOR
    static const bool bBenchTest=FParse::Param(FCommandLine::Get(),TEXT("KoukiBenchTest"));
    if (bBenchTest) return PryorsNeighbourhoodPlan::Phase3;
#endif
    int32 Kind=FMath::Max(0,Asked);
    if (Asked==INDEX_NONE && PryorsSettings::UsesFile() && !GConfig->GetInt(PryorsSettings::Section,HomeKey,Kind,GGameUserSettingsIni))
    {
        PryorsCity::FBase Base;
        Kind=Base.Load() ? Base.HouseChoice() : 0;
    }
    return FMath::Clamp(Kind,0,PryorsNeighbourhoodPlan::BrickChoice);
}

int32 PryorsNeighbourhood::Chosen()
{
    return PryorsNeighbourhoodPlan::Tier(ResidenceChoice());
}

bool PryorsNeighbourhood::OwnsStreet()
{
    return PryorsNeighbourhoodPlan::Built::bStreetOwner;
}

void PryorsNeighbourhood::Choose(int32 Kind)
{
    if (!PryorsSettings::UsesFile()) return;
    GConfig->SetInt(PryorsSettings::Section,HomeKey,FMath::Clamp(Kind,0,PryorsNeighbourhoodPlan::BrickChoice),GGameUserSettingsIni);
    PryorsSettings::Commit();
}

void PryorsNeighbourhood::Forget()
{
    if (!PryorsSettings::UsesFile()) return;
    GConfig->RemoveKey(PryorsSettings::Section,HomeKey,GGameUserSettingsIni);
    PryorsSettings::Commit();
}

bool PryorsNeighbourhood::Owned()
{
    // Asked every frame beside the gate, so the file is read again only now and then.
    static double ReadAt=-1;
    static bool bOwned=false;
    if (const double Now=FPlatformTime::Seconds(); ReadAt<0 || Now-ReadAt>1)
    {
        ReadAt=Now;
        PryorsCity::FBase Base;
        bOwned=Base.Load() && Base.House>0;
    }
    return bOwned;
}

int32 PryorsNeighbourhood::ResidentIndex()
{
    using namespace PryorsNeighbourhoodPlan;
    return Built::Living==Owner ? Plots : Built::Own;
}

int32 PryorsNeighbourhood::TrialIndex(int32 Index)
{
    using namespace PryorsNeighbourhoodPlan;
    if (Index<0 || Index>=Plots || Index!=Built::Own) return Index;
    // Match the original site, even when the resident has upgraded to another tier.
    for (int32 Other=0;Other<Plots;++Other)
        if (Other!=Index && Drawn[Other]==Drawn[Index]) return Other;
    return INDEX_NONE;
}

bool PryorsNeighbourhood::Vacant(int32 Index)
{
    using namespace PryorsNeighbourhoodPlan::Built;
#if WITH_EDITOR
    // Compare the former street population with identical geometry, lighting and executable.
    static const bool Baseline=FParse::Param(FCommandLine::Get(),TEXT("HomeKitTest")) &&
        FParse::Param(FCommandLine::Get(),TEXT("LeaseBaseline"));
    if (Baseline && Index!=0 && Index!=4) return false;
#endif
    return bRentalStreet && (!bShowHome || !IsResidentPlot(Index)) && Index!=PracticePlot && Index>=0 && Index<=PryorsNeighbourhoodPlan::Plots;
}

bool PryorsNeighbourhood::RentalAvailable(int32 Number)
{
    return PryorsNeighbourhoodPlan::Built::bLetting && Vacant(Number-1);
}

void PryorsNeighbourhood::HideBoardText(UWorld& World,bool bHidden)
{
    for (TActorIterator<AActor> It(&World);It;++It)
        if (It->ActorHasTag(TEXT("Neighbourhood")))
            It->ForEachComponent<UTextRenderComponent>(false,[bHidden](UTextRenderComponent* Text)
            {
                if (Text->ComponentHasTag(TEXT("PlotBoardText"))) Text->SetHiddenInGame(bHidden);
            });
}

FTransform PryorsNeighbourhood::RentalSign(int32 Number)
{
    using namespace PryorsNeighbourhoodPlan;
    if (Number<1 || Number>Plots+1) return FTransform::Identity;
    const int32 Index=Number-1;
    return FTransform(FVector(Built::BoardX,(Index==Plots ? OwnerDeep : Depths[Index])/2+Built::BoardOut+.02,Built::BoardHigh)*100)*PlotFrame(Index);
}

// Chaos keys complex collision by the provider's mesh ID. Each home changes
// the coordinate frame, and the cutouts also depend on the occupied plots.
void UPryorsMeadowComponent::GetMeshId(FString& OutMeshId)
{
    const auto* Mesh=GetMesh();
    if (!Mesh) { OutMeshId.Reset(); return; }
    FBlake3 Hash;
    const int32 Count=Mesh->VertexCount();
    Hash.Update(&Count,sizeof(Count));
    for (int32 Id : Mesh->VertexIndicesItr())
    {
        const auto Point=Mesh->GetVertex(Id);
        Hash.Update(&Point,sizeof(Point));
    }
    for (int32 Id : Mesh->TriangleIndicesItr())
    {
        const auto Face=Mesh->GetTriangle(Id);
        Hash.Update(&Face,sizeof(Face));
    }
    OutMeshId=TEXT("PryorsMeadow_")+LexToString(Hash.Finalize());
}

#include "PryorsHomeKeyRack.inl"

void PryorsNeighbourhood::FurnishStreet(UWorld& World)
{
    using namespace PryorsNeighbourhoodPlan;
    for (int32 Plot=0;Plot<=Plots;++Plot) Built::FurnishPlot(World,Plot);
}

void PryorsNeighbourhood::Build(UWorld& World)
{
    const int32 Choice=ResidenceChoice();
    PryorsNeighbourhoodPlan::Built::Living=PryorsNeighbourhoodPlan::Tier(Choice);
    using namespace PryorsNeighbourhoodPlan;
    using namespace PryorsNeighbourhoodPlan::Built;
    PryorsCity::FBase Account;
    const bool bPrivate=World.GetNetMode()==NM_Standalone && !PryorsOnline::On() && Account.Load();
    Own=bPrivate && Account.RentalPlot ? Account.RentalPlot-1 : 0;
    int32 Override=INDEX_NONE;
    const bool bAdmin=PryorsSettings::UsesFile() && GConfig->GetInt(PryorsSettings::Section,HomeKey,Override,GGameUserSettingsIni);
    bRentalStreet=bPrivate && Asked==INDEX_NONE;
    bStreetOwner=bRentalStreet && Account.House==4;
    bLetting=bRentalStreet && !Account.House;
    bShowHome=Account.House || bAdmin || Choice!=Phase1;
    PracticePlot=INDEX_NONE;
    ReadHomes(Choice);
    auto* Actor=Stage(World,TEXT("Neighbourhood"));
    if (!Actor) return;
    FSite Site{*Actor};
    const int32 Hills=Meadows(Site);
    Carriageway(Site);
    Circle(Site);
    Edge(Site);
    Sow(Site);
    // Tells the near grass where to grow.
    Actor->Tags.Add(TEXT("Street"));
    const bool bOwner=Living==Owner;
    for (int32 I=0;I<Plots;++I)
    {
        const bool bOwn=IsResidentPlot(I);
        if (!bOwn && OnTrial(I)) TrialPlot(World,I,false);
        else House(Site,PlotKind(I),I,bOwn);
    }
    House(Site,Owner,Plots,bOwner);
    if (bRentalStreet && Account.House)
    {
        Site.Frame=KeyRack();
        MountRails(Site);
        ShowKeys(World,Account);
    }
    PryorsSceneryDetail::Register(*Actor);
    ShowName(World);
    ShowDevices(World);
    ShowDoors(World,FPryorsHomeDoors::Saved());
    UE_LOG(LogTemp,Display,TEXT("PRYORS_NEIGHBOURHOOD home=%d pieces=%d batches=%d ground=%d"),Living,Site.Pieces,Site.Batches.Num(),Hills);
}

namespace PryorsNeighbourhoodPlan::Built
{
    const FName DoorsTag(TEXT("HomeDoors"));
    FName Hinge(int32 Door) { return FName(*FString::Printf(TEXT("Door%d"),Door)); }
}

void PryorsNeighbourhood::ShowDoors(UWorld& World,uint32 Open)
{
    using namespace PryorsNeighbourhoodPlan;
    using namespace PryorsNeighbourhoodPlan::Built;
    Clear(World,DoorsTag);
    if (Vacant(ResidentIndex())) return;
    auto* Actor=Stage(World,TEXT("HomeDoors"));
    if (!Actor) return;
    FSite Site{*Actor};
    const FStyle Look=Style(Living,Own);
    auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    UStaticMesh* ExteriorModel=HasOutside(Living) ? LoadObject<UStaticMesh>(nullptr,*LeafPath(Living)) : nullptr;
    UMaterialInterface* LeafPaint=ExteriorModel ? FSite::PaintOf(*ExteriorModel,TrimPaint(Living),*Actor) : nullptr;
    FDoorway List[MostDoors];
    const int32 ExteriorCount=Doorways(Living,List);
    const int32 Total=ResidentDoors(Living,List);
    for (int32 I=0;I<Total;++I)
    {
        const auto& D=List[I];
        const bool bInterior=I>=ExteriorCount;
        UStaticMesh* Model=bInterior ? LoadObject<UStaticMesh>(nullptr,*HousePath(FirstData,"DoorInner")) : ExteriorModel;
        // The hinge can move to the other jamb to clear the furniture.
        const double Swing=D.bFarHinge ? -1. : 1.;
        // A garage door has it on the midline of its wall, in the middle.
        const FVector At=(D.bGate ? FVector(D.X,D.Y,0) : D.bAlongX ? FVector(D.X-Swing*D.Wide/2,D.Y-D.Out*.02,0) : FVector(D.X-D.Out*.02,D.Y-Swing*D.Wide/2,0))*100;
        auto* Pin=NewObject<USceneComponent>(Actor,Hinge(I));
        Pin->SetMobility(EComponentMobility::Movable);
        Pin->SetupAttachment(Actor->GetRootComponent());
        // Its X runs along the leaf, and its Y out of the house or into it.
        Pin->SetRelativeLocation(At);
        if (D.bGate) Pin->SetRelativeRotation(GarageFacing(D.bAlongX,D.Out));
        Pin->RegisterComponent();
        // Along the leaf, out of the house, base height; then the size in the same order. Metres.
        const auto Part=[&](const FFinish& Finish,double Along,double Out,double Z,double Wide,double Deep,double High,bool bLeaf)
        {
            auto* Piece=NewObject<UStaticMeshComponent>(Actor);
            Piece->SetMobility(EComponentMobility::Movable);
            Piece->SetupAttachment(Pin);
            Piece->SetStaticMesh(Cube);
            Piece->SetMaterial(0,Site.Material(Finish));
            const FVector Where(Along,Out*D.Out*Swing,Z+High/2), Size(Wide,Deep,High);
            Piece->SetRelativeLocation((D.bAlongX ? Where : FVector(Where.Y,Where.X,Where.Z))*100);
            Piece->SetRelativeScale3D(D.bAlongX ? Size : FVector(Size.Y,Size.X,Size.Z));
            Piece->SetCollisionProfileName(bLeaf ? TEXT("BlockAllDynamic") : TEXT("NoCollision"));
            Piece->SetCastShadow(bLeaf && !Model);
            Piece->SetVisibility(!Model);
            Piece->SetGenerateOverlapEvents(false);
            Piece->SetCanEverAffectNavigation(false);
            if (!bLeaf) Piece->SetCullDistance(3000);

            Piece->RegisterComponent();
        };
        if (D.bGate)
        {
            const auto* Data=Home[Living].Data;
            if (Data) GarageSeal(Site,D.bAlongX,D.X,D.Y,D.Out,D.Wide);
            const bool bHas=Data && HasHouse(*Data);
            const auto Add=[&](const FString& Path,FName Name)
            {
                auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
                if (!Mesh) return false;
                auto* Piece=NewObject<UPryorsSceneryMesh>(Actor,Name);
                Piece->SetMobility(EComponentMobility::Movable);
                Piece->SetupAttachment(Pin);
                Piece->SetStaticMesh(Mesh);
                Piece->SetCollisionProfileName(TEXT("NoCollision"));
                Piece->SetGenerateOverlapEvents(false);
                Piece->SetCanEverAffectNavigation(false);
                Piece->RegisterComponent();
                return true;
            };
            // Show the simple panels only if the detailed model is unavailable.
            bool bDrawn=bHas;
            for (int32 K=0;K<4 && bDrawn;++K) bDrawn=Add(GateSectionPath(*Data,K),FName(*FString::Printf(TEXT("Section%d_%d"),I,K)));
            if (bHas) Add(HousePath(RanchData,"Gate_Rails"),NAME_None);
            // Keep each blocker on its own rail segment, including the overhead return.
            for (int32 K=0;K<4;++K)
            {
                auto* Block=NewObject<UStaticMeshComponent>(Actor,FName(*FString::Printf(TEXT("GateBlock%d_%d"),I,K)));
                Block->SetMobility(EComponentMobility::Movable);
                Block->SetupAttachment(Pin);
                Block->SetStaticMesh(Cube);
                Block->SetMaterial(0,Site.Material(Zinc));
                Block->SetCollisionProfileName(TEXT("BlockAllDynamic"));
                Block->SetVisibility(!bDrawn);
                Block->SetCastShadow(false);
                Block->SetGenerateOverlapEvents(false);
                Block->SetCanEverAffectNavigation(false);
                Block->RegisterComponent();
            }
            TurnDoor(World,I,Open>>I&1,!(Open>>I&1));
            continue;
        }
        Part(Look.Wood,D.Wide/2,.04,0,D.Wide,.08,2.4,true);
        if (Model)
        {
            if (!bInterior) DoorStop(Site,D.bAlongX,D.bAlongX ? D.X : D.Y,(D.bAlongX ? D.Y : D.X)+D.Out*.1,D.Out,D.Wide,2.4);
            auto* Panel=NewObject<UPryorsSceneryMesh>(Actor);
            Panel->SetMobility(EComponentMobility::Movable);
            Panel->SetupAttachment(Pin);
            Panel->SetStaticMesh(Model);
            if (!bInterior && LeafPaint) Panel->SetMaterial(0,LeafPaint);
            if (bInterior) Panel->SetRelativeLocation(FVector(2,0,2.5));
            else Panel->SetRelativeTransform(Home[Living].Data==&FirstData ? FTransform(FRotator(0,180,0),FVector::ZeroVector) : LeafIn(D.bAlongX,D.Out*Swing,D.Wide));
            Panel->SetCollisionProfileName(TEXT("NoCollision"));
            Panel->SetGenerateOverlapEvents(false);
            Panel->SetCanEverAffectNavigation(false);
            Panel->RegisterComponent();
        }
        else for (double Side : {-.02,.1}) Part(Zinc,D.Wide*.86,Side,1,.05,.05,.18,false);
        TurnDoor(World,I,Open>>I&1,!(Open>>I&1));
    }
}

void PryorsNeighbourhood::TurnDoor(UWorld& World,int32 Door,double Share,bool /*bSolid*/)
{
    using namespace PryorsNeighbourhoodPlan;
    using namespace PryorsNeighbourhoodPlan::Built;
    FDoorway List[MostDoors];
    if (Door<0 || Door>=ResidentDoors(Living,List)) return;
    for (TActorIterator<AActor> It(&World);It;++It)
    {
        if (!It->ActorHasTag(DoorsTag) || It->IsActorBeingDestroyed()) continue;
        auto* Pin=FindObjectFast<USceneComponent>(*It,Hinge(Door));
        if (!Pin) continue;
        // Into the room: from +X towards -Out in Y, or from +Y towards -Out in X.
        const auto& D=List[Door];
        if (D.bGate)
        {
            for (int32 K=0;K<4;++K)
            {
                const FTransform Pose=PryorsNeighbourhoodPlan::Built::GateSection(K,Share);
                if (auto* Section=FindObjectFast<USceneComponent>(*It,FName(*FString::Printf(TEXT("Section%d_%d"),Door,K))))
                    Section->SetRelativeTransform(Pose);
                if (auto* Block=FindObjectFast<UStaticMeshComponent>(*It,FName(*FString::Printf(TEXT("GateBlock%d_%d"),Door,K))))
                    Block->SetRelativeTransform(FTransform(FQuat::Identity,FVector(0,0,32.5),FVector(D.Wide,.08,.65))*Pose);
            }
        }
        else Pin->SetRelativeRotation(FRotator(0,(D.bFarHinge ? 180. : 0.)+Share*(D.bFarHinge ? -92. : 92.)*(D.bAlongX ? -D.Out : D.Out),0));
    }
}

void PryorsNeighbourhood::ShowDevices(UWorld& World)
{
    using namespace PryorsNeighbourhoodPlan::Built;
    static const FName Tag(TEXT("HomeDevices"));
    Clear(World,Tag);
    PryorsCity::FSecurity Set;
    PryorsCity::FGateBox Box;
    if (Asked!=INDEX_NONE)
    {
        // The photographs show one of everything.
        for (int32 K=0;K<PryorsHomeSecurity::Count;++K) Set.Places[K]=uint8((1<<PryorsHomeSecurity::Rules[K].Places)-1);
        Box={18,true};
    }
    else
    {
        PryorsCity::FBase Base;
        if (!Base.Load() || !Base.House) return;
        Set=Base.Security;
        Box=Base.Box;
    }
    auto* Actor=Stage(World,TEXT("HomeDevices"));
    if (!Actor) return;
    FSite Site{*Actor};
    Site.Go(MyPlot(),MyHigh());
    Devices(Site,Living,Set);
    GateBox(Site,Living,Box,Box.bAlarm);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_NEIGHBOURHOOD devices=%d pieces=%d"),PryorsHomeSecurity::Used(Set),Site.Pieces);
}

FTransform PryorsNeighbourhood::PlotFrame(int32 Plot)
{
    using namespace PryorsNeighbourhoodPlan;
    const FSpot S=Seen(Built::MyPlot(),Plot==Plots ? OwnerAt() : PlotAt(Plot));
    const double High=Plot==Plots ? EndHigh() : PlotHigh[Plot];
    return FTransform(FQuat(FVector::ZAxisVector,S.A),FVector(S.X,S.Y,High-Built::MyHigh())*100);
}

FTransform PryorsNeighbourhood::GateDevice(int32 Kind)
{
    using namespace PryorsNeighbourhoodPlan;
    return Built::GateBoxAt(Home[Kind].Deep);
}

void PryorsNeighbourhood::ShowRaid(UWorld& World,int32 Plot,bool bRaided)
{
    using namespace PryorsNeighbourhoodPlan::Built;
    const bool bNight=IsNight(World);
    Clear(World,TEXT("RaidWork"));
    Clear(World,TEXT("RaidCar"));
    PryorsHomeSecrets::RemovePlot(Plot);
    PryorsHomeKitchen::RemovePlot(Plot);
    PracticePlot=bRaided ? Plot : INDEX_NONE;
    TrialPlot(World,Plot,bRaided);
    FurnishPlot(World,Plot);
    if (bRaided) RaisedGate(World,Plot); else Clear(World,TEXT("RaidGate"));
    if (!bNight) return;
    for (TActorIterator<AActor> It(&World);It;++It) if (It->ActorHasTag(FName(*PlotTag(Plot)))) Dress(**It,true);
}

void PryorsNeighbourhood::ShowRaidWork(UWorld& World,const PryorsRaidRules::FRaid& Raid)
{
    using namespace PryorsNeighbourhoodPlan;
    using namespace PryorsNeighbourhoodPlan::Built;
    Clear(World,TEXT("RaidWork"));
    auto* Actor=Stage(World,TEXT("RaidWork"));
    if (!Actor) return;
    FSite Site{*Actor};
    const FHome& H=Home[Raid.Kind];
    const FStyle Look=Style(Raid.Kind,Raid.Plot);
    Site.Go(PlotAt(Raid.Plot),PlotHigh[Raid.Plot]);
    if (!HasGate()) GateLeaf(Site,H.Deep,Look,Raid.GateOpen());
    int32 Door=0;
    for (const auto& Each : H.Walls) if (Each.Out) Openings(Site,Raid.Kind,Each,Look,Leaves,Raid.Doors,Door);
    ContainerDoors(Site,H,Raid.bHatch);
    // Steel leaf over the second way into the basement. Open, it lies beside a dark hole.
    const FSpot& At=H.Grate;
    Site.Box(Ink,At.X,At.Y,.035,1.2,1.2,.02,Paint,80);
    Site.Box(Iron,At.X+(Raid.bGrate ? 1.3 : 0),At.Y,Raid.bGrate ? .04 : .06,1.2,1.2,.08,Paint,80);
    if (!Raid.bGrate) Site.Box(Zinc,At.X+.43,At.Y,.14,.12,.3,.05,Paint,30);
    Devices(Site,Raid.Kind,Raid.Set,Raid.Live(),Raid.Broken,Raid.WatchBroken);
    GateBox(Site,Raid.Kind,Raid.Box,Raid.bSiren,Raid.bRang);
    // Rack with three hooks. The copy hangs on the middle one until somebody takes it.
    const FPoint Rack=RackAt(Raid.Kind);
    Site.Box(Wood,Rack.X,Rack.Y-.02,Rack.Z+.08,.42,.04,.1,Paint,30);
    for (double Off : {-.13,0.,.13}) Site.Box(Zinc,Rack.X+Off,Rack.Y-.06,Rack.Z+.1,.02,.05,.02,Paint,30);
    if (!Raid.bKey)
    {
        Site.Box(Sand,Rack.X,Rack.Y-.07,Rack.Z+.04,.06,.012,.06,Paint,30);
        Site.Box(Sand,Rack.X,Rack.Y-.07,Rack.Z-.05,.018,.012,.09,Paint,30);
        // The tooth begins at the shaft edge, keeping both faces flush without overlap.
        Site.Box(Sand,Rack.X+.022,Rack.Y-.07,Rack.Z-.05,.026,.012,.014,Paint,30);
    }
    // Without power the rooms go dark too.
    for (TActorIterator<AActor> It(&World);It;++It)
    {
        if (!It->ActorHasTag(FName(*PlotTag(Raid.Plot)))) continue;
        It->ForEachComponent<UPointLightComponent>(false,[&](UPointLightComponent* Lamp)
        {
            if (Lamp->ComponentHasTag(InsideLamp)) Lamp->SetVisibility(!Raid.Dark());
        });
    }
    PryorsHomeRooms::SetLamps(World,FName(*PlotTag(Raid.Plot)),!Raid.Dark());
}

void PryorsNeighbourhood::TickGate(int32 Plot,EGateLamp Lamp,double Share,float Gone)
{
    using namespace PryorsNeighbourhoodPlan;
    using namespace PryorsNeighbourhoodPlan::Built;
    auto* Actor=RaidGate.Get();
    if (!Actor) return;
    if (auto* Moving=FindObjectFast<UStaticMeshComponent>(Actor,TEXT("PlotGate_Leaf")))
    {
        const double K=FMath::Clamp(Share,0.,1.);
        const FSpot S=Seen(MyPlot(),PlotAt(Plot));
        const FTransform Frame(FQuat(FVector::ZAxisVector,S.A),FVector(S.X,S.Y,PlotHigh[Plot]-MyHigh())*100);
        const FVector At=(FTransform(FVector(0,LeafWay*K*K*(3-2*K),0))*GateAt(Home[Drawn[Plot]].Deep)*Frame).GetLocation();
        if (!Moving->GetRelativeLocation().Equals(At,.01)) Moving->SetRelativeLocation(At);
    }
    auto* Lights=FindObjectFast<UStaticMeshComponent>(Actor,TEXT("PlotGateBox_Lights"));
    auto* Look=Lights ? Cast<UMaterialInstanceDynamic>(Lights->GetMaterial(0)) : nullptr;
    if (!Look) return;
    switch (Lamp)
    {
    case EGateLamp::Hacked: SetLamps(*Look,LampHacked,1); break;
    case EGateLamp::Blocked: SetLamps(*Look,LampBlocked,2,Gone); break;
    case EGateLamp::Open: SetLamps(*Look,LampOpen,3); break;
    case EGateLamp::Hit: SetLamps(*Look,LampHit,0); break;
    case EGateLamp::Miss: SetLamps(*Look,LampBlocked,0); break;
    default: SetLamps(*Look,LampShut,0); break;
    }
}

void PryorsNeighbourhood::TickGrass(UWorld& World,const FVector& Eye,bool bAll)
{
    PryorsNeighbourhoodPlan::Built::NearGrass.Tick(World,Eye,bAll);
}

AActor* PryorsNeighbourhood::StandCar(UWorld& World,const TCHAR* Tag,int32 Variant,int32 Skin)
{
    using namespace PryorsNeighbourhoodPlan::Built;
    Clear(World,Tag);
    auto* Actor=Stage(World,Tag);
    if (!Actor) return nullptr;
    const FVector Extent=APryorsCar::FleetExtent(Variant);
    auto& Root=*Actor->GetRootComponent();
    Root.SetMobility(EComponentMobility::Movable);
    TArray<TObjectPtr<UStaticMeshComponent>> Pieces;
    APryorsCar::Display(Variant,Root,Pieces,Skin);
    const double High=73+Extent.Z;
    auto* Hull=NewObject<UBoxComponent>(Actor);
    Hull->SetupAttachment(&Root);
    Hull->SetBoxExtent(FVector(Extent.X,Extent.Y,High/2));
    Hull->SetRelativeLocation(FVector(0,0,High/2));
    Hull->SetCollisionProfileName(TEXT("BlockAll"));
    Hull->SetCanEverAffectNavigation(false);
    Hull->RegisterComponent();
    return Actor;
}

bool PryorsNeighbourhood::ShowRaidCar(UWorld& World,const PryorsRaidRules::FRaid& Raid,FVector& Boot,bool bWait)
{
    using namespace PryorsNeighbourhoodPlan::Built;
    constexpr int32 Car=APryorsCar::DefaultCar;
    if (!bWait && !PryorsFleetMeshes::PrepareGarageCar(Car)) return false;
    Clear(World,TEXT("RaidCar"));
    const FTransform Plot=PlotFrame(Raid.Plot);
    const FVector Extent=APryorsCar::FleetExtent(Car);
    const double X=1.7, Y=PryorsNeighbourhoodPlan::Home[Raid.Kind].Deep/2+17;
    // The lane climbs, so each end stands on its own ground.
    const auto Ground=[&](double Along)
    {
        const FVector At=Plot.TransformPosition(FVector(X,Along,0)*100);
        FHitResult Hit;
        return World.LineTraceSingleByChannel(Hit,At+FVector(0,0,400),At-FVector(0,0,900),ECC_Visibility) ? Hit.ImpactPoint : At;
    };
    const FVector Rear=Ground(Y-1.3),Nose=Ground(Y+1.3);
    auto* Actor=StandCar(World,TEXT("RaidCar"),Car,APryorsCar::StarterSkin);
    if (!Actor) return false;
    Actor->SetActorTransform(FTransform((Nose-Rear).Rotation(),(Rear+Nose)/2));
    Boot=Plot.InverseTransformPosition(Actor->GetActorTransform().TransformPosition(FVector(-Extent.X,0,85)))/100;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_NEIGHBOURHOOD raidcar boot=%s"),*Boot.ToString());
    return true;
}

FTransform PryorsNeighbourhood::Sign()
{
    using namespace PryorsNeighbourhoodPlan;
    const FSpot S=Seen(Built::MyPlot(),{SignX,SignY,Pi});
    return FTransform(FRotator(0,FMath::RadiansToDegrees(S.A),0),FVector(S.X,S.Y,SignLow+SignHigh/2-Built::MyHigh())*100);
}

void PryorsNeighbourhood::ShowName(UWorld& World)
{
    UTextRenderComponent *Word=nullptr, *Name=nullptr;
    for (TActorIterator<AActor> It(&World);It && !Name;++It)
    {
        if (!It->ActorHasTag(TEXT("Neighbourhood"))) continue;
        Word=It->FindComponentByTag<UTextRenderComponent>(TEXT("StreetWord"));
        Name=It->FindComponentByTag<UTextRenderComponent>(TEXT("StreetName"));
    }
    if (!Word || !Name) return;
    const FTransform Plate=Sign();
    const FString Chosen=OwnsStreet() ? PryorsStreetName::Get() : FString();
    const auto Place=[&](UTextRenderComponent& Text,double Up,float Size)
    {
        Text.SetWorldTransform(FTransform(Plate.GetRotation(),Plate.GetLocation()+FVector(0,0,Up)));
        Text.SetWorldSize(Size);
        // Long names shrink to stay on the plate.
        const double Wide=Text.GetTextLocalSize().Y, Room=PryorsNeighbourhoodPlan::SignWide*90;
        if (Wide>Room) Text.SetWorldSize(float(Size*Room/Wide));
    };
    // Without a name the word stands alone, in the middle.
    PryorsText::Sign(*Word,TEXT("STREET"));
    Place(*Word,Chosen.IsEmpty() ? 0. : 44.,Chosen.IsEmpty() ? 80.f : 32.f);
    Name->ComponentTags.AddUnique(PryorsText::Written);
    Name->SetText(FText::FromString(Chosen));
    Name->SetVisibility(!Chosen.IsEmpty());
    if (!Chosen.IsEmpty()) Place(*Name,-18,80);
}

bool PryorsNeighbourhood::IsNight(const UWorld& World)
{
    for (TActorIterator<AActor> It(&World);It;++It)
        if (It->ActorHasTag(TEXT("Neighbourhood"))) return It->ActorHasTag(TEXT("Night"));
    return false;
}

void PryorsNeighbourhood::SetNight(UWorld& World,bool bNight)
{
    using namespace PryorsNeighbourhoodPlan::Built;
    if (IsNight(World)==bNight) return;
    // The lights of the map keep their day in their own tags, so the way back is exact.
    const auto Turn=[bNight](ULightComponentBase& Light,float Share,const FLinearColor& Colour)
    {
        const FString Mark=TEXT("Day=");
        if (bNight)
        {
            Light.ComponentTags.Add(FName(FString::Printf(TEXT("%s%.4f,%s"),*Mark,Light.Intensity,*Light.LightColor.ToHex())));
            if (auto* Sun=Cast<ULightComponent>(&Light)) { Sun->SetIntensity(Light.Intensity*Share); Sun->SetLightColor(Colour); }
            if (auto* Sky=Cast<USkyLightComponent>(&Light)) { Sky->SetIntensity(Light.Intensity*Share); Sky->SetLightColor(Colour); }
            return;
        }
        for (int32 I=Light.ComponentTags.Num()-1;I>=0;--I)
        {
            FString Value=Light.ComponentTags[I].ToString(),Power,Tone;
            if (!Value.RemoveFromStart(Mark) || !Value.Split(TEXT(","),&Power,&Tone)) continue;
            const FLinearColor Was(FColor::FromHex(Tone));
            if (auto* Sun=Cast<ULightComponent>(&Light)) { Sun->SetIntensity(FCString::Atof(*Power)); Sun->SetLightColor(Was); }
            if (auto* Sky=Cast<USkyLightComponent>(&Light)) { Sky->SetIntensity(FCString::Atof(*Power)); Sky->SetLightColor(Was); }
            Light.ComponentTags.RemoveAt(I);
        }
    };
    const FLinearColor Moon(.55f,.7f,1.f);
    USkyLightComponent* Sky=nullptr;
    for (TActorIterator<AActor> It(&World);It;++It)
    {
        if (It->ActorHasTag(TEXT("Neighbourhood")))
        {
            Dress(**It,bNight);
            continue;
        }
        It->ForEachComponent<ULightComponentBase>(false,[&](ULightComponentBase* Light)
        {
            // The sun becomes the moon and the sky goes dark with it.
            if (Light->IsA<UDirectionalLightComponent>()) Turn(*Light,MoonShare,Moon);
            if (auto* Found=Cast<USkyLightComponent>(Light)) { Turn(*Light,SkyShare,FLinearColor::White); Sky=Found; }
        });
    }
    if (Sky) Sky->RecaptureSky();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_NEIGHBOURHOOD night=%d"),bNight);
}

#if WITH_EDITOR
// Photographs of the street without opening the game: Assets/Environments/Street/Night/photograph.py.
static FAutoConsoleCommandWithWorldAndArgs StreetPreview(TEXT("Pryors.StreetPreview"),TEXT("Builds the street in the open map, without saving. Home from 0 to 5, then the open doors as bits."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args,UWorld* World)
    {
        if (!World) return;
        for (TActorIterator<AActor> It(World);It;++It) if (It->ActorHasTag(TEXT("Neighbourhood"))) It->Destroy();
        Asked=Args.IsEmpty() ? 0 : FCString::Atoi(*Args[0]);
        PryorsNeighbourhood::Build(*World);
        Asked=INDEX_NONE;
        if (Args.Num()>1) PryorsNeighbourhood::ShowDoors(*World,uint32(FCString::Atoi(*Args[1])));
    }));
// Grass of the open land around a point, in the centimetres of the world.
static FAutoConsoleCommandWithWorldAndArgs GrassPreview(TEXT("Pryors.StreetGrass"),TEXT("Grows the near grass of the open land around a place: X Y."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args,UWorld* World)
    {
        if (World && Args.Num()>1) PryorsNeighbourhood::TickGrass(*World,FVector(FCString::Atod(*Args[0]),FCString::Atod(*Args[1]),0),true);
    }));
// The same photographs of a test plot during a raid: 0 to 2 is the phase, and 1 after it opens everything.
static FAutoConsoleCommandWithWorldAndArgs RaidPreview(TEXT("Pryors.RaidPreview"),TEXT("Opens a test plot in the street of the editor, without saving."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args,UWorld* World)
    {
        if (!World || Args.IsEmpty()) return;
        PryorsRaidRules::FRaid Raid;
        auto Trial=PryorsRaidRules::Trials[FMath::Clamp(FCString::Atoi(*Args[0]),0,2)];
        Trial.Plot=PryorsNeighbourhood::TrialIndex(Trial.Plot);
        Raid.Begin(Trial,0,1);
        if (Args.Num()>1) { Raid.Box={}; Raid.GateAt=0; Raid.Doors=MAX_uint32; Raid.bHatch=Raid.bGrate=true; }
        PryorsNeighbourhood::ShowRaid(*World,Raid.Plot,true);
        PryorsNeighbourhood::ShowRaidWork(*World,Raid);
        PryorsNeighbourhood::TickGate(Raid.Plot,Args.Num()>1 ? PryorsNeighbourhood::EGateLamp::Open : PryorsNeighbourhood::EGateLamp::Shut,Args.Num()>1,0);
        FVector Boot;
        PryorsNeighbourhood::ShowRaidCar(*World,Raid,Boot,true);
        PryorsNeighbourhoodPlan::Built::Clear(*World,TEXT("OwnerCar"));
        if (Args.Num()>1)
        {
            FPryorsOwnerDrive Way;
            Way.Build(Raid.Plot,Raid.Kind,PryorsRaidRules::CarSeconds[Raid.Plot]);
            const FTransform Frame=PryorsNeighbourhood::PlotFrame(Raid.Plot);
            if (auto* Sturm=PryorsNeighbourhood::StandCar(*World,TEXT("OwnerCar"),APryorsCar::LamboVariant))
                Sturm->SetActorTransform(FTransform(Frame.TransformVectorNoScale(FVector(0,-1,0)).Rotation(),Frame.TransformPosition(Way.Points.Last()*100)));
        }
        // The photograph reads the axes of the plot from here.
        PryorsNeighbourhoodPlan::Built::Clear(*World,TEXT("RaidFrame"));
        if (auto* Mark=PryorsNeighbourhoodPlan::Built::Stage(*World,TEXT("RaidFrame")))
        {
            Mark->GetRootComponent()->SetMobility(EComponentMobility::Movable);
            Mark->SetActorTransform(PryorsNeighbourhood::PlotFrame(Raid.Plot));
        }
    }));
#endif
#if !UE_BUILD_SHIPPING
static FAutoConsoleCommandWithWorld StreetNight(TEXT("Pryors.StreetNight"),TEXT("Changes the street between day and night."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World) { if (World) PryorsNeighbourhood::SetNight(*World,!PryorsNeighbourhood::IsNight(*World)); }));
#endif

FTransform PryorsNeighbourhood::Start()
{
    const auto& S=PryorsNeighbourhoodPlan::Built::Mine().Start;
    return FTransform(FRotator(0,FMath::RadiansToDegrees(S.A),0),FVector(S.X,S.Y,0)*100);
}
static FVector Spot(const PryorsNeighbourhoodPlan::FSpot& S,double Along=0) { return FVector(S.X+Along,S.Y,0)*100; }
FVector PryorsNeighbourhood::Hatch() { return Spot(PryorsNeighbourhoodPlan::Built::Mine().Hatch); }
FTransform PryorsNeighbourhood::LiftFrame(int32 Kind)
{
    using namespace PryorsNeighbourhoodPlan;
    return Built::LiftAt(Kind==INDEX_NONE ? Built::Mine() : Home[Kind]);
}
FVector PryorsNeighbourhood::Grate() { return Spot(PryorsNeighbourhoodPlan::Built::Mine().Grate); }
FVector PryorsNeighbourhood::GrateStep() { return Spot(PryorsNeighbourhoodPlan::Built::Mine().Grate,PryorsNeighbourhoodPlan::GrateStep); }
static FVector InFirst(PryorsNeighbourhoodPlan::EModel Model,double Front,double Up)
{
    using namespace PryorsNeighbourhoodPlan;
    // What the player owns comes first in the list.
    for (const auto& F : Built::Mine().Set[0]) if (F.Model==Model) return FVector(F.X+Front,F.Y,F.Up+Up)*100;
    return FVector::ZeroVector;
}
FVector PryorsNeighbourhood::Gate()
{
    using namespace PryorsNeighbourhoodPlan::Built;
    return FVector(BoardX,Mine().Deep/2+BoardOut+.02,BoardHigh)*100;
}
FVector PryorsNeighbourhood::GateBox()
{
    using namespace PryorsNeighbourhoodPlan;
    const FPoint P=CabinetAt(Built::Living);
    return FVector(P.X,P.Y-.16,P.Z+.5)*100;
}
FVector PryorsNeighbourhood::Desk() { return InFirst(PryorsNeighbourhoodPlan::Desk,0,.95); }
FVector PryorsNeighbourhood::Safe() { return InFirst(PryorsNeighbourhoodPlan::SmallSafe,.1,.3); }
FVector PryorsNeighbourhood::Lockers()
{
    using namespace PryorsNeighbourhoodPlan;
    const auto* Data=Home[Built::Living].Data;
    return InFirst(PryorsNeighbourhoodPlan::Locker,Data ? Data->Lockers : 1.175,1);
}
static FVector FurnitureFront(PryorsNeighbourhoodPlan::EModel Model)
{
    using namespace PryorsNeighbourhoodPlan;
    for (const auto& Each : Built::Mine().Set[0])
        if (Each.Model==Model) return FRotator(0,90*Each.Turn,0).Vector();
    return FVector::ForwardVector;
}
FVector PryorsNeighbourhood::DeskFront() { return FurnitureFront(PryorsNeighbourhoodPlan::Desk); }
FVector PryorsNeighbourhood::SafeFront() { return FurnitureFront(PryorsNeighbourhoodPlan::SmallSafe); }
FVector PryorsNeighbourhood::LockerFront() { return FurnitureFront(PryorsNeighbourhoodPlan::Locker); }
double PryorsNeighbourhood::Lowest() { return -100*PryorsNeighbourhoodPlan::Built::MyHigh(); }
