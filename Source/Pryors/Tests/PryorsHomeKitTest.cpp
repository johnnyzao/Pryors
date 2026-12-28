#include "PryorsHomeMode.h"
#include "PryorsHouseRules.h"
#include "PryorsKeys.h"
#include "PryorsAdminMenu.h"
#include "PryorsAlpha.h"
#include "PryorsBlock.h"
#include "PryorsBlockShop.h"
#include "PryorsCar.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "PryorsNeighbourhoodSpots.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodHomes.h"
#include "PryorsContact.h"
#include "CollisionQueryParams.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING
// My Base must have what the TestZone has. Driven by Tests/home_kit.py, on a profile of its own.
struct FPryorsHomeKitProbe
{
    TWeakObjectPtr<APryorsHomeMode> Mode;
    FTimerHandle Timer,Ride,Battle;
    int32 Hurt=0,Aimed=-1,LiftWait=0;
    double Walked=0;
    bool bCrouched=false,bCovered=false;
    TArray<FVector> Stood;
    double Deepest=0;
    FString Shots,Before;
    int32 Trip=0,Step=0,Bad=0,Rounds=0,Kit=0,Extra=0,Waited=0;
    TArray<int32> Ids;
    FVector Gate=FVector::ZeroVector;

    static FString Profile()
    {
        FString Text;
        FFileHelper::LoadFileToString(Text,*(FPaths::ProjectSavedDir()/TEXT("SaveGames/Base-v1.txt")));
        return Text;
    }
    // Shots and sight pass between the bars, people and grenades do not. Tried a quarter of a bay from a corner, clear of the post.
    void OpenWalls(UWorld& World)
    {
        const auto& H=PryorsNeighbourhoodPlan::Home[PryorsNeighbourhood::Chosen()];
        const double X=(H.X1-.15)*100, Y=(-H.Deep/2+.15+5.32/4)*100;
        const auto Cross=[&](double Z,ECollisionChannel Channel,FHitResult& Hit)
        {
            return World.SweepSingleByChannel(Hit,FVector(X+100,Y,Z),FVector(X-100,Y,Z),FQuat::Identity,Channel,FCollisionShape::MakeSphere(6));
        };
        FHitResult Hit;
        Check(!Cross(200,ECC_Visibility,Hit),TEXT("bullets and sight pass between the bars"));
        Check(Cross(200,PryorsThrown,Hit) && Cross(200,ECC_Pawn,Hit),TEXT("bars stop grenades and people"));
        Check(!Cross(330,PryorsThrown,Hit) && !Cross(330,ECC_Visibility,Hit) && Cross(330,ECC_Pawn,Hit),TEXT("grenades pass above the wall, people do not"));
        Check(Cross(60,ECC_Visibility,Hit) && PryorsContact::Surface(Hit,true)==PryorsContact::Brick,TEXT("the low wall stops bullets and sounds like masonry"));
        const auto Middle=[](const auto& R) { return FVector((R.X0+R.X1)*50,(R.Y0+R.Y1)*50,90); };
        using FAudio=FPryorsHomeAudio;
        Check(FAudio::PlaceOf(Middle(H.Rooms[0]))==FAudio::House && FAudio::PlaceOf(Middle(H.Container))==FAudio::Container &&
            FAudio::PlaceOf(FVector(0,H.Deep*50-180,90))==FAudio::Outside,TEXT("the ambience knows the house, the container and the yard"));
    }

    int32 CarWait=0;

