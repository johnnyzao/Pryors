#include "PryorsCar.h"
#include "PryorsSceneryMesh.h"
#include "PryorsBike.h"
#include "PryorsTyreMeshes.h"
#include "PryorsFleetMeshes.h"
#include "PryorsKoukiParts.h"
#include "PryorsFleetHeight.h"
#include "PryorsDrivingPose.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/Material.h"

namespace
{
    struct FVariant
    {
        const TCHAR* Slug;
        const TCHAR* Label;
        const TCHAR* Paint;
        PryorsDriving::VehicleClass Class;
        double Boot;
        TConstArrayView<FPryorsCarShape> Shapes;
    };

    // Fit the bumper, shoulders and glasshouse separately in the centred FVC
    // coordinates. The actor pivot is 73 cm above the wheel contact plane.
    // These are the original heights. CollisionShapes raises them with the mesh.
    FPryorsCarShape Section(double Rear,double Front,double HalfWidth,double Bottom,double Top)
    {
        return {{(Front+Rear)*.5,0,(Bottom+Top)*.5-73}, {(Front-Rear)*.5,HalfWidth,(Top-Bottom)*.5}};
    }
    const FPryorsCarShape Karsen[]={
        Section(-190,190,91.45,16,95), Section(184,234.45,82,17,80), Section(-234.45,-184,83,18,102),
        Section(-186,85,78,93,120), Section(-155,43,66,117,147)
    };
    const FPryorsCarShape Adler[]={
        Section(-192,192,91.5,16,95), Section(184,235.5,82,17,82), Section(-235.5,-185,83,18,102),
        Section(-176,90,78,93,119), Section(-135,35,66,117,144)
    };
    const FPryorsCarShape Stahl[]={
        Section(-208,208,97.5,16,95), Section(201,250,89,17,80), Section(-250,-201,89,18,104),
        Section(-216,90,83,93,121), Section(-204,41,71,118,146)
    };
    const FPryorsCarShape Auroch[]={
        Section(-216,211,100.8,16,96), Section(205,255.6,92,17,82), Section(-255.6,-211,94,18,106),
        Section(-218,101,86,94,132), Section(-157,47,73,129,161)
    };
    const FPryorsCarShape Tartan[]={
        Section(-172,170,88,16,95), Section(163,213,80,17,80), Section(-213,-165,82,18,104),
        Section(-178,72,76,93,118), Section(-160,32,64,115,142)
    };
    const FPryorsCarShape Stern[]={
        Section(-218,214,94,16,98), Section(208,264,84,17,84), Section(-259.5,-213,86,22,108),
        Section(-190,98,78,95,118), Section(-140,30,67,116,147)
    };
    const FPryorsCarShape Nightline[]={
        Section(-190,188,87,16,95), Section(182,231,80,14,80), Section(-230,-185,84,20,104),
        Section(-160,88,74,93,114), Section(-118,38,58,112,134)
    };
    const FPryorsCarShape Kouki[]={
        Section(-186,184,84,16,90), Section(178,227,78,16,74), Section(-226,-181,82,18,99),
        Section(-152,62,72,88,107), Section(-108,22,57,105,127.5)
    };
    const FPryorsCarShape Sopra[]={
        Section(-188,186,88,16,91), Section(180,226,78,14,73), Section(-228,-183,84,19,99),
        Section(-150,54,72,89,106), Section(-108,16,54,104,125.5)
    };
    const FPryorsCarShape Rennard[]={
        Section(-188,184,92,16,88), Section(178,226,78,15,64), Section(-226,-182,82,19,98),
        Section(-170,62,72,86,106), Section(-112,20,56,104,128)
    };
    const FPryorsCarShape Proxity[]={
        Section(-239,205,92,22,112), Section(200,238,78,22,96),
        Section(-226,75,82,110,184), Section(70,128,76,110,146)
    };
    // The bed is closed up to its rails: nobody rides there. Cargo still rests on its floor, at Boot().
    const FPryorsCarShape Ironhorn[]={
        Section(-82,250,103,30,122), Section(245,303,90,33,126), Section(150,262,88,120,146),
        Section(-90,150,92,118,158), Section(-88,95,78,155,199),
        Section(-291,-80,103,49,144), Section(-302,-280,98,45,84)
    };
    const FPryorsCarShape Lambo[]={
        Section(-234,-155,94,16,85), Section(-155,145,98,13,80),
        Section(145,235,91,14,61), Section(-110,75,74,79,119)
    };
    const FPryorsCarShape WindShape[]={
        Section(-123,-56,11.5,12,71), Section(-77,61,27.6,16,105),
        Section(34,92,34.5,67,136), Section(55,122,10.4,12,71)
    };
    const FPryorsCarShape SparkShape[]={
        Section(-118,-52,11.5,12,71), Section(-75,58,25.3,16,99),
        Section(32,90,33.4,63,124), Section(52,117,10.4,12,71)
    };
    const FVariant Variants[]={
        {},{},{},{},{},{},{}, // Retired IDs
        {TEXT("lambo"),TEXT("Auroch Sturm"),TEXT("foam"),PryorsDriving::VehicleClass::Supercar,-235.,Lambo},
        {TEXT("wind"),TEXT("Wind RS"),TEXT("foam"),PryorsDriving::VehicleClass::TouringBike,90.,WindShape},
        {TEXT("spark"),TEXT("Spark 600"),TEXT("slate"),PryorsDriving::VehicleClass::StreetBike,86.,SparkShape},
        {TEXT("auroch"),TEXT("Auroch Koloss"),TEXT("foam"),PryorsDriving::VehicleClass::SportSUV,235.,Auroch},
        {TEXT("tartan"),TEXT("Tartan Mulligan"),TEXT("foam"),PryorsDriving::VehicleClass::Compact,198.,Tartan},
        {TEXT("stern"),TEXT("Stern Kanzler"),TEXT("foam"),PryorsDriving::VehicleClass::SportSedan,239.,Stern},
        {TEXT("nightline"),TEXT("Nightline Kaiju"),TEXT("foam"),PryorsDriving::VehicleClass::Supercar,211.,Nightline},
        {TEXT("kouki"),TEXT("Kouki Touge"),TEXT("foam"),PryorsDriving::VehicleClass::Supercar,207.,Kouki},
        {TEXT("sopra"),TEXT("Sopra Kaido"),TEXT("foam"),PryorsDriving::VehicleClass::Supercar,210.,Sopra},
        {TEXT("rennard"),TEXT("Rennard Blitz"),TEXT("foam"),PryorsDriving::VehicleClass::Supercar,-205.,Rennard},
        {TEXT("proxity"),TEXT("Proxity Hauler"),TEXT("foam"),PryorsDriving::VehicleClass::Van,228.,Proxity},
        {TEXT("ironhorn"),TEXT("Ironhorn Goliath"),TEXT("foam"),PryorsDriving::VehicleClass::OffRoad,255.,Ironhorn},
        {TEXT("karsen"),TEXT("Karsen Scout"),TEXT("foam"),PryorsDriving::VehicleClass::Compact,234.45,Karsen},
        {TEXT("adler"),TEXT("Adler Blitz"),TEXT("foam"),PryorsDriving::VehicleClass::SportSedan,235.5,Adler},
        {TEXT("stahl"),TEXT("Stahl Vektor"),TEXT("foam"),PryorsDriving::VehicleClass::SportSedan,250.,Stahl},
    };
    static_assert(UE_ARRAY_COUNT(Variants)==APryorsCar::LastGarageCar+1);
    static_assert(UE_ARRAY_COUNT(PryorsFleetHeight::Profiles)==UE_ARRAY_COUNT(Variants));

