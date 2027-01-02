#include "PryorsTestTown.h"
#include "PryorsSceneryMesh.h"
#include "PryorsFFAScene.h"
#include "PryorsFieldCache.h"
#include "PryorsShopGlass.h"
#include "PryorsGameMode.h"
#include "PryorsCar.h"
#include "GameFramework/Pawn.h"
#include "PryorsTownLootRules.h"
#include "PryorsFieldGrid.h"
#include "EngineUtils.h"
#include "PryorsScenery.h"
#include "PryorsCedarEstate.h"
#include "PryorsMarket.h"
#include "PryorsMarketPlan.h"
#include "Heists/PryorsJewellerAccess.h"
#include "Heists/PryorsJewellerDisplay.h"
#include "PryorsLegendaryJeweller.h"
#include "PryorsJewellerStock.h"
#include "PryorsPurpleJeweller.h"
#include "PryorsLegendaryEntrance.h"
#include "PryorsWatchmakerLoot.h"
#include "PryorsWatchmakerPlan.h"
#include "PryorsValuables.h"
#include "PryorsDumpster.h"
#include "PryorsAlpha.h"
#include "PryorsBodyMesh.h"
#include "PryorsStreet.h"
#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"
#include "PryorsContact.h"
#include "PryorsNeighbourhoodPlan.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "PryorsText.h"
#include "PryorsWeaponDesigns.h"

namespace PryorsHeistAdmin { const TCHAR* PieceName(int32 Model); }

namespace PryorsTestTownParts
{
    constexpr double Wall=20;

    // Size in cm for a block, scale for a facade module.
    struct FPart
    {
        const TCHAR* Type;
        int32 Shape;
        const TCHAR* Finish;
        bool bSolid;
        FVector At,Size;
        FRotator Angle;
    };
    TConstArrayView<FPart> Blocks()
    {
        static const FPart List[]={
#define CITY_BOX(Type,Shape,Finish,Solid,X,Y,Z,W,D,H,Yaw,Pitch,Roll) {TEXT(#Type),Shape,TEXT(#Finish),Solid!=0,FVector(X,Y,Z),FVector(W,D,H),FRotator(Pitch,Yaw,Roll)},
#include "PryorsTestTownBuildings.inl"
        };
        return List;
    }
    TConstArrayView<FPart> Modules()
    {
        static const FPart List[]={
#define CITY_KIT(Type,Module,X,Y,Z,W,D,H,Yaw) {TEXT(#Type),0,TEXT(#Module),false,FVector(X,Y,Z),FVector(W,D,H),FRotator(0,Yaw,0)},
#include "PryorsTestTownBuildings.inl"
        };
        return List;
    }

    struct FBuilder
    {
        AActor& Owner;
        UStaticMesh* Cube;
        TMap<FName,UInstancedStaticMeshComponent*> Solids,Paints;
        TMap<FName,UInstancedStaticMeshComponent*> Props;
        // Modelled buildings, one batch per type. Null while the type has not been imported.
        TMap<FName,UInstancedStaticMeshComponent*> Models;
        // Blocks and facade modules of the city buildings, by district so the engine hides what is out of view.
        TMap<FString,UInstancedStaticMeshComponent*> City;

