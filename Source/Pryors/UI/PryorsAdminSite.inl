// A search lives on the issuing controller. No synchronous map
// walks or client supplied destinations. The centre of each ring is the aim.
struct FPryorsSiteSearch
{
    FPryorsAdminMenu::FEntry Entry;
    TWeakObjectPtr<AActor> Moving;
    FVector Aim{},Ground{},RefineCentre{};
    FTransform Pose=FTransform::Identity;
    float Yaw=0;
    int32 Serial=0,Sample=0,Count=1,Tests=0,Loads=0;
    double Radius=0,Best=UE_BIG_NUMBER,Refine=0,Worst=0;
    bool bMove=false,bHome=false,bReserve=false,bExhausted=false,bWide=false;
    int32 Level=0,ActorIndex=0,Retries=0;
    FVector Reserve{},Origin{};
    FBox Limits=FBox(ForceInit);
    double Total=0,Started=0,Lowest=0;
    void Begin(UWorld& World)
    {
        Lowest=FMath::Max(double(World.GetWorldSettings()->KillZ),-double(HALF_WORLD_MAX));
        bHome=World.GetAuthGameMode<APryorsHomeMode>()!=nullptr;
        const auto* State=World.GetGameState<APryorsGameState>();
        Reserve=PryorsMaps::IsTwin(&World) ? FVector(0,4000,4500) :
            PryorsMaps::IsMarina(&World) ? FVector(11000,21400,0) :
            bHome ? FVector(0,3350,0) : State && State->bLobby ? FVector(0,2100,0) : FVector(-2383,36125,0);
        Origin=Aim;
        if (bHome && Aim.Z<-100)
        {
            Origin=PryorsNeighbourhood::Gate();
            Origin.Z=0;
        }
        Started=FPlatformTime::Seconds();
    }

    // Only distant misses need the full map extent. Accumulate it in slices
    // from loaded levels, including runtime streets in the persistent level.
    bool BoundsReady(UWorld& World)
    {
        const auto& Levels=World.GetLevels();
        for (int32 I=0;I<16 && Level<Levels.Num();++I)
        {
            const ULevel* L=Levels[Level];
            if (!L || ActorIndex>=L->Actors.Num()) { ++Level; ActorIndex=0; continue; }
            const AActor* A=L->Actors[ActorIndex++];
            if (IsValid(A) && A->GetActorEnableCollision()) Limits+=A->GetComponentsBoundingBox(false);
        }
        return Level>=Levels.Num();
    }

