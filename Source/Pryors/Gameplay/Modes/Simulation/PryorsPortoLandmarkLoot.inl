    // Landmark numbers are independent of heist site numbers. Each row
    // describes one physical display. A rare find replaces the last slot.
    namespace Finds=PryorsPortoFinds;
    enum class ELayout : uint8 { Alternatives, BothFloors, All };
    struct FLandmark
    {
        const TCHAR* Code;
        uint8 Number;
        ELayout Layout;
        uint8 Sets[4][3];
        TArray<FTransform> Bays;
    };
    FLandmark Landmarks[]={
        {TEXT("PortoStock05"),5,ELayout::Alternatives,{
            {Finds::RailTicket,Phone,Camera}},{}},
        {TEXT("PortoStock10"),10,ELayout::BothFloors,{
            {Finds::CoffeeTin,Apple,Tangerine},{OliveOil,Tea,CannedBeans},
            {RedWine,Phone,Tobacco},{Pear,OrangeJuice,Coffee}},{}},
        {TEXT("PortoStock11"),11,ELayout::All,{
            {Finds::BinderStamp,Documents,Tea},{Documents,Camera,Phone},
            {Coffee,Tea,Documents},{Phone,Documents,BottledWater}},{}},
        {TEXT("PortoStock18"),18,ELayout::Alternatives,{
            {Finds::QuayVintage,OrangeJuice,OliveOil}},{}},
        {TEXT("PortoStock22"),22,ELayout::All,{
            {Finds::StudioHeadphones,Phone,BottledWater},{Camera,Documents,Coffee},
            {Tea,BottledWater,OrangeJuice},{Documents,Phone,Camera}},{}},
        {TEXT("PortoStock23"),23,ELayout::All,{
            {Finds::Accreditation,Phone,BottledWater},{Camera,Documents,OrangeJuice},
            {BottledWater,Apple,OrangeJuice},{Phone,Camera,Documents}},{}}
    };
    for (TActorIterator<ATargetPoint> It(&World);It;++It)
    {
        if (!It->ActorHasTag(TEXT("PortoLandmarkLoot"))) continue;
#if WITH_EDITOR
        if (It->IsEditorOnly()) continue;
#endif
        FLandmark* Match=nullptr;
        for (auto& Site:Landmarks)
        {
            if (!It->ActorHasTag(FName(Site.Code))) continue;
            if (Match) { Match=nullptr; break; }
            Match=&Site;
        }
        const FTransform& Pose=It->GetActorTransform();
        if (!Match || !Pose.IsValid() || !Pose.GetScale3D().Equals(FVector::OneVector,.0001) ||
            !Pose.GetUnitAxis(EAxis::Z).Equals(FVector::UpVector,.0001)) continue;
        Match->Bays.Add(Pose);
    }

    for (auto& Site:Landmarks)
    {
        if (Site.Bays.IsEmpty()) continue;
        // Actor creation order and editor labels need not survive cooking.
        Site.Bays.Sort([](const FTransform& A,const FTransform& B)
        {
            const FVector Left=A.GetLocation(),Right=B.GetLocation();
            if (Left.X!=Right.X) return Left.X<Right.X;
            if (Left.Y!=Right.Y) return Left.Y<Right.Y;
            if (Left.Z!=Right.Z) return Left.Z<Right.Z;
            return A.Rotator().Yaw<B.Rotator().Yaw;
        });
        const FName Key(Site.Code);
        TArray<double> Heights;
        for (const FTransform& Bay:Site.Bays)
        {
            if (const auto* Existing=Tables.Find(Key))
                if (Existing->Bays.ContainsByPredicate([&](const FTransform& Other)
                    { return FVector::DistSquared(Bay.GetLocation(),Other.GetLocation())<=FMath::Square(60.); }))
                    continue;
            AddTable(Site.Code,Bay,FVector::ZeroVector,0);
            Heights.Add(Bay.GetLocation().Z);
        }
        auto& StockPlan=Tables.FindChecked(Key);
        StockPlan.Landmark=Site.Number;
        if (Site.Layout==ELayout::All)
            StockPlan.TableLimit=StockPlan.Bays.Num();
        // The original market has four alternative positions on one floor.
        // Only a complete pair on each level enables the enlarged hall.
        if (Site.Layout==ELayout::BothFloors && Heights.Num()==4)
        {
            Heights.Sort();
            if (Heights[1]-Heights[0]<=2. && Heights[3]-Heights[2]<=2. && Heights[2]-Heights[1]>200.)
                StockPlan.TableLimit=4;
        }
        // Draw once, before choosing a display. Failed alternative positions
        // may carry the same draw forward but only one can ever be stocked.
        int32 Roll=FMath::RandRange(0,9999);
#if !UE_BUILD_SHIPPING
        if (const auto* Probe=Finds::Find(ProbeKind); Probe && Probe->Site==Site.Number)
            Roll=(Probe->PerTenThousand || Probe->Kind==Finds::Cup2004) ? 0 : 9999;
#endif
        const uint8 Rare=Finds::Draw(Site.Number,Roll);
        int32 Featured=Site.Number==23 && StockPlan.Bays.Num()>1 ? 1 : 0;
        if (Site.Layout==ELayout::BothFloors && StockPlan.TableLimit==4)
            Featured=StockPlan.Bays.IndexOfByPredicate([&](const FTransform& Pose)
                { return Pose.GetLocation().Z>=Heights[2]; });
        for (int32 I=0;I<StockPlan.Bays.Num();++I)
        {
            const bool bAlternative=StockPlan.TableLimit==1;
            const auto& Set=Site.Sets[bAlternative || I==0 ? 0 : 1+(I-1)%3];
            StockPlan.Goods.Add(Set[0]);
            const bool bDisplay=Rare && (bAlternative || I==Featured);
            StockPlan.Goods.Add(bDisplay && Rare==Finds::Cup1987 ? uint8(Finds::Cup2004) : Set[1]);
            StockPlan.Goods.Add(bDisplay ? Rare : Set[2]);
        }
#if !UE_BUILD_SHIPPING
        if (bCheck)
            UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT roll=%s draw=%d rare=%d"),Site.Code,Roll,int32(Rare));
        UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT landmark=%s bays=%d limit=%d"),
            Site.Code,StockPlan.Bays.Num(),StockPlan.TableLimit);
#endif
    }