    struct FRaisedShapes
    {
        TArray<FPryorsCarShape> Shapes[UE_ARRAY_COUNT(Variants)];
        FRaisedShapes()
        {
            for (int32 I=0;I<UE_ARRAY_COUNT(Variants);++I)
                for (auto Shape:Variants[I].Shapes)
                {
                    const double Bottom=PryorsFleetHeight::Raise(I,73.+Shape.Centre.Z-Shape.Extent.Z);
                    const double Top=PryorsFleetHeight::Raise(I,73.+Shape.Centre.Z+Shape.Extent.Z);
                    Shape.Centre.Z=(Bottom+Top)*.5-73.;
                    Shape.Extent.Z=(Top-Bottom)*.5;
                    Shapes[I].Add(Shape);
                }
        }
    };
}

const TCHAR* APryorsCar::FleetName() const { return FleetName(FleetVariant); }
const TCHAR* APryorsCar::FleetName(int32 Variant)
{
    return IsGarageCar(Variant) ? Variants[Variant].Label : TEXT("");
}
const TCHAR* APryorsCar::FleetClass(int32 Variant)
{
    using E=PryorsDriving::VehicleClass;
    if (!IsGarageCar(Variant)) return TEXT("");
    switch (Variants[Variant].Class)
    {
    case E::Supercar: return TEXT("Supercar");
    case E::Compact: return TEXT("Compact");
    case E::Van: return TEXT("Van");
    case E::OffRoad: return TEXT("Off-road");
    case E::SportSUV: return TEXT("Sport SUV");
    case E::SportSedan: return TEXT("Sport sedan");
    default: return TEXT("Motorbike");
    }
}
#if !UE_BUILD_SHIPPING
static TAutoConsoleVariable<int32> FleetHandlingMode(TEXT("Pryors.FleetHandling"),2,
    TEXT("Standalone handling comparison: 0 previous, 1 fleet trial, 2 integrated."));
#endif
static PryorsDriving::Tune GarageTune(int32 Variant,ENetMode Mode)
{
    const auto Model=Variants[Variant].Class;
    // Bikes use the same garage profile on the client and the authority.
    bool Trial=false;
#if !UE_BUILD_SHIPPING
    static const bool Preview=FParse::Param(FCommandLine::Get(),TEXT("FleetBalance"));
    Trial=Preview && Mode==NM_Standalone;
#endif
    auto Tune=PryorsDriving::FleetProfile(Model,Variant,Trial);
#if !UE_BUILD_SHIPPING
    const int32 Handling=Mode==NM_Standalone ? FleetHandlingMode.GetValueOnGameThread() : 2;
    if (Handling==1)
        return PryorsDriving::FleetHandlingTrial(Tune,Variant);
    if (Handling==0) return Tune;
#endif
    return PryorsDriving::IntegratedHandling(Tune,Variant);
}

PryorsDriving::Tune APryorsCar::DriveTune() const
{
    return GarageTune(FleetVariant,GetNetMode());
}

namespace
{
    struct FWorkshopBounds
    {
        double Arch;
        int32 Low,High,Narrow,Wide,Diameter,Camber;
        double Lock[12];
    };

    FWorkshopBounds WorkshopBounds(int32 Model,bool Front)
    {
        switch (Model)
        {
        case 7: return Front ? FWorkshopBounds{0.075,-4,35,-20,3,13,-5,{1.725,1.593,0.902,0.363,0.291,0.254,0.233,0.205,0.2,0.136,0.093,0.075}} : FWorkshopBounds{1.784,-7,37,-20,4,13,-10,{}};
        case 10: return Front ? FWorkshopBounds{-1.015,-1,40,-20,2,20,-2,{0.79,0.493,0.154,-0.23,-0.672,-0.921,-1.007,-1.015,-1.015,-1.015,-1.015,-1.015}} : FWorkshopBounds{1.997,-11,40,-20,7,20,-15,{}};
        case 12: return Front ? FWorkshopBounds{0.755,-12,35,-19,8,17,-19,{}} : FWorkshopBounds{2.332,-15,35,-19,13,17,-24,{}};
        case 13: return Front ? FWorkshopBounds{1.750,-5,32,-19,3,16,-9,{}} : FWorkshopBounds{1.730,-7,32,-19,4,16,-11,{}};
        case 15: return Front ? FWorkshopBounds{0.258,-3,31,-17,2,15,-5,{}} : FWorkshopBounds{0.155,-4,31,-17,3,15,-7,{}};
        case 16: return Front ? FWorkshopBounds{2.635,-10,34,-20,7,16,-16,{3.201,3.003,2.793,2.658,2.637,2.635,2.635,2.635,2.635,2.635,2.635,2.635}} : FWorkshopBounds{1.312,-7,36,-20,4,17,-10,{}};
        case 17: return Front ? FWorkshopBounds{2.5,-12,34,-17,11,20,-24,{}} : FWorkshopBounds{2.5,-12,34,-17,11,20,-24,{}};
        case 18: return Front ? FWorkshopBounds{12,-15,42,-20,15,20,-24,{}} : FWorkshopBounds{12,-15,42,-20,15,20,-24,{}};
        case 19: return Front ? FWorkshopBounds{1.953737,-15,32,-16,11,17,-24,{}} : FWorkshopBounds{3.575120,-15,32,-16,11,17,-24,{}};
        case 20: return Front ? FWorkshopBounds{0.388105,-13,34,-16,9,15,-21,{}} : FWorkshopBounds{1.531982,-15,34,-16,11,15,-24,{}};
        case 21: return Front ? FWorkshopBounds{-0.867367,-6,37,-18,4,13,-8,{}} : FWorkshopBounds{0.521834,-4,37,-18,2,13,-5,{}};
        case 11: return Front ? FWorkshopBounds{-.022,-1,32,-18,1,15,-3,{}} : FWorkshopBounds{.042,-5,32,-18,3,15,-9,{}};
        default: return {};
        }
    }

    struct FAxleMeasure
    {
        double Radius=0,Width=0,Rim=0,Shoulder=0;
    };