    TSharedPtr<FStreamableHandle> AircraftAssets,CarAssets;
    bool PrepareCar(UWorld& World)
    {
        if (World.GetNetMode()!=NM_DedicatedServer && !CarAssets)
        {
            TArray<FSoftObjectPath> Paths;
            Paths.Emplace(TEXT("/Game/Pryors/Effects/Drift/M_DriftSurfaces.M_DriftSurfaces"));
            Paths.Emplace(PryorsSfx::WavePath(TEXT("GT_Crash")));
            Paths.Emplace(PryorsSfx::WavePath(TEXT("GT_Wreck")));
            if (PryorsSfx::CanPlay(&World))
                for (const TCHAR* Name:{TEXT("Engine"),TEXT("Road"),TEXT("Slip")})
                    Paths.Emplace(FString::Printf(TEXT("/Game/Pryors/Audio/Rivet/%s.%s"),Name,Name));
            CarAssets=UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths);
        }
        return PryorsFleetMeshes::PrepareGarageCar(Entry.Index-1) && (!CarAssets || CarAssets->HasLoadCompleted());
    }
    TArray<FVector> Rejected;

    bool PrepareAircraft()
    {
        if (!AircraftAssets)
        {
            TArray<FSoftObjectPath> Paths;
            for (const TCHAR* Name:{TEXT("Body"),TEXT("MainRotor"),TEXT("TailRotor"),TEXT("BladePiece"),TEXT("RotorBroken")})
                Paths.Emplace(FString::Printf(TEXT("/Game/Pryors/Art/Helicopter/SM_%s.SM_%s"),Name,Name));
            AircraftAssets=UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths);
        }
        return !AircraftAssets || AircraftAssets->HasLoadCompleted();
    }

    bool Try(UWorld& World,FVector Point,bool Recheck=false)
    {
        ++Tests;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(AdminSite),false,Moving.Get());
        FHitResult Hit;
        // Start on the requested storey, below decks and upper streets.
        // On a basement request search from the gate at exterior street height.
        const double Datum=bReserve ? Reserve.Z : bHome && Origin.Z<100 ? 0. : Origin.Z;
        const auto* Water=World.GetSubsystem<UPryorsWater>();
        FVector Surface=Origin;
        const bool Shore=!bReserve && Water && Water->SurfacePoint(Surface) && Datum<=Surface.Z+30;
        const double Top=Recheck ? Point.Z+90 : bWide && Limits.IsValid ? Limits.Max.Z+150. :
            Shore ? Surface.Z+750. : Datum+140.;
        const double Bottom=Limits.IsValid && Level>=World.GetLevels().Num() ? Limits.Min.Z-150. : Lowest;
        if (Bottom>=Top) return false;
        if (!World.LineTraceSingleByChannel(Hit,FVector(Point.X,Point.Y,Top),FVector(Point.X,Point.Y,Bottom),ECC_WorldDynamic,Query) ||
            Hit.bStartPenetrating || Hit.ImpactNormal.Z<.8 || !Hit.GetComponent() ||
            Hit.GetComponent()->GetCollisionObjectType()!=ECC_WorldStatic || Cast<APryorsAdminProp>(Hit.GetActor())) return false;
        Point=Hit.ImpactPoint;
        const double Distance=FVector::Dist(bReserve ? Reserve : Origin,Point);
        if (!Recheck && Distance>=Best) return false;
        // A low ceiling is an interior, even if a small car fits under it.
        // Elevated bridges still admit the lower street.
        if (World.LineTraceTestByChannel(Point+FVector(0,0,8),Point+FVector(0,0,650),ECC_WorldDynamic,Query)) return false;
        if (!bReserve && bHome && Origin.Z<100 && Point.Z<-80) return false;
        // Reject abrupt drops to roofs on another storey. A continuous road
        // can descend more than this over a long horizontal distance.
        if (!Shore && !bReserve && !bWide && FMath::Abs(Point.Z-Datum)>155.+FVector::Dist2D(Origin,Point)*.36) return false;
        // A short, walkable approach must continue beyond a door. Avoid
        // isolated ledges, pillars and roofs reached only across a sheer drop.
        if (Distance>300.)
        {
            bool Walkable=false;
            for (int32 I=0;I<8 && !Walkable;++I)
            {
                const FVector Direction=FRotator(0,I*45.,0).Vector();
                FVector Step=Point;
                for (int32 J=1;J<=4;++J)
                {
                    const FVector Test=Step+Direction*110;
                    FHitResult Floor;
                    if (!World.LineTraceSingleByChannel(Floor,Test+FVector(0,0,65),Test-FVector(0,0,65),ECC_Pawn,Query) ||
                        Floor.bStartPenetrating || Floor.ImpactNormal.Z<.72 || !Floor.GetComponent() ||
                        Floor.GetComponent()->GetCollisionObjectType()!=ECC_WorldStatic) break;
                    Step=Floor.ImpactPoint;
                    if (J==4) Walkable=true;
                }
            }
            if (!Walkable) return false;
        }
        if (Water && Water->Covers(Point)) return false;
        for (const FVector& Failed:Rejected)
            if (FVector::DistSquared(Point,Failed)<FMath::Square(90.)) return false;
        // A newly placed pawn can already be in the server registry before
        // a physics overlap sees it. Check the registry again at confirmation.
        if (Recheck)
        {
            for (auto It=World.GetPlayerControllerIterator();It;++It)
            {
                const auto* Owner=Cast<APryorsPlayerController>(It->Get());
                if (!Owner) continue;
                for (const auto& Placed:Owner->AdminPlaced)
                {
                    const auto* H=Cast<APryorsHelicopter>(Placed.Actor.Get());
                    if (!IsValid(H) || H==Moving.Get()) continue;
                    const FVector Position=H->GetActorLocation();
                    if (FMath::Abs(Point.Z+145-Position.Z)<400 &&
                        FVector::Dist2D(Point,Position)<(Entry.Kind==FPryorsAdminMenu::Helicopter ? 838. : 210.)) return false;
                }
            }
        }
        // Rotor meshes have no collision. Nearby pawn hulls identify the
        // other discs and tails, including machines owned by other admins.
        TArray<FOverlapResult> Nearby;
        World.OverlapMultiByObjectType(Nearby,Point+FVector(0,0,145),FQuat::Identity,
            FCollisionObjectQueryParams(ECC_WorldDynamic),FCollisionShape::MakeSphere(1350),Query);
        for (const auto& Result:Nearby)
        {
            const auto* Other=Cast<APryorsHelicopter>(Result.GetActor());
            if (!Other || FMath::Abs(Point.Z+145-Other->GetActorLocation().Z)>400) continue;
            const FVector Their=Other->GetActorLocation();
            const FVector TheirTail=Their-Other->GetActorForwardVector()*569;
            const FVector Tail=Point-FRotator(0,Yaw,0).Vector()*569;
            if (Entry.Kind==FPryorsAdminMenu::Helicopter)
            {
                if (FVector::Dist2D(Point,Their)<838 || FVector::Dist2D(Point,TheirTail)<510 ||
                    FVector::Dist2D(Tail,Their)<510 || FVector::Dist2D(Tail,TheirTail)<180) return false;
            }
            else if (FVector::Dist2D(Point,TheirTail)<APryorsCar::FleetExtent(Entry.Index-1).X+90) return false;
        }
        FTransform Candidate;
        if (Entry.Kind==FPryorsAdminMenu::Helicopter)
        {
            if (!APryorsHelicopter::LandingSite(World,Point,Yaw,Query,Candidate)) return false;
        }
        else
        {
            const int32 Model=Entry.Index-1;
            const FQuat Facing=FRotator(0,Yaw,0).Quaternion();
            const FVector Extent=APryorsCar::FleetExtent(Model);
            const FVector Normal=Hit.ImpactNormal;
            double Highest=Point.Z;
            for (double X : {-1.,1.})
            for (double Y : {-1.,1.})
            {
                const FVector Arm=Facing.RotateVector(FVector(X*Extent.X*.7,Y*Extent.Y*.78,0));
                const FVector At=Point+Arm;
                if (!World.LineTraceSingleByChannel(Hit,At+FVector(0,0,140),At-FVector(0,0,140),ECC_WorldDynamic,Query) ||
                    Hit.bStartPenetrating || Hit.ImpactNormal.Z<.8 || !Hit.GetComponent() ||
                    Hit.GetComponent()->GetCollisionObjectType()!=ECC_WorldStatic || (Water && Water->Covers(Hit.ImpactPoint)) ||
                    FMath::Abs(Hit.ImpactPoint.Z-Point.Z+FVector::DotProduct(Arm,Normal)/Normal.Z)>26) return false;
                Highest=FMath::Max(Highest,Hit.ImpactPoint.Z);
            }
            // Reserve the entire footprint down to road level for the springs.
            const FQuat Slope=FQuat::FindBetweenNormals(FVector::UpVector,Normal)*Facing;
            if (World.OverlapBlockingTestByChannel(Point+Normal*85,Slope,ECC_WorldDynamic,
                FCollisionShape::MakeBox(FVector(Extent.X,Extent.Y,58)),Query)) return false;
            FVector Centre=Point+FVector(0,0,LiftOf(Entry));
            while (APryorsCar::IsParkingBlocked(World,Model,Centre,Query,Facing))
            {
                Centre.Z+=5;
                if (Centre.Z>Highest+LiftOf(Entry)+20) return false;
            }
            Candidate=FTransform(Facing,Centre);
        }
        Ground=Point;
        Pose=Candidate;
        Best=Distance;
        return true;
    }

    bool Advance(UWorld& World)
    {
        if (Refine>0)
        {
            const double A=Sample*UE_PI/8.;
            Try(World,RefineCentre+FVector(FMath::Cos(A),FMath::Sin(A),0)*Refine);
            if (++Sample<16) return false;
            Sample=0;
            RefineCentre=Ground;
            Refine*=.5;
            return Refine<4;
        }
        if (!bReserve && Radius>=4000 && !BoundsReady(World)) return false;
        const double Angle=Sample*2.*UE_PI/Count;
        Try(World,(bReserve ? Reserve : Origin)+FVector(FMath::Cos(Angle),FMath::Sin(Angle),0)*Radius);
        if (Best<1.) return true;
        if (++Sample<Count) return false;
        Sample=0;
        const double Step=bWide ? FMath::Max(300.,Radius*.025) : Radius<1500 ? 80. : Radius<6000 ? 140. : 220.;
        Radius+=Step;
        Count=FMath::CeilToInt(Radius*2.*UE_PI/Step);
        if (Best==UE_BIG_NUMBER && Radius>4000)
        {
            const double Far=Limits.IsValid ? FVector::Dist2D(Origin,Limits.GetCenter())+Limits.GetExtent().Size2D() : 0.;
            // Beyond the local street grid, check the map's known public
            // open area. Never force a spawn on an occupied reserve point.
            if (!bReserve && !bWide && (Radius>Far || Radius>16000))
            {
                bReserve=true;
                Radius=0;
                Count=1;
                return false;
            }
            if (bReserve && Radius>6000)
            {
                bReserve=false;
                bWide=true;
                Radius=FMath::Min(16000.,Far);
                Count=FMath::Max(1,FMath::CeilToInt(Radius*2.*UE_PI/300.));
            }
            if (bWide && Radius>Far) { bExhausted=true; return true; }
        }
        if (Radius>=Best)
        {
            Refine=Step;
            RefineCentre=Ground;
        }
        return false;
    }
};

