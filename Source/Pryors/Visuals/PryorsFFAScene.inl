#include "PryorsSceneryDetail.h"

namespace PryorsFFAScene
{
    using FBuilder=PryorsTestTownParts::FBuilder;
    static const FName SceneTag(TEXT("PryorsFFAScene"));
    static const FVector GateCentre(8800,-4200,0);

    static AActor* FindScene(UWorld* World)
    {
        if (!World) return nullptr;
        static TWeakObjectPtr<AActor> LastScene;
        if (auto* Cached=LastScene.Get(); Cached && Cached->GetWorld()==World) return Cached;
        for (TActorIterator<AActor> It(World);It;++It)
            if (It->ActorHasTag(SceneTag))
            {
                LastScene=*It;
                return *It;
            }
        return nullptr;
    }

    static void Streets(FBuilder& Town)
    {
        Town.Box({0,0,-80},{30000,24000,160},TEXT("shale"));
        Town.Box({0,0,.5},{30000,24000,.4},TEXT("road"),false);
        for (double Side:{-1.,1.})
        {
            Town.Solid(Side*14950,0,0,100,24000,390,TEXT("biscuit"));
            Town.Solid(0,Side*11950,0,29800,100,390,TEXT("biscuit"));
            // The ring runs between the outer terraces and the inner blocks.
            Town.Ground(0,Side*10900,29800,2000,TEXT("setts"));
            Town.Ground(Side*13800,0,2200,19800,TEXT("setts"));
            for (int32 I=-16;I<=16;++I)
                Town.Ground(I*680,Side*9000,280,12,TEXT("foam"));
            for (int32 I=-11;I<=11;++I)
                Town.Ground(Side*11800,I*680,12,280,TEXT("foam"));
            for (double Edge:{-1.,1.})
            {
                const double X=11800+Edge*700, Y=9000+Edge*700;
                Town.Ground(0,Side*Y,2*X,14,TEXT("foam"));
                Town.Ground(Side*X,0,14,2*Y-14,TEXT("foam"));
            }
        }
        const TCHAR* Houses[]={TEXT("HouseLow"),TEXT("HouseWide"),TEXT("HouseNarrow"),TEXT("HouseDeep"),TEXT("HouseSlim")};
        const auto Terrace=[&](double X,double Y,int32 Count,double Yaw,int32 Start)
        {
            const FVector Along=FRotator(0,Yaw,0).Vector();
            for (int32 I=0;I<Count;++I)
            {
                const FVector At=FVector(X,Y,0)+Along*(I*1050.);
                Town.Building(Houses[(Start+I)%UE_ARRAY_COUNT(Houses)],At.X,At.Y,Yaw);
            }
        };
        for (double Side:{-1.,1.})
        {
            Terrace(-13650*Side,Side*10900,27,Side>0 ? 0 : 180,Side>0 ? 1 : 3);
            Terrace(Side*13800,9450*Side,19,Side>0 ? -90 : 90,Side>0 ? 4 : 0);
            for (double Y:{-5500.,0.,5500.})
            {
                if (Side>0 || Y<0) continue;
                Town.Ground(Side*8200,Y,4000,4000,TEXT("setts"));
                Terrace(Side*8200-1575,Y+840,4,0,2);
                Terrace(Side*8200+1575,Y-840,4,180,4);
                Town.Solid(Side*8200,Y,0,4100,30,190,TEXT("biscuit"));
            }
        }
        for (double X:{-3000.,3000.})
        {
            Town.Ground(X,-5500,4000,4000,TEXT("setts"));
            Terrace(X-1575,-4650,4,0,1);
            Terrace(X+1575,-6350,4,180,3);
            Town.Solid(X,-5500,0,4100,30,190,TEXT("biscuit"));
        }
        Terrace(9780,-7900,4,180,4);
    }

