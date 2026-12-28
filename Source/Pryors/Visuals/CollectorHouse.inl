// TestZone only. The existing avenue buildings, their launch flags and their stock stay independent.
#include "PryorsValuablesPlan.h"

namespace PryorsTestTownParts
{
    static void BuildCollectorHouse(FBuilder& Town)
    {
        AActor& Owner=Town.Owner;
        UWorld& World=*Owner.GetWorld();
        if (!World.GetMapName().EndsWith(TEXT("TestZone"))) return;
        const FVector C=PryorsValuablesPlan::Centre;
        const bool Render=World.GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender();
        const auto Point=[&](double X,double Y,double Z){return C+FVector(X,Y,Z);};
        const auto Solid=[&](double X,double Y,double Z,double W,double D,double H,double Angle=0.)
        {
            Town.Veil(FTransform(FRotator(0,Angle,0),Point(X,Y,Z),FVector(W,D,H)/100.));
        };
        // The eastern court starts flush with the outside of the existing kerb. Walking access is
        // over it, leaving the inside two driving lanes as they are.
        Town.Box(Point(0,-775,-80),FVector(7600,7650,160),TEXT("shale"));
        Town.Yard(C.X,C.Y-775,.65,7600,7650,TEXT("Pad"));
        Town.Yard(C.X,C.Y,1.1,5030,3670,TEXT("Setts"));
        Town.Yard(C.X,C.Y-3200,1.4,1640,2720,TEXT("Setts"));
        Town.Yard(C.X-2300,C.Y-2900,1.6,2990,620,TEXT("Setts"));
        Town.Yard(C.X,C.Y+2240,1.6,860,815,TEXT("Setts"));
        for (double Side:{-1.,1.})
        {
            for (int32 I=0;I<6;++I)
            {
                const double Height=(6-I)*18.;
                Town.Box(Point(-3850+Side*(69+I*38),-2900,Height*.5),FVector(38,528,Height),TEXT("concrete"));
            }
            Town.Box(Point(Side*690,-3190,1.75),FVector(19,2690,.45),TEXT("slate"),false);
            for (double X:{1110.,1870.,2600.})
            {
                const FVector V=Point(Side*X,-2250,1.9);
                Town.Model(TEXT("/Game/Pryors/Environments/Plants/SM_LotHydrangea"),FTransform(V),false,true,62);
            }
            for (double Y:{-1850.,-3440.,2110.})
                Town.Model(TEXT("/Game/Pryors/Environments/Plants/SM_LotCypress"),
                    FTransform(FRotator(0,Side*30,0),Point(Side*2450,Y,1),FVector(1.47)),true,true,112);
            for (double Y:{-1200.,-420.,420.,1200.,2280.})
                Town.Model(TEXT("/Game/Pryors/Environments/Plants/SM_LotOlive"),
                    FTransform(FRotator(0,Side*Y/17.,0),Point(Side*3110,Y,1),FVector(1.28)),true,true,89);
            for (double X:{750.,1330.,1930.})
                Town.Model(TEXT("/Game/Pryors/Environments/Plants/SM_LotOrange"),
                    FTransform(Point(Side*X,2285,1.)),true,true,83);
        }
        for (int32 K=0;K<5;++K)
            Town.Box(Point(0,-2220-512*K,1.72),FVector(1380,16,.47),TEXT("slate"),false);
        Town.Fence(C.X-3724,C.Y-4573,C.X+3724,C.Y-4573,14);
        Town.Fence(C.X+3724,C.Y-4573,C.X+3724,C.Y+2875,14);
        Town.Fence(C.X+3724,C.Y+2875,C.X-3724,C.Y+2875,14);

#define COLLECTOR_BLOCK(X,Y,Z,W,D,H) Solid(X,Y,Z,W,D,H);
#define COLLECTOR_LAMP(A,B,Z,R,P) if (Render) Town.Lamp(C.X+A,C.Y+B,Z,R,P*.49f,.07f);
#include "CollectorRooms.inl"
#undef COLLECTOR_BLOCK
#undef COLLECTOR_LAMP
        // An uninterrupted walking surface meets each end of the twenty-four visible steps.
        const FVector Rise(0,960,450);
        const FQuat Tilt=FQuat::FindBetweenNormals(FVector::RightVector,Rise.GetSafeNormal());
        const FVector Stair=Point(0,30,233)-Tilt.RotateVector(FVector(0,0,9));
        Town.Veil(FTransform(Tilt,Stair,FVector(4.44,Rise.Size()/100.,.18)));
        // Close off the space below the stairs so that the player cannot pass through a riser.
        for (int32 I=0;I<24;++I)
        {
            const double Height=I*18.75-4;
            if (Height>0) Solid(0,-430+40*I,8+Height*.5,439,40,Height);
        }
        if (Render)
        {
            for (const TCHAR* Name:{TEXT("Facade"),TEXT("Hall")})
            {
                const FString Path=FString::Printf(TEXT("/Game/Pryors/Environments/Interiors/CollectorHouse/SM_Collector%s.SM_Collector%s"),Name,Name);
                if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path))
                    Town.Single(Mesh,FTransform(FRotator(0,180,0),C),false,FCString::Strcmp(Name,TEXT("Hall"))==0 ? 8200.f : 0.f)->SetCastShadow(true);
                else UE_LOG(LogTemp,Error,TEXT("COLLECTOR_MISSING %s"),*Path);
            }
            Town.Lamp(C.X,C.Y-1710,430,658,13,.035f);
            Town.Lamp(C.X,C.Y+1620,320,530,16,.045f);
            // Illumination from the floor lamps, the lower landing and the glazing above the stair.
            Town.Lamp(C.X,C.Y-568,301,828,51,.035f);
            for (double Side:{-1.,1.})
            {
                Town.Lamp(C.X+Side*473,C.Y+240,219,590,19,.045f);
                Town.Lamp(C.X+Side*473,C.Y+240,669,590,17,.045f);
            }
            // The patterned centre sits inside the original woven border.
            for (double Floor:{8.,458.})
                for (double Side:{-1.,1.})
                    Town.Model(TEXT("/Game/Pryors/Environments/Homes/SM_LivingRug"),
                        FTransform(FRotator(0,90,0),Point(Side*1470,Side*780,Floor+1.43),FVector(1.5,1.5,.5)),false,false,39);
        }
        const auto Fit=[&](const TCHAR* Name,double X,double Y,double Z,double Yaw=0.,double Width=0.,double Depth=0.,double Height=0.,double Scale=1.)
        {
            if (Render)
            {
                const bool Interior=FCString::Strcmp(Name,TEXT("Sofa"))==0 || FCString::Strcmp(Name,TEXT("Bed"))==0;
                const FString Asset=FString::Printf(TEXT("/Game/Pryors/Environments/%s/SM_%s"),Interior ? TEXT("Interiors") : TEXT("Homes"),Name);
                Town.Model(Asset,FTransform(FRotator(0,Yaw,0),Point(X,Y,Z),FVector(Scale)),false,true,41);
            }
            if (Width>0) Solid(X,Y,Z+Height*.5,Depth,Width,Height,Yaw);
        };
        const auto Seat=[&](double X,double Y,double Z,double Yaw)
        {
            Fit(TEXT("KitchenChair"),X,Y,Z,Yaw,39,39,86);
        };
        const auto Sofa=[&](double X,double Y,double Z,double Yaw)
        {
            Fit(TEXT("Sofa"),X,Y,Z,Yaw,198,85,85);
        };
        const auto Shelf=[&](double X,double Y,double Z,double Yaw)
        {
            Fit(TEXT("LivingSideboard"),X,Y,Z,Yaw,220,61,95);
            Fit(TEXT("LivingShelfThings"),X,Y,Z+95,Yaw);
        };
        const auto Plant=[&](double X,double Y,double Z)
        {
            Fit(TEXT("HomePlant"),X,Y,Z,0.,0.,0.,0.,.86);
        };
        for (double S:{-1.,1.})
        {
            Fit(TEXT("HomePlant"),S*485,-1710,8,0.,0.,0.,0.,1.24);
            Plant(S*2010,-1695,468);
            Plant(S*2010,1695,468);
            for (double Floor:{8.,458.})
            {
                for (double Y:{-1390.,1360.})
                {
                    Plant(S*602,Y,Floor);
                    Plant(S*850,Y,Floor);
                }
                Plant(S*2180,110,Floor);
                const bool Seaward=(S>0)==(Floor<400);
                Fit(Seaward ? TEXT("HomePictureBay") : TEXT("HomePictureBoat"),
                    S*686,-173,Floor+223,S>0 ? 180 : 0,0.,0.,0.,Seaward ? 1.94 : 2.26);
                Fit(Seaward ? TEXT("HomeClock") : TEXT("HomePictureBottle"),
                    S*686,203,Floor+221,S>0 ? 180 : 0,0.,0.,0.,1.72);
                Fit(TEXT("HomePictureBottle"),S*1990,14,Floor+193,90,0.,0.,0.,1.9);
                Fit(TEXT("HomeClock"),S*1080,-14,Floor+216,-90,0.,0.,0.,1.58);
                Fit(TEXT("HomeSwitch"),S*687,-1091,Floor+121,S>0 ? 180 : 0);
                Fit(TEXT("HomeFloorLamp"),S*594,376,Floor);
                Fit(TEXT("HomePlant"),S*1510,1406,Floor);
            }
        }
        // The front wings are a tasting room and a music salon.
        for (double Floor:{8.,458.})
        {
            Plant(-360,-450,Floor);
            Plant(360,-450,Floor);
        }
        Fit(TEXT("LivingArmchair"),-531,-281,8,31,84,86,92);
        Fit(TEXT("LivingArmchair"),512,-190,8,158,84,86,92);
        Fit(TEXT("LivingArmchair"),-458,-106,458,22,84,86,92);
        Fit(TEXT("LivingArmchair"),-476,164,458,-28,84,86,92);
        Fit(TEXT("LivingLowTable"),-455,32,458,0,120,65,42);
        Fit(TEXT("LivingThings"),-455,32,500,0);
        Shelf(643,26,458,180);
        Fit(TEXT("LivingRug"),-2038,-1190,8,90);
        Fit(TEXT("LivingLowTable"),-2020,-1103,8,90,120,65,42);
        Fit(TEXT("LivingThings"),-2020,-1103,50,90);
        for (double X:{-1680.,-1510.,-1350.}) Seat(X,-636,8,-90);
        Seat(-1803,-810,8,7);
        Seat(-1231,-780,8,168);
        Shelf(-983,-69,8,-90);
        Sofa(-2065,-1250,8,90);
        Fit(TEXT("HomeFloorLamp"),-2200,-1310,8);
        Fit(TEXT("KitchenStool"),-1820,-390,8,8,35,35,72);
        Sofa(1488,-100,8,-90);
        Sofa(1065,-311,8,0);
        Seat(1496,-694,8,-85);
        Seat(1242,-850,8,10);
        Fit(TEXT("LivingArmchair"),1840,-820,8,170,84,86,92);
        Fit(TEXT("HomeFloorLamp"),1810,-655,8);
        Shelf(1330,-1440,8,90);
        // North rooms. The pantry and the counting tables have independent access.
        Fit(TEXT("KitchenRunStone"),-2234,710,8,0,619,65,123);
        Fit(TEXT("KitchenLarder"),-2230,1150,8,0,82,71,185);
        Fit(TEXT("KitchenPots"),-2220,714,113);
        Fit(TEXT("KitchenFood"),-2220,898,113);
        for (double X:{-1552.,-1417.,-1278.})Fit(TEXT("KitchenStool"),X,934,8,-90,36,36,71);
        Shelf(-1003,72,8,90);
        Sofa(1040,1117,8,0);
        Seat(1370,879,8,-90);
        Seat(1519,917,8,-115);
        Fit(TEXT("LivingLowTable"),1276,1135,8,180,120,65,42);
        Fit(TEXT("LivingThings"),1276,1135,50,180);
        Shelf(2200,724,8,180);
        // Upper rooms. Beds, wardrobes and side tables keep their original scale.
        Fit(TEXT("LivingArmchair"),-1901,-531,458,-24,84,86,92);
        Fit(TEXT("HomeFloorLamp"),-1966,-491,458);
        Plant(-2159,-340,458);
        Fit(TEXT("LivingRug"),1608,-1272,458,90,0.,0.,0.,1.16);
        Fit(TEXT("LivingArmchair"),1250,-773,458,3,84,86,92);
        Fit(TEXT("HomeFloorLamp"),1157,-754,458);
        Fit(TEXT("LivingArmchair"),1840,-814,458,157,84,86,92);
        Plant(2105,-1128,458);
        Fit(TEXT("HomePictureBay"),904,-14,675,-90,0.,0.,0.,1.74);
        Shelf(1036,-77,458,-90);
        Fit(TEXT("HomePlant"),1821,-234,458,25,0.,0.,0.,1.15);
        for (double Y:{435.,1139.})
            Fit(TEXT("Bed"),-2100,Y,458,0,105,202,60);
        Fit(TEXT("Bed"),1560,-1335,458,90,105,202,60);
        Fit(TEXT("Bed"),1665,-1335,458,90,105,202,60);
        Sofa(1562,-570,458,-90);
        Fit(TEXT("HomeFloorLamp"),1770,-534,458);
        Shelf(2226,-773,458,180);
        Sofa(-1000,1110,458,180);
        Fit(TEXT("LivingArmchair"),-1770,844,458,-25,84,86,92);
        Fit(TEXT("HomeFloorLamp"),-1722,1032,458);
        Seat(-1500,-588,458,-90);
        Seat(-1344,-564,458,-103);
        Seat(-1197,-842,458,142);
        Shelf(-2210,-784,458,0);
        Fit(TEXT("LivingArmchair"),-980,-1100,458,135,84,86,92);
        Fit(TEXT("LivingCabinet"),1905,1461,458,-90,220,51,50);
        Fit(TEXT("HomeTelevision"),1905,1461,508,-90);
        Sofa(1900,1052,458,90);
        Seat(1520,563,458,93);
        Fit(TEXT("LivingArmchair"),1170,670,458,17,84,86,92);
        Fit(TEXT("HomeFloorLamp"),1112,535,458);
        const FVector Origin=Owner.GetActorLocation()+C;
        APryorsLegendaryEntrance::Create(World,Origin+FVector(0,-1540,8),Origin+FVector(0,1540,8),
            Origin+FVector(-230,-1590,108),-90,160,280);
        PryorsValuables::BuildEstate(Owner);
        if (auto* GM=World.GetAuthGameMode<APryorsGameMode>())
        {
            // Cabinets and safes still open normally, independent of the items above the tables.
            static const PryorsTestTown::FPiece Furniture[]={
                {0,{-1700,-55,8},-90},{5,{-1970,-55,8},-90},{16,{-2190,-888,8},0},
                {7,{-788,-378,8},180},{5,{1940,-66,8},-90},{16,{2180,-1112,8},180},
                {0,{771,-1211,8},0},{5,{752,376,8},0},{7,{778,209,8},0},{16,{2010,90,8},90},
                {7,{2180,321,8},180},{0,{-756,350,8},180},{2,{-1177,1450,8},-90},
                {0,{576,71,8},180},{5,{-577,64,8},0},
                {0,{-1081,-1450,458},90},{16,{-1900,-87,458},-90},{7,{-773,-210,458},180},
                {0,{2088,-73,458},-90},{1,{1394,-1389,458},90},{1,{1815,-1334,458},90},
                {7,{1118,-1377,458},90},{16,{799,-315,458},0},{7,{2178,380,458},180},
                {0,{1157,94,458},90},{16,{2185,724,458},180},{1,{-2150,769,458},0},
                {7,{-1670,1441,458},-90},{0,{-939,97,458},90},{16,{-1345,93,458},90}
            };
            int32 Placed=0;
            for (const auto& Piece:Furniture)
                if (PryorsWatchmakerLoot::Spawn(*GM,Piece.Model,Origin+Piece.At,Piece.Yaw,Piece.At.Z>400,Piece.At.Y>0))
                    ++Placed;
            UE_LOG(LogTemp,Display,TEXT("COLLECTOR_HOUSE furniture=%d surfaces=%d"),Placed,int32(UE_ARRAY_COUNT(PryorsValuablesPlan::Items)));
        }
    }
}