void FPryorsAdminMenu::PreviewVehicle(APryorsPlayerController& PC,int32 Model,FVector AimPoint,float Yaw,int32 Serial)
{
    if (!PC.HasAuthority() || !PC.AdminMode() || (Model!=INDEX_NONE && !APryorsCar::IsGarageCar(Model))) return;
    FEntry Entry;
    Entry.Kind=Model==INDEX_NONE ? Helicopter : DrivableCar;
    Entry.Index=Model+1;
    QueueSite(PC,Entry,AimPoint,Yaw,nullptr,Serial);
}

void FPryorsAdminMenu::ReceiveSite(int32 Serial,const FTransform& Pose,float Distance)
{
    if (Serial!=PreviewSerial) return;
    bPreviewPending=false;
    if (Distance<0) { NextPreview=0; bSiteReady=false; return; }
    PreviewPose=Pose;
    SiteDistance=Distance;
    bSiteReady=true;
}

void FPryorsAdminMenu::QueueSite(APryorsPlayerController& PC,const FEntry& Entry,FVector At,float Yaw,AActor* Moving,int32 Serial)
{
    if (Entry.Kind==DrivableCar && (Entry.Index<=0 || !APryorsCar::IsGarageCar(Entry.Index-1)))
    {
        Status=TEXT("Model unavailable");
        return;
    }
    const bool bIdle=SiteQueue.IsEmpty();
    if (Moving && SiteQueue.ContainsByPredicate([&](const auto& Old)
        { return Old->Moving.Get()==Moving && Old->Aim.Equals(At,2.) && Old->Yaw==Yaw; })) return;
    // Keep an active search. Coalesce only outstanding previews and drag
    // updates. A confirmation adopts the work already done for its preview.
    if (!Serial && !Moving && !bIdle)
    {
        auto& Active=*SiteQueue[0];
        if (Active.Serial && Active.Entry.Kind==Entry.Kind && Active.Entry.Index==Entry.Index &&
            Active.Aim.Equals(At,1.) && FMath::IsNearlyEqual(Active.Yaw,Yaw,.01f))
        {
            if (PC.IsLocalController()) bPreviewPending=false;
            else PC.ClientAdminSite(Active.Serial,FTransform::Identity,-1.f);
            Active.Serial=0;
            Active.Entry=Entry;
            return;
        }
    }
    for (int32 I=SiteQueue.Num()-1;I>0;--I)
        if ((Serial && SiteQueue[I]->Serial) || (Moving && SiteQueue[I]->Moving.Get()==Moving)) SiteQueue.RemoveAt(I);
    if (SiteQueue.Num()>=MostObjects) { Status=TEXT("Too many objects. Clear some first."); return; }
    auto Job=MakeShared<FPryorsSiteSearch>();
    Job->Entry=Entry;
    Job->Aim=At;
    Job->Yaw=Yaw;
    Job->Moving=Moving;
    Job->bMove=Moving!=nullptr;
    Job->Serial=Serial;
    Job->Begin(*PC.GetWorld());
    if (!Serial && !Moving && LastPreview && LastPreview->Entry.Kind==Entry.Kind &&
        LastPreview->Entry.Index==Entry.Index && LastPreview->Aim.Equals(At,1.) && FMath::IsNearlyEqual(LastPreview->Yaw,Yaw,.01f))
    {
        Job->Ground=LastPreview->Ground;
        Job->Best=LastPreview->Best;
        LastPreview.Reset();
    }
    SiteQueue.Add(Job);
    if (bIdle) SearchSites(PC);
}