    FAxleMeasure WorkshopMeasure(int32 Model,bool Front)
    {
        if (!APryorsCar::IsFourWheeled(Model)) return {};
        static FAxleMeasure Measures[UE_ARRAY_COUNT(Variants)][2];
        auto& Result=Measures[Model][int32(Front)];
        if (Result.Radius>0.) return Result;
        const auto& Entry=Variants[Model];
        TArray<PryorsFleetMeshes::FPart> Parts;
        if (PryorsFleetMeshes::LoadRaised(Model,Entry.Slug,Entry.Paint,Parts))
            for (const auto& Part:Parts)
                if (const auto& Shape=Part.Geometry->Tyre; Shape && (Part.Offset.X>0)==Front)
                {
                    const double Width=Shape->Outer-Shape->Inner;
                    if (Result.Radius==0.) Result={Shape->Radius,Width,Shape->Rim};
                    if (Part.Offset.Y>0)
                    {
                        for (const auto& P:Part.Geometry->Points)
                            if (FMath::Sqrt(P.X*P.X+P.Z*P.Z)>Shape->Radius-.08f)
                                Result.Shoulder=FMath::Max(Result.Shoulder,FMath::Abs(double(P.Y)));
                    }
                    Result.Radius=FMath::Min(Result.Radius,double(Shape->Radius));
                    Result.Width=FMath::Min(Result.Width,Width);
                }
        return Result;
    }
}

FTransform APryorsCar::WorkshopRide() const
{
    // Resolve suspension compression in the visual parent. The inverse in
    // MoveFleetParts leaves the contact patch on the simulated wheel path.
    auto RiseAt=[&](bool Front)
    {
        const auto& A=Front ? Workshop.Front : Workshop.Rear;
        double Height=A.Height*.1;
        const auto Bounds=WorkshopBounds(FleetVariant,Front);
        const double Arch=Bounds.Lock[0]!=0. ? Bounds.Lock[FMath::Clamp(FMath::CeilToInt(WorkshopYaw/5.),0,11)] : Bounds.Arch;
        const auto M=WorkshopMeasure(FleetVariant,Front);
        const double Angle=FMath::DegreesToRadians(FMath::Abs(A.Camber)*.1);
        const double Margin=FleetVariant>=19 ? .85 :
            FleetVariant==7 || FleetVariant==10 || FleetVariant==16 ? .35 :
            (M.Width+A.Width*.1)*FMath::Sin(Angle)+.25;
        for (int32 I=0;I<FleetHubs.Num();++I)
            if ((FleetHubs[I].X>0)==Front)
                Height=FMath::Max(Height,WheelStroke(I)+Margin-Arch);
        return Height;
    };
    const double FrontRise=RiseAt(true),RearRise=RiseAt(false);
    if (!FrontRise && !RearRise) return FTransform::Identity;
    FVector FrontHub=FVector::ZeroVector,RearHub=FVector::ZeroVector;
    for (const FVector& Hub:FleetHubs)
    {
        if (Hub.X>FrontHub.X) FrontHub=Hub;
        if (Hub.X<RearHub.X) RearHub=Hub;
    }
    const double Span=FrontHub.X-RearHub.X;
    if (Span<1.) return FTransform::Identity;
    const FVector Centre=(FrontHub+RearHub)*.5;
    const double Rise=FrontRise-RearRise;
    const double Reserve=55.*FMath::Abs(Rise)/Span;
    const FQuat Tilt(FVector::RightVector,-FMath::Asin(Rise/Span));
    return FTransform(Tilt,Centre-Tilt.RotateVector(Centre)+FVector(0,0,(FrontRise+RearRise)*.5+Reserve));
}

#if WITH_EDITOR
bool APryorsCar::ProbeWorkshopTravel()
{
    if (FleetHubs.Num()!=4 || FleetWheels.Num()!=4 || !Workshop.Tuned()) return false;
    const auto Original=WheelTravel;
    const auto OriginalSteer=Handwheel;
    bool Clear=true;
    WheelTravel.SetNum(4);
    for (float Lock:{-1.f,0.f,1.f})
    {
        Handwheel=Lock;
        for (int32 Corner=0;Corner<4;++Corner)
            for (float Stroke:{-15.f,0.f,7.f,10.f,12.f,18.f})
            {
                for (int32 I=0;I<4;++I) WheelTravel[I]=I==Corner ? Stroke : 0.f;
                MoveFleetParts(0.f);
                const auto Ride=WorkshopRide();
                for (int32 I=0;I<4;++I)
                {
                    const FVector Hub=WheelHub(I);
                    const auto Bounds=WorkshopBounds(FleetVariant,Hub.X>0);
                    const double Gap=Bounds.Lock[0]!=0. ? Bounds.Lock[FMath::Clamp(FMath::CeilToInt(WorkshopYaw/5.),0,11)] : Bounds.Arch;
                    const auto Wheel=Ride.TransformPosition(FleetWheels[I]->GetRelativeLocation());
                    Clear&=Ride.TransformPosition(Hub).Z+Gap>=Wheel.Z && FVector::Dist2D(Hub,Wheel)<.01;
                }
            }
    }
    WheelTravel=Original;
    Handwheel=OriginalSteer;
    MoveFleetParts(0.f);
    return Clear;
}
#endif

int32 FKoukiBuild::MaxLift(int32 Model,bool FrontAxle)
{
    if (Model==APryorsCar::KoukiVariant) return 45;
    return WorkshopBounds(Model,FrontAxle).High;
}

int32 FKoukiBuild::MinWidth(int32 Model,bool FrontAxle)
{
    if (Model==APryorsCar::KoukiVariant) return -20;
    return WorkshopBounds(Model,FrontAxle).Narrow;
}

int32 FKoukiBuild::MaxWidth(int32 Model,bool FrontAxle)
{
    if (Model==14) return 30;
    return WorkshopBounds(Model,FrontAxle).Wide;
}

int32 FKoukiBuild::MaxCamber(int32 Model,bool FrontAxle)
{
    if (Model==14) return 50;
    return -WorkshopBounds(Model,FrontAxle).Camber;
}

int32 FKoukiBuild::MaxDiameter(int32 Model,bool FrontAxle)
{
    if (Model==14) return 20;
    return WorkshopBounds(Model,FrontAxle).Diameter;
}

int32 FKoukiBuild::MinHeight(int32 Model,bool FrontAxle,int32 Camber)
{
    FKoukiAxle A;
    A.Camber=Camber;
    if (Model==14) return A.MinimumHeight();
    return WorkshopBounds(Model,FrontAxle).Low;
}

FVector APryorsCar::WorkshopExtent(int32 Variant)
{
    if (!IsFourWheeled(Variant) || Variant==KoukiVariant) return FleetExtent(Variant);
    static TMap<int32,FVector> Measured;
    if (const auto* Saved=Measured.Find(Variant)) return *Saved;
    const auto& Entry=Variants[Variant];
    TArray<PryorsFleetMeshes::FPart> Parts;
    if (!PryorsFleetMeshes::LoadRaised(Variant,Entry.Slug,Entry.Paint,Parts)) return FleetExtent(Variant);
    FVector Extent=FleetExtent(Variant);
    for (const auto& Part:Parts)
        for (const auto& Point:Part.Geometry->Points)
            Extent=Extent.ComponentMax((Part.Offset+FVector(Point)).GetAbs());
    Measured.Add(Variant,Extent);
    return Extent;
}