    void Check(bool bGood,const TCHAR* What)
    {
        Bad+=!bGood;
        UE_LOG(LogTemp,Display,TEXT("HOME_KIT %s %s"),bGood ? TEXT("ok") : TEXT("FAIL"),What);
    }
    static void Key(APryorsPlayerController& PC,FKey Which,bool bDown)
    {
        PC.InputKey(FInputKeyEventArgs(PC.GetWorld()->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
            Which,bDown ? IE_Pressed : IE_Released,bDown ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
    }
    static void Tap(APryorsPlayerController& PC,FKey Which) { Key(PC,Which,true); Key(PC,Which,false); }
    void Photo(const TCHAR* Name) const { if (!Shots.IsEmpty()) FScreenshotRequest::RequestScreenshot(Shots/Name,true,false); }
    static TArray<int32> Listed(const APryorsPlayerController& PC)
    {
        TArray<int32> Out;
        for (const auto* Each : {&PC.FieldPack,&PC.FieldEquipment,&PC.FieldPouch}) for (const auto& Item : *Each) { Out.Add(Item.Id); Out.Add(Item.Count); }
        Out.Append(PC.FieldShortcuts);
        return Out;
    }

    // Ten times a second of the ride: in the air, or moved by more than the cabin and one change of end.
    void Watch()
    {
        const auto* PC=Mode.IsValid() ? Mode->GetWorld()->GetFirstPlayerController() : nullptr;
        const auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Runner) return;
        const FVector Now=Runner->GetActorLocation();
        Waited+=!Runner->GetCharacterMovement()->IsMovingOnGround();
        const double Moved=FVector::Dist(Now,Gate);
        if (Moved<500) Deepest=FMath::Max(Deepest,Moved);
        Gate=Now;
    }

    // Down and up in the lift of the plot under raid, with its container already open. One second at a time.
    void RaidRide(APryorsPlayerController& PC,APryorsCharacter& Runner)
    {
        auto& Raid=Mode->Raid;
        const FTransform Lift=PryorsNeighbourhood::LiftFrame(Raid.Raid.Kind)*Raid.Frame;
        // Streaming can delay the cabin. Still require arrival before using the return button.
        if ((Trip==10 || Trip==19) && Mode->PlantationFloor.Riding() && LiftWait++<4) return;
        switch (Trip++)
        {
        case 0:
            Raid.Raid.bHatch=true;
            Runner.TeleportTo(Lift.TransformPosition(FVector(-180,0,100)),Lift.Rotator());
            PC.SetControlRotation(FRotator(-5,Lift.Rotator().Yaw,0));
            break;
        case 2: case 11:
            Photo(Trip==3 ? TEXT("raid-lift.png") : TEXT("raid-lift-below.png"));
            // The raid reads the key while it is down.
            Key(PC,PryorsKeys::Get(EPryorsAction::Use),true);
            break;
        case 3: case 12: Key(PC,PryorsKeys::Get(EPryorsAction::Use),false); break;
        case 5: Photo(TEXT("raid-lift-down.png")); break;
        case 10:
            Check(Raid.IsOn() && Mode->PlantationFloor.Visiting() && !Mode->PlantationFloor.Riding() && Mode->PlantationFloor.Contains(Runner.GetActorLocation()),TEXT("down in the lift during a raid"));
            break;
        case 19:
            Check(Raid.IsOn() && !Mode->PlantationFloor.Visiting() && FVector::Dist(Runner.GetActorLocation(),Lift.GetLocation())<300,TEXT("up again in the plot under raid"));
            Photo(TEXT("raid-lift-up.png"));
            break;
        }
    }

    // Twenty times a second of the fight: what the player loses is counted and given back, and the view follows one guard.
    void Fighting()
    {
        auto* PC=Mode.IsValid() ? Cast<APryorsPlayerController>(Mode->GetWorld()->GetFirstPlayerController()) : nullptr;
        auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Runner || !Mode->Raid.IsOn()) return;
        Hurt+=200-Runner->HP-Runner->Armor;
        Runner->HP=Runner->Armor=100;
        auto& List=Mode->Raid.Guards.List;
        Stood.SetNumZeroed(List.Num());
        int32 Best=INDEX_NONE;
        double Near=MAX_dbl;
        for (int32 I=0;I<List.Num();++I)
        {
            const auto* Body=List[I].Body.Get();
            if (!Body || List[I].bDown) continue;
            const FVector At=Body->GetActorLocation();
            if (!Stood[I].IsZero()) Walked+=FVector::Dist2D(At,Stood[I]);
            Stood[I]=At;
            bCrouched|=Body->bIsCrouched;
            bCovered|=List[I].Step==FPryorsGuards::FGuard::EStep::Hide;
            const double Away=FVector::Dist(At,Runner->GetActorLocation())+(List[I].bSees ? 0 : 3000);
            if (Away<Near) { Near=Away; Best=I; }
        }
        if (Aimed<0 || Best==INDEX_NONE) return;
        FVector Eye; FRotator View;
        PC->GetPlayerViewPoint(Eye,View);
        PC->SetControlRotation((List[Best].Body->GetActorLocation()+FVector(0,0,20)-Eye).Rotation());
    }

