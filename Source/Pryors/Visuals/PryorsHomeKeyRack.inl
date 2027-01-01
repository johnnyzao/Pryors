// Included by PryorsNeighbourhood.cpp so the rails share the house's material
// batches. Only the things on the hooks change when a storage move succeeds.
namespace PryorsNeighbourhoodPlan::Built
{
    namespace Rack=PryorsHomeKeyRack;

    FTransform RackFrame(const FHome& Residence)
    {
        const auto WallFace=[](double X,double Y,double Yaw)
        {
            const FRotator Turn(0,Yaw,0);
            return FTransform(Turn,FVector(X,Y,145)+Turn.Vector()*2.5);
        };
        // Between the car poster and the cork board.
        if (Residence.Data==FirstHome.Data) return WallFace(-720,-970,90);
        if (Residence.Data==SecondHome.Data) return WallFace(-1240,-561,0);
        if (Residence.Data==ThirdHome.Data) return WallFace(-440,-267,0);
        if (Residence.Data==FourthHome.Data) return WallFace(-270,-886,180);
        if (Residence.Data==BrickHome.Data) return WallFace(-1460,-835,180);
        if (Residence.Data==RanchHome.Data) return WallFace(-440,-1671,90);
        return WallFace(-2690,-2380-Residence.Back*100,90);
    }

    // All rack dimensions and positions below are in centimetres.
    void RackBlock(FSite& Site,const FFinish& Look,FVector Centre,FVector Size,
        const FQuat& Turn=FQuat::Identity,uint8 Use=Paint)
    {
        Site.Put(TEXT("/Engine/BasicShapes/Cube.Cube"),Look,FTransform(Turn,Centre,Size*.01),Use,Use==Wall ? 24 : 9);
    }