void FPryorsAdminMenu::SearchSites(APryorsPlayerController& PC)
{
    UWorld* World=PC.GetWorld();
    if (!World || !PC.HasAuthority() || !PC.AdminMode() || !PC.GetPawn()) { SiteQueue.Reset(); return; }
    if (SiteQueue.IsEmpty()) return;
    const auto Job=SiteQueue[0];
    auto& S=*Job;
    // All controllers share the game thread. Charge the complete synchronous
    // slice (including model preparation and spawning) before admitting more.
    static uint64 BudgetFrame=0;
    static double Spent=0;
    if (BudgetFrame!=GFrameCounter) { BudgetFrame=GFrameCounter; Spent=0; }
    const double Start=FPlatformTime::Seconds();
    const double Slice=FMath::Min(.00065,.0015-Spent);
    bool Done=false;
    if (Slice<=0) { /* Continue next frame after the global budget resets. */ }
    else if (S.bMove && (!S.Moving.IsValid() || Busy(*S.Moving) || !Spawned.Contains(S.Moving))) Done=true;
    else if (!S.bMove && S.Entry.Kind==Helicopter && !S.PrepareAircraft())
    {
        if (++S.Loads>=600) { Status=TEXT("Model unavailable"); Done=true; }
    }
    else if (!S.bMove && S.Entry.Kind==DrivableCar && !S.PrepareCar(*World))
    {
        if (++S.Loads>=600) { Status=TEXT("Model unavailable"); Done=true; }
    }
    else
    {
        bool bFoundSite=S.Tests==0 && S.Best<UE_BIG_NUMBER;
        if (!bFoundSite)
        {
            for (int32 I=0;I<96 && FPlatformTime::Seconds()-Start<Slice;++I)
                if (S.Advance(*World)) { bFoundSite=true; break; }
        }
        if (bFoundSite)
        {
            // Other players may have driven into the preview since the last frame.
            if (S.bExhausted) { Done=true; Status=AdminSiteUnavailable(); }
            else if (S.Try(*World,S.Ground,true)) Done=true;
            else
            {
                S.Rejected.Add(S.Ground);
                S.bReserve=++S.Retries>=3;
                if (S.Retries>6) { Done=true; S.bExhausted=true; Status=AdminSiteUnavailable(); }
                S.Best=UE_BIG_NUMBER;
                S.Radius=S.Refine=0;
                S.Sample=0;
                S.Count=1;
            }
        }
        S.Worst=FMath::Max(S.Worst,(FPlatformTime::Seconds()-Start)*1.e6);
        if (Done && S.bExhausted)
        {
            if (S.Serial)
            {
                if (PC.IsLocalController()) ReceiveSite(S.Serial,FTransform::Identity,-1.f);
                else PC.ClientAdminSite(S.Serial,FTransform::Identity,-1.f);
            }
            if (!PC.IsLocalController()) PC.ClientAdminStatus(Status,SpawnedCount());
        }
        if (Done && !S.bExhausted)
        {
            S.Best=FVector::Dist(S.Aim,S.Ground);
            if (S.Serial)
            {
                LastPreview=Job;
                UE_LOG(LogTemp,Display,TEXT("K_PREVIEW worst_us=%.2f count=%d location=%s"),S.Worst,S.Tests,*S.Ground.ToString());
                if (PC.IsLocalController()) ReceiveSite(S.Serial,S.Pose,S.Best);
                else PC.ClientAdminSite(S.Serial,S.Pose,S.Best);
            }
            else if (!FinishSite(PC,S) && S.Retries<6)
            {
                S.Rejected.Add(S.Ground);
                S.bReserve=++S.Retries>=3;
                S.Best=UE_BIG_NUMBER;
                S.Radius=S.Refine=0;
                S.Sample=0;
                S.Count=1;
                Done=false;
            }
        }
    }
    const double Cost=FPlatformTime::Seconds()-Start;
    Spent+=Cost;
    S.Total+=Cost;
    S.Worst=FMath::Max(S.Worst,Cost*1.e6);
    if (Done)
    {
        UE_LOG(LogTemp,Display,TEXT("K_COST preview=%d max_us=%.2f total_us=%.2f elapsed_ms=%.2f loads=%d retries=%d reserve=%d exhausted=%d"),
            S.Serial,S.Worst,S.Total*1.e6,(FPlatformTime::Seconds()-S.Started)*1000,S.Loads,S.Retries,int32(S.bReserve),int32(S.bExhausted));
        SiteQueue.RemoveAt(0);
    }
    if (!SiteQueue.IsEmpty())
        World->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(&PC,[&PC,World]
        {
            if (PC.GetWorld()==World) PC.AdminMenu().SearchSites(PC);
        }));
}