    // Three guards against somebody just inside the open gate, who first stands still and then shoots back.
    void Fight(APryorsPlayerController& PC,APryorsCharacter& Runner,const APryorsGameState& State)
    {
        auto& Raid=Mode->Raid;
        auto& List=Raid.Guards.List;
        const auto Tell=[&]
        {
            FString Text;
            for (const auto& Each : List) Text+=FString::Printf(TEXT("  [step %d sees %d hp %d armor %d ammo %d crouched %d]"),int32(Each.Step),Each.bSees,
                Each.Body.IsValid() ? Each.Body->HP : -1,Each.Body.IsValid() ? Each.Body->Armor : -1,Each.Body.IsValid() ? Each.Body->Ammo() : -1,Each.Body.IsValid() && Each.Body->bIsCrouched);
            UE_LOG(LogTemp,Display,TEXT("HOME_KIT fight %d, lost %d%s"),Trip,Hurt,*Text);
        };
        switch (Trip++)
        {
        case 0:
            Raid.Raid.GateAt=0;
            Runner.TeleportTo(Raid.Frame.TransformPosition(FVector(1,PryorsNeighbourhoodPlan::Home[Raid.Raid.Kind].Deep/2-3.5,1.3)*100),FRotator(0,Raid.Frame.Rotator().Yaw-90,0));
            PC.SetControlRotation(FRotator(-4,Raid.Frame.Rotator().Yaw-60,0));
            Mode->GetWorldTimerManager().SetTimer(Battle,FTimerDelegate::CreateLambda([this] { Fighting(); }),.05f,true);
            break;
        case 2:
        {
            bool bFull=List.Num()==3;
            for (const auto& Each : List) bFull&=Each.Body.IsValid() && Each.Body->PlateVest>0 && Each.Body->Armor>50 && !Each.Body->bCompact;
            Check(bFull,TEXT("three guards with a vest and a long weapon"));
            Photo(TEXT("fight-start.png"));
            Hurt=0;
            break;
        }
        case 10:
            UE_LOG(LogTemp,Display,TEXT("HOME_KIT fight: %.0f lost each second standing still, guards moved %.0f m"),Hurt/8.,Walked/100);
            Check(Hurt>0,TEXT("the guards hit"));
            Check(Walked>300,TEXT("the guards move in a fight"));
            Check(bCovered && bCrouched,TEXT("the guards use cover"));
            Aimed=0;
            break;
        case 11: Key(PC,EKeys::LeftMouseButton,true); break;
        case 14: case 17: case 20: case 23: case 26: case 29:
            Key(PC,EKeys::LeftMouseButton,false);
            Tap(PC,PryorsKeys::Get(EPryorsAction::Reload));
            break;
        case 16: case 19: case 22: case 25: case 28: case 31: Key(PC,EKeys::LeftMouseButton,true); break;
        case 34:
        {
            Key(PC,EKeys::LeftMouseButton,false);
            int32 Broken=0;
            for (const auto& Each : List) Broken+=Each.bDown || (Each.Body.IsValid() && Each.Body->Armor<100);
            Check(Broken>0,TEXT("the shield of a guard takes the damage"));
            Check(Raid.Guards.Down()>0 && State.Kills.Num()>0,TEXT("a guard falls and the feed says so"));
            Mode->GetWorldTimerManager().ClearTimer(Battle);
            break;
        }
        }
        if (Trip>2) { Tell(); Photo(*FString::Printf(TEXT("fight-%02d.png"),Trip-1)); }
    }

    int32 BathroomSide=0;
    int32 TestDoor() const { return BathroomSide ? 1 : PryorsNeighbourhoodPlan::Home[PryorsNeighbourhood::Chosen()].Data ? 0 : 3; }
    FVector Entrance(double Away,double Z) const
    {
        const auto Point=FPryorsHomeDoors::Aim(PryorsNeighbourhood::Chosen(),TestDoor(),false).At;
        return FVector(Point.X,Point.Y,Z)+(TestDoor()==0 ? FVector::RightVector : FVector::ForwardVector)*Away;
    }
    int32 Posing=0;
    // In front of the basic camera over the power box: a photo after four seconds, and then one bullet for it.
    void Pose(APryorsPlayerController& PC,APryorsCharacter& Runner)
    {
        using namespace PryorsNeighbourhoodPlan;
        auto& Raid=Mode->Raid;
        FWatch List[MostWatches];
        const int32 Last=Watches(Raid.Raid.Kind,List)-1;
        const FPoint& Eye=List[Last].At;
        Runner.HP=100;
        const FVector Lens=Raid.Frame.TransformPosition(FVector(Eye.X,Eye.Y-.17,Eye.Z+.05)*100);
        switch (Posing++)
        {
        case 0:
            Runner.TeleportTo(Raid.Frame.TransformPosition(FVector(Eye.X+.6,Eye.Y-2.4,1.1)*100),FRotator::ZeroRotator);
            break;
        case 1: case 2: case 3: case 4: case 5:
        {
            FVector From; FRotator View;
            PC.GetPlayerViewPoint(From,View);
            PC.SetControlRotation((Lens-From).Rotation());
            if (Posing==3) Check(Raid.Raid.Watched[Last]>0 && !Raid.Raid.Sent(),TEXT("a basic camera takes its time"));
            if (Posing==4) Photo(TEXT("raid-watch.png"));
            break;
        }
        case 6:
            Check(Raid.Raid.Warnings.ContainsByPredicate([](const auto& W) { return W.bPhoto; }),TEXT("the photo of a basic camera warns the owner"));
            Rounds=Runner.Ammo();
            Key(PC,EKeys::LeftMouseButton,true);
            break;
        case 7:
            Key(PC,EKeys::LeftMouseButton,false);
            Check(Raid.Raid.WatchBroken==1u<<Last,TEXT("a shot breaks the basic camera"));
            break;
        }
    }
    void AimDoor(APryorsPlayerController& PC,bool bOpen) const
    {
        FVector Eye; FRotator View;
        PC.GetPlayerViewPoint(Eye,View);
        PC.SetControlRotation((FPryorsHomeDoors::Aim(PryorsNeighbourhood::Chosen(),TestDoor(),bOpen).At-Eye).Rotation());
    }
    bool Blocked() const
    {
        FCollisionQueryParams Query;
        if (const auto* PC=Mode->GetWorld()->GetFirstPlayerController()) Query.AddIgnoredActor(PC->GetPawn());
        FHitResult Hit;
        return Mode->GetWorld()->SweepSingleByChannel(Hit,Entrance(55,110),Entrance(-55,110),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(30),Query);
    }

