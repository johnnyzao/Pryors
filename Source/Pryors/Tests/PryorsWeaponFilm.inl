    // -PryorsAimPoseTest -WeaponFilm=<script>: films any weapon in the TestZone from a list of scenes, all in one opening.
    // The player is driven with the real keys, so a scene goes through the same input, shots and gestures as a match.
    // One line each, written by output/weapon-review/filma.py:
    //   scene <name> <folder> <option=value>...
    //   at <seconds> key <Key> down|up / look <pitch> <yaw> <seconds> / loaded <rounds> / hp <points> / weapon <design> <level> /
    //                shoulder left|right|other / aimat / use <supply> / vest <kind> / down / mate / dent / surrender on|off /
    //                bag <design> / swap (the weapon in the hands with the one in the bag) / close
    // With -WeaponFilm on a listen server, a second player on the same PC films the first one (FilmPeer).
    // The camera is left to the game after each look, so the recoil shows as it does for the player.
    struct FFilmEvent { double At=0.; TArray<FString> Words; };
    struct FFilmScene
    {
        FString Name,Folder,Place=TEXT("floor"),Cam=TEXT("player");
        int32 Weapon=0,Level=0,Sex=1,Loaded=-1,HP=100,Car=-1;
        bool bLeft=false,bAuto=true;
        double Seconds=3.,Lead=2.,Pitch=0.,Yaw=0.,Wall=0.,Fov=40.;
        TArray<FFilmEvent> Events;
    };

    static bool ReadFilm(TArray<FFilmScene>& Scenes)
    {
        FString File;
        TArray<FString> Lines;
        if (!FParse::Value(FCommandLine::Get(),TEXT("WeaponFilm="),File) || !FFileHelper::LoadFileToStringArray(Lines,*File)) return false;
        for (const FString& Line:Lines)
        {
            TArray<FString> Words;
            Line.ParseIntoArrayWS(Words);
            if (Words.Num()>2 && Words[0]==TEXT("scene"))
            {
                auto& Scene=Scenes.AddDefaulted_GetRef();
                Scene.Name=Words[1];
                Scene.Folder=Words[2];
                for (int32 I=3;I<Words.Num();++I)
                {
                    FString Key,Value;
                    if (!Words[I].Split(TEXT("="),&Key,&Value)) return false;
                    const double Number=FCString::Atod(*Value);
                    if (Key==TEXT("weapon")) Scene.Weapon=int32(Number);
                    else if (Key==TEXT("level")) Scene.Level=int32(Number);
                    else if (Key==TEXT("sex")) Scene.Sex=int32(Number);
                    else if (Key==TEXT("loaded")) Scene.Loaded=int32(Number);
                    else if (Key==TEXT("hp")) Scene.HP=int32(Number);
                    else if (Key==TEXT("car")) Scene.Car=int32(Number);
                    else if (Key==TEXT("left")) Scene.bLeft=Number!=0.;
                    else if (Key==TEXT("auto")) Scene.bAuto=Number!=0.;
                    else if (Key==TEXT("seconds")) Scene.Seconds=Number;
                    else if (Key==TEXT("lead")) Scene.Lead=Number;
                    else if (Key==TEXT("pitch")) Scene.Pitch=Number;
                    else if (Key==TEXT("yaw")) Scene.Yaw=Number;
                    else if (Key==TEXT("wall")) Scene.Wall=Number;
                    else if (Key==TEXT("fov")) Scene.Fov=Number;
                    else if (Key==TEXT("place")) Scene.Place=Value;
                    else if (Key==TEXT("cam")) Scene.Cam=Value;
                    else return false;
                }
            }
            else if (Words.Num()>2 && Words[0]==TEXT("at") && Scenes.Num())
            {
                auto& Event=Scenes.Last().Events.AddDefaulted_GetRef();
                Event.At=FCString::Atod(*Words[1]);
                Words.RemoveAt(0,2);
                Event.Words=MoveTemp(Words);
            }
            else if (Words.Num() && !Words[0].StartsWith(TEXT("#"))) return false;
        }
        return Scenes.Num()>0;
    }

    // A visible block with collision, for the floor and the wall of a scene.
    static AActor* FilmBlock(UWorld& World,const FVector& Centre,const FRotator& Turn,const FVector& Size)
    {
        auto* Actor=World.SpawnActor<AActor>();
        auto* Mesh=NewObject<UStaticMeshComponent>(Actor);
        Actor->SetRootComponent(Mesh);
        Mesh->SetMobility(EComponentMobility::Movable);
        Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube")));
        if (auto* Paint=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineMaterials/WorldGridMaterial"))) Mesh->SetMaterial(0,Paint);
        Mesh->SetCollisionProfileName(TEXT("BlockAll"));
        Mesh->SetWorldLocationAndRotation(Centre,Turn);
        Mesh->SetWorldScale3D(Size/100.);
        // The high floor would darken everything under it.
        Mesh->SetCastShadow(false);
        Mesh->RegisterComponent();
        return Actor;
    }

    // Stands the player where a real piece of the map can be used, looking at it. False when none is free.
    static bool FilmStand(APryorsCharacter& R,APryorsPlayerController& PC,const FString& Place,FVector& Target)
    {
        FString Kind,Rest;
        if (!Place.Split(TEXT(":"),&Kind,&Rest)) Kind=Place;
        int32 Skip=FCString::Atoi(*Rest);
        const auto* Capsule=R.GetCapsuleComponent();
        FCollisionQueryParams Query(SCENE_QUERY_STAT(WeaponFilm),false,&R);
        // Round the piece, from its nearest free ground.
        const auto Try=[&](const FVector& Point,TFunctionRef<bool()> Reaches)
        {
            for (const double Away:{75.,95.,115.})
                for (int32 Turn=0;Turn<16;++Turn)
                {
                    const FVector Side=FRotator(0,Turn*22.5,0).Vector();
                    FHitResult Floor;
                    if (!R.GetWorld()->LineTraceSingleByChannel(Floor,Point+Side*Away+FVector(0,0,30),Point+Side*Away-FVector(0,0,260),ECC_Pawn,Query)) continue;
                    const FVector At=Floor.ImpactPoint+FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+3.);
                    if (R.GetWorld()->OverlapBlockingTestByChannel(At,FQuat::Identity,ECC_Pawn,Capsule->GetCollisionShape(),Query)) continue;
                    R.SetActorLocationAndRotation(At,FRotator(0,(-Side).Rotation().Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
                    if (!Reaches()) continue;
                    Target=Point;
                    return true;
                }
            return false;
        };
        if (Kind==TEXT("glass") || Kind==TEXT("loot") || Kind==TEXT("lock"))
        {
            for (TActorIterator<APryorsFieldCache> It(R.GetWorld());It;++It)
            {
                if (!It->HoldsLoot() || It->FurnitureState || It->HasGlass()!=(Kind==TEXT("glass")) ||
                    (Kind!=TEXT("glass") && (It->OpenSeconds()>=PryorsUnlock::Shortest)!=(Kind==TEXT("lock"))) || Skip-->0) continue;
                if (Try(It->Handle(),[&]{ return It->CanReach(R); }))
                {
                    UE_LOG(LogTemp,Display,TEXT("FILM_PLACE %s title=%s model=%d seconds=%.2f"),*Place,*It->Title,It->GlassModel(),It->OpenSeconds());
                    return true;
                }
            }
            return false;
        }
        if (Kind==TEXT("door"))
        {
            for (TActorIterator<APryorsLegendaryEntrance> It(R.GetWorld());It;++It)
            {
                bool bLocked=false;
                if (Skip-->0) continue;
                // From the inside where it needs no key, and never the key on its stand.
                const auto Reaches=[&]
                {
                    if (FString(It->Prompt(R,bLocked))!=TEXT("Open door") || bLocked || FVector::Dist(R.GetActorLocation(),It->Focus())>170.) return false;
                    FCollisionQueryParams Sight(SCENE_QUERY_STAT(FilmDoor),false,&R);
                    Sight.AddIgnoredActor(*It);
                    return !R.GetWorld()->LineTraceTestByChannel(R.GetPawnViewLocation(),It->Focus(),ECC_Visibility,Sight);
                };
                if (Try(It->Focus(),Reaches)) return true;
            }
            return false;
        }
        if (Kind==TEXT("bin"))
        {
            for (TActorIterator<APryorsDumpster> It(R.GetWorld());It;++It)
            {
                if (Skip-->0) continue;
                // The places the game itself tries when somebody comes out.
                for (const FVector& Spot:{FVector(135,0,0),FVector(110,0,0),FVector(135,90,0),FVector(135,-90,0),FVector(85,165,0),FVector(85,-165,0)})
                {
                    const FVector Side=It->GetActorTransform().TransformPosition(Spot);
                    FHitResult Ground;
                    if (!R.GetWorld()->LineTraceSingleByChannel(Ground,Side+FVector(0,0,90),Side-FVector(0,0,90),ECC_Pawn,Query)) continue;
                    const FVector At=Ground.ImpactPoint+FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+3.);
                    if (R.GetWorld()->OverlapBlockingTestByChannel(At,FQuat::Identity,ECC_Pawn,Capsule->GetCollisionShape(),Query)) continue;
                    const FVector Middle=It->GetActorLocation()+FVector(0,0,85);
                    R.SetActorLocationAndRotation(At,FRotator(0,(Middle-At).Rotation().Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
                    if (APryorsDumpster::Nearby(R)!=*It) continue;
                    Target=Middle;
                    return true;
                }
            }
            return false;
        }
        if (Kind==TEXT("market"))
        {
            const FVector Counter=PryorsMaps::Market(R.GetWorld(),R.GetActorLocation());
            // The game asks only for the position, and the TestZone has no counter there: it gets a floor.
            static bool bFloor=false;
            const FVector At=Counter-FVector(60,0,0);
            if (!bFloor) FilmBlock(*R.GetWorld(),At-FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+53.),FRotator::ZeroRotator,FVector(1600,1600,100));
            bFloor=true;
            R.SetActorLocationAndRotation(At,FRotator::ZeroRotator,false,nullptr,ETeleportType::TeleportPhysics);
            Target=At+FVector(1500,0,40);
            PC.Wallet.Credits=FMath::Max(PC.Wallet.Credits,1000000);
            return PryorsMaps::AtMarket(R.GetWorld(),At);
        }
        return false;
    }

    static FString FilmNote()
    {
        FString File;
        FParse::Value(FCommandLine::Get(),TEXT("WeaponFilm="),File);
        return FPaths::GetPath(File)/TEXT("agora.txt");
    }

    // The second player of a film over the network. It only looks: the first one runs the scenes and writes in agora.txt
    // which one is on and when it starts, by the clock of the server.
    static void FilmPeer(APryorsCharacter& R,APryorsPlayerController& PC)
    {
        static TArray<FFilmScene> Scenes;
        static TWeakObjectPtr<ACameraActor> Lens;
        static int32 Index=-1,Shot=0;
        static double At=0.,Read=0.,Last=-1.;
        static bool bOver=false;
        auto& World=*R.GetWorld();
        if (bOver || World.URL.Host!=TEXT("127.0.0.1")) return;
        if (Scenes.IsEmpty())
        {
            if (!ReadFilm(Scenes)) { bOver=true; FPlatformMisc::RequestExit(false); return; }
            Lens=World.SpawnActor<ACameraActor>();
            Lens->GetCameraComponent()->bConstrainAspectRatio=false;
        }
        const double Real=FPlatformTime::Seconds();
        if (Real-Read>.2)
        {
            Read=Real;
            FString Note,Left,Right;
            if (FFileHelper::LoadFileToString(Note,*FilmNote()))
            {
                if (Note==TEXT("over")) { bOver=true; UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST PASS weapon_film_peer")); FPlatformMisc::RequestExit(false); return; }
                if (Note.Split(TEXT(" "),&Left,&Right) && FCString::Atoi(*Left)!=Index)
                {
                    Index=FCString::Atoi(*Left);
                    At=FCString::Atod(*Right);
                    Shot=0;
                    Last=-1.;
                }
            }
        }
        APryorsCharacter* Other=nullptr;
        for (TActorIterator<APryorsCharacter> It(&World);It;++It) if (*It!=&R && !It->IsBot() && It->GetPlayerState()) Other=*It;
        // The map takes long to load here: the player only starts once somebody is really watching.
        static double SeenAt=0.;
        static bool bTold=false;
        if (Other && !SeenAt) SeenAt=Real;
        if (Other && !bTold && Real-SeenAt>5. && (bTold=true)) FFileHelper::SaveStringToFile(TEXT("ready"),*(FPaths::GetPath(FilmNote())/TEXT("pronto.txt")));
        if (!Other || !Scenes.IsValidIndex(Index)) return;
        const FFilmScene& Scene=Scenes[Index];
        R.SetActorHiddenInGame(true);
        TArray<FString> Part;
        Scene.Cam.ParseIntoArray(Part,TEXT(","));
        const bool bGiven=Part.Num()>3;
        const FVector Focus=Other->GetActorLocation()+FVector(0,0,bGiven ? FCString::Atod(*Part[3]) : 15.);
        const FVector Eye=Focus+FRotator(bGiven ? FCString::Atod(*Part[1]) : 6.,Other->GetActorRotation().Yaw+(bGiven ? FCString::Atod(*Part[0]) : 40.),0).Vector()*
            (bGiven ? FCString::Atod(*Part[2]) : 300.);
        Lens->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());
        Lens->GetCameraComponent()->SetFieldOfView(Scene.Fov);
        if (PC.GetViewTarget()!=Lens.Get()) PC.SetViewTarget(Lens.Get());
        const double T=R.Clock()-At;
        if (T<0. || T>=Scene.Seconds || T-Last<1./30.) return;
        Last=T;
        UE_LOG(LogTemp,Display,TEXT("FILM %s %d t=%.3f design=%d reload=%.2f crouch=%d shot=%.2f left=%d placed=1"),*Scene.Name,Shot,T,Other->DesignIndex(),
            Other->ReloadUntil>0. ? Other->ReloadUntil-R.Clock() : 0.,int(Other->bIsCrouched),R.Clock()-Other->ShownShotAt(),int(Other->LeftHold()));
        FScreenshotRequest::RequestScreenshot(Scene.Folder/FString::Printf(TEXT("%04d.png"),Shot++),false,false);
    }

    static void CheckFilm(APryorsCharacter& R,APryorsPlayerController& PC,double Now)
    {
        // The rig calls this on foot. In a seat the rig does not run, so the frames it misses are taken here.
        static uint64 Frame=0;
        static bool bSeat=false;
        Frame=GFrameCounter;
        if (!bSeat)
        {
            bSeat=true;
            FWorldDelegates::OnWorldTickStart.AddLambda([](UWorld* World,ELevelTick,float)
            {
                if (!World || !World->IsGameWorld() || Frame+1>=GFrameCounter) return;
                auto* Mine=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
                auto* Body=Mine ? Cast<APryorsCharacter>(Mine->GetPawn()) : nullptr;
                static bool bTold=false;
                if (Body && !bTold) { bTold=true; UE_LOG(LogTemp,Display,TEXT("FILM_SEAT")); }
                if (Body) CheckFilm(*Body,*Mine,World->GetTimeSeconds());
            });
        }
        static TArray<FFilmScene> Scenes;
        static int32 Index=0,Next=0,Shot=0,Shown=-1;
        static double At=-1.;
        static uint64 Tick=0;
        static bool bOver=false,bPlaced=false;
        static FVector Spawn=FVector::ZeroVector,Target=FVector::ZeroVector;
        static float SpawnYaw=0.f;
        static TArray<FKey> Held;
        static TArray<TWeakObjectPtr<AActor>> Props;
        static TWeakObjectPtr<ACameraActor> Lens;
        static TWeakObjectPtr<APryorsCharacter> Mate;
        static TWeakObjectPtr<APryorsFieldCache> Bag;
        static bool bNet=false;
        static FRotator TurnFrom,TurnBy;
        static double TurnAt=0.,TurnFor=0.;
        // Away from the town, with room to run.
        const FVector Floor(-14200,-11500,3500);
        auto& World=*R.GetWorld();
        // Only the server knows when an inventory is ready.
        if (World.GetNetMode()==NM_Client) return FilmPeer(R,PC);
        if (bOver || !PC.FieldReady() || Now<3.) return;
        bNet=World.GetNetMode()==NM_ListenServer;
        APawn* Guest=nullptr;
        if (bNet)
        {
            FString Bind;
            if (!FParse::Value(FCommandLine::Get(),TEXT("MULTIHOME="),Bind) || Bind!=TEXT("127.0.0.1")) return;
            for (TActorIterator<APryorsPlayerController> It(&World);It;++It) if (!It->IsLocalController() && It->GetPawn()) Guest=It->GetPawn();
            static bool bWatched=false;
            if (!bWatched) bWatched=FPaths::FileExists(FPaths::GetPath(FilmNote())/TEXT("pronto.txt"));
            if ((!Guest || !bWatched) && (Scenes.IsEmpty() || Index<Scenes.Num())) return;
        }
        const auto Finish=[&](bool bPass)
        {
            bOver=true;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TEST %s weapon_film scenes=%d"),bPass ? TEXT("PASS") : TEXT("FAIL"),Index);
            if (!bNet) { FPlatformMisc::RequestExit(false); return; }
            // The one who films reads this before the connection closes.
            FFileHelper::SaveStringToFile(TEXT("over"),*FilmNote());
            static FTimerHandle Leaving;
            World.GetTimerManager().SetTimer(Leaving,[]{ FPlatformMisc::RequestExit(false); },2.f,false);
        };
        if (Scenes.IsEmpty())
        {
            if (!ReadFilm(Scenes)) return Finish(false);
            Spawn=R.GetActorLocation();
            SpawnYaw=PC.GetControlRotation().Yaw;
            FilmBlock(World,Floor-FVector(0,0,50),FRotator::ZeroRotator,FVector(16000,16000,100));
            double Surface=0.;
            // The bank of the pool: swimming starts at X above zero (PryorsSwim::FSheet::Test).
            if (FParse::Value(FCommandLine::Get(),TEXT("SwimSurface="),Surface))
                FilmBlock(World,FVector(-1500,Floor.Y,Surface-PryorsSwim::CentreDepth-150.),FRotator::ZeroRotator,FVector(3000,3000,100));
            Lens=World.SpawnActor<ACameraActor>();
            Lens->GetCameraComponent()->bConstrainAspectRatio=false;
        }
        const auto Press=[&](const FKey& Key,bool bDown)
        {
            PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key,bDown ? IE_Pressed : IE_Released,bDown ? 1.f : 0.f));
            if (bDown) Held.AddUnique(Key); else Held.Remove(Key);
        };
        if (Index>=Scenes.Num()) return Finish(true);
        const FFilmScene& Scene=Scenes[Index];
        if (At<0.)
        {
            for (const FKey& Key:TArray<FKey>(Held)) Press(Key,false);
            if (R.Ride) R.Dismount(true);
            if (R.bInLocker) R.LeaveLocker();
            if (R.Downed()) R.StandUp(100);
            if (Mate.IsValid())
            {
                R.StopRescue(false);
                if (Mate->Downed()) Mate->StandUp(100);
                FPryorsAdminMenu::SquadBot(R);
                Mate.Reset();
            }
            if (PC.FieldOpen()) PC.ServerFieldAccess(0,0,nullptr);
            PC.InterruptUse(R);
            Bag.Reset();
            for (auto& Prop:Props) if (Prop.IsValid()) Prop->Destroy();
            Props.Reset();
            R.StopFire();
            R.EndAim();
            R.Stand();
            R.Utility=0;
            R.HP=Scene.HP;
            R.bAutoReload=Scene.bAuto;
            R.PerspectiveOptions.ShoulderMode=Scene.bLeft ? PryorsSettings::EShoulderMode::Left : PryorsSettings::EShoulderMode::Right;
            Next=Shot=0;
            TurnFor=-1.;
            bPlaced=true;
            Target=FVector::ZeroVector;
            At=Now+Scene.Lead;
            if (Shown!=Scene.Sex)
            {
                // The look is read again from the command line, as at the start of a visit.
                FString Line=FCommandLine::Get();
                Line.ReplaceInline(*FString::Printf(TEXT("-StreetHero=%d"),1-Scene.Sex),*FString::Printf(TEXT("-StreetHero=%d"),Scene.Sex));
                FCommandLine::Set(*Line);
                R.bStreetSent=false;
                Shown=Scene.Sex;
                At+=3.;
            }
            FVector Where=Floor+FVector(0,0,98);
            double Yaw=Scene.Yaw;
            if (Scene.Place==TEXT("spawn")) { Where=Spawn; Yaw+=SpawnYaw; }
            else if (Scene.Place==TEXT("pool"))
            {
                double Surface=0.;
                bPlaced=FParse::Value(FCommandLine::Get(),TEXT("SwimSurface="),Surface);
                Where=FVector(420,Floor.Y,Surface-PryorsSwim::CentreDepth);
                Yaw=180.;
            }
            else if (Scene.Place.StartsWith(TEXT("at:")))
            {
                TArray<FString> Part;
                Scene.Place.RightChop(3).ParseIntoArray(Part,TEXT(","));
                if (Part.Num()<3) return Finish(false);
                Where=FVector(FCString::Atod(*Part[0]),FCString::Atod(*Part[1]),FCString::Atod(*Part[2]));
            }
            else if (Scene.Place!=TEXT("floor"))
            {
                bPlaced=FilmStand(R,PC,Scene.Place,Target);
                Where=R.GetActorLocation();
                Yaw=R.GetActorRotation().Yaw;
            }
            R.SetActorLocationAndRotation(Where,FRotator(0,Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
            R.GetCharacterMovement()->StopMovementImmediately();
            PC.SetControlRotation(FRotator(Scene.Pitch,Yaw,0));
            if (Scene.Wall>0.)
            {
                // Distance from the middle of the player to the face of the wall.
                const FVector Ahead=FRotator(0,Yaw,0).Vector();
                Props.Add(FilmBlock(World,Where+Ahead*(Scene.Wall+10.)+FVector(0,0,52),FRotator(0,Yaw,0),FVector(20,500,300)));
            }
            if (Scene.Car>=0)
            {
                const FVector Extent=APryorsCar::FleetExtent(Scene.Car);
                auto* Car=World.SpawnActor<APryorsCar>(Where+FVector(-20,Extent.Y+70.,-25),FRotator::ZeroRotator);
                if (!Car || !Car->SelectFleetCar(Scene.Car)) return Finish(false);
                Props.Add(Car);
                Target=Car->GetActorLocation()+FVector(20,-Extent.Y,10);
            }
            if (Guest)
            {
                // Close enough to be sent every change, and behind the camera of the one who films.
                Guest->SetActorLocation(Where-FRotator(0,Yaw,0).Vector()*700.+FVector(0,0,10),false,nullptr,ETeleportType::TeleportPhysics);
                FFileHelper::SaveStringToFile(FString::Printf(TEXT("%d %.4f"),Index,R.Clock()+At-Now),*FilmNote());
            }
        }
        const double T=Now-At;
        if (T<-.6)
        {
            R.PerspectiveOptions.ShoulderMode=Scene.bLeft ? PryorsSettings::EShoulderMode::Left : PryorsSettings::EShoulderMode::Right;
            if (R.ReloadUntil>Now) R.CancelReload();
            if ((R.DesignIndex()!=Scene.Weapon || R.WeaponLevel()!=Scene.Level || R.bHolstered || !PC.FieldOwnsDesign(Scene.Weapon)) &&
                !R.Utility && !R.SwapLocked()) PC.EquipTestZoneItem(R,Scene.Weapon,INDEX_NONE,Scene.Level);
            if (R.Reserve()<R.Capacity()) PC.GrantFieldAmmo(PryorsFieldGrid::AmmoOf(Scene.Weapon)-PryorsFieldGrid::AmmoBase);
            (R.bCompact ? R.SpareCharge : R.Charge)=Scene.Loaded<0 ? R.Capacity() : FMath::Min(Scene.Loaded,R.Capacity());
            if (!Target.IsZero()) PC.SetControlRotation((Target-FPryorsInteractionRay(R).Origin).Rotation());
        }
        while (Next<Scene.Events.Num() && T>=Scene.Events[Next].At)
        {
            const TArray<FString>& Do=Scene.Events[Next++].Words;
            const auto Number=[&](int32 I) { return Do.IsValidIndex(I) ? FCString::Atod(*Do[I]) : 0.; };
            if (Do[0]==TEXT("key") && Do.Num()==3)
            {
                const FKey Key(*Do[1]);
                if (!Key.IsValid()) { UE_LOG(LogTemp,Error,TEXT("FILM_KEY %s"),*Do[1]); return Finish(false); }
                Press(Key,Do[2]==TEXT("down"));
            }
            else if (Do[0]==TEXT("look"))
            {
                // Pitch is where the camera ends. Yaw is how far it turns.
                TurnFrom=PC.GetControlRotation().GetNormalized();
                TurnBy=FRotator(Number(1)-TurnFrom.Pitch,Number(2),0);
                TurnAt=T;
                TurnFor=FMath::Max(.001,Number(3));
            }
            else if (Do[0]==TEXT("loaded")) (R.bCompact ? R.SpareCharge : R.Charge)=int32(Number(1));
            else if (Do[0]==TEXT("hp")) R.HP=int32(Number(1));
            else if (Do[0]==TEXT("weapon")) PC.EquipTestZoneItem(R,int32(Number(1)),INDEX_NONE,int32(Number(2)));
            else if (Do[0]==TEXT("shoulder"))
                R.PerspectiveOptions.ShoulderMode=Do.Last()==TEXT("left") || (Do.Last()==TEXT("other") && R.PerspectiveOptions.ShoulderMode!=PryorsSettings::EShoulderMode::Left) ?
                    PryorsSettings::EShoulderMode::Left : PryorsSettings::EShoulderMode::Right;
            else if (Do[0]==TEXT("use"))
            {
                const int32 Id=int32(Number(1));
                if (Id<PryorsTrade::Count && !PryorsTrade::Wear(Id) && !PryorsTrade::Amount(PC.Wallet.Carry,Id)) PC.Wallet.Carry+=PryorsTrade::Unit(Id);
                PC.StartUse(R,Id);
            }
            else if (Do[0]==TEXT("vest")) { R.SetPlateVest(uint8(Number(1)),true); R.Armor=0; }
            else if (Do[0]==TEXT("down"))
            {
                if (!PryorsTrade::Amount(PC.Wallet.Carry,PryorsTrade::Syringe)) PC.Wallet.Carry+=PryorsTrade::Unit(PryorsTrade::Syringe);
                R.Knock();
            }
            else if (Do[0]==TEXT("mate"))
            {
                FPryorsAdminMenu::SquadBot(R);
                for (TActorIterator<APryorsCharacter> It(&World);It;++It) if (It->IsBot() && R.SquadId() && It->SquadId()==R.SquadId()) Mate=*It;
                bPlaced=Mate.IsValid();
                if (Mate.IsValid())
                {
                    Mate->TeleportTo(R.GetActorLocation()+R.GetActorForwardVector()*95.+FVector(0,0,5),R.GetActorRotation()+FRotator(0,90,0),false,true);
                    Mate->Knock();
                }
            }
            else if (Do[0]==TEXT("surrender"))
            {
                // The TestZone has no police, so the key is refused there. This is what ServerSurrender does after that check.
                if (Do.Last()==TEXT("off")) R.ServerSurrender_Implementation(false);
                else
                {
                    R.StopFire();
                    R.EndAim();
                    R.CancelReload();
                    R.bBeforeSurrenderHolstered=R.bHolstered;
                    R.bHolstered=true;
                    R.bAimPose=false;
                    R.ServerBurstLeft=0;
                    R.bSurrendered=true;
                    R.OnRep_Surrendered();
                    R.TickDrawClock(0.f);
                }
            }
            else if (Do[0]==TEXT("dent")) { for (auto& Prop:Props) if (auto* Car=Cast<APryorsCar>(Prop.Get())) Car->BrokenPanes=1; }
            else if (Do[0]==TEXT("bag"))
            {
                FPryorsFieldItem Gun{940003,uint8(PryorsFieldGrid::WeaponBase+int32(Number(1))),0,false};
                Gun.Loaded=5;
                Bag=APryorsFieldCache::Create(World,APryorsFieldCache::Person,R.GetActorLocation()+R.GetActorForwardVector()*90-FVector(0,0,50),TEXT("Film"),{Gun});
                Props.Add(Bag.Get());
            }
            else if (Do[0]==TEXT("swap"))
            {
                // What the inventory does when the weapon of the bag is dropped on the slot of the one worn.
                bPlaced=Bag.IsValid() && Bag->CanReach(R) && Bag->Stock.Num();
                if (bPlaced)
                {
                    const int32 Item=Bag->Stock[0].Id;
                    PC.ServerFieldAccess(0,uint8(PryorsInventory::EMode::Loot),Bag.Get());
                    // A bag just opened keeps its content closed until it is searched.
                    Bag->RevealAll();
                    PC.ServerFieldMove(0,Item,uint8(PryorsInventory::EZone::Equipment),WeaponDesigns::IsPistol(Scene.Weapon) ? 1 : 0);
                }
            }
            else if (Do[0]==TEXT("close")) PC.ServerFieldAccess(0,0,nullptr);
            else if (Do[0]==TEXT("aimat")) PC.SetControlRotation((Target-FPryorsInteractionRay(R).Origin).Rotation());
            else { UE_LOG(LogTemp,Error,TEXT("FILM_EVENT %s"),*Do[0]); return Finish(false); }
        }
        if (TurnFor>0.)
        {
            const double Way=FMath::Clamp((T-TurnAt)/TurnFor,0.,1.);
            PC.SetControlRotation(TurnFrom+TurnBy*FMath::SmoothStep(0.,1.,Way));
            if (Way>=1.) TurnFor=-1.;
        }
        if (Scene.Cam==TEXT("player") || R.Ride)
        {
            if (PC.GetViewTarget()!=&R) PC.SetViewTarget(&R);
        }
        else
        {
            // cam=<yaw>,<pitch>,<distance>,<height>: round the player, from the way the camera of the player faces.
            TArray<FString> Part;
            Scene.Cam.ParseIntoArray(Part,TEXT(","));
            if (Part.Num()<4) return Finish(false);
            const FVector Focus=R.GetActorLocation()+FVector(0,0,FCString::Atod(*Part[3]));
            const FVector Eye=Focus+FRotator(FCString::Atod(*Part[1]),PC.GetControlRotation().Yaw+FCString::Atod(*Part[0]),0).Vector()*FCString::Atod(*Part[2]);
            Lens->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());
            Lens->GetCameraComponent()->SetFieldOfView(Scene.Fov);
            if (PC.GetViewTarget()!=Lens.Get()) PC.SetViewTarget(Lens.Get());
            R.SetOwnBodyHidden(false);
        }
        static const int32 Every=[]{ int32 N=2; FParse::Value(FCommandLine::Get(),TEXT("FilmEvery="),N); return FMath::Max(1,N); }();
        if (T>=0. && T<Scene.Seconds && !bNet && ++Tick%Every==0)
        {
            const FVector Bore=R.OuterProp->GetForwardVector();
            const FRotator View=PC.GetControlRotation();
            const FVector Tip=R.OuterProp->GetComponentTransform().TransformPosition(FVector(R.OuterProp->GetStaticMesh() ? R.OuterProp->GetStaticMesh()->GetBoundingBox().Max.X : 0.,0.,0.));
            const FVector From=R.ShotOrigin(), Seen=R.ShoulderCamera(From,View,R.Aim,R.Shoulder.Side());
            const FVector Lands=PryorsPerspective::Focus(*R.GetWorld(),&R,Seen+View.Vector()*FMath::Max(0.,FVector::DotProduct(From-Seen,View.Vector())),View);
            const double Aside=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Bore,(Lands-Tip).GetSafeNormal()),-1.,1.)));
            UE_LOG(LogTemp,Display,TEXT("FILM %s %d t=%.3f design=%d level=%d ammo=%d reload=%.2f crouch=%d aim=%.2f shot=%.2f pitch=%.1f bore=%.1f speed=%.0f air=%d holster=%d utility=%d item=%d smash=%d loot=%d ride=%d left=%d placed=%d desvio=%.1f hp=%d swim=%d knocked=%d locker=%d surrender=%d patient=%d"),
                *Scene.Name,Shot,T,R.DesignIndex(),R.WeaponLevel(),R.Ammo(),R.ReloadUntil>0. ? R.ReloadUntil-R.Clock() : 0.,int(R.bIsCrouched),R.Aim,Now-R.LastShotAt,
                FRotator::NormalizeAxis(PC.GetControlRotation().Pitch),FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Bore.Z,-1.,1.))),R.GetVelocity().Size2D(),
                int(R.GetCharacterMovement()->IsFalling()),int(R.bHolstered),int(R.Utility),int(R.Consuming),int(R.Smashing()),
                int(PryorsLootGesture::Phase(R)>=0.),int(R.Ride!=nullptr),int(R.LeftHold()),int(bPlaced),Aside,
                R.HP,int(R.Swimming()),int(R.Downed()),int(R.bInLocker || R.LockerMoving()),int(R.Surrendered()),int(R.Patient!=nullptr));
            FScreenshotRequest::RequestScreenshot(Scene.Folder/FString::Printf(TEXT("%04d.png"),Shot++),false,false);
        }
        if (T<Scene.Seconds) return;
        ++Index;
        At=-1.;
    }