    static void ShopFixtures(FBuilder& Town,const FVector& Market,const FVector& Pharmacy,const FVector& Electronics)
    {
        using PryorsTestTown::EStock;
        const FTransform Turn(FRotator(0,180,0),Electronics);
        for (const auto& Piece:PryorsTestTown::Pieces())
        {
            FTransform Place(FRotator(0,Piece.Yaw,0),Piece.At);
            if (Piece.Stock==EStock::Dispensary)
                Place.AddToTranslation(Pharmacy-FVector(10000,12800,0));
            else if (Piece.Stock==EStock::Computers || Piece.Stock==EStock::Phones)
            {
                Place.AddToTranslation(FVector(0,12100,0));
                Place=Place*Turn;
            }
            else if (Piece.At.X<-8800 && Piece.At.X>-10200 && Piece.At.Y>=12000 && Piece.At.Y<=12320)
                Place.AddToTranslation(Market-FVector(PryorsMarketPlan::CentreX,PryorsMarketPlan::CentreY,0));
            else continue;

            const auto* Fixture=PryorsFurnitureMeshes::Find(Piece.Model);
            if (!Fixture) continue;
            const auto Put=[&](const TCHAR* Suffix,const FTransform& Where,bool bSolid)
            {
                if (auto* Mesh=PryorsFurnitureMeshes::Load(*Fixture,Suffix))
                    Town.Single(Mesh,Where,bSolid,5500);
            };
            Put(Fixture->bClosedMesh ? TEXT("") : Fixture->Body,Place,true);
            for (const auto& Extra:Fixture->Extras)
                if (Extra.bAlways) Put(Extra.Suffix,FTransform(Extra.Pivot)*Place,false);
        }

        struct FProduct
        {
            int32 Kind;
            const TCHAR* Mesh;
            double X,Y,Z,Yaw,Sx,Sy,Sz;
        };
        struct FDisplay { int32 First,Count; double Facing; };
#include "ElectronicsProducts.inl"
        static_assert(UE_ARRAY_COUNT(Displays)>0);
        for (const auto& Product:Products)
        {
            const FTransform Local(FRotator(0,Product.Yaw,0),FVector(Product.X,Product.Y,Product.Z),
                FVector(Product.Sx,Product.Sy,Product.Sz));
            Town.Model(FString(TEXT("/Game/Pryors/Environments/Electronics/SM_Product_"))+Product.Mesh,Local*Turn,false,false,34);
        }
    }

    static void Shops(FBuilder& Town,const FVector& Market,const FVector& Pharmacy,const FVector& Electronics)
    {
        const FString MarketPath=TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/SM_Market");
        Town.Model(MarketPath+TEXT("Hall"),FTransform(FRotator(0,180,0),Market),true);
        Town.Label(TEXT("MARKET"),Market+FVector(0,-1517.5,430),-90,66);
        const TCHAR* Displays[]={TEXT("Bay"),TEXT("Cooler"),TEXT("Window"),TEXT("Fruit")};
        for (const auto& D:PryorsMarketPlan::Displays)
            Town.Model(MarketPath+Displays[D.Model],FTransform(FRotator(0,180.+D.Yaw,0),Market+FVector(-D.X,-D.Y,4)),true,true,55);
        Town.Model(TEXT("/Game/Pryors/Environments/Pharmacy/SM_PharmacyHall"),FTransform(Pharmacy),true);
        Town.Label(TEXT("PHARMACY"),Pharmacy+FVector(0,-1370,366),-90,64);
        Town.Model(TEXT("/Game/Pryors/Environments/Electronics/SM_ElectronicsHall"),FTransform(FRotator(0,180,0),Electronics),true);
        Town.Label(TEXT("Electronics"),Electronics+FVector(0,-1273,359),-90,77);
        ShopFixtures(Town,Market,Pharmacy,Electronics);
        for (const FVector& Hall:{Market,Pharmacy,Electronics})
            for (double X:{-800.,0.,800.})
                for (double Y:{-800.,0.,800.})
                    Town.Lamp(Hall.X+X,Hall.Y+Y,320,800,48,.12f);
    }

