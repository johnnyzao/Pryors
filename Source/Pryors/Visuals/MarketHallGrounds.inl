// South-facing hall on the north-west apron. Keep the existing ring and guard rails.
namespace PryorsTestTownParts
{
    static void BuildMarketHall(FBuilder& Town,AActor& Owner)
    {
        using namespace PryorsMarketPlan;
        const double X=CentreX, Y=CentreY;
        Town.Box({X,Y-600,-80},{4700,5600,160},TEXT("shale"));
        Town.Yard(X,Y-600,.7,4700,5600,TEXT("Pad"));
        Town.Yard(X,Y-2445,1.3,4620,1910,TEXT("Setts"));
        Town.Yard(X,Y+1825,1.3,4620,650,TEXT("Setts"));
        for (double Side:{-1.,1.})
        {
            Town.Yard(X+Side*2055,Y,1.3,510,2980,TEXT("Setts"));
            Town.Fence(X+Side*2310,9800,X+Side*2310,15120,10);
            Town.Prop(TEXT("StreetLamp"),X+Side*2110,10900,90,60,140,520,TEXT("steel"));
            Town.Prop(TEXT("Bench"),X+Side*1910,11430,-90,180,62,84,TEXT("timber"));
            for (int32 I=0;I<6;++I)
            {
                const double Z=(6-I)*18.;
                Town.Box({-9000,9750+Side*(69+I*38),Z*.5},{432,38,Z},TEXT("concrete"));
            }
        }
        Town.Fence(X-2310,15120,X+2310,15120,9);
        Town.Fence(X-2310,9800,X-2310+3192,9800,6);
        Town.Box({-9000,9750,122},{432,100,4},TEXT("concrete"));
        const FString Folder=TEXT("/Game/Pryors/Environments/Interiors/CornerMarket/SM_Market");
        Town.Model(Folder+TEXT("Hall"),FTransform(FRotator(0,180,0),FVector(X,Y,0)),true);
        Town.Label(TEXT("MARKET"),FVector(X,Y-1517.5,430),-90,66);
        const TCHAR* Models[]={TEXT("Bay"),TEXT("Cooler"),TEXT("Window"),TEXT("Fruit")};
        for (const auto& D:Displays)
            Town.Model(Folder+Models[D.Model],FTransform(FRotator(0,180.+D.Yaw,0),FVector(X-D.X,Y-D.Y,4)),true,true,55);
        for (int32 I=-2;I<=2;++I)
            for (int32 J=-2;J<=2;++J)
                Town.Lamp(X+I*700,Y+J*575,395,685,36,.12f);
        APryorsMarket::Build(Owner);
    }
}
