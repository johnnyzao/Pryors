// Inside PryorsTestTownParts. The annex begins outside the east edge of the driving ring.
static void LegendaryJeweller(FBuilder& Town)
{
    using namespace PryorsJewellerStock;
    const FVector Centre=PryorsLegendaryJeweller::Centre;
    const auto Point=[&](double X,double Y,double Z){return Centre+FVector(X,Y,Z);};
    Town.Box(Point(0,550,-80),{6000,5900,160},TEXT("shale"));
    Town.Yard(Centre.X,Centre.Y+550,.7,6000,5900,TEXT("Pad"));
    Town.Yard(Centre.X,Centre.Y+2160,1.3,5960,1820,TEXT("Setts"));
    Town.Yard(Centre.X,Centre.Y-1540,1.3,4360,560,TEXT("Setts"));
    for (double S:{-1.,1.})
    {
        Town.Yard(Centre.X+S*2050,Centre.Y,1.3,500,2500,TEXT("Setts"));
        // Clear of the outer lane. Both flights crest the original 120 cm guard wall.
        for (int32 I=0;I<6;++I)
        {
            const double Height=18.*(6-I);
            Town.Box(Point(-3050+S*(69+I*38),2160,Height*.5),{38,480,Height},TEXT("concrete"));
        }
        Town.Box(Point(0,S<0 ? -2390. : 3490.,64),{6000,20,128},TEXT("concrete"));
    }
    Town.Box(Point(2990,550,64),{20,5860,128},TEXT("concrete"));
    Town.Model(TEXT("/Game/Pryors/Environments/LegendaryJeweller/SM_LegendaryHall"),
        FTransform(Centre),true,true);
    PryorsJewellerAccess::Build(&Town.Owner);

    // Open wall cabinets: centre and heading. The same rows build their woodwork in hall.py.
    static const FVector Cabinets[]={
        {-400,-494,90},{400,-494,90},{-1580,-494,90},{1580,-494,90},{0,-1196,90},
        {-559,-880,0},{559,-880,180},{-641,-880,180},{641,-880,0},{-1746,-880,0},{1746,-880,180}};
    if (Town.Owner.HasAuthority())
    {
        UWorld& World=*Town.Owner.GetWorld();
        const auto Put=[&](ENames Index,FVector Base,double Facing)
        {
            const FGood& Good=Goods[Index];
            const FRotator Rotation(0,Facing+Good.Yaw,0);
            const FVector At=Town.Owner.GetActorTransform().TransformPosition(Centre+Base+Rotation.RotateVector(Good.Offset));
            APryorsJewellerDisplay::Spawn(World,At,float(Rotation.Yaw),float(Good.Scale),uint8(Good.Kind),Good.Path);
        };
        constexpr ENames Lower[]={Coins,Watch,GoldBar,Ring,Necklace,Diamonds,ShelfWatch};
        constexpr ENames Upper[]={WindowBust,Statuette,ShelfNecklace,Perfume,WindowBust};
        for (int32 I=0;I<UE_ARRAY_COUNT(Cabinets);++I)
            for (int32 J=0;J<3;++J)
            {
                const FVector& Row=Cabinets[I];
                const FRotator Turn(0,Row.Z,0);
                const FVector Middle(Row.X,Row.Y,0);
                Put(Lower[(I*3+J)%7],Middle+Turn.RotateVector(FVector(11,90.*(J-1),80)),Row.Z);
                Put(Upper[(I*3+J)%5],Middle+Turn.RotateVector(FVector(6,90.*(J-1),156)),Row.Z);
            }
        // Open backs to the windows. The exterior pane blocks the player and the use ray.
        for (double S:{-1.,1.})
        {
            for (int32 I=0;I<4;++I)
            {
                const double X=S*(300.+400.*I);
                // The raised centre faces the street. Turn the lower pieces into the room.
                Put(WindowBust,{X,1190,119},90);
                Put(I%2 ? Statuette : ShelfNecklace,{X-83,1190,99},-65);
                Put(I%2 ? ShelfNecklace : WindowBust,{X+83,1190,99},-115);
            }
            constexpr ENames Low[]={Watch,Necklace,Diamonds,Coins,ShelfWatch,Ring};
            constexpr ENames High[]={Statuette,WindowBust,ShelfNecklace,WindowBust,Perfume,ShelfNecklace};
            for (int32 I=0;I<4;++I)
                for (int32 J=0;J<3;++J)
                {
                    const double Y=-285.+385.*I+90.*(J-1);
                    const int32 Index=(I*3+J+(S<0 ? 0 : 2))%6;
                    Put(Low[Index],{S*1735,Y,80},S<0 ? 0 : 180);
                    Put(High[Index],{S*1740,Y,156},S<0 ? 0 : 180);
                }
            // The centre decks sit above the counters. Both ends of every island hold loose pieces.
            for (double X:{S*420,S*1170})
                for (double Y:{-100.,720.})
                {
                    const double Yaw=S<0 ? 0 : 180;
                    Put(Y>0 ? Statuette : GoldBar,{X,Y-49,105},Yaw);
                    Put(Y>0 ? WindowBust : ShelfNecklace,{X,Y,105},Yaw);
                    Put(Y>0 ? ShelfNecklace : ShelfWatch,{X,Y+49,105},Yaw);
                    Put(Watch,{X,Y+96,82},90);
                    Put(Y>0 ? Diamonds : Coins,{X,Y-96,82},-90);
                }
            const double Bench=S*1200;
            Put(S<0 ? WindowBust : ShelfNecklace,{Bench-84,-1207,152},90);
            Put(S<0 ? Perfume : Statuette,{Bench,-1207,152},90);
            Put(S<0 ? Statuette : WindowBust,{Bench+84,-1207,152},90);
            Put(S<0 ? CashBrick : CashStack,{Bench-84,-1153,105},90);
            Put(S<0 ? GoldBar : Diamonds,{Bench,-1153,105},90);
            Put(S<0 ? Coins : Ring,{Bench+84,-1153,105},90);
        }
    }

    if (!FApp::CanEverRender() || Town.Owner.GetNetMode()==NM_DedicatedServer) return;
    auto* Sign=NewObject<UTextRenderComponent>(&Town.Owner);
    Sign->SetupAttachment(Town.Owner.GetRootComponent());
    Sign->SetRelativeLocation(Point(0,1270,414));
    Sign->SetRelativeRotation(FRotator(0,90,0));
    Sign->SetHorizontalAlignment(EHTA_Center);
    Sign->SetVerticalAlignment(EVRTA_TextCenter);
    Sign->SetTextRenderColor(FColor(221,192,132));
    Sign->SetWorldSize(51);
    Sign->SetCullDistance(7800);
    Sign->RegisterComponent();
    PryorsText::Sign(*Sign,TEXT("JEWELRY"));
    for (double Y:{-870.,-80.,710.})
        for (double X:{-1200.,0.,1200.})
            Town.Lamp(Centre.X+X,Centre.Y+Y,312,695,8,.20f);
    // Warm light above each display reaches the brass edges without flooding the aisle.
    for (double X:{-1170.,-420.,420.,1170.})
        for (double Y:{-100.,720.})
            Town.Lamp(Centre.X+X,Centre.Y+Y,135,222,2.4f,.42f);
    for (double S:{-1.,1.})
        for (double X:{300.,700.,1100.,1500.})
            Town.Lamp(Centre.X+S*X,Centre.Y+1120,215,238,2.4f,.25f);
    // One lamp in front of each wall cabinet, and one between each pair on the long walls.
    for (const FVector& Row : Cabinets)
    {
        const FVector At=Centre+FVector(Row.X,Row.Y,0)+FRotator(0,Row.Z,0).RotateVector(FVector(95,0,0));
        Town.Lamp(At.X,At.Y,205,250,3.f,.35f);
    }
    for (double S:{-1.,1.})
        for (double Y:{-92.,677.})
            Town.Lamp(Centre.X+S*1640,Centre.Y+Y,205,340,4.5f,.35f);
}
