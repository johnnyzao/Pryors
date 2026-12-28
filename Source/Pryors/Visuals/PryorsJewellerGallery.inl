namespace PryorsTestTownParts
{
    static void BuildJewellerGallery(FBuilder& Town)
    {
        // Join the existing low wall with two stair flights. Leave the driving lanes intact.
        Town.Box({0,12600,-80},{4200,5600,160},TEXT("shale"));
        Town.Yard(0,12600,.7,4200,5600,TEXT("Pad"));
        Town.Yard(0,10795,1.3,4180,1990,TEXT("Setts"));
        Town.Box({0,9750,122},{500,100,4},TEXT("concrete"));
        for (double Side:{-1.,1.})
        {
            for (int32 I=0;I<6;++I)
            {
                const double Z=(6-I)*18.;
                Town.Box({0,9750+Side*(69+I*38),Z*.5},{500,38,Z},TEXT("concrete"));
            }
            Town.Fence(Side*2070,9870,Side*2070,15190,10);
            Town.Box({Side*2070,9835,60},{60,70,120},TEXT("brick"));
            Town.Prop(TEXT("StreetLamp"),Side*1620,11180,Side>0 ? 180 : 0,60,140,520,TEXT("steel"));
            Town.Prop(TEXT("LitterBin"),Side*1670,11270,0,48,48,100,TEXT("steel"));
        }
        Town.Fence(-2070,15190,2070,15190,8);

        // Warm pendants over the aisles and workbenches. Smaller pools over the window plinths.
        for (double X:{-1000.,-500.,0.,500.,1000.})
            for (double Y:{-1040.,-430.,180.})
                Town.Lamp(X,13200+Y,302,595,38);
        for (double X:{-1000.,0.,1000.})
        {
            Town.Lamp(X,14155,288,580,43);
            Town.Lamp(X,14467,216,330,16);
        }
        for (double Side:{-1.,1.})
        {
            for (double X:{350.,780.,1210.}) Town.Lamp(Side*X,11878,243,336,17);
            for (double Y:{-900.,-350.,200.}) Town.Lamp(Side*1364,13200+Y,203,305,13);
        }
    }
}