FVector APryorsCar::FleetExtent(int32 Variant)
{
    FVector Extent=FVector::ZeroVector;
    for (const auto& Shape:CollisionShapes(Variant))
        Extent=Extent.ComponentMax(Shape.Centre.GetAbs()+Shape.Extent);
    return Extent;
}

TConstArrayView<FPryorsCarShape> APryorsCar::CollisionShapes(int32 Variant)
{
    static const FRaisedShapes Raised;
    return Raised.Shapes[GarageSelection(Variant)];
}

PryorsDriving::Body APryorsCar::CollisionBody() const
{
    const auto Extent=CollisionExtent();
    return {float(Extent.X),float(Extent.Y),DriveTune().Mass};
}

bool APryorsCar::IsParkingBlocked(UWorld& World,int32 Variant,const FVector& Location,const FCollisionQueryParams& Query,const FQuat& Turn)
{
    for (const auto& Shape:CollisionShapes(Variant))
        if (World.OverlapBlockingTestByChannel(Location+Turn.RotateVector(Shape.Centre),Turn,ECC_WorldDynamic,
                FCollisionShape::MakeBox(Shape.Extent),Query))
            return true;
    return false;
}

TConstArrayView<APryorsCar::FCoat> APryorsCar::Coats()
{
    // The instances are made by Assets/Vehicles/Surface/material.py with these colours.
    static const FCoat List[]={
        {TEXT("White"),nullptr,FColor(240,233,214)},
        {TEXT("Black"),TEXT("MI_Coat_Black"),FColor(18,18,20)},
        {TEXT("Grey"),TEXT("MI_Coat_Grey"),FColor(104,108,114)},
        {TEXT("Midnight blue"),TEXT("MI_Coat_Midnight"),FColor(15,25,56)},
        {TEXT("Red"),TEXT("MI_Coat_Red"),FColor(176,18,24)}};
    return List;
}

void APryorsCar::SetCoat(int32 Index)
{
    if (!HasAuthority() || !Coats().IsValidIndex(Index) || Coat==Index) return;
    Coat=uint8(Index);
    ApplyCoat();
    ForceNetUpdate();
}

TConstArrayView<APryorsCar::FSkin> APryorsCar::Skins()
{
    // MI_Skin_<asset> and the places in <car>.fvs come from Tools/Atelier/CarBody: skin.py, then import_atlas.ps1 skins.
    static const FSkin List[]={
        {TEXT(""),TEXT(""),INDEX_NONE},
        {TEXT("PRYORS"),TEXT("breakout"),TartanVariant},
        {TEXT("Redhorn"),TEXT("redhorn"),LamboVariant},
        {TEXT("Timberline"),TEXT("timberline"),AurochVariant},
        {TEXT("Mesa"),TEXT("mesa"),IronhornVariant},
        {TEXT("Switchback"),TEXT("switchback"),KoukiVariant},
        {TEXT("Prism Fold"),TEXT("prismfold"),NightlineVariant},
        {TEXT("Slipway"),TEXT("slipway"),ProxityVariant},
        {TEXT("Slipstream"),TEXT("slipstream"),RennardVariant},
        {TEXT("Cherry Curl"),TEXT("cherrycurl"),SopraVariant},
        {TEXT("Regent"),TEXT("regent"),SternVariant},
        {TEXT("PRYORS"),TEXT("pryorssturm"),LamboVariant},
        {TEXT("Police"),TEXT("policekarsen"),KarsenVariant},
        {TEXT("Police"),TEXT("policeadler"),AdlerVariant},
        {TEXT("Police"),TEXT("policestahl"),StahlVariant}};
    return List;
}

int32 APryorsCar::FitSkin(int32 Index,int32 Variant)
{
    return Index>0 && Skins().IsValidIndex(Index) && Skins()[Index].Variant==Variant ? Index : 0;
}

FName APryorsCar::SkinAsset(int32 Index,int32 Variant)
{
    int32 Own=FitSkin(Index,Variant);
    // A police car always wears its service livery, whoever puts it in the world.
    if (!Own && IsGarageCar(Variant) && !IsCivilianCar(Variant))
        Own=FMath::Max(0,Skins().IndexOfByPredicate([Variant](const FSkin& Entry) { return Entry.Variant==Variant; }));
    return Own ? FName(Skins()[Own].Asset) : FName();
}

void APryorsCar::SetSkin(int32 Index)
{
    if (!HasAuthority() || Skin==Index || Index!=(Index ? FitSkin(Index,FleetVariant) : 0) || (FleetReady && Seats())) return;
    Skin=uint8(Index);
    ForceNetUpdate();
    if (FleetReady && GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender()) ApplyFleetVariant(FleetVariant);
}

void APryorsCar::PaintPiece(UStaticMeshComponent* Piece,int32 Index)
{
    const UStaticMesh* Mesh=Piece ? Piece->GetStaticMesh() : nullptr;
    const int32 Slot=Mesh ? Mesh->GetMaterialIndex(TEXT("paint")) : INDEX_NONE;
    // Only the car surfaces take a coat. The motorcycles keep their own paint.
    if (Slot==INDEX_NONE || !Coats().IsValidIndex(Index) || !Mesh->GetMaterial(Slot)) return;
    // A car with its own atlas is one material for every coat: the colour travels with the part. Zero alpha keeps the drawn white.
    if (const auto* Drawn=Mesh->GetMaterial(Slot)->GetBaseMaterial(); Drawn && Drawn->GetFName()==TEXT("M_CarBody"))
    {
        FLinearColor Colour=FLinearColor::FromSRGBColor(Coats()[Index].Swatch);
        Colour.A=Coats()[Index].Asset ? 1.f : 0.f;
        Piece->SetCustomPrimitiveDataVector4(0,FVector4(Colour));
        return;
    }
    if (Mesh->GetMaterial(Slot)->GetFName()!=TEXT("M_CarSurface")) return;
    const TCHAR* Asset=Coats()[Index].Asset;
    auto* Paint=Asset ? LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Art/Vehicles/%s.%s"),Asset,Asset)) : nullptr;
    Piece->SetMaterial(Slot,Paint ? Paint : Mesh->GetMaterial(Slot));
}

// Roof light bar of the police cars, a part of its own above the approved body. At is the middle of its underside, from the road.
static UStaticMesh* PoliceLightBar(int32 Variant,FVector& At)
{
    if (!APryorsCar::IsGarageCar(Variant) || APryorsCar::IsCivilianCar(Variant)) return nullptr;
    At=FVector(-12,0,Variant==APryorsCar::KarsenVariant ? 148.1 : Variant==APryorsCar::AdlerVariant ? 144.3 : 144.8);
    return LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Vehicles/PoliceFleet/SM_PoliceLightBar.SM_PoliceLightBar"));
}

