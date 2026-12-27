// The west estate uses local centimetres, +Y into the house. The entire plot turns as one.
static void Watchmaker(FBuilder& Town)
{
    AActor& Owner=Town.Owner;
    UWorld& World=*Owner.GetWorld();
    if (!World.GetMapName().EndsWith(TEXT("TestZone"))) return;
    using PryorsWatchmaker::At;
    const FVector Origin=Owner.GetActorLocation();
    const FQuat Turn=FRotator(0,90,0).Quaternion();
    const auto Block=[&](double X0,double Y0,double Z0,double X1,double Y1,double Z1)
    {
        const FVector A(X0,Y0,Z0),B(X1,Y1,Z1);
        Town.Veil(FTransform(Turn,At((A+B)*.5),(B-A)/100.));
    };
    Block(0,0,0,3000,2200,8);
    Block(0,0,827,3000,2200,864);
    Block(0,22,8,22,2178,827);
    Block(2978,22,8,3000,2178,827);
    const auto Threshold=[&](double X,double Y)
    {
        Block(0,Y,8,X-98,Y+22,827);
        Block(X+98,Y,8,3000,Y+22,827);
        Block(X-98,Y,303,X+98,Y+22,827);
    };
    Threshold(1500,0);
    Threshold(2170,2178);
    Block(1708,-60,85,2862,0,97);
    Block(550,1100,8,950,1122,407);
    Block(1570,1100,8,2978,1122,407);
    Block(950,1100,333,1570,1122,407);
    Block(840,1122,8,862,1450,407);
    Block(840,1900,8,862,2178,407);
    Block(840,1450,333,862,1900,407);

    // Deck, 24 treads on one smooth collision surface and the two guard rails.
    Block(22,22,407,180,2178,428);
    Block(530,22,407,2978,2178,428);
    Block(180,22,407,530,380,428);
    Block(180,1148,407,530,2178,428);
    const FVector Climb(0,768,420);
    const FQuat Incline=FQuat::FindBetweenNormals(FVector::RightVector,Climb.GetSafeNormal());
    Town.Veil(FTransform(Turn*Incline,At(FVector(355,764,218)-Incline.RotateVector(FVector(0,0,8))),
        FVector(3.2,Climb.Size()/100.,.16)));
    for (double X : {193.,517.}) Block(X-6,380,8,X+6,1148,528);
    Block(180,370,428,530,380,528);
    Block(200,1146,8,510,1148,407);

    // Workshop, lounge, packing room and dining room.
    Block(2904,484,8,2972,596,90);
    Block(936,635,8,1084,725,52);
    Block(2028,570,8,2212,670,52);
    Block(1341,1567,8,1699,1693,86);
    Block(1305,2112,8,1830,2178,98);
    Block(2420,930,8,2618,1016,90);
    Block(906,860,8,1114,946,90);
    Block(2416,132,8,2480,198,100);
    Block(2656,1956,8,2720,2024,100);
    for (double Y : {1430.,1900.})
    {
        Block(63,Y-155,8,173,Y+155,90);
        Block(206,Y-32,8,270,Y+32,100);
    }
    for (double Y : {1366.,1926.}) Block(2848,Y-143,8,2940,Y+143,90);
    for (double X : {1400.,1520.,1640.})
        for (double Y : {1518.,1742.}) Block(X-32,Y-32,8,X+32,Y+32,99);
    for (double X : {820.,1200.,1930.,2310.})
        Block(X-40,595,8,X+40,675,101);
    // Library, two reading areas and master suite.
    Block(1410,1110,428,2978,1132,827);
    Block(1249,1570,428,1271,2120,827);
    Block(1445,1054,428,2275,1110,718);
    Block(2735,995,428,2785,1045,517);
    Block(1580,452,428,1980,588,505);
    Block(1625,390,428,1675,440,517);
    Block(1625,603,428,1675,653,517);
    Block(1755,386,428,1805,436,517);
    Block(1755,608,428,1805,658,517);
    Block(1885,382,428,1935,432,517);
    Block(1885,613,428,1935,663,517);
    Block(1513,493,428,1563,543,517);
    Block(2001,492,428,2051,542,517);
    Block(1043,275,428,1107,395,471);
    Block(920,287,428,1000,367,522);
    Block(1150,287,428,1230,367,522);
    Block(2088,1810,428,2152,1930,471);
    Block(1965,1822,428,2045,1902,522);
    Block(2195,1822,428,2275,1902,522);
    Block(2287.5,42,428,2672.5,106,478);
    Block(2482,2093,428,2798,2157,478);
    Block(1045,1705,428,1125,1785,521);
    Block(1920,1132,428,2514,1206,706);
    Block(2715,1517,428,2966,1743,506);
    Block(2908,1440,428,2966,1506,486);
    Block(2908,1754,428,2966,1820,486);
    // Furniture groups along the walls. The wide lanes between rooms, both doors and every container stay clear.
    struct FGroup { const TCHAR* Name; double X,Y,Z,Yaw,W,D,H; bool bWall; };
    static const FGroup Groups[]={
        // Reception hall.
        {TEXT("LivingSideboard"),2280,1099,8,-90,220,61,95,true},
        {TEXT("LivingSideboard"),740,1099,8,-90,220,61,95,true},
        {TEXT("LivingSideboard"),2050,23,8,90,220,61,95,true},
        {TEXT("LivingSideboard"),800,23,8,90,220,61,95,true},
        {TEXT("LivingDining"),2560,470,8,90,300,140,76,false},
        {TEXT("KitchenChair"),2480,365,8,90,40,40,86,false},
        {TEXT("KitchenChair"),2640,575,8,-90,40,40,86,false},
        // Packing room.
        {TEXT("LivingDining"),480,1660,8,0,300,140,76,false},
        {TEXT("KitchenStool"),590,1590,8,180,36,36,72,false},
        {TEXT("KitchenStool"),370,1740,8,0,36,36,72,false},
        {TEXT("LivingSideboard"),839,2040,8,180,220,61,95,true},
        {TEXT("LivingCabinet"),500,2177,8,-90,220,51,50,true},
        // Dining side, with the television between the passage and the far tables.
        {TEXT("LivingSideboard"),1900,1123,8,90,220,61,95,true},
        {TEXT("LivingCabinet"),2400,1123,8,90,220,51,50,true},
        {TEXT("LivingLowTable"),2400,1440,8,90,120,65,42,false},
        {TEXT("LivingArmchair"),2205,1430,8,10,84,86,92,false},
        {TEXT("KitchenLarder"),1890,2177,8,-90,82,71,185,true},
        // Upper salon, west landing and suite.
        {TEXT("LivingLowTable"),2560,480,428,90,120,65,42,false},
        {TEXT("LivingArmchair"),2350,470,428,8,84,86,92,false},
        {TEXT("LivingArmchair"),2785,470,428,172,84,86,92,false},
        {TEXT("LivingSideboard"),2977,680,428,180,220,61,95,true},
        {TEXT("LivingLowTable"),650,1640,428,90,120,65,42,false},
        {TEXT("LivingArmchair"),455,1630,428,10,84,86,92,false},
        {TEXT("LivingSideboard"),700,2177,428,-90,220,61,95,true},
        {TEXT("LivingSideboard"),1700,2177,428,-90,220,61,95,true},
        {TEXT("LivingSideboard"),2977,2050,428,180,220,61,95,true},
        {TEXT("LivingLowTable"),1760,1600,428,90,120,65,42,false},
        {TEXT("LivingArmchair"),1565,1590,428,9,84,86,92,false},
        {TEXT("LivingArmchair"),1955,1590,428,171,84,86,92,false}
    };
    static const FVector Sofas[]={{2400,1610,8},{2560,650,428},{650,1810,428}};
    for (const auto& G : Groups)
    {
        // Wall pieces have their origin at the back, loose pieces in the middle.
        const FVector Front=FRotator(0,G.Yaw,0).Vector();
        const FVector Mid=FVector(G.X,G.Y,0)+(G.bWall ? Front*(G.D*.5) : FVector::ZeroVector);
        const bool bAlongX=FMath::Abs(Front.Y)>.7;
        const double HX=(bAlongX ? G.W : G.D)*.5,HY=(bAlongX ? G.D : G.W)*.5;
        Block(Mid.X-HX,Mid.Y-HY,G.Z,Mid.X+HX,Mid.Y+HY,G.Z+G.H);
    }
    for (const FVector& S : Sofas) Block(S.X-99,S.Y-43,S.Z,S.X+99,S.Y+43,S.Z+82);
    if (World.GetNetMode()!=NM_DedicatedServer)
    {
        for (const TCHAR* Name : {TEXT("House"),TEXT("Rooms")})
        {
            const bool bOutside=FCString::Strcmp(Name,TEXT("House"))==0;
            const FString MeshPath=FString::Printf(TEXT("/Game/Pryors/Environments/Interiors/Watchmaker/SM_Watchmaker%sEstate.SM_Watchmaker%sEstate"),Name,Name);
            if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*MeshPath))
            {
                // FBX needs a half-turn before the plot rotation.
                const FTransform Placement(FRotator(0,-90,0),At({1500,1100,0}));
                auto* Part=Town.Single(Mesh,Placement,false,bOutside ? 0.f : 6600.f);
                Part->SetCastShadow(true);
            }
            else UE_LOG(LogTemp,Error,TEXT("WATCHMAKER missing %s"),*MeshPath);
        }
        const auto Home=[&](const TCHAR* Name,double X,double Y,double Z,double Yaw,double Size=1.)
        {
            const FString Path=FString(TEXT("/Game/Pryors/Environments/Homes/"))+Name;
            Town.Model(Path,FTransform(FRotator(0,Yaw+90,0),At({X,Y,Z}),FVector(Size)),false,true,56);
        };
        if (auto* Sofa=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/Interiors/SM_Sofa.SM_Sofa")))
        {
            for (const FVector& Place : {FVector(2520,973,8),FVector(1010,903,8)})
                Town.Single(Sofa,FTransform(FRotator::ZeroRotator,At(Place)),false,5200);
            for (const FVector& Place : Sofas)
                Town.Single(Sofa,FTransform(FRotator::ZeroRotator,At(Place)),false,5200);
        }
        for (double X : {820.,1200.,1930.,2310.})
            Home(TEXT("SM_LivingArmchair"),X,635,8,(X==820. || X==1930.) ? 16. : 164.);
        Home(TEXT("SM_HomePictureBay"),2978,556,217,180);
        Home(TEXT("SM_HomePictureBoat"),2540,1100,210,-90);
        Home(TEXT("SM_HomePictureBottle"),850,1100,211,-90);
        Home(TEXT("SM_HomeFloorLamp"),1175,954,8,-90);
        Home(TEXT("SM_HomeFloorLamp"),2712,997,8,-90);
        Home(TEXT("SM_HomePlant"),1306,-54,3,0);
        Home(TEXT("SM_HomePlant"),1694,-54,3,0);
        for (double X : {757.,1160.,1775.,2130.,2675.,2850.})
            Home(TEXT("SM_HomePlant"),X,-86,477,0,.8);
        for (const FVector& Place : {FVector(75,90,8),FVector(2884,90,8),FVector(2865,1064,8),
                FVector(1495,1205,8),FVector(1990,2115,8),FVector(212,2120,8)})
            Home(TEXT("SM_HomePlant"),Place.X,Place.Y,Place.Z,0);
        Home(TEXT("SM_HomePictureBay"),2640,1110,590,-90);
        Home(TEXT("SM_HomePlant"),2345,1045,428,0);
        Home(TEXT("SM_LivingRug"),1075,335,428,90);
        Home(TEXT("SM_LivingLowTable"),1075,335,429,0);
        Home(TEXT("SM_LivingArmchair"),960,327,429,17);
        Home(TEXT("SM_LivingArmchair"),1190,327,429,163);
        Home(TEXT("SM_HomeFloorLamp"),957,202,428,0);
        Home(TEXT("SM_LivingRug"),2120,1870,428,90);
        Home(TEXT("SM_LivingLowTable"),2120,1870,429,0);
        Home(TEXT("SM_LivingArmchair"),2005,1862,429,9);
        Home(TEXT("SM_LivingArmchair"),2235,1862,429,171);
        Home(TEXT("SM_HomeFloorLamp"),2002,1737,428,0);
        Home(TEXT("SM_HomePlant"),917,110,428,0);
        Home(TEXT("SM_HomePlant"),2910,160,428,0);
        Home(TEXT("SM_HomePlant"),1350,2100,428,0);
        Home(TEXT("SM_LivingArmchair"),1085,1745,428,-141);
        Home(TEXT("SM_HomePictureBottle"),1249,1680,578,180);
        Home(TEXT("SM_HomePictureBoat"),1710,1132,558,90);
        Home(TEXT("SM_HomePlant"),1500,1220,428,0);
        Home(TEXT("SM_LivingRug"),2612,1630,428,0);
        for (const auto& G : Groups)
        {
            const FString Mesh=FString(TEXT("SM_"))+G.Name;
            Home(*Mesh,G.X,G.Y,G.Z,G.Yaw);
            const FVector Front=FRotator(0,G.Yaw,0).Vector();
            if (FCString::Strcmp(G.Name,TEXT("LivingSideboard"))==0)
                Home(TEXT("SM_LivingShelfThings"),G.X+Front.X*27,G.Y+Front.Y*27,G.Z+G.H,G.Yaw);
            else if (FCString::Strcmp(G.Name,TEXT("LivingLowTable"))==0)
            {
                Home(TEXT("SM_LivingThings"),G.X,G.Y,G.Z+G.H,G.Yaw);
                Home(TEXT("SM_LivingRug"),G.X,G.Y,G.Z,G.Yaw);
            }
        }
        Home(TEXT("SM_HomeTelevision"),2400,1147,58,90);
        Home(TEXT("SM_HomePictureBoat"),2977,1630,608,180,1.9);
        for (const FVector& Place : {FVector(2255,1600,8),FVector(2420,640,428),FVector(510,1800,428)})
            Home(TEXT("SM_HomeFloorLamp"),Place.X,Place.Y,Place.Z,0);
        // The owner's clocks, at different sizes on the two long blank walls.
        for (double Floor : {8.,428.})
        {
            Home(TEXT("SM_HomeClock"),2977,790,Floor+182,180,1.7);
            Home(TEXT("SM_HomeClock"),2977,858,Floor+212,180,1.1);
            Home(TEXT("SM_HomeClock"),2977,866,Floor+158,180,1.4);
            Home(TEXT("SM_HomeClock"),2977,924,Floor+190,180,.9);
        }
        Home(TEXT("SM_HomeClock"),740,1099,212,-90,1.6);
        Home(TEXT("SM_HomeClock"),2280,1099,214,-90,1.5);
        const auto Light=[&](double X,double Y,double Z,float Reach,float Candelas)
        {
            const FVector P=At({X,Y,Z});
            Town.Lamp(P.X,P.Y,P.Z,Reach,Candelas,.08f);
        };
        Light(1000,670,287,956,32);
        Light(2080,615,287,948,29);
        Light(2612,480,287,850,23);
        Light(412,1668,287,840,34);
        Light(1300,1668,287,920,32);
        Light(2270,1668,287,978,36);
        Light(355,790,652,1090,69);
        // The soffit beside the stair had no light of its own.
        Light(100,700,250,620,12);
        Light(1500,-124,315,495,6);
        Light(1920,-71,165,139,1.8f);
        Light(2538,96,124,165,2);
        Light(1050,500,698,990,35);
        Light(1810,525,698,990,32);
        Light(2600,675,698,990,34);
        Light(1750,1600,698,990,37);
        Light(2570,1640,698,990,35);
    }
    PryorsValuables::Build(Owner);
    if (auto* GM=World.GetAuthGameMode<APryorsGameMode>())
    {
        APryorsLegendaryEntrance::Create(World,Origin+At({1500,11,8}),Origin+At({2170,2189,8}),
            Origin+At({1920,-44,97}),0,196,295);
        static const PryorsTestTown::FPiece Stock[]={
            {16,{2550,62,8},90},{0,{1720,1071,8},-90},{5,{1960,1081,8},-90},
            {16,{2550,2118,8},-90},{0,{700,1151,8},90},{7,{1120,2145,8},-90},{2,{905,1330,8},0},
            {16,{2640,1069,428},-90},{7,{1710,1158,428},90},{0,{1302,1690,428},0},{1,{1218,1920,428},180}
        };
        for (const auto& Piece : Stock)
        {
            const bool bUpstairs=Piece.At.Z>400;
            if (!PryorsWatchmakerLoot::Spawn(*GM,Piece.Model,Origin+At(Piece.At),Piece.Yaw+90.,
                bUpstairs,!bUpstairs && Piece.At.Y>1122))
                UE_LOG(LogTemp,Error,TEXT("WATCHMAKER failed to spawn furniture %d"),Piece.Model);
        }
    }
}