    void MountRails(FSite& Site)
    {
        constexpr FFinish Oak{Grain,TEXT("bark"),0x784831,0,TEXT("/Game/Pryors/Environments/PurpleHouse/M_ExteriorOak")};
        for (int32 Row=0;Row<Rack::Rails;++Row)
        {
            const double Height=Rack::Hook(Row*Rack::PerRail).Z-1.;
            RackBlock(Site,Oak,{-1.5,0,Height},{2,Rack::RailWidth,10},FQuat::Identity,Wall);
            constexpr double Screw=Rack::RailWidth*.5-1.;
            for (double Y : {-Screw,Screw})
            {
                Site.Put(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),Ink,
                    FTransform(FQuat(FVector::YAxisVector,PI/2),FVector(-.42,Y,Height),FVector(.015,.015,.002)),Paint,6);
                RackBlock(Site,Coal,{-.31,Y,Height},{.05,.96,.16});
                RackBlock(Site,Coal,{-.31,Y,Height},{.05,.16,.96});
            }
        }
        for (int32 Index=0;Index<Rack::Hooks;++Index)
        {
            const FVector Pivot=Rack::Hook(Index);
            RackBlock(Site,Ink,Pivot+FVector(-1.37,0,-.55),{.28,1.8,3.8});
            RackBlock(Site,Coal,Pivot,{3,.4,.4});
            RackBlock(Site,Coal,Pivot+FVector(1.3,0,.8),{.4,.4,1.2});
        }
    }

    FVector HangRing(FSite& Site,const FVector& Pivot)
    {
        // A 22 mm ring of 1.4 mm wire passes through the eye and rests on the peg.
        constexpr double RingRadius=1.1,Wire=.14;
        const FVector Centre=Pivot+FVector(-.08,0,.2+Wire*.5-RingRadius);
        const FVector Along(.916515,.4,0);
        FVector A=Centre+FVector(0,0,RingRadius);
        constexpr int32 Steps=16;
        for (int32 I=1;I<=Steps;++I)
        {
            const double Angle=I*(2.*PI/Steps);
            const FVector B=Centre+RingRadius*(Along*FMath::Sin(Angle)+FVector::UpVector*FMath::Cos(Angle));
            RackBlock(Site,Steel,(A+B)*.5,{(B-A).Size()+.028,Wire,Wire},(B-A).Rotation().Quaternion());
            A=B;
        }
        return Centre-FVector(0,0,RingRadius);
    }

    void HangCard(FSite& Site,const FVector& Eye,uint8 Kind)
    {
        // A real slot for the ring, with a continuous strip above it.
        const auto& Face=Kind==PryorsPortoItems::C05 ? Dusk : Ink;
        RackBlock(Site,Face,Eye+FVector(0,0,-4),{.1,5.4,7.6});
        RackBlock(Site,Face,Eye+FVector(0,0,.5),{.1,5.4,.6});
        for (double Side : {-1.,1.}) RackBlock(Site,Face,Eye+FVector(0,Side*1.95,0),{.1,1.5,.4});
        if (Kind==PryorsPortoItems::C05)
            for (int32 I=0;I<6;++I)
            {
                const FQuat Turn(FVector::XAxisVector,PI*I/3);
                RackBlock(Site,Salt,Eye+FVector(.06,0,-3.6)+Turn.RotateVector(FVector(0,.68,.26)),{.025,.42,.9},Turn);
            }
    }

    FString PortoKeyPackage(uint8 Kind)
    {
        using namespace PryorsPortoItems;
        if (Kind!=R02 && Kind!=R04 && Kind!=B02 && Kind!=B08) return {};
        const auto* Entry=PryorsPortoItems::Find(Kind);
        return FString::Printf(TEXT("/Game/Pryors/Art/PortoKeys/%s/StaticMeshes/%s"),Entry->Ref,Entry->Ref);
    }

    UStaticMesh* RackMesh(const FString& Package)
    {
        return LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".")+FPackageName::GetShortName(Package)));
    }

    void HangKey(FSite& Site,const FVector& Eye,uint8 Kind)
    {
        const FString Custom=PortoKeyPackage(Kind);
        const bool bCustom=!Custom.IsEmpty() && FPackageName::DoesPackageExist(Custom);
        const FString Package=bCustom ? Custom : FString::Printf(TEXT("/Game/Pryors/Art/Menu/Basement/SM_GuildKey%d"),Kind%4);
        auto* Mesh=RackMesh(Package);
        if (!Mesh) return;
        auto* Key=NewObject<UPryorsSceneryMesh>(&Site.Owner);
        Key->SetupAttachment(Site.Owner.GetRootComponent());
        Key->SetMobility(EComponentMobility::Static);
        Key->SetStaticMesh(Mesh);
        Key->SetRelativeTransform(FTransform(FRotator(0,90,0),Eye+FVector(0,0,bCustom ? 0. : .15))*Site.Frame);
        Key->SetCollisionProfileName(TEXT("NoCollision"));
        Key->SetGenerateOverlapEvents(false);
        Key->SetCanEverAffectNavigation(false);
        Key->SetCullDistance(900);
        Key->RegisterComponent();
    }
}

FTransform PryorsNeighbourhood::KeyRack()
{
    using namespace PryorsNeighbourhoodPlan::Built;
    return RackFrame(Mine());
}

bool PryorsNeighbourhood::CanUseKeyRack(const APawn& Pawn)
{
    using namespace PryorsNeighbourhoodPlan::Built;
    const auto* World=Pawn.GetWorld();
    if (!World || !bRentalStreet || bLetting || World->GetNetMode()!=NM_Standalone ||
        PryorsOnline::On() || APryorsHomeMode::Raiding(World) || !Pawn.IsLocallyControlled()) return false;
    const auto Frame=KeyRack();
    return Rack::InReach(Frame,Pawn.GetActorLocation()) &&
        !World->LineTraceTestByChannel(Pawn.GetPawnViewLocation(),Frame.TransformPosition(FVector(4,0,0)),
            ECC_Visibility,FCollisionQueryParams(SCENE_QUERY_STAT(HomeKeyRack),false,&Pawn));
}