        // The town uses the finishes of the city maps. Only what the cities lack comes from the palette.
        // Looked up once per colour and use: hundreds of blocks share a handful of materials.
        TMap<FString,FString> Painted;
        const FString& Paint(const FString& Finish,bool bSloped=false,bool bRound=false)
        {
            FString& Path=Painted.FindOrAdd(FString::Printf(TEXT("%s%d%d"),*Finish,bSloped,bRound));
            if (Path.IsEmpty()) Path=FindPaint(Finish,bSloped,bRound);
            return Path;
        }
        static FString FindPaint(const FString& Finish,bool bSloped,bool bRound)
        {
            static const TMap<FString,FString> City={
                {TEXT("paving"),TEXT("biscuit")},{TEXT("road"),TEXT("shale")},{TEXT("foam"),TEXT("cloud")},
                {TEXT("brick"),TEXT("shade")},{TEXT("roof"),TEXT("tile")},{TEXT("red"),TEXT("salmon")},
                {TEXT("ochre"),TEXT("sand")},{TEXT("timber"),TEXT("bark")},{TEXT("slate"),TEXT("garage")}};
            // Textured version of the same colour, once Tools/import_town_surfaces.py has brought it into Unreal.
            const TCHAR* Kind=bSloped ? TEXT("Roof") : Finish==TEXT("road") ? TEXT("Asphalt") : Finish==TEXT("paving") ? TEXT("Paving") :
                Finish==TEXT("brick") ? TEXT("Brick") : TEXT("Wall");
            const auto* Known=City.Find(Finish);
            const FString Colour=Known ? *Known : Finish;
            const FString Rich=FString::Printf(TEXT("/Game/Pryors/Art/Town/MI_Town_%s_%s"),Kind,*Colour);
            // The textures are laid flat on each face, so round pieces keep the plain colour.
            if (!bRound && FPackageName::DoesPackageExist(Rich)) return Rich+TEXT(".")+FPackageName::GetShortName(Rich);
            const TCHAR* Folder=Colour==TEXT("floor") || Colour==TEXT("steel") ? TEXT("Palette") : TEXT("Clay");
            return FString::Printf(TEXT("/Game/Pryors/Art/%s/M_%s.M_%s"),Folder,*Colour,*Colour);
        }
        UInstancedStaticMeshComponent* Batch(UStaticMesh* Mesh,const TCHAR* Finish,bool bSolid)
        {
            auto* Parts=NewObject<UInstancedStaticMeshComponent>(&Owner);
            // Static: a movable base would make clients send positions relative to an actor the server cannot name.
            Parts->SetMobility(EComponentMobility::Static);
            Parts->SetupAttachment(Owner.GetRootComponent());
            Parts->SetStaticMesh(Mesh);
            if (Finish)
                if (auto* Material=LoadObject<UMaterialInterface>(nullptr,*Paint(Finish)))
                    Parts->SetMaterial(0,Material);
            Parts->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
            Parts->SetGenerateOverlapEvents(false);
            Parts->SetCanEverAffectNavigation(false);
            Parts->SetCastShadow(bSolid);
            Parts->RegisterComponent();
            return Parts;
        }
        void Box(FVector Center,FVector Size,const TCHAR* Finish,bool bSolid=true,double Yaw=0)
        {
            auto*& Parts=(bSolid ? Solids : Paints).FindOrAdd(FName(Finish));
            if (!Parts) Parts=Batch(Cube,Finish,bSolid);
            Parts->AddInstance(FTransform(FRotator(0,Yaw,0),Center,Size/100.));
        }
        // Lines over streets over lawns over paving over yards, a few millimetres apart, so they never flicker.
        void Ground(double X,double Y,double W,double D,const TCHAR* Finish)
        {
            const FStringView Name(Finish);
            if (Name==TEXTVIEW("concrete")) { Yard(X,Y,.8,W,D,TEXT("Concrete")); return; }
            if (Name==TEXTVIEW("setts")) { Yard(X,Y,1.25,W,D,TEXT("Setts")); return; }
            if (Name==TEXTVIEW("turf")) { Yard(X,Y,1.8,W,D,TEXT("Pad")); return; }
            Box({X,Y,Name==TEXTVIEW("foam") ? 2.6 : Name==TEXTVIEW("road") ? 2.1 : 1.6},{W,D,.4},Finish,false);
        }
        // Grounds of the neighbourhood. Their materials read the place and size of each piece in metres, as in FSite::Floor.
        void Yard(double X,double Y,double Z,double W,double D,const TCHAR* Kind)
        {
            const FString Material=FString::Printf(TEXT("/Game/Pryors/Environments/Ground/M_Ground_%s.M_Ground_%s"),Kind,Kind);
            auto*& Parts=Paints.FindOrAdd(FName(*Material));
            if (!Parts)
            {
                Parts=Batch(Cube,nullptr,false);
                Parts->SetNumCustomDataFloats(9);
                if (auto* Look=LoadObject<UMaterialInterface>(nullptr,*Material)) Parts->SetMaterial(0,Look);
            }
            const float Data[]={float(X/100),float(Y/100),float(W/100),float(D/100),0,0,0,0,0};
            Parts->SetCustomData(Parts->AddInstance(FTransform(FQuat::Identity,FVector(X,Y,Z),FVector(W,D,.4)/100)),MakeArrayView(Data));
        }
        void Solid(double X,double Y,double Base,double W,double D,double H,const TCHAR* Finish)
        {
            Box({X,Y,Base+H*.5},{W,D,H},Finish);
        }
        void Room(const TCHAR* Sign,double X,double Y,double W,double D,double H,int32 Door,double Gap,double Back,const TCHAR* Finish,const TCHAR* Trim)
        {
            // One stretch of wall, along the side from A to B and from Low to High.
            const auto Stretch=[&](int32 Side,double A,double B,double Low,double High,const TCHAR* Paint,double Thick=Wall)
            {
                if (B-A<1 || High-Low<1) return;
                const double Sense=Side<2 ? 1. : -1., Mid=(A+B)*.5, Up=(Low+High)*.5;
                if (Side%2==0) Box({X+Sense*(W-Wall)*.5,Y+Mid,Up},{Thick,B-A,High-Low},Paint);
                else Box({X+Mid,Y+Sense*(D-Wall)*.5,Up},{B-A,Thick,High-Low},Paint);
            };
            const double Head=FMath::Min(H-20.,Gap>300. ? 340. : 240.);
            for (int32 Side=0;Side<4;++Side)
            {
                const double Half=(Side%2==0 ? D : W-2*Wall)*.5;
                const double Open=(Side==Door ? Gap : Side==(Door+2)%4 ? Back : 0.)*.5;
                if (Open<=0) { Stretch(Side,-Half,Half,0,H,Finish); continue; }
                Stretch(Side,-Open,Open,Head,H,Finish);
                for (double Hand : {-1.,1.})
                {
                    const double Near=Hand*Open, Far=Hand*Half, Middle=(Near+Far)*.5;
                    const double A=FMath::Min(Near,Far), B=FMath::Max(Near,Far);
                    // A window beside the front door, at a height to lean out and shoot.
                    if (Side!=Door || B-A<260) { Stretch(Side,A,B,0,H,Finish); continue; }
                    const double L=Middle-70, R=Middle+70;
                    Stretch(Side,A,L,0,H,Finish);
                    Stretch(Side,R,B,0,H,Finish);
                    Stretch(Side,L,R,0,110,Finish);
                    Stretch(Side,L,R,215,H,Finish);
                }
            }
            Box({X,Y,H+10},{W,D,20},Trim);
            // Painted band under the roof, without collision, standing 2 cm off each wall.
            for (double S : {-1.,1.})
            {
                Box({X+S*(W*.5+1),Y,H-12},{2,D+4,24},Trim,false);
                Box({X,Y+S*(D*.5+1),H-12},{W+4,2,24},Trim,false);
            }
            if (!*Sign) return;
            const double Sense=Door<2 ? 1. : -1.;
            const FVector Out=Door%2==0 ? FVector(Sense,0,0) : FVector(0,Sense,0);
            // Above the awning, and in front of the stone belt of the building, which stands 11 cm out.
            Label(Sign,FVector(X,Y,Head+112)+Out*((Door%2==0 ? W : D)*.5+13),Out.Rotation().Yaw,46);
        }
        void Label(const TCHAR* Sign,const FVector& At,double Yaw,float Size)
        {
            auto* Text=NewObject<UTextRenderComponent>(&Owner);
            Text->SetupAttachment(Owner.GetRootComponent());
            Text->SetRelativeLocation(At);
            Text->SetRelativeRotation(FRotator(0,Yaw,0));
            Text->SetHorizontalAlignment(EHTA_Center);
            Text->SetVerticalAlignment(EVRTA_TextCenter);
            const bool bDarkEnamel=FStringView(Sign)==TEXTVIEW("PHARMACY") || FStringView(Sign)==TEXTVIEW("Electronics") ||
                FStringView(Sign)==TEXTVIEW("MARKET");
            Text->SetTextRenderColor(bDarkEnamel || FStringView(Sign)==TEXTVIEW("Jewelry Store") ? FColor(243,227,195) : FColor(9,24,46));
            Text->SetWorldSize(Size);
            Text->RegisterComponent();
            PryorsText::Sign(*Text,Sign);
        }
        // Same meshes, finishes and viewing distances as the city maps, see Tools/build_porto_gaia.py.
        void CityPart(const FString& Mesh,const TCHAR* Material,const FTransform& Where,bool bSolid,bool bShadow,float Reach)
        {
            constexpr double District=6000;
            const FVector At=Where.GetLocation();
            const FString Key=FString::Printf(TEXT("%s %s %d %d %d %d"),*Mesh,Material,bSolid,bShadow,
                FMath::FloorToInt32(At.X/District),FMath::FloorToInt32(At.Y/District));
            auto** Known=City.Find(Key);
            if (!Known)
            {
                auto* Shape=LoadObject<UStaticMesh>(nullptr,*Mesh);
                Known=&City.Add(Key,Shape ? Batch(Shape,nullptr,bSolid) : nullptr);
                if (auto* Parts=*Known)
                {
                    // An empty name keeps the material of the model.
                    if (*Material)
                        if (auto* Paint=LoadObject<UMaterialInterface>(nullptr,Material)) Parts->SetMaterial(0,Paint);
                    Parts->SetCastShadow(bShadow);
                    if (Reach>0) Parts->SetCullDistances(int32(Reach*85),int32(Reach*100));
                }
            }
            if (*Known) (*Known)->AddInstance(Where);
        }
        void Building(const TCHAR* Type,double X,double Y,double Yaw)
        {
            const FTransform Base(FRotator(0,Yaw,0),FVector(X,Y,0));
            const FName Key(Type);
            auto** Known=Models.Find(Key);
            if (!Known)
            {
                // Made by Tools/import_town_buildings.py, with its own collision. Until then the blocks below stand in for it.
                const FString Package=FString::Printf(TEXT("/Game/Pryors/Art/Town/SM_Town_%s"),Type);
                auto* Mesh=FPackageName::DoesPackageExist(Package) ? LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".SM_Town_")+Type)) : nullptr;
                Known=&Models.Add(Key,Mesh ? Batch(Mesh,nullptr,true) : nullptr);
            }
            if (*Known) { (*Known)->AddInstance(Base); return; }
            BuildingParts(Type,Base);
        }
        void BuildingParts(const TCHAR* Type,const FTransform& Base,bool bOpen=false)
        {
            const FStringView Wanted(Type);
            for (const auto& Part : Blocks())
            {
                if (Wanted!=Part.Type) continue;
                FVector Centre=Part.At,Size=Part.Size;
                if (bOpen && Centre.Z<550)
                {
                    if (!Part.bSolid) continue;
                    // The lower storey is a walkable room. Keep the original upper walls and roof.
                    const double Top=Centre.Z+Size.Z*.5;
                    Size.Z=Top-320;
                    Centre.Z=320+Size.Z*.5;
                }
                const FTransform Where=FTransform(Part.Angle,Centre,Size/100.)*Base;
                const double Large=FMath::Max3(Part.Size.X,Part.Size.Y,Part.Size.Z), Wide=FMath::Max(Part.Size.X,Part.Size.Y);
                const bool bSmall=!Part.bSolid && Large<450;
                const TCHAR* Mesh=Part.Shape==0 ? TEXT("/Engine/BasicShapes/Cube.Cube") :
                    Part.Shape==2 ? TEXT("/Game/Pryors/Art/Clay/SM_Pebble.SM_Pebble") :
                    Part.bSolid || Wide>1400 ? TEXT("/Engine/BasicShapes/Cylinder.Cylinder") : TEXT("/Game/Pryors/Art/Clay/SM_Reed.SM_Reed");
                CityPart(Mesh,*Paint(Part.Finish,!FMath::IsNearlyZero(Part.Angle.Pitch),Part.Shape!=0),Where,Part.bSolid,!bSmall,bSmall ? 230.f : 0.f);
            }
            for (const auto& Part : Modules())
            {
                if (Wanted!=Part.Type) continue;
                const FStringView Name(Part.Finish);
                if (bOpen && Name.StartsWith(TEXTVIEW("Door"))) continue;
                const bool bRoof=Name.StartsWith(TEXTVIEW("Rooftile")) || Name.StartsWith(TEXTVIEW("Clay"));
                const float Reach=bRoof ? 0.f : Name.StartsWith(TEXTVIEW("Window")) ? 185.f : Name.StartsWith(TEXTVIEW("Door")) ? 125.f : 195.f;
                CityPart(FString::Printf(TEXT("/Game/Pryors/Art/Foz/SM_Street_%s.SM_Street_%s"),Part.Finish,Part.Finish),
                    TEXT("/Game/Pryors/Art/Foz/M_Street.M_Street"),FTransform(Part.Angle,Part.At,Part.Size)*Base,false,bRoof,Reach);
            }
        }
        // An approved model with its own material and collision.
        void Model(const FString& Package,const FTransform& Where,bool bSolid,bool bShadow=true,float Reach=0)
        {
            if (Owner.HasAuthority())
            {
                if (Package.EndsWith(TEXT("/Pharmacy/SM_PharmacyHall")))
                    APryorsShopGlass::Install(*Owner.GetWorld(),EPryorsShopGlassPreset::Pharmacy,Where*Owner.GetActorTransform());
                else if (Package.EndsWith(TEXT("/Electronics/SM_ElectronicsHall")))
                    APryorsShopGlass::Install(*Owner.GetWorld(),EPryorsShopGlassPreset::Electronics,Where*Owner.GetActorTransform());
                else if (Package.EndsWith(TEXT("/CornerMarket/SM_MarketHall")))
                    APryorsShopGlass::Install(*Owner.GetWorld(),EPryorsShopGlassPreset::MarketHall,Where*Owner.GetActorTransform());
                else if (Package.EndsWith(TEXT("/CornerMarket/SM_CornerMarket")))
                    APryorsShopGlass::Install(*Owner.GetWorld(),EPryorsShopGlassPreset::CornerMarket,Where*Owner.GetActorTransform());
                else if (Package.EndsWith(TEXT("/PurpleJeweller/Gallery/SM_PJ_Gallery")))
                    APryorsShopGlass::Install(*Owner.GetWorld(),EPryorsShopGlassPreset::PurpleJeweller,Where*Owner.GetActorTransform());
                else if (Package.EndsWith(TEXT("/LegendaryJeweller/SM_LegendaryHall")))
                    APryorsShopGlass::Install(*Owner.GetWorld(),EPryorsShopGlassPreset::LegendaryJeweller,Where*Owner.GetActorTransform());
            }
            // The cabinet glass and House Y's furniture atlas use regular static mesh shaders.
            if (Package.StartsWith(TEXT("/Game/Pryors/Environments/HouseY/")) ||
                Package.EndsWith(TEXT("/PurpleJeweller/Gallery/SM_PJ_Gallery")) ||
                Package.EndsWith(TEXT("/LegendaryJeweller/SM_LegendaryHall")) ||
                Package.EndsWith(TEXT("/Electronics/SM_ElectronicsHall")))
            {
                if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Package))
                    Single(Mesh,Where,bSolid,Reach*100.f)->SetCastShadow(bShadow);
                return;
            }
            CityPart(Package,TEXT(""),Where,bSolid,bShadow,Reach);
        }
        // A box nobody sees. Without bShots only people, the camera and thrown objects stop at it, as at the bars of a plot.
        UInstancedStaticMeshComponent* Veils[2]={};
        void Veil(const FTransform& Where,bool bShots=true)
        {
            auto*& Parts=Veils[bShots];
            if (!Parts)
            {
                Parts=Batch(Cube,nullptr,true);
                Parts->SetVisibility(false);
                Parts->SetCastShadow(false);
                if (!bShots)
                {
                    Parts->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
                    Parts->SetCollisionObjectType(ECC_WorldStatic);
                    Parts->SetCollisionResponseToAllChannels(ECR_Ignore);
                    for (const auto Channel : {ECC_Pawn,ECC_Camera,PryorsThrown}) Parts->SetCollisionResponseToChannel(Channel,ECR_Block);
                }
            }
            Parts->AddInstance(Where);
        }
        // The low wall with bars of the plots, put together as OpenWall in PryorsNeighbourhood.cpp does it.
        // The invisible barrier above it belongs to the raids and stays there.
        TMap<FIntPoint,FVector> FenceEnds;
        void Fence(double X0,double Y0,double X1,double Y1,int32 Bays)
        {
            constexpr double Bay=532, Low=120, High=300;
            const FString Path(TEXT("/Game/Pryors/Environments/Neighbourhood/SM_PlotWall_"));
            const FVector From(X0,Y0,0), To(X1,Y1,0);
            const double Long=FVector::Dist(From,To), Each=Long/Bays;
            const FVector Way=(To-From)/Long;
            const FQuat Turn(FRotator(0,Way.Rotation().Yaw-90,0));
            for (int32 I=0;I<Bays;++I)
            {
                const FVector Middle=From+Way*((I+.5)*Each);
                const FTransform Piece(Turn,Middle,FVector(1,Each/Bay,1));
                Model(Path+TEXT("Base"),Piece,true);
                Model(Path+TEXT("Bars"),Piece,false);
                Model(Path+TEXT("Post"),FTransform(Turn,Middle),true);
            }
            // Every second one turned, so the marks do not repeat.
            for (int32 I=1;I<Bays;++I) Model(Path+TEXT("Pillar"),FTransform(Turn*FQuat(FRotator(0,I%2 ? 180 : 0,0)),From+Way*(I*Each)),true);
            // Which way the walls leave each end.
            FenceEnds.FindOrAdd(FIntPoint(int32(X0),int32(Y0)),FVector::ZeroVector)+=Way;
            FenceEnds.FindOrAdd(FIntPoint(int32(X1),int32(Y1)),FVector::ZeroVector)-=Way;
            Veil(FTransform(Turn,(From+To)*.5+FVector(0,0,(Low+High)*.5),FVector(34,Long,High-Low)/100),false);
        }
        // A corner where two walls meet, a pillar where one ends. After every Fence.
        void CloseFences()
        {
            for (const auto& [At,Ways] : FenceEnds)
            {
                const double Hand=Ways.X*Ways.Y;
                const bool bCorner=FMath::Abs(Hand)>.5;
                Model(FString(TEXT("/Game/Pryors/Environments/Neighbourhood/SM_PlotWall_"))+(bCorner ? TEXT("Corner") : TEXT("Pillar")),
                    FTransform(FRotator(0,bCorner ? (Hand>0 ? 90 : -90) : Ways.Rotation().Yaw-90,0),FVector(At.X,At.Y,0)),true);
            }
        }
        // The first house of the neighbourhood, from its own plan. Its front door stays open and nothing in it can be taken.
        void Home(double X,double Y,double Yaw)
        {
            using namespace PryorsNeighbourhoodPlan;
            // Middle of the rooms in the plot of the house, in metres.
            constexpr double MidX=-5.5, MidY=-6.5;
            const FTransform Place(FRotator(0,Yaw,0),FVector(X,Y,0));
            const auto At=[&](double A,double B,double Z) { return FVector(A-MidX,B-MidY,Z)*100; };
            const auto Block=[&](double X0,double Y0,double X1,double Y1,double Low,double High)
            {
                if (X1-X0<.001 || Y1-Y0<.001 || High-Low<.001) return;
                Veil(FTransform(FQuat::Identity,At((X0+X1)/2,(Y0+Y1)/2,(Low+High)/2),FVector(X1-X0,Y1-Y0,High-Low))*Place);
            };
            for (const auto& M : FirstData.Meshes)
                Model(TEXT("/Game/Pryors/Environments/Homes/First/SM_First")+FString(ANSI_TO_TCHAR(M.Name)),
                    FTransform(FRotator(0,M.Turn,0),At(M.X,M.Y,M.Z))*Place,false,M.bShade,M.Reach);
            for (const auto& S : FirstData.Solids) Block(S.At.X0,S.At.Y0,S.At.X1,S.At.Y1,S.Z,S.Z+S.High);
            const double Ceil=FirstData.Ceil;
            for (const auto& W : FirstHome.Walls)
            {
                const bool bAlongX=W.X1-W.X0>W.Y1-W.Y0;
                const auto Part=[&](double A,double B,double Low,double High)
                {
                    if (bAlongX) Block(A,W.Y0,B,W.Y1,Low,High); else Block(W.X0,A,W.X1,B,Low,High);
                };
                double Done=bAlongX ? W.X0 : W.Y0;
                for (int32 I=0;I<W.Count;++I)
                {
                    const auto& O=W.Holes[I];
                    const double A=O.At-O.Wide/2, B=O.At+O.Wide/2;
                    Part(Done,A,0,Ceil);
                    // Windows are shut, doorways are not.
                    if (O.bShutter) Part(A,B,0,O.High);
                    Part(A,B,O.High,Ceil);
                    Done=B;
                }
                Part(Done,bAlongX ? W.X1 : W.Y1,0,Ceil);
            }
            for (const auto& R : FirstHome.Roofs)
            {
                Block(R.X0,R.Y0,R.X1,R.Y1,Ceil,Ceil+.1);
                const double Half=(R.Y1-R.Y0)/2, Run=FMath::Sqrt(Half*Half+R.Ridge*R.Ridge);
                for (double Hand : {-1.,1.})
                    Veil(FTransform(FQuat::FindBetweenNormals(FVector::UpVector,FVector(0,Hand*R.Ridge,Half).GetSafeNormal()),
                        At((R.X0+R.X1)/2,(R.Y0+R.Y1)/2+Hand*Half/2,Ceil+.1+R.Ridge/2),FVector(R.X1-R.X0,Run,.1))*Place);
            }
            for (const auto& L : FirstData.Lamps)
            {
                const FVector Bulb=Place.TransformPosition(At(L.X,L.Y,L.Z));
                Lamp(Bulb.X,Bulb.Y,Bulb.Z,600,40);
            }
        }
        UStaticMeshComponent* Single(UStaticMesh* Mesh,const FTransform& Where,bool bSolid,float Reach)
        {
            auto* Piece=NewObject<UPryorsSceneryMesh>(&Owner);
            Piece->SetMobility(EComponentMobility::Static);
            Piece->SetupAttachment(Owner.GetRootComponent());
            Piece->SetStaticMesh(Mesh);
            Piece->SetRelativeTransform(Where);
            Piece->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
            Piece->SetGenerateOverlapEvents(false);
            Piece->SetCanEverAffectNavigation(false);
            // The walls and the roof already keep the sun out.
            Piece->SetCastShadow(false);
            Piece->SetCullDistance(Reach);
            Piece->RegisterComponent();
            return Piece;
        }
        // Made by Tools/import_town_interiors.py, with its own collision. Without it the room keeps its bare walls.
        void Interior(const TCHAR* Name,double X,double Y)
        {
            const FString Package=FString::Printf(TEXT("/Game/Pryors/Art/Town/SM_Room_%s"),Name);
            if (!FPackageName::DoesPackageExist(Package)) return;
            if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".SM_Room_")+Name))) Single(Mesh,FTransform(FVector(X,Y,0)),true,6000);
        }
        // Warm and without shadows. It goes out from afar.
        void Lamp(double X,double Y,double Z,float Reach,float Candelas,float Specular=.25f)
        {
            auto* Light=NewObject<UPointLightComponent>(&Owner);
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetupAttachment(Owner.GetRootComponent());
            Light->SetRelativeLocation(FVector(X,Y,Z));
            Light->SetCastShadows(false);
            Light->SetIntensityUnits(ELightUnits::Candelas);
            Light->SetIntensity(Candelas);
            Light->SetLightColor(FLinearColor(1.f,.8f,.55f));
            Light->SetAttenuationRadius(Reach);
            Light->SetSourceRadius(12.f);
            Light->SetSpecularScale(Specular);
            Light->MaxDrawDistance=3500.f;
            Light->MaxDistanceFadeRange=800.f;
            Light->RegisterComponent();
        }
        static UStaticMesh* Weapon(const TCHAR* Id)
        {
            for (const auto& Each : WeaponDesigns::Designs)
                if (FCString::Strcmp(Each.Id,Id)==0) return LoadObject<UStaticMesh>(nullptr,*Each.MeshPath());
            return nullptr;
        }
        // A weapon of the game lying on its side, with the middle of its silhouette at X,Y.
        void Gun(const TCHAR* Id,double X,double Y,double Z,double Yaw,bool bFlip)
        {
            auto* Mesh=Weapon(Id);
            if (!Mesh) return;
            const double Side=bFlip ? -1. : 1.;
            const FQuat Lie=FRotator(0,Yaw,0).Quaternion()*FMatrix(FVector(Side,0,0),FVector(0,0,Side),FVector(0,-1,0),FVector::ZeroVector).ToQuat();
            const FBox Bounds=Mesh->GetBoundingBox();
            const FBox Laid=Bounds.TransformBy(FTransform(Lie));
            const FVector Middle=Lie.RotateVector(Bounds.GetCenter());
            Single(Mesh,FTransform(Lie,FVector(X-Middle.X,Y-Middle.Y,Z-Laid.Min.Z)),false,1800);
        }
        // The same, upright on a wall board: X,Y on its face, Z the middle of the silhouette. Its right side rests on the board.
        void Hung(const TCHAR* Id,double X,double Y,double Z,double Yaw)
        {
            auto* Mesh=Weapon(Id);
            if (!Mesh) return;
            const FRotator Turn(0,Yaw,0);
            const FBox Bounds=Mesh->GetBoundingBox();
            const FVector Middle=Bounds.GetCenter();
            // The dots of the board stand a millimetre out of it.
            const FVector Touch=Turn.RotateVector(FVector(Middle.X,Bounds.Max.Y+.3,Middle.Z));
            Single(Mesh,FTransform(Turn,FVector(X,Y,Z)-Touch),false,1800);
        }
        // The final mesh when it has been imported, with its own collision. Until then a plain block of the same size.
        void Prop(const TCHAR* Asset,double X,double Y,double Yaw,double Width,double Depth,double Height,const TCHAR* Finish)
        {
            if (FCString::Strcmp(Asset,TEXT("Dumpster"))==0)
            {
                if (Owner.GetNetMode()!=NM_Client)
                {
                    const FTransform Frame=Owner.GetActorTransform();
                    Owner.GetWorld()->SpawnActor<APryorsDumpster>(Frame.TransformPosition(FVector(X,Y,0)),
                        Frame.TransformRotation(FRotator(0,Yaw,0).Quaternion()).Rotator());
                }
                return;
            }
            const FName Key(Asset);
            auto** Known=Props.Find(Key);
            if (!Known)
            {
                const FString Package=FString::Printf(TEXT("/Game/Pryors/Environments/Interiors/SM_%s"),Asset);
                auto* Mesh=FPackageName::DoesPackageExist(Package) ? LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".SM_")+Asset)) : nullptr;
                Known=&Props.Add(Key,Mesh ? Batch(Mesh,nullptr,true) : nullptr);
            }
            if (*Known) { (*Known)->AddInstance(FTransform(FRotator(0,Yaw,0),FVector(X,Y,0))); return; }
            // Lamps are a post at the back of their footprint, not a slab.
            const bool bPost=Height>400;
            const FVector Offset=FRotator(0,Yaw,0).RotateVector(FVector(bPost ? 10-Depth*.5 : 0.,0,0));
            Box(FVector(X,Y,Height*.5)+Offset,{bPost ? 16. : Depth,bPost ? 16. : Width,Height},Finish,true,Yaw);
        }
    };