    void Lease(APryorsPlayerController& PC,APryorsCharacter& Runner,int32 Number)
    {
        using namespace PryorsNeighbourhood;
        using namespace PryorsHouseRules;
        PryorsCity::FBase Saved;
        if (!Saved.Load() || !CanRent(Number)) { Check(false,TEXT("isolated rental profile")); Finish(); return; }
        const auto Board=RentalSign(Number);
        const FVector Out=Board.GetUnitAxis(EAxis::Y);
        const auto BlockedFront=[&](double X)
        {
            FHitResult Hit;
            const FVector Entry(X,PryorsNeighbourhoodPlan::Home[0].Deep*50,100);
            const auto Frame=PlotFrame(Number-1);
            return Mode->GetWorld()->LineTraceSingleByChannel(Hit,Frame.TransformPosition(Entry+FVector(0,180,0)),
                Frame.TransformPosition(Entry-FVector(0,180,0)),ECC_Pawn,FCollisionQueryParams(NAME_None,false,&Runner));
        };
        const auto EmptyLot=[&]()
        {
            if (!Vacant(Number-1) || BlockedFront(0) || BlockedFront(630)) return false;
            const auto Frame=PlotFrame(Number-1);
            const auto& H=PryorsNeighbourhoodPlan::Home[0];
            const auto Flat=[&](double X,double Y)
            {
                FHitResult Hit;
                const FVector At=Frame.TransformPosition(FVector(X,Y,0)*100);
                return Mode->GetWorld()->LineTraceSingleByChannel(Hit,At+FVector(0,0,500),At-FVector(0,0,50),
                    ECC_Pawn,FCollisionQueryParams(NAME_None,false,&Runner)) && FMath::Abs(Hit.ImpactPoint.Z-At.Z)<2;
            };
            for (const auto& R : H.Rooms) if (!Flat((R.X0+R.X1)/2,(R.Y0+R.Y1)/2)) return false;
            return Flat(H.Hatch.X,H.Hatch.Y) && Flat(H.Grate.X,H.Grate.Y);
        };
        if (Saved.House && Step==0)
        {
            Check(Saved.House==1 && Saved.RentalPlot==Number && Saved.Credits==30000,TEXT("one debit and the selected lot survive travel"));
            Check(ResidentIndex()==Number-1 && !RentalAvailable(1) && !RentalAvailable(5),TEXT("no duplicate rental after travel"));
            Check(!BlockedFront(0) && BlockedFront(630) && FVector::Dist2D(Runner.GetActorLocation(),Start().GetLocation())<200,TEXT("open gate and fenced yard at the new home"));
            Check(!Vacant(Number-1) && Vacant(Number==1 ? 4 : 0),TEXT("only the chosen starter plot is built"));
            Check(!Rent(Saved,Number) && Saved.Credits==30000,TEXT("duplicate request refused"));
            Check(TrialIndex(4)!=ResidentIndex(),TEXT("the practice raid targets a different house"));
            const FString Old=Saved.Encode();
            Saved.Doors=1;
            PryorsCity::FBase Copy;
            Check(Copy.Decode(Saved.Encode()) && Copy.RentalPlot==Number && Copy.Doors==1,TEXT("lease and door state round trip"));
            Check(!Copy.Decode(Old.LeftChop(1)+TEXT("2")),TEXT("occupied plot refused on load"));
            Check(Copy.Decode(TEXT("120000,3,0,2,0,0,0,0,0,0,0,1,0,0")) && !Copy.RentalPlot,TEXT("legacy house still loads"));
            Photo(TEXT("leased.png"));
            Finish();
            return;
        }
        switch (Step++)
        {
        case -1: Photo(TEXT("arrival.png")); break;
        case 0:
        {
            Check(RentalAvailable(1) && RentalAvailable(5) && !RentalAvailable(2) && !CanRent(8),TEXT("two vacant starter lots only"));
            Check(EmptyLot(),TEXT("clear ground without walls, gate, rooms or basement access"));
            Check(!Rent(Saved,2) && Saved.Encode()==Before,TEXT("occupied lot takes no cash"));
            const FRotator Facing=(-Out).Rotation();
            Runner.GetCharacterMovement()->StopMovementImmediately();
            Check(Runner.TeleportTo(Board.GetLocation()+Out*155-FVector(0,0,43),Facing),TEXT("stand by the rental sign"));
            PC.SetControlRotation(Facing);
            break;
        }
        case 1: case 2: case 3:
        {
            FVector Eye; FRotator View;
            PC.GetPlayerViewPoint(Eye,View);
            PC.SetControlRotation((Board.GetLocation()-Eye).Rotation());
            break;
        }
        case 4:
            Check(Mode->PlantationFloor.HasFocus(),TEXT("the sign takes the use key"));
            Photo(TEXT("sign.png"));
            break;
        case 5: Tap(PC,PryorsKeys::Get(EPryorsAction::Use)); break;
        case 6:
            Check(Mode->PlantationFloor.Modal() && Profile()==Before,TEXT("terms open without charging"));
            Photo(TEXT("terms.png"));
            break;
        case 7:
            Tap(PC,EKeys::Escape);
            break;
        case 8:
            Check(!Mode->PlantationFloor.Modal() && Profile()==Before && EmptyLot(),TEXT("cancel leaves cash and land untouched"));
            break;
        case 9: Key(PC,PryorsKeys::Get(EPryorsAction::Use),true); break;
        case 10:
            Check(Mode->PlantationFloor.Modal() && Profile()==Before,TEXT("holding use cannot confirm"));
            Key(PC,PryorsKeys::Get(EPryorsAction::Use),false);
            break;
        case 11:
            Check(Mode->PlantationFloor.Modal() && Profile()==Before,TEXT("release leaves the terms open"));
            if (Bad) { Finish(); return; }
            Tap(PC,EKeys::E);
            break;
        case 12:
            if (Before.StartsWith(TEXT("119999,")))
            {
                Check(!Saved.House && Profile()==Before && EmptyLot(),TEXT("short by one credit leaves the plot vacant"));
                Finish();
            }
            break;
        case 16: Check(false,TEXT("expected a visit after confirming")); Finish(); break;
        }
    }