void PryorsNeighbourhood::ShowKeys(UWorld& World,const PryorsCity::FBase& Account)
{
    using namespace PryorsNeighbourhoodPlan::Built;
    constexpr auto Tag=TEXT("HomeRackKeys");
    Clear(World,Tag);
    if (!bRentalStreet || bLetting || !Account.House || World.GetNetMode()!=NM_Standalone || PryorsOnline::On()) return;
    const auto Contents=Rack::Stored(Account);
    AActor* Display=nullptr;
    for (uint8 Kind : Contents)
        if (Kind) { Display=Stage(World,Tag); break; }
    if (!Display) return;
    Display->Tags.Add(TEXT("Neighbourhood"));
    FSite Site{*Display};
    Site.Frame=KeyRack();
    for (int32 I=0;I<Rack::Hooks;++I)
    {
        const uint8 Kind=Contents[I];
        if (!Kind) continue;
        const FVector Eye=HangRing(Site,Rack::Hook(I));
        if (Kind==105 || Kind==185 || Kind==186 || (Kind>=PryorsPortoItems::C01 && Kind<=PryorsPortoItems::C06))
            HangCard(Site,Eye,Kind);
        else HangKey(Site,Eye,Kind);
    }
}

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPryorsHomeKeyRackModels,"Pryors.Home.KeyRack.Models",
    EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FPryorsHomeKeyRackModels::RunTest(const FString&)
{
    using namespace PryorsNeighbourhoodPlan;
    using namespace PryorsNeighbourhoodPlan::Built;
    for (const FHome* HouseData : {&FirstHome,&SecondHome,&ThirdHome,&FourthHome,&BrickHome,&RanchHome})
    {
        const auto Frame=RackFrame(*HouseData);
        const FVector Mount=Frame.TransformPosition(FVector(-2.5,0,0))*.01;
        const auto RackNormal=Frame.GetRotation().GetForwardVector();
        const bool bAcrossX=FMath::Abs(RackNormal.Y)>.5;
        bool bSupported=false;
        for (const auto& Panel : HouseData->Walls)
        {
            const double Surface=bAcrossX ? (RackNormal.Y>0 ? Panel.Y1 : Panel.Y0) : (RackNormal.X>0 ? Panel.X1 : Panel.X0);
            if (FMath::Abs(Surface-(bAcrossX ? Mount.Y : Mount.X))>.0001) continue;
            const double Centre=bAcrossX ? Mount.X : Mount.Y;
            constexpr double HalfRail=Rack::RailWidth/200.;
            if (Centre-HalfRail<(bAcrossX ? Panel.X0 : Panel.Y0) || Centre+HalfRail>(bAcrossX ? Panel.X1 : Panel.Y1)) continue;
            bSupported=true;
            for (int32 I=0;I<Panel.Count;++I)
                if (FMath::Abs(Centre-Panel.Holes[I].At)<HalfRail+.5*Panel.Holes[I].Wide) bSupported=false;
            if (bSupported) break;
        }
        TestTrue(TEXT("Entire rail on a solid wall between openings"),bSupported);
        const auto CanStand=[&](double X,double Z){return Rack::InReach(Frame,Frame.TransformPosition(FVector(X,0,Z)));};
        TestTrue(TEXT("Only in front and on the same floor"),CanStand(115,-50) && !CanStand(-40,-50) &&
            !CanStand(210,-50) && !CanStand(30,-300));
    }
    for (const uint8 Kind : {PryorsPortoItems::R02,PryorsPortoItems::B02,PryorsPortoItems::R04,PryorsPortoItems::B08})
    {
        const auto Package=PortoKeyPackage(Kind);
        auto* Mesh=RackMesh(Package);
        if (!TestNotNull(*Package,Mesh)) continue;
        const auto Box=Mesh->GetBoundingBox();
        TestTrue(TEXT("Hanging eye at the origin and blade above the next row"),
            Box.Min.Z<-3 && Box.Max.Z>0 && Box.Max.Z<2 && Box.Min.Z>2-Rack::Spacing && Box.GetSize().Y<2);
    }
    return true;
}
#endif
