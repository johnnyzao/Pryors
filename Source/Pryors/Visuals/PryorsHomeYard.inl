    void DressHomeYard(FSite& Site,const FHome& H)
    {
        auto Prop=[&](const TCHAR* Path,double X,double Y,double Z,double Yaw,double Size=1.)
        {
            return Site.Prop(Path,FTransform(FRotator(0,Yaw,0),FVector(X,Y,Z)*100,FVector(Size)),Shade,65);
        };
        const double PostY=H.Deep*.5-.65;
        Site.Box(Wood,4.92,PostY,0,.12,.12,1.31,Wall,65);
        Prop(TEXT("/Game/Pryors/Environments/PurpleHouse/SM_Letterbox"),4.92,PostY-.06,1.12,0);
        const bool bSecond=H.Data==&SecondData;
        if (!bSecond && H.Data!=&ThirdData) return;

        const FFinish Wear{nullptr,TEXT("coal"),0,0,TEXT("/Game/Pryors/Environments/Homes/Yard/M_HomeDrive")};
        if (FSite::Has(Wear))
        {
            constexpr auto Plane=TEXT("/Engine/BasicShapes/Plane.Plane");
            Site.Put(Plane,Wear,FTransform(FQuat::Identity,FVector(0,bSecond ? 700 : 915,5.4),FVector(4.96,17.4,1)),Paint,50);
            Site.Put(Plane,Wear,FTransform(FQuat::Identity,FVector(0,bSecond ? -650 : -448,3.2),FVector(4.1,7.8,1)),Paint,35);
        }
        const double X=bSecond ? -16.4 : -21.;
        const double Y=bSecond ? 11. : 6.3;
        if (Prop(TEXT("/Game/Pryors/Art/PortoGaia/StreetFestival/SM_FestivalGrill"),X,Y,.12,bSecond ? 180 : -90))
            Site.Box(Iron,X,Y,0,bSecond ? 1.74 : .72,bSecond ? .72 : 1.74,1.17,Solid|Unseen,0);
        for (double Side : {-1.,1.})
        {
            const double PoleX=bSecond ? X+Side*1.25 : X-.7;
            const double PoleY=bSecond ? Y+.7 : Y+Side*1.25;
            Site.Box(Wood,PoleX,PoleY,0,.11,.11,2.24,Wall,65);
            Prop(TEXT("/Game/Pryors/Environments/Cave/SM_CaveWallLamp"),PoleX+(bSecond ? 0. : .06),PoleY-(bSecond ? .06 : 0.),2.04,bSecond ? -90 : 0);
            Site.Light(PoleX+(bSecond ? 0. : .27),PoleY-(bSecond ? .27 : 0.),1.93,3.8f,28.f,0,false);
        }
        const double ReelX=bSecond ? 4.8 : 5.8, ReelY=bSecond ? -.6 : .85;
        Site.Box(Wood,ReelX,ReelY,0,.13,.13,1.04,Wall,50);
        Prop(TEXT("/Game/Pryors/Environments/Cave/SM_CaveHose"),ReelX,ReelY+.035,.38,90);
        // Keep the whole centre bay available for the player's vehicle.
        const double Offset=bSecond ? 0. : 2.02;
        auto Equipment=[&](const TCHAR* Name,double Lateral,double Depth,double Width,double Length,double Height,double Yaw)
        {
            const FString Path=FString(TEXT("/Game/Pryors/Environments/Neighbourhood/SM_"))+Name;
            if (Prop(*Path,Lateral,Depth+Offset,.025,Yaw))
                Site.Box(Iron,Lateral,Depth+Offset,.025,Width,Length,Height,Solid|Unseen,0);
        };
        Equipment(TEXT("Compressor"),3.,-3.65,.5,1.4,1.1,0);
        Equipment(TEXT("ToolChest"),bSecond ? 2.08 : -1.02,bSecond ? -10.55 : -11.26,1.5,.78,1.45,-90);

        // Shared lawn equipment. The two paths meet the lawns on different sides.
        auto YardItem=[&](const TCHAR* Name,double AtX,double AtY,double AtZ,double Yaw)
        {
            const FString Path=FString(TEXT("/Game/Pryors/Environments/Homes/Yard/SM_HomeYard_"))+Name;
            return Prop(*Path,AtX,AtY,AtZ,Yaw);
        };
        const double LawnX=bSecond ? -14.52 : -8.4;
        const double LawnY=bSecond ? 9.26 : 10.1;
        if (YardItem(TEXT("Mower"),LawnX,LawnY,.0002,15))
            Site.Box(Iron,LawnX,LawnY,0,1.26,.59,.56,Solid|Unseen,0);
        YardItem(TEXT("Scraps"),bSecond ? -17.38 : X+.8,bSecond ? 10.2 : Y-.98,.0002,bSecond ? 7 : 97);
        if (!bSecond) return;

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