    void Next()
    {
        if (!Mode.IsValid()) return;
        auto* PC=Cast<APryorsPlayerController>(Mode->GetWorld()->GetFirstPlayerController());
        auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        auto* State=Mode->GetGameState<APryorsGameState>();
        if (!PC || !Runner || !State) { Check(false,TEXT("player in the world")); Finish(); return; }
        int32 Number=0;
        if (FParse::Value(FCommandLine::Get(),TEXT("LeaseTest="),Number)) { Lease(*PC,*Runner,Number); return; }
        using namespace PryorsFieldGrid;
        switch (Step++)
        {
        case 0:
        {
            Check(State->bCity && State->Block && State->Block->bHome && State->Block->Shop.bLab,TEXT("practice rules of the TestZone"));
            Check(PC->AdminMode() && PC->Admin,TEXT("practice menu"));
            Check(PC->FieldReady(),TEXT("backpack ready"));
            int32 Weapons=0,Grenades=0;
            for (const auto& Item : PC->FieldEquipment) Weapons+=IsWeapon(Item.Kind);
            for (const auto& Item : PC->FieldPack) Grenades+=IsUtility(Item.Kind);
            Check(Weapons==2,TEXT("rifle and pistol"));
            Check(Grenades>0,TEXT("grenades"));
            Check(PC->FieldPack.Num()>Grenades,TEXT("ammunition and supplies"));
            Check(PC->FieldShortcuts.ContainsByPredicate([](int32 Id) { return Id!=0; }),TEXT("quick keys"));
            Check(Runner->PlateVest>0 && Runner->Armor>0,TEXT("vest"));
            Check(!FPryorsBlockShop::EmptyHands(*Runner),TEXT("weapon in the hands"));
            OpenWalls(*Runner->GetWorld());
            Check(Runner->GetCharacterMovement()->IsMovingOnGround(),TEXT("standing on the lane"));
            Photo(TEXT("visit.png"));
            break;
        }
        case 1:
            Rounds=Runner->Ammo();
            Key(*PC,EKeys::LeftMouseButton,true);
            break;
        case 2:
            Key(*PC,EKeys::LeftMouseButton,false);
            Check(Rounds>0 && Runner->Ammo()<Rounds,TEXT("the weapon fires"));
            Tap(*PC,PryorsKeys::Get(EPryorsAction::Inventory));
            break;
        case 3:
            Check(PC->FieldOpen(),TEXT("the backpack opens"));
            Photo(TEXT("backpack.png"));
            break;
        case 4:
            Tap(*PC,PryorsKeys::Get(EPryorsAction::Inventory));
            Runner->HP=0;
            Mode->Eliminate(Runner);
            break;
        case 5:
            Check(!PC->FieldOpen() && Runner->HP==100 && !Runner->Out() && !Runner->Downed(),TEXT("nobody dies at home"));
            // The sale sign disappears after purchase. Use the office computer instead.
            {
                const bool bOwner=PryorsNeighbourhood::Owned();
                Gate=bOwner ? PryorsNeighbourhood::Desk() : PryorsNeighbourhood::Gate();
                const FVector Front=bOwner ? PryorsNeighbourhood::DeskFront() : FVector::RightVector;
                FVector At=Gate+Front*120;
                At.Z=Runner->GetActorLocation().Z;
                Check(Runner->TeleportTo(At,(-Front).Rotation()),TEXT("the interaction can be approached"));
                PC->SetControlRotation((-Front).Rotation());
            }
            break;
        case 6: case 7:
        {
            // The dot sits beside the body, so the camera moves with every turn: aim twice.
            FVector Eye; FRotator View;
            PC->GetPlayerViewPoint(Eye,View);
            PC->SetControlRotation((Gate-Eye).Rotation());
            break;
        }
        case 8:
            Check(Mode->PlantationFloor.HasFocus(),TEXT("the house takes the use key"));
            Tap(*PC,PryorsKeys::Get(EPryorsAction::Use));
            break;
        case 9:
            Check(Mode->PlantationFloor.Modal(),TEXT("the page of the house opens"));
            Rounds=Runner->Ammo();
            Key(*PC,EKeys::LeftMouseButton,true);
            Photo(TEXT("page.png"));
            break;
        case 10:
            Key(*PC,EKeys::LeftMouseButton,false);
            Check(Runner->Ammo()==Rounds,TEXT("no shot behind an open page"));
            if (Mode->PlantationFloor.Modal()) Tap(*PC,EKeys::Escape);
            break;
        case 11:
            Check(!Mode->PlantationFloor.Modal(),TEXT("the page closes"));
            if (FParse::Param(FCommandLine::Get(),TEXT("FourthPlanTest")))
            {
                Check(PryorsNeighbourhood::ResidenceChoice()==PryorsNeighbourhoodPlan::FourthChoice,TEXT("fourth purchase is loaded"));
                Check(!Before.IsEmpty() && Profile()==Before,TEXT("the saved profile did not change"));
            }
            Runner->HP=63;
            Kit=Runner->DesignIndex();
            Extra=Runner->Armor;
            Ids=Listed(*PC);
            Mode->Raid.Start(*PC,2);
            Aimed=-1;
            Trip=0;
            break;
        case 12:
            if (!Trip)
            {
                Check(Mode->Raid.IsOn() && PC->FieldReady() && Ids==Listed(*PC) && Runner->HP==100 && Runner->Armor==100,TEXT("the raid is fought with the player's own kit"));
                Check(!FPryorsBlockShop::EmptyHands(*Runner) && Runner->DesignIndex()==Kit,TEXT("the weapon of the player"));
                Photo(TEXT("raid.png"));
            }
            if (Trip<35) { Fight(*PC,*Runner,*State); --Step; break; }
            Mode->Raid.Stop(*PC);
            Check(PC->FieldReady() && Ids==Listed(*PC),TEXT("the ammunition of the fight comes back"));
            Mode->Raid.Start(*PC,0);
            Trip=0;
            break;
        case 13:
            if (Posing<8) { Pose(*PC,*Runner); --Step; break; }
            if (Trip<20) { RaidRide(*PC,*Runner); --Step; break; }
            Mode->Raid.Stop(*PC);
            break;
        case 14:
            Check(!Mode->Raid.IsOn() && PC->FieldReady() && Ids==Listed(*PC),TEXT("the raid gives the backpack back"));
            Check(Runner->HP==63 && Runner->Armor==Extra && Runner->DesignIndex()==Kit,TEXT("health, plates and weapon back"));
            State->Block->Shop.DeliverCar(*PC,APryorsCar::LamboVariant);
            break;
        case 15:
        {
            const auto* Car=State->Block->Shop.Fleet.Num() ? State->Block->Shop.Fleet.Last().Get() : nullptr;
            // The model loads in the background, longer on a busy computer.
            if ((!Car || Car->FleetIndex()!=APryorsCar::LamboVariant) && ++CarWait<20) { --Step; break; }
            Check(Car && FMath::Abs(Car->GetActorUpVector().Z)>.9 && FVector::Dist(Car->GetActorLocation(),PryorsNeighbourhood::Start().GetLocation())<3000,TEXT("a car on the lane"));
            Photo(TEXT("car.png"));
            break;
        }
        case 16:
            if (auto* Car=State->Block->Shop.Fleet.Num() ? State->Block->Shop.Fleet.Last().Get() : nullptr)
            {
                Runner->TeleportTo(Car->GetActorLocation()+Car->GetActorRotation().RotateVector(FVector(0,-Car->CollisionExtent().Y-80,40)),Car->GetActorRotation());
                PC->SetControlRotation(Car->GetActorRotation());
                Runner->ServerUseVehicle(Car,Car->GetActorRotation());
                Gate=Car->GetActorLocation();
            }
            Check(Runner->Ride!=nullptr,TEXT("into the car"));
            Key(*PC,EKeys::W,true);
            break;
        case 17:
            // The engine takes a second and a half to start.
            if (++Waited<4) --Step;
            break;
        case 18:
            Key(*PC,EKeys::W,false);
            UE_LOG(LogTemp,Display,TEXT("HOME_KIT drove %.0f cm, height %.0f to %.0f"),FVector::Dist2D(Gate,Runner->GetActorLocation()),Gate.Z,Runner->GetActorLocation().Z);
            Check(Runner->Ride && FVector::Dist2D(Gate,Runner->GetActorLocation())>500,TEXT("the car drives along the lane"));
            Photo(TEXT("drive.png"));
            break;
        case 19:
            Runner->Dismount(true);
            Check(!Runner->Ride,TEXT("out of the car"));
            break;
        case 20:
            // Down into the plantation, below the height that returns a player in the other maps.
            Runner->TeleportTo(PryorsPlantation::FStations::Hatch()+FVector(0,0,112),FRotator(0,90,0));
            PC->SetControlRotation(FRotator(-5,90,0));
            break;
        case 21:
            Check(Mode->PlantationFloor.HasFocus(),TEXT("the button of the lift"));
            Photo(TEXT("lift-0.png"));
            break;
        case 22: case 31:
            Tap(*PC,PryorsKeys::Get(EPryorsAction::Use));
            Waited=0;
            Gate=Runner->GetActorLocation();
            Deepest=0;
            Mode->GetWorldTimerManager().SetTimer(Ride,FTimerDelegate::CreateLambda([this] { Watch(); }),.1f,true);
            break;
        case 23: case 24: case 25: case 26: case 27: case 28:
            Photo(*FString::Printf(TEXT("lift-%d.png"),Step-23));
            break;
        case 29:
            // A busy computer rides slower.
            if (Mode->PlantationFloor.Riding() && ++CarWait<40) { --Step; break; }
            Mode->GetWorldTimerManager().ClearTimer(Ride);
            UE_LOG(LogTemp,Display,TEXT("HOME_KIT lift down: off the floor %d times, longest step %.0f cm"),Waited,Deepest);
            Check(!Mode->PlantationFloor.Riding() && Mode->PlantationFloor.Contains(Runner->GetActorLocation()),TEXT("the plantation keeps the player"));
            Check(!Waited && Deepest<40,TEXT("feet on the cabin all the way down"));
            Photo(TEXT("plantation.png"));
            break;
        case 30:
            Check(Mode->PlantationFloor.HasFocus(),TEXT("the button to go up"));
            break;
        case 32: case 33: case 34: case 35: case 36: case 37:
            Photo(*FString::Printf(TEXT("lift-up-%d.png"),Step-32));
            break;
        case 38:
            if (Mode->PlantationFloor.Riding() && ++CarWait<60) { --Step; break; }
            Mode->GetWorldTimerManager().ClearTimer(Ride);
            UE_LOG(LogTemp,Display,TEXT("HOME_KIT lift up: off the floor %d times, longest step %.0f cm"),Waited,Deepest);
            Check(!Mode->PlantationFloor.Riding() && FVector::Dist(Runner->GetActorLocation(),PryorsPlantation::FStations::Hatch())<250,TEXT("back in the container"));
            Check(!Waited && Deepest<40,TEXT("feet on the cabin all the way up"));
            Photo(TEXT("lift-up-end.png"));
            break;
        case 39:
            // Outside the entrance of the house, which starts open.
            {
                const FRotator Facing(0,BathroomSide<0 ? -65 : BathroomSide>0 ? -155 : TestDoor()==0 ? -90 : 180,0);
                Runner->TeleportTo(Entrance(BathroomSide ? BathroomSide*112 : 140,Runner->GetActorLocation().Z),Facing);
                PC->SetControlRotation(Facing);
            }
            break;
        case 40: case 41: case 44: case 45: AimDoor(*PC,Mode->PlantationFloor.HouseDoors().Open()>>TestDoor()&1); break;
        // Before the key: the caption goes away while the leaf moves.
        case 46: Photo(BathroomSide<0 ? TEXT("bath-inside-shut.png") : BathroomSide ? TEXT("bath-shut.png") : TEXT("door-shut.png")); break;
        case 42:
            Check((Mode->PlantationFloor.HouseDoors().Open()>>TestDoor()&1) && !Blocked(),TEXT("an open door lets people through"));
            Check(Mode->PlantationFloor.HasFocus(),TEXT("the door takes the use key"));
            Tap(*PC,PryorsKeys::Get(EPryorsAction::Use));
            break;
        case 43: case 48: break;
        case 47:
            Check(!(Mode->PlantationFloor.HouseDoors().Open()>>TestDoor()&1) && Blocked(),TEXT("a shut door stops people"));
            Tap(*PC,PryorsKeys::Get(EPryorsAction::Use));
            break;
        case 49:
            Check((Mode->PlantationFloor.HouseDoors().Open()>>TestDoor()&1) && !Blocked(),TEXT("the door opens again"));
            Runner->TeleportTo(Entrance(-5,Runner->GetActorLocation().Z),FRotator(0,BathroomSide ? -135 : TestDoor()==0 ? -90 : 180,0));
            if (BathroomSide) PC->SetControlRotation(FRotator(-12,-135,0));
            break;
        case 50: AimDoor(*PC,true); break;
        case 51: AimDoor(*PC,true); Photo(BathroomSide<0 ? TEXT("bath-inside-open.png") : BathroomSide ? TEXT("bath-open.png") : TEXT("door-open.png")); break;
        case 52:
            Check(Mode->PlantationFloor.HasFocus(),TEXT("the leaf from its own doorway"));
            Tap(*PC,PryorsKeys::Get(EPryorsAction::Use));
            break;
        case 53: case 54: case 55: break;
        case 56:
            Check((Mode->PlantationFloor.HouseDoors().Open()>>TestDoor()&1) && !Blocked(),TEXT("a door never shuts on somebody"));
            if (PryorsNeighbourhoodPlan::Home[PryorsNeighbourhood::Chosen()].Data==&PryorsNeighbourhoodPlan::FirstData && BathroomSide!=-1)
            {
                Check((Mode->PlantationFloor.HouseDoors().Open()&1)!=0,TEXT("entrance remains open during bathroom test"));
                BathroomSide=BathroomSide ? -1 : 1;
                Step=39;
                break;
            }
            State->Block->Reset(*Mode,false);
            break;
        case 57:
            Check(PC->FieldReady() && FVector::Dist(Runner->GetActorLocation(),PryorsNeighbourhood::Start().GetLocation())<400,TEXT("restart returns to the gate with the kit"));
            Check(!Before.IsEmpty() && Profile()==Before,TEXT("the saved profile did not change"));
            Finish();
            break;
        }
    }
    void Finish()
    {
        Mode->GetWorldTimerManager().ClearTimer(Timer);
        UE_LOG(LogTemp,Display,TEXT("HOME_KIT %s"),Bad ? TEXT("RESULT FAIL") : TEXT("RESULT PASS"));
        FTimerHandle Out;
        Mode->GetWorldTimerManager().SetTimer(Out,FTimerDelegate::CreateLambda([] { FPlatformMisc::RequestExit(false); }),2.f,false);
    }
};

