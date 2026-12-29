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

    struct FHouse
    {
        const TCHAR* Type;
        FVector Centre;
        double Yaw;
        const PryorsTestTownParts::FPart* Shell;
    };

    static TConstArrayView<FHouse> Houses()
    {
        static const TArray<FHouse> Layout=[]
        {
            TArray<FHouse> Result;
            const TCHAR* Types[]={TEXT("HouseLow"),TEXT("HouseWide"),TEXT("HouseNarrow"),TEXT("HouseDeep"),TEXT("HouseSlim")};
            const auto Terrace=[&](double X,double Y,int32 Count,double Yaw,int32 Start)
            {
                const FVector Along=FRotator(0,Yaw,0).Vector();
                for (int32 I=0;I<Count;++I)
                {
                    const TCHAR* Type=Types[(Start+I)%UE_ARRAY_COUNT(Types)];
                    const auto* Shell=PryorsTestTownParts::Blocks().FindByPredicate([Type](const auto& Part)
                    {
                        return FStringView(Type)==Part.Type && Part.bSolid;
                    });
                    if (Shell) Result.Add({Type,FVector(X,Y,0)+Along*(I*1050.),Yaw,Shell});
                }
            };
            for (double Side:{-1.,1.})
            {
                Terrace(-13650*Side,Side*10900,27,Side>0 ? 0 : 180,Side>0 ? 1 : 3);
                Terrace(Side*13800,9450*Side,19,Side>0 ? -90 : 90,Side>0 ? 4 : 0);
            }
            for (double Y:{0.,5500.})
            {
                Terrace(-9775,Y+840,4,0,2);
                Terrace(-6625,Y-840,4,180,4);
            }
            for (double X:{-3000.,3000.})
            {
                Terrace(X-1575,-4650,4,0,1);
                Terrace(X+1575,-6350,4,180,3);
            }
            Terrace(9780,-7900,4,180,4);
            return Result;
        }();
        return Layout;
    }

    TConstArrayView<FVector> Buildings()
    {
        static const TArray<FVector> Centres=[]
        {
            TArray<FVector> Result;
            for (const auto& House:Houses()) Result.Add(House.Centre);
            return Result;
        }();
        return Centres;
    }

    static FVector HouseTable(const FHouse& House)
    {
        return House.Centre+FRotator(0,House.Yaw,0).RotateVector(FVector(0,House.Shell->Size.Y*.5-90,0));
    }

    static const FVector MarketDesk(800,-930,0), TechDesk(-400,730,0);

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
        for (const auto& House:Houses())
        {
            const FVector& At=House.Centre;
            const auto& Shell=*House.Shell;
            const bool bAcross=FMath::Abs(House.Yaw)==90;
            const double Width=bAcross ? Shell.Size.Y : Shell.Size.X;
            const double Depth=bAcross ? Shell.Size.X : Shell.Size.Y;
            const int32 Door=House.Yaw==0 ? 3 : House.Yaw==180 ? 1 : House.Yaw==90 ? 0 : 2;
            Town.Room(TEXT(""),At.X,At.Y,Width,Depth,300,Door,200,0,Shell.Finish,TEXT("biscuit"));
            Town.BuildingParts(House.Type,FTransform(FRotator(0,House.Yaw,0),At),true);
            Town.Yard(At.X,At.Y,1.9,Width-40,Depth-40,TEXT("Concrete"));
            Town.Lamp(At.X,At.Y,270,590,26,.1f);
            const FVector Desk=HouseTable(House);
            Town.Prop(TEXT("Table"),Desk.X,Desk.Y,House.Yaw-90,135,80,76,TEXT("timber"));
        }
        for (double Y:{0.,5500.})
        {
            Town.Ground(-8200,Y,4000,4000,TEXT("setts"));
            Town.Solid(-8200,Y,0,4100,30,190,TEXT("biscuit"));
        }
        for (double X:{-3000.,3000.})
        {
            Town.Ground(X,-5500,4000,4000,TEXT("setts"));
            Town.Solid(X,-5500,0,4100,30,190,TEXT("biscuit"));
        }
    }

    using FPiece=PryorsTestTown::FPiece;
    using EStock=PryorsTestTown::EStock;

    TConstArrayView<FPiece> Fixtures()
    {
        static const TArray<FPiece> Layout=[]
        {
            TArray<FPiece> Result;
            constexpr int32 Rooms[][2]={
                {14,0},{2,1},{16,15},{3,0},{7,2},{1,16},{21,14},{15,7},
                {0,2},{3,1},{14,16},{2,21},{16,0},{7,14},{1,15},{0,3}
            };
            int32 Index=0;
            for (const auto& House:Houses())
            {
                const FRotator Facing(0,House.Yaw,0);
                const double Side=House.Shell->Size.X*.5-65;
                const auto& Room=Rooms[Index%UE_ARRAY_COUNT(Rooms)];
                const double Offset=Index%3==0 ? 120. : Index%3==1 ? -100. : 0.;
                Result.Add({Room[0],House.Centre+Facing.RotateVector(FVector(-Side,Offset,0)),House.Yaw});
                Result.Add({Room[1],House.Centre+Facing.RotateVector(FVector(Side,-Offset,0)),House.Yaw+180});
                ++Index;
            }
            for (int32 I=0;I<UE_ARRAY_COUNT(Markets);++I)
            {
                Result.Add({9,Markets[I]+MarketDesk+FVector(32,0,76),-90.});
                Result.Add({9,Electronics[I]+FVector(444.9,20.9,109),0.});
                for (double Side:{-1.,1.})
                {
                    Result.Add({21,Markets[I]+FVector(Side*1170,1120,4),-90.});
                    Result.Add({15,Electronics[I]+FVector(Side*680,1030,4),-90.});
                    Result.Add({Side<0 ? 7 : 14,Markets[I]+FVector(Side*940,1120,4),-90.});
                }
                // Aisles remain open through the front, between each pair and behind the tills.
                for (double X:{-1020.,-330.,330.,1020.})
                    for (double Y:{-420.,-180.,180.,420.})
                        for (double Side:{-1.,1.})
                            Result.Add({10,Markets[I]+FVector(X+Side*33,Y,4),Side>0 ? 0. : 180.,EStock::Market});
                for (const auto& Piece:PryorsTestTown::Pieces())
                {
                    if (Piece.Stock==EStock::Dispensary)
                        Result.Add({Piece.Model,Pharmacies[I]+Piece.At-FVector(10000,12800,0),Piece.Yaw,Piece.Stock});
                    else if (Piece.Stock==EStock::Computers || Piece.Stock==EStock::Phones)
                        Result.Add({11,Electronics[I]-FVector(Piece.At.X,Piece.At.Y+12100,-4),Piece.Yaw+180,Piece.Stock});
                }
                for (double Side:{-1.,1.})
                    for (double Y:{-460.,-240.,0.,240.,460.})
                        Result.Add({10,Electronics[I]+FVector(Side*780,Y,4),Side>0 ? 180. : 0.,EStock::Computers});
            }
            return Result;
        }();
        return Layout;
    }

    void Refill(APryorsFieldCache& Cache)
    {
        if (!Cache.HasAuthority()) return;
        auto* Game=Cache.GetWorld()->GetAuthGameMode<APryorsGameMode>();
        if (!Game) return;
        if (auto* Single=Cast<APryorsJewelleryCase>(&Cache); Single && Single->TableKind)
        {
            if (Cache.Stock.IsEmpty())
            {
                PryorsFieldGrid::Insert(Cache.Stock,FPryorsFieldItem{Game->AllocateFieldItem(),Single->TableKind});
                Cache.SetBare(false);
            }
            return;
        }
        const auto* Fixture=Fixtures().FindByPredicate([&Cache](const FPiece& Piece)
        {
            return Piece.At.Equals(Cache.GetActorLocation(),1.) && Cache.HeistSite==-2-Piece.Model;
        });
        if (!Fixture) return;
        const int32 Model=Fixture->Model;
        Cache.Stock.Reset();
        const auto Add=[&](uint8 Kind)
        {
            const FPryorsFieldItem Item{Game->AllocateFieldItem(),Kind};
            if (PryorsFieldGrid::SaleValue(Item)>0) PryorsFieldGrid::Insert(Cache.Stock,Item);
        };
        using namespace PryorsTownLoot;
        namespace Grid=PryorsFieldGrid;
        // Draw without replacement within each pass. The server replicates the actual objects.
        const auto Draw=[&](TArray<uint8> Pool,int32 Count)
        {
            for (int32 I=0;I<Count;++I)
            {
                const int32 Slot=I%Pool.Num();
                Pool.Swap(Slot,FMath::RandRange(Slot,Pool.Num()-1));
                Add(Pool[Slot]);
            }
        };
        if (Model==9) Draw({Coins,Phone,Watch,Documents},2);
        else if (Model==1) Draw({Perfume,Phone,Watch,Ring,Necklace},2);
        else if (Model==2) Draw({Silk,Perfume,Camera,Necklace,Watch,Violin},3);
        else if (Model==3) Draw({Cutlery,Bottle,Tobacco,Medicine,Radio},3);
        else if (Model==7) Draw({Diamonds,GoldBar,Coins,Necklace,Watch},2);
        else if (Model==15) Draw({Documents,Phone,Coins,Camera},2);
        else if (Model==16) Draw({Laptop,Phone,Documents,Radio,Camera},3);
        else if (Model==21) Draw({Console,Radio,Grid::StereoUnit,Camera,Grid::Headphones},3);
        else if (Fixture->Stock==EStock::Market)
        {
            TArray<uint8> Food;
            for (uint8 Kind=Grid::GroceryFirst;Kind<=Grid::GroceryLast;++Kind) Food.Add(Kind);
            Draw(MoveTemp(Food),25);
        }
        else if (Fixture->Stock==EStock::Computers || Fixture->Stock==EStock::Phones)
        {
            if (Model==10)
                Draw({Grid::Headphones,Phone,Camera,Grid::StereoUnit,Console,Grid::Loudspeaker},15);
            else if (Fixture->Stock==EStock::Phones)
                Draw({Phone,Camera,Grid::Headphones,Console,Laptop},4);
            else
                Draw({Laptop,Grid::Television,Grid::StereoUnit,Console,Camera,Grid::Loudspeaker},4);
        }
        else if (Fixture->Stock==EStock::Dispensary)
        {
            if (Model==10)
            {
                Draw({Perfume,Medicine},12);
                Draw({Surgical,Antibiotics,Perfume},3);
            }
            else if (Model==11 || Model==17 || Model==36)
                Draw({Surgical,Antibiotics,Perfume,Medicine},Model==36 ? 4 : 8);
            else
                Draw({Documents,Phone,Antibiotics,Medicine,Surgical},2);
        }
        else if (Model==14)
        {
            Draw({Laptop,Camera,Radio,Console,Phone,Watch,Silk,Documents},2);
            if (FMath::RandRange(1,8)==1) Draw({Painting,Violin,GoldBar,Statuette,Server},1);
            else Draw({Necklace,Coins,Ring,Perfume},1);
        }
        else
        {
            Draw({Cutlery,Perfume,Phone,Tobacco,Watch,Coins,Silk,Radio},2);
            if (FMath::RandRange(1,8)==1) Add(Diamonds);
            else Draw({Ring,Documents,Necklace,Bottle},1);
        }
        Cache.SetBare(false);
        Cache.SetFurnitureState(0);
        Cache.Dress();
    }

    static void SpawnFixtures(UWorld& World)
    {
        if (World.GetNetMode()==NM_Client) return;
        using namespace PryorsTownLoot;
        const auto Place=[&](FVector At,double Yaw,uint8 Kind)
        {
            PryorsValuables::PlaceSingle(World,At,Yaw+FMath::RandRange(-12,12),Kind);
        };
        constexpr uint8 Pairs[][2]={
            {Camera,Watch},{Perfume,Necklace},{Laptop,Phone},{Bottle,Tobacco},
            {Statuette,Coins},{Console,Phone},{Medicine,Perfume},{Camera,Ring},
            {Watch,Coins},{Bottle,Medicine},{Laptop,Camera},{Perfume,Watch}
        };
        const int32 Start=FMath::RandHelper(UE_ARRAY_COUNT(Pairs));
        int32 Index=Start;
        for (const auto& House:Houses())
        {
            const auto& Pair=Pairs[Index++%UE_ARRAY_COUNT(Pairs)];
            const auto At=HouseTable(House)+FVector(0,0,76);
            const FRotator Facing(0,House.Yaw,0);
            Place(At+Facing.RotateVector(FVector(-32,-7,0)),House.Yaw-90,Pair[0]);
            Place(At+Facing.RotateVector(FVector(33,5,0)),House.Yaw-90,Pair[1]);
        }
        for (int32 I=0;I<UE_ARRAY_COUNT(Markets);++I)
        {
            Place(Markets[I]+MarketDesk+FVector(-34,0,76),-90,I ? Tobacco : Bottle);
            Place(Electronics[I]+TechDesk+FVector(-32,0,76),-90,I ? Console : Laptop);
            Place(Electronics[I]+TechDesk+FVector(34,0,76),-90,I ? Phone : Camera);
            Place(Pharmacies[I]+FVector(447,420,107.4),90,Medicine);
            Place(Pharmacies[I]+FVector(-360,420,107.4),90,Perfume);
        }
        for (const auto& Piece:Fixtures())
        {
            auto* Box=APryorsFieldCache::Create(World,APryorsFieldCache::Crate,Piece.At,
                PryorsHeistAdmin::PieceName(Piece.Model),{},FRotator(0,Piece.Yaw,0));
            if (!Box) continue;
            Box->HeistSite=-2-Piece.Model;
            Refill(*Box);
        }
    }

    static void Shops(FBuilder& Town,const FVector& Market,const FVector& Pharmacy,const FVector& ElectronicsHall)
    {
        Town.Model(TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/SM_MarketHall"),FTransform(FRotator(0,180,0),Market),true);
        Town.Label(TEXT("MARKET"),Market+FVector(0,-1517.5,430),-90,66);
        Town.Model(TEXT("/Game/Pryors/Environments/Pharmacy/SM_PharmacyHall"),FTransform(Pharmacy),true);
        Town.Label(TEXT("PHARMACY"),Pharmacy+FVector(0,-1370,366),-90,64);
        Town.Model(TEXT("/Game/Pryors/Environments/Electronics/SM_ElectronicsHall"),FTransform(FRotator(0,180,0),ElectronicsHall),true);
        Town.Label(TEXT("Electronics"),ElectronicsHall+FVector(0,-1273,359),-90,77);
        for (const FVector& Desk:{Market+MarketDesk,ElectronicsHall+TechDesk})
            Town.Prop(TEXT("Table"),Desk.X,Desk.Y,-90,135,80,76,TEXT("timber"));
        for (const FVector& Hall:{Market,Pharmacy,ElectronicsHall})
            for (double X:{-800.,0.,800.})
                for (double Y:{-800.,0.,800.})
                    Town.Lamp(Hall.X+X,Hall.Y+Y,320,800,48,.12f);
    }

    static void Square(FBuilder& Town)
    {
        Town.Ground(0,0,9000,7500,TEXT("setts"));
        Town.Ground(0,5550,9600,3600,TEXT("setts"));
        Shops(Town,Markets[0],Pharmacies[0],Electronics[0]);
        for (const FVector& At:{FVector(-8200,-5500,0),FVector(8200,5500,0),FVector(8200,0,0)})
            Town.Ground(At.X,At.Y,4000,4000,TEXT("setts"));
        Shops(Town,Markets[1],Pharmacies[1],Electronics[1]);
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

    static void Trade(FBuilder& Town)
    {
        Walls(Town,true);
        Town.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_LargeSafe"),FTransform(FRotator(0,90,0),Safe),true);
        for (const FVector& Point:Buyers)
        {
            PryorsTestTownParts::StreetBuyer(Town,Point);
            if (auto* Table=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashTable")))
                Town.Single(Table,FTransform(FRotator(0,270,0),Point+FVector(-145,-470,0)),true,0);
        }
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
        SpawnFixtures(*World);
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
