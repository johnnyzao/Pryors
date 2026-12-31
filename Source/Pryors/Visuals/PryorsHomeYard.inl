    void DressHomeYard(FSite& Site,const FHome& H)
    {
        auto Prop=[&](const TCHAR* Path,double X,double Y,double Z,double Yaw,double Size=1.)
        {
            return Site.Prop(Path,FTransform(FRotator(0,Yaw,0),FVector(X,Y,Z)*100,FVector(Size)),Shade,65);
        };
        const double PostY=H.Deep*.5-.65;
        Site.Box(Wood,4.92,PostY,0,.12,.12,1.31,Wall,65);
        Prop(TEXT("/Game/Pryors/Environments/PurpleHouse/SM_Letterbox"),4.92,PostY-.06,1.12,0);
        // Metres in plot space. Leave the gate, the car bays and the service route clear.
        struct FYardFit
        {
            const FHouseData* House;
            double GrillX,GrillY,ReelX,ReelY,MowerX,MowerY;
            bool AlongY;
        };
        static const FYardFit Fits[]={
            {&FirstData,-10.6,10.4,6.1,3.8,-6.8,11.,false},
            {&SecondData,-16.4,11.,4.8,-.6,-14.52,9.26,false},
            {&ThirdData,-21.,6.3,5.8,.85,-8.4,10.1,true},
            {&FourthData,-20.,16.,6.6,6.8,-18.4,13.4,false},
            {&RanchData,-36.,16.,8.7,14.4,-34.,13.4,false},
            {&BrickData,15.,18.,12.5,4.5,11.8,18.3,false}
        };
        const FYardFit* Fit=nullptr;
        for (const auto& Entry : Fits) if (H.Data==Entry.House) { Fit=&Entry; break; }
        if (!Fit) return;
        const bool bSecond=H.Data==&SecondData;
        const bool bThird=H.Data==&ThirdData;
        const bool bAcrossLawn=!Fit->AlongY;
        const FFinish Wear{nullptr,TEXT("coal"),0,0,TEXT("/Game/Pryors/Environments/Homes/Yard/M_HomeDrive")};
        if (FSite::Has(Wear))
        {
            constexpr auto Plane=TEXT("/Engine/BasicShapes/Plane.Plane");
            const auto Marks=[&](double X,double Y,double Z,double Wide,double Long)
            {
                Site.Put(Plane,Wear,FTransform(FQuat::Identity,FVector(X,Y,Z),FVector(Wide,Long,1)),Paint,50);
            };
            if (bSecond || bThird)
            {
                Marks(0,bSecond ? 700 : 915,5.4,4.96,17.4);
                Marks(0,bSecond ? -650 : -448,3.2,4.1,7.8);
            }
            else if (H.Data==&FirstData) Marks(0,821,.6,3.9,8.);
            else if (H.Data==&FourthData) Marks(0,1600,1.9,4.8,10.2);
            else if (H.Data==&RanchData) Marks(0,1740,1.8,4.8,12.8);
            else if (H.Data==&BrickData) Marks(0,1820,2.1,4.8,11.2);
        }
        const double X=Fit->GrillX,Y=Fit->GrillY;
        if (Prop(TEXT("/Game/Pryors/Art/PortoGaia/StreetFestival/SM_FestivalGrill"),X,Y,.12,bAcrossLawn ? 180 : -90))
            Site.Box(Iron,X,Y,0,bAcrossLawn ? 1.74 : .72,bAcrossLawn ? .72 : 1.74,1.17,Solid|Unseen,0);
        for (double Side : {-1.,1.})
        {
            const double PoleX=bAcrossLawn ? X+Side*1.25 : X-.7;
            const double PoleY=bAcrossLawn ? Y+.7 : Y+Side*1.25;
            Site.Box(Wood,PoleX,PoleY,0,.11,.11,2.24,Wall,65);
            Prop(TEXT("/Game/Pryors/Environments/Cave/SM_CaveWallLamp"),PoleX+(bAcrossLawn ? 0. : .06),PoleY-(bAcrossLawn ? .06 : 0.),2.04,bAcrossLawn ? -90 : 0);
            Site.Light(PoleX+(bAcrossLawn ? 0. : .27),PoleY-(bAcrossLawn ? .27 : 0.),1.93,3.8f,28.f,0,false);
        }
        const double ReelX=Fit->ReelX, ReelY=Fit->ReelY;
        Site.Box(Wood,ReelX,ReelY,0,.13,.13,1.04,Wall,50);
        Prop(TEXT("/Game/Pryors/Environments/Cave/SM_CaveHose"),ReelX,ReelY+.035,.38,90);
        // Keep the whole centre bay available for the player's vehicle.
        const double Offset=bThird ? 2.02 : 0.;
        auto Equipment=[&](const TCHAR* Name,double Lateral,double Depth,double Width,double Length,double Height,double Yaw)
        {
            const FString Path=FString(TEXT("/Game/Pryors/Environments/Neighbourhood/SM_"))+Name;
            if (Prop(*Path,Lateral,Depth+Offset,.025,Yaw))
                Site.Box(Iron,Lateral,Depth+Offset,.025,Width,Length,Height,Solid|Unseen,0);
        };
        if (bSecond || bThird) Equipment(TEXT("Compressor"),3.,-3.65,.5,1.4,1.1,0);
        if (bSecond || bThird) Equipment(TEXT("ToolChest"),bSecond ? 2.08 : -1.02,bSecond ? -10.55 : -11.26,1.5,.78,1.45,-90);

        // Shared lawn equipment. The two paths meet the lawns on different sides.
        auto YardItem=[&](const TCHAR* Name,double AtX,double AtY,double AtZ,double Yaw)
        {
            const FString Path=FString(TEXT("/Game/Pryors/Environments/Homes/Yard/SM_HomeYard_"))+Name;
            return Prop(*Path,AtX,AtY,AtZ,Yaw);
        };
        const double LawnX=Fit->MowerX,LawnY=Fit->MowerY;
        if (YardItem(TEXT("Mower"),LawnX,LawnY,.0002,15))
            Site.Box(Iron,LawnX,LawnY,0,1.26,.59,.56,Solid|Unseen,0);
        YardItem(TEXT("Scraps"),bAcrossLawn ? X-.98 : X+.8,bAcrossLawn ? Y-.8 : Y-.98,.0002,bAcrossLawn ? 7 : 97);
        // Internal garage equipment stays against a solid wall, outside the overhead door travel.
        if (!bSecond)
        {
            struct FKit { const FHouseData* House; double X,Y,Floor,Yaw; };
            static const FKit Kits[]={
                {&ThirdData,3.37,-4.64,.025,180},
                {&FourthData,-7.97,-3.3,.025,0},
                {&RanchData,4.77,-6.25,0,180},
                {&BrickData,-12.1,12.26,0,-90}
            };
            for (const auto& Kit : Kits) if (H.Data==Kit.House)
            {
                const FRotator Facing(0,Kit.Yaw,0);
                auto Tool=[&](const TCHAR* Name,double Forward,double Side,double Angle,FVector Size,double Pivot=0.)
                {
                    const FVector At=FVector(Kit.X,Kit.Y,Kit.Floor)+Facing.RotateVector(FVector(Forward,Side,0));
                    if (!YardItem(Name,At.X,At.Y,At.Z,Kit.Yaw+Angle) || Size.IsNearlyZero()) return;
                    const FVector Centre=At+Facing.RotateVector(FVector(Pivot,0,0));
                    Site.Box(Iron,Centre.X,Centre.Y,Kit.Floor,Size.X,Size.Y,Size.Z,Solid|Unseen,0,Facing.Quaternion());
                };
                Tool(TEXT("WallPair"),0,0,0,{.274,1.34,.56},.137);
                Tool(TEXT("Extinguisher"),.16,1,0,{.27,.22,.67});
                Tool(TEXT("Jack"),.2,-1.22,90,{.25,.78,.23});
                Tool(TEXT("Battery"),.24,1.52,0,{.38,.28,.24});
                Tool(TEXT("Rags"),.58,-.42,0,FVector::ZeroVector);
            }
            return;
        }

        // The pair is authored with its pivot on the back of the tyres.
        constexpr double Slab=.0252, Top=.9652;
        if (YardItem(TEXT("WallPair"),-3.399,-5.67,Slab,0))
            Site.Box(Iron,-3.262,-5.67,Slab,.274,1.34,.56,Solid|Unseen,0);
        if (YardItem(TEXT("Steps"),-3.1855,-8.62,Slab,90))
            Site.Box(Iron,-3.1855,-8.62,Slab,.41,.48,1.87,Solid|Unseen,0);
        if (YardItem(TEXT("Extinguisher"),-2.66,-2.38,Slab,0))
            Site.Box(Iron,-2.66,-2.38,Slab,.27,.22,.67,Solid|Unseen,0);
        if (YardItem(TEXT("Jack"),-2.25,-10.64,Slab,0))
            Site.Box(Iron,-2.25,-10.64,Slab,.78,.25,.23,Solid|Unseen,0);
        YardItem(TEXT("Battery"),-1.47,-10.65,Slab,180);
        YardItem(TEXT("CanA"),-.94,-10.68,Slab,0);
        YardItem(TEXT("CanB"),-.5,-10.68,Slab,0);
        YardItem(TEXT("Radio"),3.07,-6.32,Top,-90);
        YardItem(TEXT("Rags"),2.8,-6.73,Top,90);
    }
