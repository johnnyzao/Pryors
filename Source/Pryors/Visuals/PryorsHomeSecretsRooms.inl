// Plot space, centimetres. The permanent furnishings and the temporary inspection cameras share these anchors.
struct FRoomSet
{
    FVector Entrance,Coat,Head,Computer;
    double WallYaw,BedYaw,DeskYaw;
};
static const FRoomSet RoomSets[]={
    {{-240,-281,2.7},{-131,-435,174},{-217.5,-970,2.5},{-877,-825,78.5},180,90,-4},
    {{-1080,-172,5.25},{-1239,-275,174},{-360,-852,2.5},{-1840,-527,78.5},0,180,94},
    {{-1190,-19,2.7},{-1041,-155,174},{-720,-988,2.5},{-1270,-988,78.5},180,180,0},
    {{-1140,-680,2.7},{-1280,-732,174},{-3078,-976,0},{0,0,0},-90,0,0},
    {{-1630,-344,4.87},{-1796,-393,174},{-2260,-1649,2.5},{15,-664,79.5},-90,90,-90},
    {{-300,-460,2.7},{-480,-512,174},{-1980,-1661,0},{-150,-1656,77},-90,0,-90}
};
// The kitchen has already fitted the active plot. Preserve those cuts and the original collision veils.
static bool ClearPlotPart(FRoom& State,AActor& Owner,FName Name,FVector Pivot,const TCHAR* Copy=nullptr)
{
    for (TActorIterator<AActor> It(Owner.GetWorld());It;++It)
    {
        if (*It==&Owner) continue;
        TInlineComponentArray<UStaticMeshComponent*> Pieces(*It);
        for (auto* P : Pieces)
        {
            if (!P->GetStaticMesh() || P->GetStaticMesh()->GetFName()!=Name || !P->IsVisible()) continue;
            auto* Batch=Cast<UInstancedStaticMeshComponent>(P);
            for (int32 J=0;J<(Batch ? Batch->GetInstanceCount() : 1);++J)
            {
                FTransform At=P->GetComponentTransform();
                if (Batch && !Batch->GetInstanceTransform(J,At,true)) continue;
                const FTransform Local=At.GetRelativeTransform(Owner.GetActorTransform());
                if (!Local.GetLocation().Equals(Pivot,.3) || At.GetScale3D().IsNearlyZero()) continue;
                if (Copy && !Part(Owner,Copy,Local)) return false;
                if (Batch)
                {
                    FTransform Hidden=At;
                    Hidden.SetScale3D(FVector::ZeroVector);
                    if (!Batch->UpdateInstanceTransform(J,Hidden,true,true,true)) return false;
                }
                else P->SetVisibility(false);
                State.Replaced.Add(FHiddenPart{P,J,At});
                return true;
            }
        }
    }
    UE_LOG(LogTemp,Warning,TEXT("DRESSING missing source %s at %s"),*Name.ToString(),*Pivot.ToString());
    return false;
}
struct FWashPlace { int Home; FVector Roll,Brush,Eye; };
static const FWashPlace WashPlaces[]={
    {0,{-961,-440,82.5},{-793,-339,90.5},{-725,-575,154}},
    {1,{-1108,-1091,82.5},{-1153,-848,90.5},{-956,-966,164}},
    {2,{-789,-77,82.5},{-912,-77,90.5},{-856,-290,163}},
    {2,{-518,-297,-247.5},{-469,-523,-239.5},{-648,-417,-168}},
    {3,{-2258,-1657,80},{-2355,-1259,89.2},{-2451,-1430,167}},
    {4,{-1886,-1640,82.5},{-1672,-1461,90.5},{-1910,-1446,155}},
    {4,{-1674,-1270,84.5},{-1968,-1128,90.5},{-1755,-1095,156}},
    {4,{-878,-726,-245.5},{-832,-991,-241.5},{-1052,-881,-171}},
    {5,{-1384,-1862,80},{-1236,-1862,88},{-1280,-1657,161}}
};
static void DressRooms(FRoom& State,AActor& Owner,int32 I)
{
    const FRoomSet& S=RoomSets[I];
    auto Place=[&](const TCHAR* Asset,FVector At,double Yaw,FVector Size=FVector::OneVector,bool Solid=false)
    {
        return Part(Owner,Asset,FTransform(FRotator(0,Yaw,0),At,Size),Solid);
    };
    auto Install=[&](const TCHAR* Name,FVector At,double Yaw,FVector Size=FVector::OneVector,bool Solid=false)
    {
        const FString Key=FString(TEXT("/Homes/Dressing/SM_HomeSet_"))+Name;
        if (!Place(*Key,At,Yaw,Size,Solid)) UE_LOG(LogTemp,Error,TEXT("DRESSING missing %s"),Name);
    };
    const FVector Rail(S.Coat.X,S.Coat.Y,I==3 || I==5 ? 0 : 2.5);
    const double Width=I==0 || I==1 || I==4 || I==5 ? .68 : .95;
    Install(TEXT("EntryMat"),S.Entrance,0);
    Install(TEXT("Hooks"),Rail,S.WallYaw,FVector(1,Width,1));
    if (I!=1) Install(TEXT("Shoes"),Rail,180+S.WallYaw,FVector(1,Width,1),true);
    for (const auto& W : WashPlaces) if (W.Home==I)
    {
        Install(TEXT("Roll"),W.Roll,0);
        Install(TEXT("Brush"),W.Brush,0);
    }
    if (I!=3)
    {
        // Align both edges of the glowing panel with the sloping laptop lid.
        FRotator Rotation(35.48934,S.DeskYaw,0);
        const FVector Origin=S.Computer+FRotator(0,S.DeskYaw,0).RotateVector(FVector(-11.80,0,3.4))
            -Rotation.RotateVector(FVector(-10.696,0,3.4));
        Part(Owner,TEXT("/Homes/Dressing/SM_HomeDressing_Screen"),FTransform(Rotation,Origin));
    }
    Place(TEXT("/Homes/Dressing/SM_HomeDressing_Throw"),S.Head,S.BedYaw,I==3 || I==5 ? FVector(.92,.78,.85) : FVector::OneVector);
    const FVector Forward=FRotator(0,S.BedYaw,0).Vector();
    Install(TEXT("Shirt"),S.Head+Forward*145+FVector(0,0,I==3 || I==5 ? 61 : 71),S.BedYaw-180);
    static const FVector Clothing[]={{-362,-795,2.5},{-629,-887,2.5},{-991,-908,2.5},{-2850,-853,2.5},{-2400,-1440,2.5},{-1717,-1625,.2}};
    Install(TEXT("Floor"),Clothing[I],I==0 || I==4 ? 90 : 0,FVector(.79,.66,.85));
    if (I==0)
    {
        // Narrow wall between the shoe rack and bed. Keep the entrance axis free.
        Place(TEXT("/Homes/SM_LivingLowTable"),{-160,-562,2.5},0,FVector(.82,.88,1),true);
        Place(TEXT("/Homes/Dressing/SM_HomeDressing_Tube"),{-160,-562,44.5},-90,FVector(.62),true);
    }
    if (I==1)
    {
        Place(TEXT("/Homes/Dressing/SM_HomeDressing_Tube"),{-1670,-210,47.5},-90,FVector(.82));
        if (ClearPlotPart(State,Owner,TEXT("SM_SecondInterior_HouseFurniture"),{0,0,2.5}))
        {
            Install(TEXT("Wardrobe"),{-600,-620,2.5},0,FVector::OneVector,true);
            Install(TEXT("Shoes"),{-927,-565,2.5},0,FVector(1,.86,1),true);
        }
        const bool Boxes=ClearPlotPart(State,Owner,TEXT("SM_SecondBay"),{0,0,2.5},TEXT("/Homes/Dressing/SM_ClearSecondBay"));
        const bool Carton=ClearPlotPart(State,Owner,TEXT("SM_SecondFurnish_OldRoom"),{0,0,2.5},TEXT("/Homes/Dressing/SM_ClearSecondFurnish_OldRoom"));
        ClearPlotPart(State,Owner,TEXT("SM_SecondPaper"),{0,0,2.5},TEXT("/Homes/Dressing/SM_ClearPassage"));
        if (Boxes && Carton) Install(TEXT("Laundry"),{-600,-220,2.5},0,FVector::OneVector,true);
        Install(TEXT("Supplies"),{-421,-597,2.5},0,FVector::OneVector,true);
        Install(TEXT("Freezer"),{-840,-600,2.5},0,FVector::OneVector,true);
        Install(TEXT("Drawer"),{-536,-1047,2.5},0,FVector::OneVector,true);
        Place(TEXT("/Homes/Dressing/SM_HomePatina_Enamel"),{-1195,-1000,2.5},0);
    }
    if (I==2)
    {
        Place(TEXT("/Homes/SM_LivingLowTable"),{-1650,-989,2.5},45,FVector::OneVector,true);
        Place(TEXT("/Homes/Dressing/SM_HomeDressing_Tube"),{-1650,-989,44.5},-45,FVector(.82));
        if (ClearPlotPart(State,Owner,TEXT("SM_ThirdWear_HouseFurniture"),{0,152,2.5}))
            Install(TEXT("Wardrobe"),{-1255,-1228,2.5},180,FVector(.91,1,1),true);
    }
    if (I==3)
    {
        if (ClearPlotPart(State,Owner,TEXT("SM_Wardrobe"),{-2475,-1176,0}))
            Install(TEXT("Wardrobe"),{-2475,-1207,0},180,FVector(1.22,1,1),true);
        if (ClearPlotPart(State,Owner,TEXT("SM_Bench"),{-2247.5,-1631,0}))
            Place(TEXT("/Homes/Dressing/SM_HomeWashroom"),{-2247.5,-1666,0},0);
        Place(TEXT("/Homes/Dressing/SM_HomePatina_Enamel"),{-2477,-1578,52.18},0,FVector(.87,.86,.012));
        Place(TEXT("/Homes/Dressing/SM_HomeDressing_Throw"),{-2790,-1613.5,0},0,FVector(.9,.53,.85));
    }
    if (I==4 && ClearPlotPart(State,Owner,TEXT("SM_FourthHouse_HomeBedroom"),{0,2128,2.5}))
    {
        for (double Y : {-1338.,-1178.}) Install(TEXT("Wardrobe"),{-2003,Y,2.5},-90,FVector(1.03,.96,.96),true);
    }
    if (I==5)
    {
        if (ClearPlotPart(State,Owner,TEXT("SM_BrickSplit"),{0,0,0},TEXT("/Homes/Dressing/SM_ClearBrickSplit")))
            Install(TEXT("Wardrobe"),{-1460,-1401,0},-90,FVector(.91,1,1),true);
        Place(TEXT("/Homes/Dressing/SM_HomePatina_Enamel"),{-1125,-1621,0},180);
    }
    // Pick solid wall sections beside the basins. The third house has a window
    // above the sink, so the mirror hangs on the return instead.
    struct FMirror { int32 Home; FVector Back,Glass; double Yaw,Width; };
    static const FMirror Mirrors[]={
        {0,{-817.5,-330,122.5},{-817.5,-401,2.5},-90,1},
        {1,{-1177.5,-840,122.5},{-1177.5,-911,2.5},-90,1},
        {2,{-1020,-163,115},{-961,-155,2.5},0,.86},
        {2,{-460,-546,-212},{-537,-545,-327.5},180,.8},
        {3,{-2355,-1280,115},{-2355,-1208,.1},90,.5},
        {4,{-1660,-1457,114},{-1732,-1460,2.5},180,.83},
        {4,{-1980,-1152,117},{-1901,-1150,2.5},0,.88},
        {4,{-820,-971,-213},{-897,-971,-327.5},180,.8},
        {5,{-1260,-1871,125},{-1260,-1800,.2},90,1}
    };
    for (const auto& M : Mirrors) if (M.Home==I)
    {
        Place(TEXT("/Homes/Dressing/SM_HomeDressing_Mirror"),M.Back,M.Yaw,FVector(1,M.Width,1));
        Place(TEXT("/Homes/Dressing/SM_HomeDressing_Shards"),M.Glass,M.Yaw+90);
    }
    // The shallow tubs share a 14 cm flat bottom above the 2.5 cm floor.
    if (I==2) Place(TEXT("/Homes/Dressing/SM_HomePatina_Enamel"),{-982.5,-333,16.56},0,FVector(.63,.68,.009));
    if (I==4) Place(TEXT("/Homes/Dressing/SM_HomePatina_Enamel"),{-1892,-1321.6,16.56},90,FVector(.63,.68,.009));
    UE_LOG(LogTemp,Display,TEXT("DRESSING installed house=%d swaps=%d"),I,State.Replaced.Num());
}
#if WITH_EDITOR
struct FDressingView { const TCHAR* Name; FVector Eye,Target; };
static FAutoConsoleCommandWithWorld CheckDressing(TEXT("Pryors.TestDressing"),TEXT("Inspect furnished rooms in a disposable standalone profile."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
{
    if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
        !FParse::Param(FCommandLine::Get(),TEXT("HomeSecretsTest")) ||
        !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
            FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
    FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
        [Scene=TWeakObjectPtr<UWorld>(World),Camera=TWeakObjectPtr<ACameraActor>(),Index=0,Since=0.](float) mutable
    {
        auto* W=Scene.Get();
        if (!W) return false;
        auto* PC=W->GetFirstPlayerController();
        if (!PC || !PC->GetPawn() || !Room.Actor.IsValid() || W->GetTimeSeconds()<2) return true;
        const int32 I=Room.Choice;
        const auto& S=RoomSets[I];
        const FVector Forward=FRotator(0,S.BedYaw,0).Vector(),Face=FRotator(0,S.DeskYaw,0).Vector();
        TArray<FDressingView> Views={
            {TEXT("Hall"),S.Coat+FRotator(0,S.WallYaw,0).Vector()*182-FVector(0,0,38),S.Coat-FVector(0,0,83)},
            {TEXT("Entry"),S.Entrance+FVector(55,145,116),S.Entrance+FVector(0,-49,48)},
            {TEXT("Bedroom"),S.Head+Forward*295+FVector(0,0,163),S.Head+Forward*111+FVector(0,0,60)}
        };
        if (I!=3) Views.Add({TEXT("Laptop"),S.Computer+Face*53+FVector(0,0,50),S.Computer+FVector(0,0,11)});
        if (I==1)
        {
            Views.Append({
                {TEXT("Living"),{-1420,-92,149},{-1690,-284,106}},
                {TEXT("Bathroom"),{-980,-1040,165},{-1185,-887,115}},
                {TEXT("Tub"),{-1080,-1000,192},{-1195,-1000,31}},
                {TEXT("Pantry"),{-620,-307,157},{-486,-562,116}},
                {TEXT("Laundry"),{-650,-517,155},{-526,-246,98}},
                {TEXT("Wardrobe"),{-811,-985,164},{-525,-746,88}},
                {TEXT("Entrance"),{-1098,-611,146},{-1073,-214,104}}
            });
        }
        if (I==2) Views.Add({TEXT("Living"),{-1801,-750,162},{-1570,-1088,102}});
        for (const auto& Fixture : WashPlaces) if (Fixture.Home==I)
        {
            const FVector Side=(Fixture.Eye-Fixture.Roll).GetSafeNormal2D();
            Views.Add({Fixture.Roll.Z<0 ? TEXT("CellarRoll") : Fixture.Roll.Z>84 ? TEXT("GuestRoll") : TEXT("Roll"),
                Fixture.Roll+Side*62+FVector(0,0,42),Fixture.Roll+FVector(0,0,3)});
            Views.Add({Fixture.Roll.Z<0 ? TEXT("CellarBrush") : Fixture.Roll.Z>84 ? TEXT("GuestBrush") : TEXT("Brush"),
                Fixture.Brush+(Fixture.Eye-Fixture.Brush).GetSafeNormal2D()*67+FVector(0,0,41),Fixture.Brush+FVector(0,0,9)});
        }
        if (I==1)
        {
            Views.Add({TEXT("Freezer"),{-679,-344,149},{-829,-577,88}});
            Views.Add({TEXT("Rack"),{-1105,-465,100},{-946,-565,44}});
            Views.Add({TEXT("Drawers"),{-747,-875,157},{-527,-1062,67}});
        }
        if (I==2) Views.Add({TEXT("Wardrobe"),{-1069,-925,154},{-1243,-1187,93}});
        if (I==3) Views.Add({TEXT("Wardrobe"),{-2670,-886,149},{-2483,-1140,96}});
        if (I==4) Views.Add({TEXT("Wardrobe"),{-2364,-1197,144},{-2031,-1256,95}});
        if (I==5) Views.Add({TEXT("Wardrobe"),{-1750,-1403,154},{-1483,-1405,89}});
        if (!Camera.IsValid())
        {
            Camera=W->SpawnActor<ACameraActor>();
            if (!Camera.IsValid()) return false;
            Camera->GetCameraComponent()->SetFieldOfView(94);
            Camera->GetCameraComponent()->bConstrainAspectRatio=false;
            PC->GetPawn()->SetActorHiddenInGame(true);
            if (auto* HUD=PC->GetHUD()) HUD->bShowHUD=false;
            PC->SetViewTarget(Camera.Get());
            int32 Solid=0,Errors=0;
            TInlineComponentArray<UStaticMeshComponent*> Pieces(Room.Actor.Get());
            for (auto* P : Pieces)
            {
                if (!P->GetStaticMesh() || !P->GetStaticMesh()->GetName().StartsWith(TEXT("SM_HomeSet_"))) continue;
                if (P->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)
                {
                    ++Solid;
                    if (!P->GetBodySetup() || P->GetCollisionResponseToChannel(ECC_Pawn)!=ECR_Block) ++Errors;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("DRESSING_COLLISION home=%d solid=%d errors=%d"),I,Solid,Errors);
        }
        const double Now=W->GetTimeSeconds();
        if (Since>0 && Now-Since<1.6) return true;
        if (Since<0 && Now+Since<.4) return true;
        if (Since>0 && Index>0 && Index<=Views.Num())
        {
            const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/FString::Printf(TEXT("H%d-%s.png"),I,Views[Index-1].Name));
            FScreenshotRequest::RequestScreenshot(Path,false,false);
            Since=-Now;
            return true;
        }
        if (Index>=Views.Num())
        {
            UE_LOG(LogTemp,Display,TEXT("DRESSING_TEST home=%d shots=%d"),I,Views.Num());
            FPlatformMisc::RequestExit(false);
            return false;
        }
        const auto& V=Views[Index++];
        Camera->SetActorLocationAndRotation(V.Eye,(V.Target-V.Eye).Rotation());
        Since=Now;
        return true;
    }),.1f);
}));
#endif