#include "PryorsWatchmaker.inl"
#include "PryorsLegendaryJeweller.inl"

    static void Receiver(FBuilder& Town,const FVector& At)
    {
        PryorsNpcPose::SpawnReceiver(Town.Owner,At);
    }

    static void Warehouse(FBuilder& Town)
    {
        // Rear of the market. West faces the village street and the loading door faces the lanes.
        Town.Ground(-7830,-2040,1020,900,TEXT("concrete"));
        Town.Solid(-7330,-2040,0,20,900,450,TEXT("brick"));
        Town.Solid(-7830,-1600,0,980,20,450,TEXT("brick"));
        const auto Portal=[&](FVector Centre,bool bSide,double Left,double Right,double Half)
        {
            const auto Beam=[&](double A,double B,double Low,double High,double Depth,const TCHAR* Paint,bool bBlock)
            {
                const double Mid=(A+B)*.5;
                Town.Box(Centre+FVector(bSide ? Mid : 0.,bSide ? 0. : Mid,(High+Low)*.5),
                    FVector(bSide ? B-A : Depth,bSide ? Depth : B-A,High-Low),Paint,bBlock);
            };
            Beam(-Left,-Half,0,450,20,TEXT("brick"),true);
            Beam(Half,Right,0,450,20,TEXT("brick"),true);
            Beam(-Half,Half,326,450,20,TEXT("brick"),true);
            for (double Side:{-1.,1.})
            {
                const double Edge=Side*(Half+6);
                Beam(Edge-6,Edge+6,0,338,30,TEXT("slate"),false);
                for (int32 I=0;I<3;++I)
                    Beam(Edge-6,Edge+6,14+I*26,26+I*26,31,TEXT("ochre"),false);
            }
            Beam(-Half-15,Half+15,326,360,36,TEXT("slate"),false);
            for (int32 I=0;I<4;++I)
                Beam(-Half,Half,288+I*10,297+I*10,8,TEXT("steel"),true);
        };
        Portal({-8330,-2040,0},false,450,450,192);
        Portal({-7990,-2480,0},true,330,650,230);
        Town.Box({-7830,-2040,460},{1020,900,20},TEXT("slate"));
        // The one-door mesh includes low side vents and a plinth across the second opening.
        // Use the gable, roof panels and awning separately to leave both approaches clear.
        Town.BuildingParts(TEXT("OverWarehouse"),
            FTransform(FRotator(0,-90,0),FVector(-7830,-2040,0),FVector(.90,1020./1400.,1)));
        for (double Side:{-1.,1.})
        {
            Town.Box({-7830,-2040+Side*451,444},{1030,12,16},TEXT("steel"),false);
            Town.Box({-7830+Side*511,-2040,444},{12,900,16},TEXT("steel"),false);
            for (double End:{-1.,1.})
                Town.Box({-7830+Side*506,-2040+End*446,218},{16,16,436},TEXT("slate"),false);
        }
        // Steel ceiling joists and two suspended workshop lights.
        for (double X:{-8240.,-7960.,-7680.,-7400.})
        {
            Town.Box({X,-2040,432},{7,860,36},TEXT("slate"),false);
            Town.Box({X,-2040,414},{20,860,5},TEXT("steel"),false);
        }
        for (double X:{-8060.,-7560.})
            Town.Model(TEXT("/Game/Pryors/Environments/Farm/SM_Light"),FTransform(FVector(X,-2110,344)),false,false);
        const auto Cave=[&](const TCHAR* Name,FVector At,double Yaw)
        {
            // CaveHome and CaveWork are authored for individual components.
            const FString Path=FString::Printf(TEXT("/Game/Pryors/Environments/Cave/SM_Cave%s.SM_Cave%s"),Name,Name);
            if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path))
                Town.Single(Mesh,FTransform(FRotator(0,Yaw,0),At),false,4000);
        };
        Cave(TEXT("Board"),{-7341,-2150,169},180);
        Cave(TEXT("Clock"),{-7341,-2238,198},180);
        Cave(TEXT("Coat"),{-7341,-2350,190},180);
        Cave(TEXT("Shelf"),{-7341,-1856,1},180);
        Town.Veil(FTransform(FQuat::Identity,FVector(-7366,-1856,112),FVector(.48,2.16,2.22)));
        Town.Prop(TEXT("WoodCrate"),-7480,-2382,180,115,90,90,TEXT("timber"));
        Town.Prop(TEXT("WoodCrate"),-7480,-1995,180,115,90,90,TEXT("timber"));
        Town.Model(TEXT("/Game/Pryors/Environments/Neighbourhood/SM_Drums"),
            FTransform(FRotator(0,90,0),FVector(-8245,-1700,1)),true);
        Cave(TEXT("Trolley"),{-8245,-2345,1},25);
        Town.Veil(FTransform(FRotator(0,25,0),FVector(-8245,-2345,51),FVector(.49,.78,1)));
        for (double X:{-7610.,-7730.})
        {
            Cave(TEXT("Crate"),{X,-1680,1},90);
            Town.Veil(FTransform(FQuat::Identity,FVector(X,-1680,51),FVector(1.05,.93,1)));
        }
        Cave(TEXT("WallLamp"),{-7341,-2034,226},180);
        Cave(TEXT("Tools"),{-7635,-1611,203},-90);
        Cave(TEXT("Hose"),{-7820,-1611,1},-90);
        Town.Lamp(-7555,-2080,252,455,19);
        Town.Lamp(-7980,-2230,288,525,39);
        Town.Lamp(-7730,-1780,305,505,20);
    }

    static void StreetBuyer(FBuilder& Town,const FVector& Point=PryorsAlpha::SalePoints[0])
    {
        const FVector Sill=Point+PryorsAlpha::CounterOffset;
        const TCHAR* Truck=TEXT("/Game/Pryors/Equipment/TradeTruck/SM_TradeTruck");
        Town.Model(Truck,FTransform(FRotator(0,90,0),Sill),true);
        Receiver(Town,Sill+FVector(0,0,127));
        for (const int Side : {-1,1})
            Town.Lamp(Sill.X-55,Sill.Y+Side*76,220,225,8,.045f);
        // Spill across the cash and the rear wheel, with a soft reflection on the cab.
        Town.Lamp(Sill.X+155,Sill.Y-248,188,255,9,.055f);
        Town.Lamp(Sill.X+155,Sill.Y+185,235,345,8,.08f);
    }

}