bool APryorsCar::Display(int32 Variant,USceneComponent& Parent,TArray<TObjectPtr<UStaticMeshComponent>>& Pieces,int32 Skin)
{
    if (!IsGarageCar(Variant) || !FApp::CanEverRender()) return false;
    const auto& Entry=Variants[Variant];
    const auto Add=[&](UStaticMesh* Mesh,const FVector& At,const FQuat& Turn=FQuat::Identity)
    {
        if (!Mesh) return;
        auto* Piece=NewObject<UPryorsSceneryMesh>(Parent.GetOwner());
        Piece->SetupAttachment(&Parent);
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Piece->SetCanEverAffectNavigation(false);
        Piece->SetStaticMesh(Mesh);
        Piece->SetRelativeLocationAndRotation(At,Turn);
        Piece->RegisterComponent();
        Pieces.Add(Piece);
    };
    TArray<PryorsFleetMeshes::FPart> Parts,Bay;
    if (!PryorsFleetMeshes::LoadRaised(Variant,Entry.Slug,Entry.Paint,Parts)) return false;
    FName Drawing=SkinAsset(Skin,Variant);
    if (!Drawing.IsNone() && !PryorsFleetMeshes::LoadSkin(Entry.Slug,Drawing,Parts)) Drawing=FName();
    for (const auto& Part:Parts) Add(PryorsFleetMeshes::Build(*Part.Geometry,Part.Geometry->Points,Drawing),Part.Offset);
    FVector Roof(0);
    if (auto* Bar=PoliceLightBar(Variant,Roof)) Add(Bar,Roof);
    if (!IsFourWheeled(Variant)) return true;
    const FString Lid=FString(Entry.Slug)+TEXT("Bay");
    if (PryorsFleetMeshes::LoadRaised(Variant,*Lid,Entry.Paint,Bay))
    {
        const FName Cover=PryorsFleetMeshes::LoadSkin(*Lid,Drawing,Bay) ? Drawing : FName();
        for (const auto& Part:Bay) Add(PryorsFleetMeshes::Build(*Part.Geometry,Part.Geometry->Points,Cover),Part.Offset);
    }
    // Same place as in ApplyFleetVariant, measured from the floor.
    if (PryorsDrivingPose::HasProfile(Variant))
    {
        const auto Fit=PryorsDrivingPose::Fit(Variant);
        Add(PryorsFleetMeshes::BuildSteering(Variant,Parts),FVector(Fit.RimX,Fit.Y,Fit.RimZ+73.),PryorsDrivingPose::WheelRotation(Variant,0));
    }
    return true;
}

void APryorsCar::UpdateLamps()
{
    // Only cars with their own atlas have lamps that light. They sit on the body, the boot and the rear doors.
    if (FleetParts.IsEmpty() || GetNetMode()==NM_DedicatedServer) return;
    FVector4f Now(0,0,0,0); // front, tail, brake, reverse, as in M_CarBody
    if (Driver && Running())
    {
        const float Moving=DriverSpeed();
        const bool Held=Predicting ? PendingRoad.Last().Brake : bRearLocked;
        const bool Slowing=Held || (FMath::Abs(Moving)>15.f && Gas*Moving<0.f);
        Now=FVector4f(1.f,Slowing ? 1.f : .35f,Slowing ? 1.f : 0.f,Moving<-5.f || (Gas<0.f && Moving<15.f) ? 1.f : 0.f);
    }
    if (LampBody==FleetParts[0] && Now==Lamps) return;
    LampBody=FleetParts[0];
    Lamps=Now;
    for (const auto& Piece:FleetParts)
        if (!FleetWheels.Contains(Piece)) Piece->SetCustomPrimitiveDataVector4(4,FVector4(Now));
}

void APryorsCar::ApplyCoat()
{
    if (GetNetMode()==NM_DedicatedServer || !FApp::CanEverRender() || !Coats().IsValidIndex(Coat)) return;
    for (const auto& Piece:FleetParts) PaintPiece(Piece,Coat);
    for (const auto& Piece:MotorParts) PaintPiece(Piece,Coat);
    if (IsFourWheeled(FleetVariant) && IsCivilianCar(FleetVariant))
    {
        for (const auto& Piece:FleetParts) PryorsFleetMeshes::ApplyWorkshopPaint(Piece,Workshop);
        for (const auto& Piece:MotorParts) PryorsFleetMeshes::ApplyWorkshopPaint(Piece,Workshop);
    }
    UE_LOG(LogTemp,Verbose,TEXT("PRYORS_COAT car=%s coat=%d net=%d own=%d"),FleetName(),int32(Coat),int32(GetNetMode()),int32(GetOwner()!=nullptr));
}

void APryorsCar::OnRep_FleetVariant()
{
    Workshop=InstalledWorkshop;
    if (FleetReady) ApplyFleetVariant(FleetVariant);
}

void APryorsCar::ReleaseGarageOwner()
{
    SetOwner(nullptr);
    bRemoveWhenVacant=true;
}

bool PryorsFleetMeshes::PrepareGarageCar(int32 Variant)
{
    if (!APryorsCar::IsGarageCar(Variant)) return false;
    if (!FApp::CanEverRender()) return true;
    const auto& Entry=Variants[Variant];
    return PryorsFleetMeshes::Prepare(Variant,Entry.Slug,Entry.Paint);
}

bool APryorsCar::SelectFleetCar(int32 Variant)
{
    if (!HasAuthority() || Seats() || FMath::Abs(Speed)>25.f ||
        !IsGarageCar(Variant)) return false;
    if (Variant==FleetVariant) return true;
    if (WorkshopOperator.IsValid()) return false;
    const auto Previous=Workshop;
    Workshop={};
    if (!ApplyFleetVariant(Variant))
    {
        Workshop=Previous;
        return false;
    }
    FleetVariant=Variant;
    InstalledWorkshop={};
    Skin=0; // drawn for the other model
    bArmouredTyres=false;
    ResetDamage();
    ForceNetUpdate();
    return true;
}