bool FPryorsAdminMenu::FinishSite(APryorsPlayerController& PC,const FPryorsSiteSearch& S)
{
    const FRotator Rotation=S.Pose.Rotator();
    UE_LOG(LogTemp,Display,TEXT("K_SITE model=%d worst_us=%.2f count=%d distance=%.1f location=%s pitch=%.2f roll=%.2f"),
        S.Entry.Index,S.Worst,S.Tests,S.Best,*S.Ground.ToString(),Rotation.Pitch,Rotation.Roll);
    if (S.bMove)
    {
        if (S.Best>=1.)
        {
            Status=FString::Printf(TEXT("Open spot %.1f m away"),S.Best*.01);
            PlacedUntil=FPlatformTime::Seconds()+2;
            if (!PC.IsLocalController()) PC.ClientAdminStatus(Status,SpawnedCount());
        }
        if (auto* Car=Cast<APryorsCar>(S.Moving.Get()))
        {
            Car->SetGarageHome(S.Pose.GetLocation());
            Car->Stand(S.Pose.GetLocation(),S.Yaw);
        }
        else if (auto* H=Cast<APryorsHelicopter>(S.Moving.Get())) H->Stand(S.Ground,S.Yaw);
        return true;
    }
    if (SpawnedCount()>=MostObjects) Status=TEXT("Too many objects. Clear some first.");
    else if (S.Entry.Kind==DrivableCar) PlaceCar(PC,S.Entry,S.Pose.GetLocation(),S.Yaw);
    else if (auto* H=APryorsHelicopter::Create(*PC.GetWorld(),S.Ground,S.Yaw))
    {
        Track(PC,*H,S.Entry,145);
        Status=FString::Printf(TEXT("Placed: %s"),*S.Entry.Name);
    }
    else if (S.Retries<6) return false;
    else Status=TEXT("Model unavailable");
    if (Status.StartsWith(TEXT("Placed:")) && S.Best>=1.)
        Status=FString::Printf(TEXT("Open spot %.1f m away"),S.Best*.01);
    PlacedUntil=FPlatformTime::Seconds()+2;
    if (!PC.IsLocalController()) PC.ClientAdminStatus(Status,SpawnedCount());
    return true;
}