    static void Square(FBuilder& Town)
    {
        Town.Ground(0,0,9000,7500,TEXT("setts"));
        Town.Ground(0,5550,9600,3600,TEXT("setts"));
        const FVector Market(-3300,5500,0);
        Shops(Town,Market,{300,5350,0},{3300,5250,0});
        for (const FVector& At:{FVector(-8200,-5500,0),FVector(8200,5500,0),FVector(8200,0,0)})
            Town.Ground(At.X,At.Y,4000,4000,TEXT("setts"));
        Shops(Town,{-8200,-5500,0},{8200,5500,0},{8200,0,0});
        // Keep the display stock separate from the TestZone pickup coordinates.
        if (Town.Owner.GetNetMode()!=NM_Client)
            Town.Owner.GetWorld()->SpawnActor<APryorsMarket>(Market,FRotator::ZeroRotator);
        const FString MarketPath=TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/SM_Market");
        for (double X:{-4240.,-2240.})
        {
            Town.Model(TEXT("/Game/Pryors/Art/Foz/SM_Street_Awning1"),FTransform(FRotator(0,180,0),FVector(X,3980,265)),false);
            Town.Model(MarketPath+TEXT("Fruit"),FTransform(FRotator(0,-90,0),FVector(X,3880,2)),true);
            for (int32 I=-4;I<=4;++I)
                for (int32 J=-1;J<=1;++J)
                    Town.Model(MarketPath+(I<0 ? TEXT("Goods_Apple") : TEXT("Goods_Pear")),
                        FTransform(FVector(X+20*I,3880+22*J,71)),false,false,34);
        }
        for (double Side:{-1.,1.})
        {
            for (double Y:{-2200.,1800.})
            {
                const double X=Side*(Y<0 ? 2900 : 1900);
                Town.Solid(X,Y,0,520,440,83,TEXT("biscuit"));
                Town.Box({X,Y,84},{470,390,5},TEXT("timber"),false);
                Town.Model(TEXT("/Game/Pryors/Environments/Pipas/Trees/SM_Oak"),FTransform(FRotator(0,Side*70+Y,0),FVector(X,Y,86)),false);
                Town.Prop(TEXT("Bench"),X,Y-300,-90,180,62,84,TEXT("timber"));
                Town.Prop(TEXT("StreetLamp"),X+Side*350,Y,90,60,140,520,TEXT("steel"));
            }
            Town.Solid(Side*3900,-400,0,100,1800,115,TEXT("biscuit"));
            Town.Solid(Side*1500,-2900,0,1400,90,105,TEXT("biscuit"));
            for (int32 I=0;I<3;++I)
            {
                Town.Prop(TEXT("WoodCrate"),Side*(850+I*122),600,90,115,90,90,TEXT("timber"));
                Town.Prop(TEXT("WoodCrate"),Side*(3000+I*122),2800,90,115,90,90,TEXT("timber"));
            }
        }
        for (int32 I=0;I<4;++I)
            Town.Solid(-2900,3550+I*38,0,920,38,12*(I+1),TEXT("biscuit"));
        Town.Solid(-2900,3850,0,920,296,48,TEXT("biscuit"));
    }

    static void Parked(FBuilder& Town,int32 Model,FVector At,double Angle,int32 Coat)
    {
        const FRotator Facing(0,Angle,0);
        const FVector Extent=APryorsCar::FleetExtent(Model);
        const double Height=73.+Extent.Z;
        Town.Veil(FTransform(Facing,At+FVector(0,0,Height*.5),FVector(2*Extent.X,2*Extent.Y,Height)/100));
        if (!FApp::CanEverRender()) return;
        auto* Mount=NewObject<USceneComponent>(&Town.Owner);
        Mount->SetupAttachment(Town.Owner.GetRootComponent());
        Mount->SetRelativeLocationAndRotation(At,Facing);
        Mount->RegisterComponent();
        TArray<TObjectPtr<UStaticMeshComponent>> Pieces;
        if (APryorsCar::Display(Model,*Mount,Pieces))
            for (auto& Piece:Pieces)
            {
                APryorsCar::PaintPiece(Piece,Coat);
                Piece->SetCullDistance(9500);
            }
    }