bool APryorsCar::ApplyFleetVariant(int32 Variant)
{
    if (!IsGarageCar(Variant)) return false;
    // FleetLineup selects the model before BeginPlay. Validate the constructor's
    // chassis before replacing any parts or changing collision on the actor.
    if (!IsValid(GetRootComponent()) || Hull.Get()!=GetRootComponent())
    {
        UE_LOG(LogTemp,Error,TEXT("PRYORS_FLEET invalid chassis actor=%s variant=%d"),*GetName(),Variant);
        return false;
    }
    TArray<PryorsFleetMeshes::FPart> Parts;
    const auto& Entry=Variants[Variant];
    // Dedicated and headless instances simulate the same footprint without creating render resources.
    const bool bRender=FleetReady && GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender();
    if (!PryorsFleetMeshes::LoadRaised(Variant,Entry.Slug,Entry.Paint,Parts))
    {
        UE_LOG(LogTemp,Error,TEXT("PRYORS_FLEET missing or invalid model %s"),Entry.Slug);
        return false;
    }

    if (HasDoorParts(Variant) && Parts.Num()!=PartCount(Variant))
    {
        UE_LOG(LogTemp,Error,TEXT("PRYORS_FLEET %s has %d parts for %d doors"),Entry.Slug,Parts.Num(),DoorLeaves(Variant));
        return false;
    }

    FName Drawing=bRender ? SkinAsset(Skin,Variant) : FName();
    if (!Drawing.IsNone() && !PryorsFleetMeshes::LoadSkin(Entry.Slug,Drawing,Parts))
    {
        UE_LOG(LogTemp,Error,TEXT("PRYORS_SKIN missing or invalid skin %s for %s"),*Drawing.ToString(),Entry.Slug);
        Drawing=FName();
    }
    const bool CustomFleet=bRender && IsFourWheeled(Variant) && Variant!=KoukiVariant &&
        (Workshop.Paint || Workshop.Rim || Workshop.Tire || Workshop.bSkirts || Workshop.bLip ||
         Workshop.bSpoiler || Workshop.Front.Diameter || Workshop.Rear.Diameter);
    if (CustomFleet && !PryorsFleetMeshes::LoadSurfaceMap(Entry.Slug,Parts)) return false;
    TArray<UStaticMesh*> Meshes;
    TArray<TSharedPtr<FPryorsPanelSource>> Sources;
    for (const auto& Part:Parts)
    {
        UStaticMesh* Mesh=nullptr;
        if (bRender)
        {
            const auto Custom=Variant==KoukiVariant ? PryorsKoukiParts::Customize(Part,Workshop) :
                CustomFleet ? PryorsKoukiParts::Fit(Part,Workshop,Variant) : nullptr;
            const auto& Visual=Custom ? *Custom : *Part.Geometry;
            Mesh=Part.Name.ToString().StartsWith(TEXT("Roda_"))
                ? PryorsFleetMeshes::Build(Visual,Visual.Points,Drawing)
                : PryorsFleetMeshes::BuildDentable(Visual,Drawing,ActorHasTag(TEXT("AdminPlacement")));
        }
        if (bRender && !Mesh) return false;
        Meshes.Add(Mesh);
        Sources.Add(Part.Geometry);
    }
    TArray<PryorsFleetMeshes::FPart> Bay;
    if (bRender && IsFourWheeled(Variant) && (!PryorsFleetMeshes::LoadRaised(Variant,*(FString(Entry.Slug)+TEXT("Bay")),Entry.Paint,Bay) || (Bay.Num()!=5 && Bay.Num()!=6))) return false;
    // Only a car whose lid or wing is drawn on has places for the bay. The others keep it plain.
    const FName Cover=PryorsFleetMeshes::LoadSkin(*(FString(Entry.Slug)+TEXT("Bay")),Drawing,Bay) ? Drawing : FName();
    ResetSideDoors();
    DoorOccupied[0]=DoorOccupied[1]=DoorOccupied[2]=false;
    DoorTime[0]=DoorTime[1]=DoorTime[2]=0.f;
    DoorRiders=0;
    for (auto& Piece:MotorParts) Piece->DestroyComponent();
    MotorParts.Reset();
    Bonnet=nullptr;
    HoodPhase=0;
    HoodOpen=false;
    FleetOriginal=Meshes.IsEmpty() ? nullptr : Meshes[0];
    for (const auto& Part:FleetParts) Part->DestroyComponent();
    FleetParts.Reset();
    FleetWheels.Reset();
    FleetHubs.Reset();
    TyreSink.Reset();
    DriveMotion={};
    if (HasAuthority())
    {
        bBurnout=false;
        PendingRoad.Reset();
        Predicting=Reconcile=false;
        bFullSupport=true;
    }
    RoadState={};
    LeanRoll=LeanPitch=LeanLastSpeed=0.f;
    WheelAngles.Reset();
    WheelLastYaw=GetActorRotation().Yaw;
    FleetDoors.Reset();
    const FVector Extent=FleetExtent(Variant);
    BootDistance=Entry.Boot;
    Hull->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    for (const auto& Component:FleetCollision) Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    {
        const auto Shapes=CollisionShapes(Variant);
        for (int32 I=0;I<Shapes.Num();++I)
        {
            if (!FleetCollision.IsValidIndex(I))
            {
                auto* Component=NewObject<UBoxComponent>(this);
                Component->SetupAttachment(Hull);
                Component->SetCollisionProfileName(TEXT("BlockAllDynamic"));
                Component->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
                Component->SetCollisionResponseToChannel(ECC_PhysicsBody,ECR_Ignore);
                Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Component->SetGenerateOverlapEvents(false);
                Component->SetCanEverAffectNavigation(false);
                Component->RegisterComponent();
                FleetCollision.Add(Component);
            }
            auto* Component=FleetCollision[I].Get();
            Component->SetRelativeLocation(Shapes[I].Centre);
            Component->SetBoxExtent(Shapes[I].Extent);
            Component->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        }
    }
    if (!FleetReady) return true;
    if (bRender && (!IsFourWheeled(Variant) || !PryorsDrivingPose::HasProfile(Variant))) SteeringWheel->SetStaticMesh(nullptr);
    else if (bRender)
    {
        const auto Fit=PryorsDrivingPose::Fit(Variant);
        SteeringWheel->SetStaticMesh(PryorsFleetMeshes::BuildSteering(Variant,Parts));
        SteeringWheel->SetRelativeLocation(FVector(Fit.RimX,Fit.Y,Fit.RimZ+59.));
        SteeringWheel->SetRelativeRotation(PryorsDrivingPose::WheelRotation(Variant,SteeringPose()));
    }
    for (const auto& Part:Parts)
    {
        auto* Component=NewObject<UStaticMeshComponent>(this);
        Component->SetupAttachment(Body);
        Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if (HasDoorParts(Variant)) Component->ComponentTags.Add(Part.Name);
        Component->SetStaticMesh(Meshes[FleetParts.Num()]);
        Component->SetRelativeLocation(Part.Offset+FVector(0,0,-14));
        Component->RegisterComponent();
        if (const int32 Slide=FleetParts.Num()-FirstSlidingPart; HasCargoDoors(Variant) && (Slide==0 || Slide==1)) SlideAnchors[Slide]=Component->GetRelativeLocation();
        FleetParts.Add(Component);
        const FString Name=Part.Name.ToString();
        if (Name.StartsWith(TEXT("Roda_")))
        {
            FleetWheels.Add(Component);
            FleetHubs.Add(Component->GetRelativeLocation());
        }
        if (Name=="Boot")
        {
            // With the engine behind, the rear lid is its cover and the front one opens on the luggage.
            if (BootDistance<0.) Bonnet=Component;
            else FleetDoors.Add(Component);
        }
        if (Name=="Hood")
        {
            if (BootDistance<0.) FleetDoors.Add(Component);
            else Bonnet=Component;
        }
        if (Name.StartsWith(TEXT("Porta_"))) FleetDoors.Add(Component);
    }
    for (const auto& Part:Bay)
    {
        auto* Piece=NewObject<UStaticMeshComponent>(this);
        Piece->SetupAttachment(Body);
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        const auto Custom=CustomFleet ? PryorsKoukiParts::Fit(Part,Workshop,Variant,true) : nullptr;
        Piece->SetStaticMesh(PryorsFleetMeshes::BuildDentable(Custom ? *Custom : *Part.Geometry,Cover,ActorHasTag(TEXT("AdminPlacement"))));
        const int32 Index=MotorParts.Num();
        const FVector Origin=Part.Offset+FVector(0,0,-14);
        if (Index<5) HoodAnchors[Index]=Origin;
        if (HasDoorParts(Variant)) Piece->ComponentTags.Add(Part.Name);
        if (Part.Name=="Boot") Bonnet=Piece;
        Piece->SetRelativeLocation(Origin);
        Piece->RegisterComponent();
        MotorParts.Add(Piece);
    }
    FVector Roof(0);
    auto* Bar=bRender ? PoliceLightBar(Variant,Roof) : nullptr;
    if (Bar && !LightBar)
    {
        LightBar=NewObject<UStaticMeshComponent>(this);
        LightBar->SetupAttachment(Body);
        LightBar->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        LightBar->SetCanEverAffectNavigation(false);
        LightBar->RegisterComponent();
    }
    if (LightBar)
    {
        LightBar->SetStaticMesh(Bar);
        LightBar->SetRelativeLocation(Roof+FVector(0,0,-14));
    }
    // Selection commits FleetVariant only after the new meshes are complete.
    if (FleetVariant==Variant) ApplyCoat();
    else
    {
        for (const auto& Piece:FleetParts) PaintPiece(Piece,Coat);
        for (const auto& Piece:MotorParts) PaintPiece(Piece,Coat);
    }
    if (!Drawing.IsNone()) UE_LOG(LogTemp,Display,TEXT("PRYORS_SKIN car=%s skin=%s net=%d"),Entry.Label,*Drawing.ToString(),int32(GetNetMode()));
    PrepareFleetPanels(Sources);
    // On authority, SelectFleetCar commits FleetVariant only after this succeeds.
    const auto Performance=GarageTune(Variant,GetNetMode());
    if (FParse::Param(FCommandLine::Get(),TEXT("FleetBalance")))
    {
        const auto& Balance=Performance;
        UE_LOG(LogTemp,Display,TEXT("FLEET_BALANCE %s front=%.2f height=%.2f inertia=%.2f"),Entry.Slug,Balance.FrontShare,Balance.CentreHeight,Balance.YawInertia);
    }
    UE_LOG(LogTemp,Display,TEXT("PRYORS_FLEET selected=%s wheels=%d doors=%d length=%.0f width=%.0f speed=%.0f net=%d kmh=%.0f launch=%.2f falloff=%.3f brake=%.2f"),
        Entry.Slug,FleetWheels.Num(),FleetDoors.Num(),Extent.X*2,Extent.Y*2,Performance.ForwardSpeed,int32(GetNetMode()),
        Performance.ForwardSpeed*.036f,Performance.Launch,Performance.Falloff,Performance.ServiceBrake());
    return true;
}