#include "CedarEstateGrounds.inl"
#include "CollectorHouse.inl"
#include "MarketHallGrounds.inl"
#include "ElectronicsGrounds.inl"
#include "PryorsJewellerGallery.inl"
#include "PryorsFFAScene.inl"

TConstArrayView<PryorsTestTown::FPiece> PryorsTestTown::Pieces()
{
    static const FPiece List[]={
#define TOWN_PIECE(Model,X,Y,Base,Yaw,...) {Model,FVector(X,Y,Base),Yaw, __VA_ARGS__},
#include "PryorsTestTownPlan.inl"
#define CEDAR_PIECE(Model,X,Y,Z,Yaw) {Model,CedarEstate::Centre+FVector(X,Y,Z),Yaw,EStock::CedarEstate},
#include "CedarEstatePlan.inl"
#define GALLERY_FIXTURE(Model,X,Y,Base,Yaw) {Model,PryorsLegendaryJeweller::Centre+FVector(X,Y,Base),Yaw,EStock::LegendaryJeweller},
#include "LegendaryGalleryPlan.inl"
        // Three independent checkouts in the hall and two cash machines against its east wall.
        {36,FVector(-10080,12230,4),0,EStock::Default},
        {9,FVector(-10080,12190,109),0,EStock::Default},
        {36,FVector(-9640,12230,4),0,EStock::Default},
        {9,FVector(-9640,12190,109),0,EStock::Default},
        {36,FVector(-9200,12230,4),0,EStock::Default},
        {9,FVector(-9200,12190,109),0,EStock::Default},
        {13,FVector(-8890,12030,4),180,EStock::Default},
        {13,FVector(-8890,12320,4),180,EStock::Default},
    };
    return List;
}

