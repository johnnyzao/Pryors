// Included in MatineYard after FYard. The original ATM, popcorn machine and table
// keep their original art, supports and collision. Small fittings share SteelProps.
void GarageTerminal(FYard& Yard)
{
    Yard.Go(CarMachine.X,CarMachine.Y,BarFloor,Bar.Turn);
    Yard.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_ATM"),0,0,0,0,FVector::OneVector,Shade);
    Yard.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_PipasGarage"),0,0,0,0,FVector::OneVector,Shade,30);
    Yard.Box(Dark,0,0,0,.70,.56,1.56,Solid);
    Yard.Box(Red,0,-.015,1.58,.78,.15,.23,Shade);
    Yard.Say(TEXT("GARAGE"),0,-.095,1.695,.144,FColor(247,240,217),true,65);
    // Thin metal return on the sign, with the original red enamel left exposed.
    for (double Side : {-1.,1.})
    {
        Yard.Box(Steel,Side*.384,-.015,1.586,.012,.153,.218,Shade,30);
        for (double Z : {1.602,1.788}) Yard.Disc(Tin,Side*.36,-.092,Z,.006,.005,Paint,14);
    }
    // A single illuminated car symbol behind the hood, in the physical screen.
    auto* Phosphor=Yard.Glow(FLinearColor(.34f,.78f,.67f));
    auto Stroke=[&](double X,double Z,double W,double H,double Angle=0.)
    {
        Yard.Put(Cube,Phosphor,FTransform(FRotator(0,0,Angle),PryorsMatine::Point(X,-.295,Z),
            FVector(.0015,W,H)),Paint,18);
    };
    Stroke(0,1.22,.103,.007);
    Stroke(0,1.18,.19,.007);
    Stroke(0,1.14,.19,.007);
    for (double Side : {-1.,1.})
    {
        Stroke(.068*Side,1.20,.055,.007,Side*49.);
        Stroke(.092*Side,1.16,.007,.04);
        Stroke(.063*Side,1.161,.031,.011);
        Stroke(.074*Side,1.129,.022,.017);
    }
    Yard.Ground();
}

void Activities(FYard& Yard)
{
    auto Moving=[&](const TCHAR* Path,const TCHAR* Tag,double X,double Y,double Z,
                    const FVector& Scale=FVector::OneVector,UMaterialInterface* Material=nullptr)
    {
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,Path);
        if (!Mesh) return;
        auto* Part=NewObject<UStaticMeshComponent>(&Yard.Owner);
        Part->SetMobility(EComponentMobility::Movable);
        Part->SetupAttachment(Yard.Owner.GetRootComponent());
        Part->SetStaticMesh(Mesh);
        Part->SetRelativeTransform(FTransform(FRotator(0,180,0),PryorsMatine::Point(X,Y,Z),Scale)*Yard.Frame);
        Part->ComponentTags.Add(FName(Tag));
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        Part->SetCullDistance(3500);
        if (Material) Part->SetMaterial(0,Material);
        Part->RegisterComponent();
        ++Yard.Pieces;
    };
    Yard.Go(9,9.6,0,-8*Pi/180);
    Yard.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_PipasBoard"),0,0,0,0,FVector::OneVector,Shade,65);
    Yard.Go(3.4,7.2,0,28*Pi/180);
    Yard.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_PipasCamera"),0,0,0,180,FVector::OneVector,Shade,45);
    Yard.Go(-8.4,10.4,.735,24*Pi/180);
    Yard.Model(TEXT("/Game/Pryors/Environments/Interiors/SM_PipasDeck"),0,0,0,0,FVector::OneVector,Shade,35);
    const TCHAR* ReelMesh=TEXT("/Game/Pryors/Environments/Interiors/SM_PipasReel");
    Moving(ReelMesh,TEXT("PipasReel0"),-.075,.03,.092);
    Moving(ReelMesh,TEXT("PipasReel1"),.015,.03,.092);
    Moving(Cube,TEXT("PipasRecord"),.12,-.08,.085,FVector(.03,.04,.03),Yard.Glow(FLinearColor(.8f,.035f,.015f)));
    Yard.Ground();
    Moving(TEXT("/Game/Pryors/Environments/Interiors/SM_PipasShoes"),TEXT("PipasShoes"),0,0,0);
    // Mount the gearbox to the existing light pole, spanning the gap from its back.
    Yard.Box(Steel,4.2,22.37,1.03,.12,.16,.18,Shade,38);
    Yard.Box(Red,4.2,22.2,.91,.34,.2,.42,Wall,60);
    Yard.Disc(Dark,4.2,22.095,1.12,.088,.015,Shade,32);
    Moving(TEXT("/Game/Pryors/Environments/Interiors/SM_PipasCrank"),TEXT("PipasCrank"),4.2,22.06,1.12);
    const FSpot Roof=At(Bar,-3.2,-.9);
    Yard.Wire(PryorsMatine::Point(4.2,22.39,1.2),PryorsMatine::Point(Roof.X,Roof.Y,4.9),.35,12,false);
}