const UStaticMeshComponent* APryorsCar::RiderBar() const
{
    return IsMotorcycle() && FleetParts.IsValidIndex(4) ? FleetParts[4].Get() : nullptr;
}

void APryorsCar::MoveFleetParts(float Dt)
{
    const float VisibleSpeed=DriverSpeed();
    const float VisibleRack=Predicting ? Forecast.Rack : Rack;
    const float VisibleSlip=Predicting ? Forecast.Slip : Slip;
    const bool Locked=Predicting ? PendingRoad.Last().Brake && !Forecast.Wheels.Burnout : bRearLocked;
    const bool Spinning=Predicting ? Forecast.Wheels.Burnout : bBurnout;
    const double Heading=Predicting ? SmoothYaw : GetActorRotation().Yaw;
    const double DeltaYaw=FMath::DegreesToRadians(FRotator::NormalizeAxis(Heading-WheelLastYaw));
    WheelLastYaw=Heading;
    WheelAngles.SetNumZeroed(FleetWheels.Num());
    const bool Free=!IsMotorcycle() && GetActorUpVector().Z<.5;
    const auto Tune=DriveTune();
    if (Free)
    {
        const float Pedal=Driver && Running() && !Locked ? Gas : 0.f;
        const double Target=Pedal*(Pedal<0 ? 850. : 1700.);
        FreeDriveSpeed=FMath::FInterpConstantTo(FreeDriveSpeed,Target,double(Dt),
            Locked ? 6000. : Pedal!=0 ? 2850. : 1250.);
    }
    else FreeDriveSpeed=VisibleSpeed;
    auto SteeringAt=[&](const FVector& Hub,bool bFront) -> double
    {
        const double Lock=Driver && !Free && !IsMotorcycle() ?
            (Predicting && Forecast.Wheels.Rolling ? Forecast.Wheels.Lock :
            HasAuthority() && RoadState.Rolling ? RoadState.Lock :
            (VisibleSpeed==0 ? Handwheel : VisibleRack)*PryorsRoad::LockLimit(VisibleSpeed,
                FMath::Clamp(FMath::Abs(VisibleSpeed)/(VisibleSpeed<0 ? Tune.ReverseSpeed : Tune.ForwardSpeed),0.f,1.f),
                PryorsRoad::Chassis(FleetVariant))) : 0.;
        return !bFront ? 0. : IsMotorcycle()
            ? PryorsBike::Curve(VisibleSpeed,VisibleSpeed==0 ? Handwheel : VisibleRack,DriveTune(),PryorsBike::Grip(TyreFlats())).Fork
                +FMath::DegreesToRadians(.65f*FMath::Clamp(VisibleSlip,-18.f,18.f))*FMath::Clamp(-VisibleSlip*VisibleRack,0.f,1.f)
            : Driver && !Free ? FMath::Atan2(Tune.Wheelbase*FMath::Sin(Lock),Tune.Wheelbase*FMath::Cos(Lock)-Hub.Y*FMath::Sin(Lock))
            : (Free || VisibleSpeed==0 ? Handwheel : VisibleRack)*.54;
    };
    WorkshopYaw=0.;
    if (Workshop.Tuned() && FleetVariant!=KoukiVariant)
        for (const auto& H:FleetHubs)
            if (H.X>0) WorkshopYaw=FMath::Max(WorkshopYaw,FMath::Abs(FMath::RadiansToDegrees(SteeringAt(H,true))));
    for (int32 Index=0;Index<FleetWheels.Num();++Index)
    {
        const auto& Wheel=FleetWheels[Index];
        const FVector Hub=WheelHub(Index);
        const bool bFront=Hub.X>0;
        const double Steer=SteeringAt(Hub,bFront);
        const float Sink=TyreSink.IsValidIndex(Index) ? TyreSink[Index] : 0.f;
        const double RadiusCm=FMath::Max(15.,Hub.Z+14.-Sink);
        // Project chassis translation and rotation onto this tyre's rolling direction.
        const double Travel=VisibleSpeed*Dt*FMath::Cos(FMath::DegreesToRadians(double(VisibleSlip))-Steer)
            +DeltaYaw*(Hub.X*FMath::Sin(Steer)-Hub.Y*FMath::Cos(Steer));
        double& Pitch=WheelAngles[Index];
        const bool Driven=bFront ? Tune.FrontDrive>0.f : Tune.FrontDrive<1.f;
        if (Free && Driven)
            Pitch=FMath::Fmod(Pitch-FMath::RadiansToDegrees(FreeDriveSpeed*Dt/RadiusCm),360.);
        else if (Spinning && !bFront)
            Pitch=FMath::Fmod(Pitch-FMath::RadiansToDegrees(1350.*Dt/RadiusCm),360.);
        else if (!Free && (bFront || !Locked) && VisibleSpeed!=0)
            Pitch=FMath::Fmod(Pitch-FMath::RadiansToDegrees(Travel/RadiusCm),360.);
        const float Lift=TyreLift.IsValidIndex(Index) ? TyreLift[Index] : 0.f;
        const FVector Centre=Hub+FVector(0,0,Lift+WheelStroke(Index));
        double Yaw=FMath::RadiansToDegrees(Steer);
        if (bFront && RiderBar())
        {
            // Share the visible steering stop. Keep the simulation and tyre travel independent.
            const double Slow=1.-FMath::SmoothStep(950.,1800.,FMath::Abs(double(VisibleSpeed)));
            const double Road=Yaw/FMath::Sqrt(1.+FMath::Square(Yaw/10.5));
            const double Parking=Yaw/FMath::Sqrt(1.+FMath::Square(Yaw/23.));
            Yaw=FMath::Lerp(Road,Parking,Slow);
            FleetParts[4]->SetRelativeRotation(FRotator(0,Yaw,0));
        }
        if (FleetVariant==KoukiVariant)
            PryorsKoukiParts::PoseWheel(*Wheel,Workshop,Centre,Pitch,Yaw,TyreState(Index)==PryorsTyres::State::Rim);
        else if (IsFourWheeled(FleetVariant) && (Workshop.Tuned() || Wheel->GetRelativeScale3D().Y!=1.))
        {
            const auto& Axle=bFront ? Workshop.Front : Workshop.Rear;
            const auto M=WorkshopMeasure(FleetVariant,bFront);
            const bool Bare=TyreState(Index)==PryorsTyres::State::Rim;
            const double Scale=M.Width>0. ? 1.+Axle.Width*.1/M.Width : 1.;
            const double Angle=FMath::DegreesToRadians(Axle.Camber*.1);
            const double Radius=Bare ? M.Rim+Axle.Diameter*.127 : M.Radius;
            const double Shoulder=Bare ? M.Width*.41 : Workshop.Tire ? M.Width*8.58/22.1 : M.Shoulder;
            const double Contact=Shoulder*Scale*FMath::Abs(FMath::Sin(Angle))+Radius*FMath::Cos(Angle)-(Bare ? M.Rim : M.Radius);
            const FTransform FitPose=WorkshopRide();
            const FQuat Tilt(FVector::ForwardVector,Hub.Y>0 ? -Angle : Angle);
            const FQuat Spin=FRotator(0,Yaw,0).Quaternion()*Tilt*FRotator(Pitch,0,0).Quaternion();
            Wheel->SetRelativeTransform(FTransform(FitPose.GetRotation().Inverse()*Spin,
                FitPose.InverseTransformPosition(Centre+FVector(0,0,Contact)),FVector(1.,Scale,1.)));
        }
        else Wheel->SetRelativeLocationAndRotation(Centre,FRotator(Pitch,Yaw,0));
    }
    if (const int32 Leaves=DoorLeaves(FleetVariant); Leaves && FleetParts.Num()==PartCount(FleetVariant))
    {
        const bool Occupied[]={Occupant(0)!=nullptr,Occupant(1)!=nullptr,Occupant(2)!=nullptr};
        const int32 Riders=int32(Occupied[0])+int32(Occupied[1])+int32(Occupied[2]);
        // The rear passenger sits on the right, with a second hinge for left-side access. In a coupe
        // they share the front doors, so each leaf takes the widest swing asked of it.
        double Open[4]={};
        for (int32 I=0;I<3;++I)
        {
            const bool Left=I==0 || (I==2 && bRearAccessLeft);
            if (Riders!=DoorRiders && Occupied[I]!=DoorOccupied[I])
            {
                DoorTime[I]=1.f;
                // Exit audio arrives with the server event, independently of seat replication.
                if (Occupied[I]) SoundSideDoor(!Left,true);
            }
            DoorOccupied[I]=Occupied[I];
            const bool Moving=DoorTime[I]>0.f;
            DoorTime[I]=FMath::Max(0.f,DoorTime[I]-Dt);
            if (Moving && DoorTime[I]==0.f && Occupied[I]) SoundSideDoor(!Left,false);
            const float Swing=FMath::Sin(PI*DoorTime[I]);
            double& Leaf=Open[I==2 ? (Leaves==4 ? 2 : 0)+(Left ? 0 : 1) : I];
            Leaf=FMath::Max(Leaf,60.*Swing*Swing);
        }
        for (int32 I=0;I<Leaves;++I) FleetParts[6+I]->SetRelativeRotation(FRotator(0,I%2 ? -Open[I] : Open[I],0));
        DoorRiders=Riders;
    }
    if (HasCargoDoors(FleetVariant) && FleetParts.Num()==PartCount(FleetVariant))
    {
        // The side doors slide with the rear leaves: out of the frame first, then back along the body.
        // Same numbers as Tools/Atelier/CarBody/cars/proxity/motion.py, which checks them against the mesh.
        const double Travel=OpenAngle/68.;
        const double Out=9.*FMath::SmoothStep(0.,.22,Travel), Back=84.*FMath::SmoothStep(.132,1.,Travel);
        for (int32 I=0;I<2;++I) FleetParts[FirstSlidingPart+I]->SetRelativeLocation(SlideAnchors[I]+FVector(-Back,I ? Out : -Out,0));
    }
    for (const auto& Door:FleetDoors)
    {
        const double Travel=OpenAngle/68.;
        if (HasCargoDoors(FleetVariant))
        {
            const double Side=Door->GetRelativeLocation().Y>0 ? 1. : -1.;
            Door->SetRelativeRotation(FRotator(0,-Side*112.*Travel,0));
            continue;
        }
        // OpenAngle stays in the replicated 0..68 range used for receiving bags.
        const double Pitch=HasTailgate(FleetVariant) ? FMath::RadiansToDegrees(1.56) :
            (IsMotorcycle() || HasDoorParts(FleetVariant)) ? -55. : -40.;
        Door->SetRelativeRotation(FRotator(Pitch*Travel*EngineEnd(),0,0));
    }
}
