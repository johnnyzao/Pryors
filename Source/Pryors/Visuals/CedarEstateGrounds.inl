// The estate has its own grounds behind the TestZone perimeter. The existing
// ring, guard wall, test lanes and original houses retain their transforms.
namespace PryorsTestTownParts
{
    static void BuildCedarEstate(FBuilder& Town, AActor& Owner)
    {
        const FVector Centre=CedarEstate::Centre;
        const double X=Centre.X, Y=Centre.Y;
        const auto Point=[&](double A,double B,double Z=0.) { return Centre+FVector(A,B,Z); };

        // 53.2 x 56 m. The apron starts at Y=9800, flush with the old perimeter.
        Town.Box(Point(0,-600,-80),FVector(5320,5600,160),TEXT("shale"));
        Town.Yard(X,Y-600,.7,5320,5600,TEXT("Pad"));
        Town.Yard(X,Y-2015,1.3,4140,1930,TEXT("Setts"));
        Town.Yard(X,Y-3190,1.3,600,420,TEXT("Setts"));
        for (double Side:{-1.,1.})
        {
            Town.Yard(X+Side*1950,Y,1.25,300,2100,TEXT("Setts"));
            Town.Fence(X+Side*2660,Y-3192,X+Side*2660,Y+2128,10);
            Town.Fence(X+Side*2660,Y-3192,X+Side*532,Y-3192,4);
            // Wide masonry steps across the one existing low wall.
            for (int32 I=0;I<6;++I)
            {
                const double Z=(6-I)*18.;
                Town.Box(Point(0,-3450+Side*(69+I*38),Z*.5),FVector(432,38,Z),TEXT("concrete"));
            }
        }
        Town.Fence(X-2660,Y+2128,X+2660,Y+2128,10);
        // Close the edges of the two short returns between the fence and the old barrier.
        for (double Side:{-1.,1.})
            Town.Box(Point(Side*2628,-3296,60),FVector(64,208,120),TEXT("brick"));
        Town.Box(Point(0,-3450,122),FVector(432,100,4),TEXT("concrete"));
        const auto Plant=[&](const TCHAR* Name,double A,double B,double Angle,double Scale,bool bTrunk)
        {
            Town.Model(FString(TEXT("/Game/Pryors/Environments/Plants/SM_Lot"))+Name,
                FTransform(FRotator(0,Angle,0),Point(A,B,1.),FVector(Scale)),bTrunk,true,75.f);
        };
        for (double Side:{-1.,1.})
        {
            Plant(TEXT("Cypress"),Side*810,-2800,Side*24,1.4,true);
            Plant(TEXT("Cypress"),Side*810,-2140,Side*81,1.25,true);
            Plant(TEXT("Olive"),Side*2360,-2390,Side*38,1.32,true);
            Plant(TEXT("Orange"),Side*2340,-1390,Side*78,1.17,true);
            Plant(TEXT("Hydrangea"),Side*2110,-1960,Side*28,1.15,false);
            Plant(TEXT("Shrub"),Side*2170,-2090,Side*70,1.15,false);
            for (int32 I=0;I<4;++I)
            {
                Plant(I%2 ? TEXT("Orange") : TEXT("Olive"),Side*(2340+I%2*85),-670+I*680,I*117+Side*25,1.12,true);
                Plant(TEXT("Hydrangea"),Side*2200,-620+I*515,I*54+Side*76,.95,false);
                Plant(TEXT("Cypress"),Side*(360+I*545),1770,Side*65+I*110,1.14,true);
            }
        }

        Town.Model(TEXT("/Game/Pryors/Environments/CedarEstate/SM_Exterior"),FTransform(Centre),true);
        // The furniture atlas is a regular mesh material. There is only one interior.
        if (auto* Room=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Environments/CedarEstate/SM_Interior")))
            Town.Single(Room,FTransform(Centre),true,6500.f);
        Town.Model(TEXT("/Game/Pryors/Environments/PurpleHouse/SM_Letterbox"),
            FTransform(Point(124,-1051.5,118)),false,true,40);
        const FVector Door=Owner.GetActorTransform().TransformPosition(Centre+CedarEstate::Entrance);
        APryorsLegendaryEntrance::Create(*Owner.GetWorld(),Door,FVector::ZeroVector,
            Door+FVector(124,-23,112),-90,136,240,false,PryorsFieldGrid::PurpleHouseKey);

#define CEDAR_LIGHT(A,B,Z,Reach,Power) Town.Lamp(X+A,Y+B,Z,Reach,.48f*Power,.14f);
#include "CedarEstatePlan.inl"
        Town.Lamp(X-124,Y-1092,193,245,1.9f,.06f);
        Town.Lamp(X+124,Y-1092,193,245,1.9f,.06f);
    }
}