FTransform PryorsTestTown::CashTable()
{
#define TOWN_CASH(X,Y,Yaw) return FTransform(FRotator(0,Yaw,0),FVector(X,Y,0));
#include "PryorsTestTownPlan.inl"
}

void PryorsTestTown::Build(AActor& Owner)
{
    auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    if (!Cube || !Owner.GetRootComponent()) return;
    PryorsTestTownParts::FBuilder Town{Owner,Cube};
#define TOWN_GROUND(X,Y,W,D,Finish) Town.Ground(X,Y,W,D,TEXT(#Finish));
#define TOWN_ROOM(Sign,X,Y,W,D,H,Door,Gap,Back,Finish,Trim) Town.Room(TEXT(Sign),X,Y,W,D,H,Door,Gap,Back,TEXT(#Finish),TEXT(#Trim));
#define TOWN_SOLID(X,Y,Base,W,D,H,Finish) Town.Solid(X,Y,Base,W,D,H,TEXT(#Finish));
#define TOWN_BUILDING(Type,X,Y,Yaw) Town.Building(TEXT(#Type),X,Y,Yaw);
#define TOWN_INTERIOR(Name,X,Y) Town.Interior(TEXT(#Name),X,Y);
#define TOWN_LAMP(X,Y,Z,Reach,Candelas) Town.Lamp(X,Y,Z,Reach,Candelas);
#define TOWN_GUN(Id,X,Y,Z,Yaw,Flip) Town.Gun(TEXT(#Id),X,Y,Z,Yaw,Flip!=0);
#define TOWN_HUNG(Id,X,Y,Z,Yaw) Town.Hung(TEXT(#Id),X,Y,Z,Yaw);
#define TOWN_PROP(Asset,X,Y,Yaw,W,D,H,Finish) Town.Prop(TEXT(#Asset),X,Y,Yaw,W,D,H,TEXT(#Finish));
#define TOWN_MODEL(Folder,Asset,X,Y,Yaw,W,D,H,Solid) Town.Model(TEXT("/Game/Pryors/Environments/" #Folder "/" #Asset),FTransform(FRotator(0,Yaw,0),FVector(X,Y,0)),Solid!=0);
#define TOWN_HOME(X,Y,Yaw) Town.Home(X,Y,Yaw);
#define TOWN_WALL(X0,Y0,X1,Y1,Bays) Town.Fence(X0,Y0,X1,Y1,Bays);
#define TOWN_SIGN(Text,X,Y,Z,Yaw,Size) Town.Label(TEXT(Text),FVector(X,Y,Z),Yaw,Size);
#include "PryorsTestTownPlan.inl"
    PryorsTestTownParts::BuildCedarEstate(Town,Owner);
    PryorsTestTownParts::BuildCollectorHouse(Town);
    PryorsTestTownParts::BuildMarketHall(Town,Owner);
    // West pedestrian apron. Bridge the wall at the end of the village street.
    // The innermost step ends at -14691, clear of the outer lane line at -14100.
    Town.Box({-16750,-1950,-80},{3500,5100,160},TEXT("shale"));
    Town.Box({-18480,-1950,60},{40,5100,120},TEXT("concrete"));
    for (double Side : {-1.,1.})
    {
        Town.Box({-16750,-1950+2530*Side,60},{3500,40,120},TEXT("concrete"));
        for (int32 I=0;I<6;++I)
        {
            const double Height=(6-I)*18.;
            Town.Box({-14950+Side*(69+I*38),0,Height*.5},{38,480,Height},TEXT("concrete"));
        }
    }
    Town.Box({-14950,0,122},{100,480,4},TEXT("concrete"));
    // Independent pharmacy apron. Bridge the existing perimeter wall without cutting other routes.
    Town.Box(FVector(10000,12250,-80),FVector(4120,4900,160),TEXT("shale"));
    Town.Yard(10000,12250,.7,4120,4900,TEXT("Pad"));
    Town.Yard(10000,10515,1.3,4120,1430,TEXT("Setts"));
    for (double Side:{-1.,1.})
    {
        Town.Yard(10000+Side*1690,12800,1.25,380,2700,TEXT("Setts"));
        for (int32 I=0;I<6;++I)
        {
            const double Height=(6-I)*18.;
            Town.Box(FVector(9000,9750+Side*(69+I*38),Height*.5),FVector(500,38,Height),TEXT("concrete"));
        }
    }
    Town.Box(FVector(9000,9750,122),FVector(500,100,4),TEXT("concrete"));
    PryorsTestTownParts::BuildElectronicsGrounds(Town);
    PryorsTestTownParts::BuildJewellerGallery(Town);
    Town.CloseFences();
    APryorsPurpleJeweller::Build(Owner);
    PryorsTestTownParts::Watchmaker(Town);
    PryorsTestTownParts::LegendaryJeweller(Town);
    const FVector VillageHome(-6597,2892,0);
    Town.Model(TEXT("/Game/Pryors/Environments/PurpleHouse/SM_Letterbox"),
        FTransform(VillageHome+FVector(124,-471.5,118)),false,true,40);
    const FVector Centre=Owner.GetActorTransform().TransformPosition(VillageHome);
    APryorsLegendaryEntrance::Create(*Owner.GetWorld(),Centre+FVector(0,-460,4),FVector::ZeroVector,
        Centre+FVector(124,-483,116),-90,136,240,false,PryorsFieldGrid::PurpleHouseKey);
    PryorsTestTownParts::Warehouse(Town);
    const FVector HouseYOrigin(5000,13200,0);
    Town.Model(TEXT("/Game/Pryors/Environments/PurpleHouse/SM_Letterbox"),
        FTransform(HouseYOrigin+FVector(124,-601.5,118)),false,true,40);
    const FVector EstateDoor=Owner.GetActorTransform().TransformPosition(HouseYOrigin+FVector(0,-590,4));
    APryorsLegendaryEntrance::Create(*Owner.GetWorld(),EstateDoor,FVector::ZeroVector,
        EstateDoor+FVector(124,-23,112),-90,136,240,false,PryorsFieldGrid::PurpleHouseKey);
    PryorsTestTownParts::StreetBuyer(Town);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE town solids=%d paints=%d props=%d pieces=%d city=%d"),
        Town.Solids.Num(),Town.Paints.Num(),Town.Props.Num(),Pieces().Num(),Town.City.Num());
}