void RunPryorsHomeKitProbe(APryorsHomeMode& Mode)
{
    FString User;
    // Never on the profile of the player.
    if (!FParse::Param(FCommandLine::Get(),TEXT("HomeKitTest")) || !FParse::Value(FCommandLine::Get(),TEXT("UserDir="),User)) return;
    static FPryorsHomeKitProbe Probe;
    // The game instance keeps its timer manager through level travel.
    Mode.GetWorldTimerManager().ClearTimer(Probe.Timer);
    Probe=FPryorsHomeKitProbe();
    Probe.Mode=&Mode;
    FParse::Value(FCommandLine::Get(),TEXT("HomeKitShots="),Probe.Shots);
    Probe.Before=FPryorsHomeKitProbe::Profile();
    // A lease test can spend notes. Only a newly seeded test profile may run it.
    int32 Number=0;
    if (FParse::Value(FCommandLine::Get(),TEXT("LeaseTest="),Number))
    {
        const FString SavedUnder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir());
        const FString TestRoot=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output"));
        if (!User.Contains(TEXT("lease-test-")) || !FPaths::IsUnderDirectory(SavedUnder,TestRoot) ||
            !FPaths::IsUnderDirectory(SavedUnder,FPaths::ConvertRelativePathToFull(User)) ||
            FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),User)) return;
        if (Probe.Before!=TEXT("150000,3,0,2") && Probe.Before!=TEXT("119999,3,0,2") && !Probe.Before.StartsWith(TEXT("30000,3,0,2,"))) return;
        if (!Probe.Before.StartsWith(TEXT("30000,"))) Probe.Step=-1;
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("BathroomOnly")))
    {
        Probe.Step=39;
        Probe.BathroomSide=1;
    }
    Mode.GetWorldTimerManager().SetTimer(Probe.Timer,FTimerDelegate::CreateLambda([] { Probe.Next(); }),1.f,true,5.f);
}
#endif