    static void Walls(FBuilder& Town,bool bStorage)
    {
        Town.Ground(8200,-5700,4000,3000,TEXT("setts"));
        if (!bStorage)
        {
            Parked(Town,APryorsCar::TartanVariant,{6710,-4610,2},178,0);
            Parked(Town,APryorsCar::SternVariant,{6760,-4960,2},171,2);
        }
        for (const FVector& At:{FVector(6470,-6790,0),FVector(6520,-5280,0),FVector(9710,-4610,0)})
        {
            Town.Model(TEXT("/Game/Pryors/Environments/Pipas/Trees/SM_Oak"),FTransform(At),false);
            Town.Solid(At.X,At.Y,0,135,135,48,TEXT("biscuit"));
        }
        for (int32 I=0;I<3;++I)
            Town.Prop(TEXT("WoodCrate"),7360+I*125,-6460,90,115,90,90,TEXT("timber"));
        for (double X:{6200.,10200.})
        {
            Town.Solid(X,-5700,350,55,3000,16,TEXT("shale"));
            for (int32 I=0;I<6;++I)
                Town.Solid(X,-7170+I*588,0,56,56,365,TEXT("shale"));
        }
        for (double X:{6200.,10200.})
            Town.Solid(X,-5700,0,32,3000,350,TEXT("biscuit"));
        Town.Solid(8200,-7200,0,4000,32,350,TEXT("biscuit"));
        Town.Solid(7360,-4200,0,2320,32,350,TEXT("biscuit"));
        Town.Solid(9640,-4200,0,1120,32,350,TEXT("biscuit"));
        const FString Gate=TEXT("/Game/Pryors/Environments/Neighbourhood/SM_PlotGate_");
        const FTransform GateAt(FRotator(0,90,0),GateCentre);
        Town.Model(Gate+TEXT("Track"),GateAt,false);
        Town.Model(Gate+TEXT("PillarLeft"),FTransform(FVector(0,280,0))*GateAt,true);
        Town.Model(Gate+TEXT("PillarRight"),FTransform(FVector(0,-280,0))*GateAt,true);
        if (bStorage)
        {
            if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(Gate+TEXT("Leaf"))))
            {
                auto* Leaf=NewObject<UStaticMeshComponent>(&Town.Owner,TEXT("FFAStorageGate"));
                Leaf->SetupAttachment(Town.Owner.GetRootComponent());
                Leaf->SetMobility(EComponentMobility::Movable);
                Leaf->SetStaticMesh(Mesh);
                Leaf->SetRelativeTransform(GateAt);
                Leaf->SetCollisionProfileName(TEXT("BlockAllDynamic"));
                Leaf->SetCanEverAffectNavigation(false);
                Leaf->RegisterComponent();
            }
        }
        else
        {
            Town.Model(Gate+TEXT("Leaf"),GateAt,true);
            Town.Veil(FTransform(FQuat::Identity,GateCentre+FVector(0,0,175),FVector(8.,.32,3.5)));
        }
        Town.Prop(TEXT("StreetLamp"),9600,-6700,90,60,140,520,TEXT("steel"));
        Town.Prop(TEXT("Bench"),9400,-7000,90,180,62,84,TEXT("timber"));
    }

    static void Court(FBuilder& Town)
    {
        Town.Box({8200,-5700,-80},{4000,3000,160},TEXT("shale"));
        Walls(Town,false);
        PryorsTestTownParts::StreetBuyer(Town,Counter-CourtOffset);
        const FVector Sill=Counter-CourtOffset+PryorsAlpha::CounterOffset;
        // The back partition is 235 cm behind the sill. The seller's stool is at 77 cm.
        Town.Box(Sill+FVector(-232,0,181),FVector(6,250,116),TEXT("slate"),false);
        Town.Hung(TEXT("KA47"),Sill.X-229,Sill.Y-62,218,90);
        Town.Hung(TEXT("R880"),Sill.X-229,Sill.Y+62,218,-90);
        Town.Hung(TEXT("VX9"),Sill.X-229,Sill.Y-62,183,90);
        Town.Hung(TEXT("MK4A"),Sill.X-229,Sill.Y+62,183,90);
        Town.Hung(TEXT("AWX"),Sill.X-229,Sill.Y,146,90);
        Town.Lamp(Sill.X-180,Sill.Y,235,260,11,.05f);
        const auto Display=[&](const TCHAR* Path,FVector At,double Yaw)
        {
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,Path);
            if (!Mesh) return;
            const FBox Bounds=Mesh->GetBoundingBox();
            const FRotator Turn(0,Yaw,0);
            const FVector Centre=Bounds.GetCenter();
            Town.Single(Mesh,FTransform(Turn,At-Turn.RotateVector(FVector(Centre.X,Centre.Y,Bounds.Min.Z))),false,2200);
        };
        Display(TEXT("/Game/Pryors/Equipment/MedicKit/SM_MedicKit_Closed"),Sill+FVector(-24,-83,127),90);
        Display(TEXT("/Game/Pryors/Equipment/RepairKit/HD/SM_RepairKit_Case"),Sill+FVector(-24,42,127),90);
        const FVector Desk=Car-CourtOffset;
        Town.Prop(TEXT("Counter"),Desk.X,Desk.Y,90,180,68,105,TEXT("timber"));
        Display(TEXT("/Game/Pryors/Environments/Electronics/SM_Product_laptop"),Desk+FVector(0,0,105),90);
    }

    static FName LootName(int32 Index)
    {
        return FName(*FString::Printf(TEXT("FFALoot%d"),Index));
    }

    static void Trade(FBuilder& Town)
    {
        Walls(Town,true);
        Town.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_LargeSafe"),FTransform(FRotator(0,90,0),Safe),true);
        for (const FVector& Point:Buyers)
            PryorsTestTownParts::StreetBuyer(Town,Point);

        const TCHAR* Goods[]={
            TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/SM_MarketGoods_Tea"),
            TEXT("/Game/Pryors/Environments/LegendaryJeweller/Goods/SM_JewellerWatch"),
            TEXT("/Game/Pryors/Environments/Electronics/SM_Product_headphones")
        };
        for (int32 I=0;I<UE_ARRAY_COUNT(LootSpots);++I)
        {
            const FVector& At=LootSpots[I];
            Town.Prop(TEXT("Counter"),At.X,At.Y,-90,180,68,105,TEXT("timber"));
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,Goods[I%UE_ARRAY_COUNT(Goods)]);
            if (!Mesh) continue;
            const FBox Bounds=Mesh->GetBoundingBox();
            const FVector Centre=Bounds.GetCenter();
            auto* Item=NewObject<UStaticMeshComponent>(&Town.Owner,LootName(I));
            Item->SetupAttachment(Town.Owner.GetRootComponent());
            Item->SetMobility(EComponentMobility::Static);
            Item->SetStaticMesh(Mesh);
            Item->SetRelativeLocation(At-FVector(Centre.X,Centre.Y,Bounds.Min.Z));
            Item->SetCollisionProfileName(TEXT("NoCollision"));
            Item->SetCanEverAffectNavigation(false);
            Item->SetCullDistance(3300);
            Item->RegisterComponent();
        }
    }

    void SetLootVisible(UWorld* World,int32 Index,bool bVisible)
    {
        if (Index<0 || Index>=UE_ARRAY_COUNT(LootSpots)) return;
        if (auto* Owner=FindScene(World))
            if (auto* Item=FindObjectFast<UStaticMeshComponent>(Owner,LootName(Index)))
                Item->SetVisibility(bVisible);
    }

    void Tick(UWorld* World)
    {
        auto* Owner=FindScene(World);
        if (!Owner) return;
        auto* Leaf=FindObjectFast<UStaticMeshComponent>(Owner,TEXT("FFAStorageGate"));
        if (!Leaf) return;
        const auto NearGate=[](const AActor& Actor)
        {
            const FVector Delta=Actor.GetActorLocation()-GateCentre;
            return FMath::Abs(Delta.X)<650 && FMath::Abs(Delta.Y)<840 && FMath::Abs(Delta.Z)<400;
        };
        bool bOpen=false;
        for (TActorIterator<APawn> It(World);It && !bOpen;++It)
            bOpen=NearGate(**It);
        for (TActorIterator<APryorsCar> It(World);It && !bOpen;++It)
            bOpen=NearGate(**It);
        const double Target=GateCentre.X-(bOpen ? 540. : 0.);
        const double Current=Leaf->GetRelativeLocation().X;
        if (Current!=Target)
            Leaf->SetRelativeLocation(FVector(FMath::FInterpConstantTo(Current,Target,.05,680.),GateCentre.Y,0));
    }

    static AActor* MakeScene(UWorld* World,const FVector& Offset)
    {
        auto* Owner=World->SpawnActor<AActor>();
        if (!Owner) return nullptr;
        auto* Root=NewObject<USceneComponent>(Owner);
        Root->SetMobility(EComponentMobility::Static);
        Owner->SetRootComponent(Root);
        Root->SetWorldLocation(Offset);
        Root->RegisterComponent();
        return Owner;
    }

    void Build(UWorld* World)
    {
        if (!World || FindScene(World)) return;
        for (TActorIterator<APryorsScenery> It(World);It;++It)
        {
            It->SetActorHiddenInGame(true);
            It->SetActorEnableCollision(false);
        }
        auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
        if (!Cube) return;
        auto* Owner=MakeScene(World,FVector::ZeroVector);
        if (!Owner) return;
        Owner->Tags.Add(SceneTag);
        FBuilder Town{*Owner,Cube};
        Streets(Town);
        Square(Town);
        Trade(Town);
        if (auto* Vendor=MakeScene(World,CourtOffset))
        {
            FBuilder Yard{*Vendor,Cube};
            Court(Yard);
        }
        PryorsSceneryDetail::UpgradeTrees(*Owner);
        Parked(Town,APryorsCar::ProxityVariant,{-2470,780,2},-64,0);
        Parked(Town,APryorsCar::ProxityVariant,{2290,-870,2},125,0);
        for (double Side:{-1.,1.})
        {
            Parked(Town,APryorsCar::SternVariant,{Side*7500,Side*9530,1},Side>0 ? 180 : 0,2);
            Parked(Town,APryorsCar::TartanVariant,{Side*6800,Side*9530,1},Side>0 ? 180 : 0,0);
            Parked(Town,APryorsCar::SternVariant,{Side*12340,Side*3800,1},90,1);
        }
    }
}
