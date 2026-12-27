// Extend the training ground without modifying the ring road or its guard wall.
namespace PryorsTestTownParts
{
    static void BuildElectronicsGrounds(FBuilder& Town)
    {
        Town.Box({0,-11950,-80},{4300,4300,160},TEXT("shale"));
        Town.Yard(0,-11950,.65,4300,4300,TEXT("Pad"));
        Town.Yard(0,-10320,1.3,4232,1040,TEXT("Setts"));
        Town.Yard(0,-13720,1.3,4232,712,TEXT("Setts"));
        Town.Ground(0,-10310,4230,530,TEXT("road"));
        for (int32 I=-3; I<=3; ++I) Town.Ground(560*I,-10310,230,10,TEXT("foam"));
        for (double Side : {-1.,1.})
        {
            Town.Yard(Side*1700,-12100,1.3,768,2500,TEXT("Setts"));
            Town.Fence(Side*2128,-9800,Side*2128,-14056,8);
            for (int32 Step=0;Step<6;++Step)
            {
                const double Height=18.*(6-Step);
                Town.Box({0,-9750+Side*(69+Step*38),Height*.5},{484,38,Height},TEXT("concrete"));
            }
            Town.Prop(TEXT("StreetLamp"),Side*1620,-10650,90,60,140,520,TEXT("steel"));
            Town.Prop(TEXT("Bench"),Side*1240,-9980,-90,180,62,84,TEXT("timber"));
        }
        Town.Fence(-2128,-14056,2128,-14056,8);
        Town.Box({0,-9750,122},{484,100,4},TEXT("concrete"));
    }
}
