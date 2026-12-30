#include "PryorsBlock.h"
#include "PryorsArena.h"
#include "PryorsBout.h"
#include "Modes/Hardcore/PryorsHardcoreMode.h"
#include "PryorsHideLocker.h"
#include "PryorsHomeMode.h"
#include "PryorsNeighbourhood.h"
#include "PryorsNeighbourhoodPlan.h"
#include "PryorsMatine.h"
#include "PryorsCombatKits.h"
#include "PryorsWeaponDesigns.h"
#include "UnrealClient.h"
#include "PryorsNametags.h"
#include "PryorsAlpha.h"
#include "PryorsKeys.h"
#include "PryorsCaldera.h"
#include "EngineUtils.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsGameMode.h"
#include "PryorsCharacter.h"
#include "PryorsCar.h"
#include "PryorsCity.h"
#include "PryorsConnection.h"
#include "PryorsContact.h"
#include "PryorsFieldCache.h"
#include "Heists/PryorsRecords.h"
#include "PryorsTestTown.h"
#include "PryorsElectronics.h"
#include "PryorsCedarEstate.h"
#include "PryorsTownLoot.h"
#include "PryorsLegendaryJeweller.h"
#include "PryorsPurpleJeweller.h"
#include "Heists/HouseDraw.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"

namespace PryorsStreet { bool PracticeLooksReady(); }
namespace PryorsHeistAdmin { const TCHAR* PieceName(int32 Model); bool StoresLoot(int32 Model); }

namespace
{
    APryorsCharacter* Visitor(UWorld* World)
    {
        const auto* PC=World->GetFirstPlayerController();
        return PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    }
    FVector Parking(int32 Index)
    {
        return FPryorsBlock::Origin+(Index==2 ? FVector(-2360,303,73) : FVector(Index ? 2300 : -2300,-1150,73));
    }
    void ReturnCar(APryorsCar& Car,int32 Index)
    {
        Car.Park();
        Car.SetActorLocationAndRotation(Parking(Index),FRotator(0,Index==1 ? 180 : 0,0));
        Car.ResetMotion();
    }
}

FVector FPryorsBlock::Spawn(int32 Id) const
{
    if (bLobby) return PryorsMatine::Start().GetLocation()+FVector(0,0,100);
    if (bHome) return PryorsNeighbourhood::Start().GetLocation()+FVector(0,0,100);
    if (Shop.bLab)
    {
        // Staggered rows in the shooting range leave clear lines of fire and keep the roaming circles apart.
        static const FVector2D Posts[]={
            {-1950,2970},{-1950,3530},{-1950,4090},
            {-1000,2690},{-1000,3250},{-1000,3810},{-1000,4370},
            {-50,2970},{-50,3530},{-50,4090},
            {850,3250},{850,3810}
        };
        static_assert(UE_ARRAY_COUNT(Posts)==LabLast-LabFirst+1);
        if (Id>=LabFirst && Id<=LabLast) return Origin+FVector(Posts[Id-LabFirst],100);
        if (Id>=RigFirst && Id<=RigLast) return Origin+RigPost(Id)+FVector(0,0,100);
        return Origin+FVector(-5120,0,100);
    }
    static const FVector Starts[]={
        {-2360,0,100},{-1540,780,100},{2180,390,100},{-1920,1250,100},
        {-1600,-590,100},{1580,-590,100},
        {-1900,-5000,100},{-900,-5000,100},{100,-5000,100}
    };
    return Origin+Starts[FMath::Clamp(Id,0,8)];
}

FTransform FPryorsBlock::Bay(const UWorld& World,int32 Index) const
{
    if (!bHome) return FTransform(Origin+FVector(-2300,-1320+660*Index,73));
    // An approved house has its own places, facing the gate.
    if (const auto* Data=PryorsNeighbourhoodPlan::Home[PryorsNeighbourhood::Chosen()].Data; Data && Index>=0 && Index<int32(Data->Cars.size()))
        return FTransform(FRotator(0,FMath::RadiansToDegrees(Data->Cars[Index].A),0),FVector(Data->Cars[Index].X*100,Data->Cars[Index].Y*100,73));
    // Along the lane behind whoever faces the gate, pointing to the road. The player keeps the middle free.
    const FTransform Lane=PryorsNeighbourhood::Start();
    FVector At=Lane.TransformPosition(FVector(-620-560*(Index/2),Index%2 ? -165 : 165,0));
    FHitResult Hit;
    if (World.LineTraceSingleByObjectType(Hit,At+FVector(0,0,300),At-FVector(0,0,900),FCollisionObjectQueryParams(ECC_WorldStatic))) At=Hit.ImpactPoint;
    return FTransform(FRotator(0,Lane.Rotator().Yaw+180,0),At+FVector(0,0,73));
}

void FPryorsBlock::Begin(APryorsGameMode& GM)
{
    UWorld* World=GM.GetWorld();
    if (bHome) return;
    if (PryorsAlpha::Active(World))
    {
        bReady=true;
        BuildRig(GM);
        ResetRig(GM);
        PryorsStreet::PracticeLooksReady();
        UE_LOG(LogTemp,Display,TEXT("PRYORS_ALPHA room net=%d port=%d"),int32(World->GetNetMode()),World->URL.Port);
        return;
    }
    // The driving lane is next to spawn. Build the distant range over successive
    // frames once the player has control, instead of dressing twelve bots at once.
    if (Shop.bLab)
    {
        GM.GetWorld()->SpawnActor<APryorsHideLocker>(APryorsHideLocker::Place(),FRotator(0,180,0));
        BuildRig(GM);
        PryorsStreet::PracticeLooksReady();
        return;
    }
    if (!World->URL.HasOption(TEXT("VaultPractice"))) BuildBots(GM);
    for (int32 I=0;I<3;++I)
    {
        auto* Car=World->SpawnActor<APryorsCar>(Parking(I),FRotator::ZeroRotator);
        if (!Car) continue;
        Cars[I]=Car;
        Car->bEast=I==1;
        ReturnCar(*Car,I);
    }
    UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOCK bots=%d cars=%d"),GM.GetGameState<APryorsGameState>()->BotCount,
        int32(Cars[0].IsValid())+int32(Cars[1].IsValid())+int32(Cars[2].IsValid()));
}

void FPryorsBlock::BuildBots(APryorsGameMode& GM,bool bOneTarget)
{
    UWorld* World=GM.GetWorld();
    const int32 Last=Shop.bLab ? (bOneTarget ? NextTarget : LabLast) : 8;
    for (int32 I=Shop.bLab ? NextTarget : 1;I<=Last;++I)
    {
        const FTransform T(FRotator::ZeroRotator,Spawn(I));
        auto* Bot=World->SpawnActorDeferred<APryorsCharacter>(APryorsCharacter::StaticClass(),T,nullptr,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Bot) continue;
        auto* PS=World->SpawnActor<APryorsPlayerState>();
        if (!PS) { Bot->Destroy(); continue; }
        PS->SetPlayerId(10000+I);
        PS->SetIsABot(true);
        PS->Profile=Shop.bLab ? PryorsCity::Thief : I==3 ? PryorsCity::Civil : I==2 || I==5 || I>=6 ? PryorsCity::Police : PryorsCity::Thief;
        Bot->BotNumber=I;
        Bot->bBotEast=PS->bEast=PS->Profile==PryorsCity::Police;
        if (Shop.bLab) PryorsNametags::DressBot(*PS);
        Bot->SetPlayerState(PS);
        auto* Movement=Bot->GetCharacterMovement();
        Movement->bRunPhysicsWithNoController=true;
        Movement->MaxWalkSpeed=Shop.bLab ? 230.f+I%4*45.f : I==3 ? 250.f : I==2 ? 430.f : 370.f;
        Movement->SetMovementMode(MOVE_Walking);
        Bot->FinishSpawning(T);
        Agents[I].Pawn=Bot;
        if (Shop.bLab) GM.ResetRunner(Bot,true);
        ++GM.GetGameState<APryorsGameState>()->BotCount;
    }
    if (Shop.bLab)
    {
        NextTarget=Last+1;
        if (NextTarget<=LabLast) return;
        bPracticeBuilt=true;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE bots=%d cars=%d rig=%d"),GM.GetGameState<APryorsGameState>()->BotCount,
            int32(RigCars[0].IsValid())+int32(RigCars[1].IsValid()),int32(RigBots[0].IsValid())+int32(RigBots[1].IsValid()));
    }
}

void FPryorsBlock::EnsurePractice(APryorsGameMode& GM)
{
    if (bPracticeBuilt) return;
    BuildBots(GM);
}

void FPryorsBlock::Announce(UWorld* World,const FString& Line)
{
    Bulletin=Line;
    NoticeUntil=World->GetTimeSeconds()+2.8;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOCK %s"),*Line);
}

void FPryorsBlock::Reset(APryorsGameMode& GM,bool Cycle)
{
    auto* World=GM.GetWorld();
    for (TActorIterator<APryorsCloud> It(World);It;++It) It->Destroy();
    auto* P=Visitor(World);
    auto* PC=P ? Cast<APryorsPlayerController>(P->GetController()) : nullptr;
    auto* PS=P ? P->GetPlayerState<APryorsPlayerState>() : nullptr;
    if (!PC || !PS) return;
    if (auto* Home=GM.GetWorld()->GetAuthGameMode<APryorsHomeMode>()) Home->Raid.Stop(*PC);
    if (P->Ride) P->Dismount(true);
    if (Shop.bLab)
    {
        auto* Movement=P->GetCharacterMovement();
        if (Movement->IsFlying())
        {
            Movement->MaxAcceleration=WalkAcceleration;
            Movement->SetMovementMode(MOVE_Falling);
        }
        Shop.ClearFleet();
        Shop.Reset(*PC,*P);
        GM.ResetRunner(P,true);
        if (bLobby) { PC->EquipLobby(*P); bReady=true; return; }
        PC->ResetTestZoneInventory(*P);
        if (bHome)
        {
            // The visit starts with the plain kit. Restarting from the menu offers the combat kits, as in the TestZone.
            if (bReady && PC->FieldReady()) Shop.OpenKits(*PC);
            if (bReady) Announce(World,TEXT("My Base   /   Free practice"));
            bReady=true;
            return;
        }
        if (World->GetNetMode()==NM_Standalone && World->URL.HasOption(TEXT("Kit")) &&
            !World->URL.GetOption(TEXT("SCTrial="),nullptr) && PC->AdminMode() && PC->FieldReady() &&
            (!FApp::IsUnattended() || FParse::Param(FCommandLine::Get(),TEXT("CombatKitTest")) ||
                FParse::Param(FCommandLine::Get(),TEXT("TestRoomTeams"))))
        {
            Shop.OpenKits(*PC);
        }
        for (auto& Agent:Agents) if (Agent.Pawn.IsValid()) GM.ResetRunner(Agent.Pawn.Get(),true);
        ResetRig(GM);
        Falls=0;
        bReady=true;
        Announce(World,TEXT("TestZone   /   Free practice"));
        return;
    }
    const bool bOperation=GM.IsA<APryorsHardcoreMode>();
    if (bOperation && bReady) return;
    GM.ResetBank();
    PC->ReportUntil=PC->NextReport=PC->NextAction=PC->MessageUntil=0;
    if (Cycle) PS->Profile=(PS->Profile+1)%3;
    PS->bEast=PS->Profile==PryorsCity::Police;
    P->SuspendMatchInput();
    Shop.Reset(*PC,*P);
    P->KOs=0;
    // A private operation already loaded the at-risk backpack. ResetRunner clears it.
    if (!bOperation) GM.ResetRunner(P,true);
    for (int32 I=1;I<=8;++I)
    {
        auto& A=Agents[I];
        if (!A.Pawn.IsValid()) continue;
        A.NextAction=A.NextReport=0;
        A.Pawn->KOs=0;
        GM.ResetRunner(A.Pawn.Get(),true);
    }
    for (int32 I=0;I<3;++I)
        if (Cars[I].IsValid()) ReturnCar(*Cars[I],I);
    PryorsContact::Clear(World);
    Crashes=Falls=Reports=Arrests=Deliveries=Hauls=0;
    bReady=true;
    bPaused=bCollision=false;
    EnterAt=World->GetTimeSeconds();
    TrafficAt=EnterAt+2.5;
    PatrolAt=StepAt=0;
    if (!bOperation) Announce(World,FString::Printf(TEXT("Dock 09   /   %s   /   Free practice"),PryorsCity::Name(PS->Profile)));
    UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOCK reset profile=%d"),int32(PS->Profile));
}

void FPryorsBlock::Traffic(APryorsGameMode& GM,bool Force)
{
    auto* GS=GM.GetGameState<APryorsGameState>();
    auto* Player=Visitor(GM.GetWorld());
    if (!Cars[0].IsValid() || !Cars[1].IsValid() || !Player) return;
    TrafficAt=GM.GetWorld()->GetTimeSeconds()+1;
    for (int32 I=0;I<2;++I)
    {
        auto* C=Cars[I].Get();
        if (C->Seats() || GS->Cargo==C || FVector::Dist2D(Parking(I),Player->GetActorLocation())<325 ||
            (Cars[2].IsValid() && FVector::Dist2D(Parking(I),Cars[2]->GetActorLocation())<500) ||
            (!Force && (FVector::Dist2D(Player->GetActorLocation(),C->GetActorLocation())<420 ||
                        FMath::Abs(C->GetActorLocation().Y-Origin.Y+1150)>350)))
        {
            if (Force) Announce(GM.GetWorld(),TEXT("Clear the cars and the starting area"));
            return;
        }
    }
    for (int32 I=0;I<2;++I)
    {
        auto& Car=*Cars[I].Get();
        ReturnCar(Car,I);
        Car.Speed=2230;
        Car.ReleaseDriver(true);
    }
    TrafficAt=GM.GetWorld()->GetTimeSeconds()+16;
    bCollision=false;
    UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOCK traffic=1"));
}

void FPryorsBlock::ReportCrime(UWorld* World)
{
    ++Reports;
    // Alternate a prompt response with a late patrol so both outcomes can be observed.
    if (!PatrolAt) PatrolAt=World->GetTimeSeconds()+((Arrests+Hauls)%2 ? 20. : 3.2);
    Announce(World,TEXT("Civilian report   /   Dock Bank"));
}

void FPryorsBlock::Reward(APryorsGameMode& GM,uint8 Profile)
{
    if (Profile==PryorsCity::Civil) ++Deliveries;
    else
    {
        PatrolAt=0;
        if (auto* PC=Cast<APryorsPlayerController>(GM.GetWorld()->GetFirstPlayerController()))
            PC->ReportUntil=0;
        if (Profile==PryorsCity::Police) ++Arrests;
        else ++Hauls;
    }
    Announce(GM.GetWorld(),Profile==PryorsCity::Civil ? TEXT("Package delivered") :
        Profile==PryorsCity::Police ? TEXT("Arrest on the block") : TEXT("Ferry extraction"));
    UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOCK arrests=%d deliveries=%d hauls=%d"),Arrests,Deliveries,Hauls);
}

// The fridge is scenery in the heist sites.
static bool OpensInTown(int32 Model) { return Model==4 || PryorsHeistAdmin::StoresLoot(Model); }

void FPryorsBlock::TendTown(APryorsGameMode& GM,const APryorsCharacter& Runner)
{
    const auto Pieces=PryorsTestTown::Pieces();
    // Everything that opens holds something here, so it can be tried at any time. The draw of the heist sites stays there.
    const auto Refill=[&](APryorsFieldCache& Box,int32 Index)
    {
        const int32 Model=Pieces[Index].Model;
        const bool bBare=!OpensInTown(Model) && Pieces[Index].Stock!=PryorsTestTown::EStock::Dispensary;
        if (Pieces[Index].Stock==PryorsTestTown::EStock::Computers) Box.ElectronicsDisplay=PryorsElectronics::Computers;
        if (Pieces[Index].Stock==PryorsTestTown::EStock::Phones) Box.ElectronicsDisplay=PryorsElectronics::Phones;
        if (Box.ElectronicsDisplay) PryorsElectronics::Stock(GM,Box);
        else if (bBare) Box.Stock.Reset();
        else Box.Stock=PryorsTownLoot::Fill(GM,Index,Model);
        Box.SetBare(bBare);
        Box.SetFurnitureState(0);
        Box.Dress();
        if (Pieces[Index].Stock==PryorsTestTown::EStock::CedarEstate)
        {
            UE_LOG(LogTemp,Display,TEXT("CEDAR_ESTATE furniture=%s items=%d first=%d"),*Box.Title,Box.Stock.Num(),
                Box.Stock.Num() ? int32(Box.Stock[0].Kind) : 0);
        }
        else if (Pieces[Index].Stock==PryorsTestTown::EStock::PurpleHouse)
        {
            UE_LOG(LogTemp,Display,TEXT("PURPLE_HOUSE furniture=%s items=%d first=%d"),*Box.Title,Box.Stock.Num(),
                Box.Stock.Num() ? int32(Box.Stock[0].Kind) : 0);
        }
        else if (Pieces[Index].Stock==PryorsTestTown::EStock::HouseY)
        {
            UE_LOG(LogTemp,Display,TEXT("HOUSE_Y furniture=%s items=%d"),*Box.Title,Box.Stock.Num());
        }
        else
        {
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE furniture=%s items=%d"),*Box.Title,Box.Stock.Num());
        }
    };
    if (TownFurniture.Num()<Pieces.Num())
    {
        if (TownFurniture.IsEmpty()) PryorsElectronics::Build(GM);
        const auto& Piece=Pieces[TownFurniture.Num()];
        // The police archive is not loot: it opens for everybody here and never needs a refill.
        if (Piece.Model==PryorsTestTown::Records)
        {
            APryorsRecords::Create(*GM.GetWorld(),FTransform(FRotator(0,Piece.Yaw,0),Origin+Piece.At),nullptr,true);
            TownFurniture.Add(nullptr);
            return;
        }
        auto* Box=APryorsFieldCache::Create(*GM.GetWorld(),APryorsFieldCache::Crate,Origin+Piece.At,
            PryorsHeistAdmin::PieceName(Piece.Model),{},FRotator(0,Piece.Yaw,0));
        if (Box)
        {
            Box->HeistSite=-2-Piece.Model;
            Refill(*Box,TownFurniture.Num());
        }
        TownFurniture.Add(Box);
        if (TownFurniture.Num()==Pieces.Num())
        {
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE town furniture=%d"),Pieces.Num());
            // The fist fight on trial, beside the entrance. It looks for free ground, so the town comes first.
            APryorsBout::Place(*GM.GetWorld(),Origin+FVector(-5120,900,0));
        }
        return;
    }
    const auto Away=[&Runner](const APryorsFieldCache& Box,bool bEstate)
    {
        const auto Near=[&Box,bEstate](const APawn& Pawn)
        {
            // Walking from one wing to another is still the same visit.
            if (bEstate)
            {
                const FVector Local=Pawn.GetActorLocation()-FPryorsBlock::Origin-CedarEstate::Centre;
                if (FMath::Abs(Local.X)<1820 && FMath::Abs(Local.Y)<1070) return true;
            }
            if (PryorsLegendaryJeweller::OnPlot(Box.GetActorLocation()-FPryorsBlock::Origin))
                return PryorsLegendaryJeweller::OnPlot(Pawn.GetActorLocation()-FPryorsBlock::Origin) ||
                    FVector::DistSquared2D(Box.GetActorLocation(),Pawn.GetActorLocation())<=FMath::Square(2000.);
            // Walking from the displays to the vault is still the same visit.
            if (APryorsPurpleJeweller::Inside(Box.GetActorLocation()) &&
                APryorsPurpleJeweller::Inside(Pawn.GetActorLocation(),600.)) return true;
            return FVector::DistSquared2D(Box.GetActorLocation(),Pawn.GetActorLocation())<FMath::Square(600.);
        };
        if (Near(Runner)) return false;
        if (PryorsAlpha::Active(Runner.GetWorld()))
            for (auto It=Runner.GetWorld()->GetPlayerControllerIterator();It;++It)
                if (const auto* PC=It->Get(); PC && PC->GetPawn() && Near(*PC->GetPawn())) return false;
        return true;
    };
    for (int32 I=0;I<Pieces.Num();++I)
        if (auto* Box=TownFurniture[I].Get(); Box && Box->FurnitureState &&
            Pieces[I].Stock!=PryorsTestTown::EStock::Dispensary && Away(*Box,Pieces[I].Stock==PryorsTestTown::EStock::CedarEstate))
            Refill(*Box,I);
}

void FPryorsBlock::Step(APryorsGameMode& GM)
{
    auto* World=GM.GetWorld();
    if (PryorsAlpha::Active(World))
    {
        PryorsAlpha::Step(GM);
        if (auto* Player=Visitor(World)) TendTown(GM,*Player);
        if (!bPracticeBuilt && PryorsStreet::PracticeLooksReady()) BuildBots(GM,true);
        TendRig(*World);
        return;
    }
    if (!bReady) { Reset(GM,false); return; }
    if (bHome)
    {
        auto* Runner=Visitor(World);
        auto* Player=Runner ? Cast<APryorsPlayerController>(Runner->GetController()) : nullptr;
        if (!Player) return;
        Player->TradeTick(Runner);
        Player->FieldTick(*Runner);
        return;
    }
    if (Shop.bLab)
    {
        if (!bPracticeBuilt && !Shop.Open() && PryorsStreet::PracticeLooksReady()) BuildBots(GM,true);
        auto* P=Visitor(World);
        if (P)
        {
            if (P->GetActorLocation().Z < -500) GM.ResetRunner(P);
            TendTown(GM,*P);
        }
        // Every training player owns a separate use timer and inventory.
        for (auto It=World->GetPlayerControllerIterator();It;++It)
        {
            auto* Player=Cast<APryorsPlayerController>(It->Get());
            auto* Runner=Player ? Player->GetPawn<APryorsCharacter>() : nullptr;
            if (!Runner) continue;
            Player->TradeTick(Runner);
            Player->FieldTick(*Runner);
        }
        if (P)
        {
            if (auto* PC=Cast<APryorsPlayerController>(P->GetController()))
            {
#if !UE_BUILD_SHIPPING
                static bool CheckingDraw=false;
                if (CheckingDraw)
                {
                    static int32 Returns=0;
                    if (P->Out())
                    {
                        if (Shop.View!=FPryorsBlockShop::EView::CombatKits)
                        {
                            if (P->Clock()<P->ReturnAt+5.) return;
                        }
                        else if (PC->bChoosingReturn && PC->bShowMouseCursor)
                        {
                            Shop.Row=Returns;
                            Shop.Input(*PC,EKeys::Enter);
                            if (!P->Out() && !PC->bChoosingReturn &&
                                P->DesignIndex()==PryorsCombatKits::Choices[Returns].Primary &&
                                Shop.View==FPryorsBlockShop::EView::CarDraw)
                            {
                                UE_LOG(LogTemp,Display,TEXT("COMBAT_KIT return=%d kit=%d"),Returns,PC->RoomKit);
                                return;
                            }
                        }
                        UE_LOG(LogTemp,Error,TEXT("COMBAT_KIT FAIL return=%d"),Returns);
                        FPlatformMisc::RequestExit(false);
                        return;
                    }
                    if (Shop.Open())
                    {
                        static bool Taken=false;
                        FString Output;
                        if (!Taken && Shop.DrawTime>=Shop.SpinSeconds && FParse::Value(FCommandLine::Get(),TEXT("DrawShot="),Output))
                        {
                            FScreenshotRequest::RequestScreenshot(Output,false,false);
                            Taken=true;
                        }
                        return;
                    }
                    const bool Seated=P->Ride && P->Ride->Driver==P && P->RideSeat==0 &&
                        P->Ride->FleetIndex()==Shop.DrawCars[0] && !PC->bShowMouseCursor;
                    UE_LOG(LogTemp,Display,TEXT("TESTZONE_DRAW seated=%d model=%d"),int32(Seated),P->Ride ? P->Ride->FleetIndex() : -1);
                    if (Seated && Returns<2 && FParse::Param(FCommandLine::Get(),TEXT("TestTeamReturns")))
                    {
                        ++Returns;
                        GM.Eliminate(P);
                        return;
                    }
                    UE_LOG(LogTemp,Display,TEXT("COMBAT_KIT %s"),Seated ? TEXT("PASS") : TEXT("FAIL"));
                    FPlatformMisc::RequestExit(false);
                    return;
                }
                if (Shop.View==FPryorsBlockShop::EView::CombatKits && World->GetTimeSeconds()>3 &&
                    FParse::Param(FCommandLine::Get(),TEXT("CombatKitTest")))
                {
                    namespace Kits=PryorsCombatKits;
                    namespace Grid=PryorsFieldGrid;
                    static bool Captured=false;
                    FString Shot;
                    if (!Captured && FParse::Value(FCommandLine::Get(),TEXT("KitShot="),Shot))
                    {
                        FScreenshotRequest::RequestScreenshot(Shot,false,false);
                        Captured=true;
                        return;
                    }
                    if (World->GetTimeSeconds()<5) return;
                    bool Passed=PC->bShowMouseCursor;
                    Shop.Input(*PC,EKeys::Escape);
                    // Alone there is no team list to go back to.
                    Passed&=Shop.View==FPryorsBlockShop::EView::CombatKits && PC->bShowMouseCursor;
                    TSet<int32> TestedDesigns;
                    for (int32 I=0;I<=Kits::Count;++I)
                    {
                        const int32 Pick=I%Kits::Count;
                        PC->ResetTestZoneInventory(*P);
                        Shop.SetView(*PC,FPryorsBlockShop::EView::CombatKits);
                        Shop.Row=0;
                        for (int32 J=0;J<Pick;++J) Shop.Input(*PC,EKeys::Down);
                        Passed&=Shop.Row==Pick && PC->bShowMouseCursor &&
                            Kits::Hit({0,Kits::Top+Kits::Pitch*Pick+40})==Pick;
                        Shop.Input(*PC,EKeys::Enter);
                        PC->FieldTick(*P);
                        const auto Pair=Kits::Choices[Pick];
                        Passed&=Shop.View==FPryorsBlockShop::EView::CarDraw && !PC->bShowMouseCursor && !PC->ChooseCombatKit(*P,Pick) &&
                            Shop.DrawCars.Num()>0 &&
                            P->DesignIndex()==Pair.Primary && P->SidearmDesign==Pair.Sidearm;
                        for (int32 Model:Shop.DrawCars) Passed&=APryorsCar::IsFourWheeled(Model);
                        if (I<Kits::Count) Shop.SetView(*PC,FPryorsBlockShop::EView::Closed);
                        for (int32 D : {Pair.Primary,Pair.Sidearm})
                        {
                            TestedDesigns.Add(D);
                            Passed&=PC->FieldOwnsDesign(D) && PC->FieldReserve(D)==Kits::Reserve(D);
                        }
                        for (uint8 Kind:Kits::Supplies)
                            Passed&=Grid::Units(PC->SeizablePack(),Kind)==Kits::SupplyCount(Kind);
                        for (const auto Type:Caldera::Active)
                            Passed&=Grid::Units(PC->SeizablePack(),uint8(Grid::UtilityBase+Type))==5;
                        const auto& Pack=PC->SeizablePack();
                        int32 PlateStacks=0;
                        bool bHotbarOrvex=false,bHotbarGrenade=false;
                        TSet<int32> Ids;
                        for (const auto& Item:Pack)
                        {
                            if (Item.Kind==PryorsTrade::Plate)
                            {
                                ++PlateStacks;
                                Passed&=Item.Count==5;
                            }
                            if (Item.Cell==Grid::HotbarCell)
                            {
                                bHotbarOrvex|=Item.Kind==PryorsTrade::Regenerator;
                                bHotbarGrenade|=Item.Kind==uint8(Grid::UtilityBase+Caldera::Shock);
                            }
                            else Passed&=Item.Cell<18;
                            Passed&=!Ids.Contains(Item.Id) && !Grid::IsWeapon(Item.Kind) && Item.Count>0 &&
                                Item.Count<=Grid::StackLimit(Item.Kind) &&
                                (Item.Cell==Grid::HotbarCell || Grid::CanPlace(Pack,Item,Item.Cell,Item.Id,PC->FieldPackCells()));
                            Ids.Add(Item.Id);
                        }
                        Passed&=PlateStacks==4 && bHotbarOrvex && bHotbarGrenade;
                        UE_LOG(LogTemp,Display,TEXT("COMBAT_KIT choice=%d primary=%d sidearm=%d reserves=%d/%d plates=%d stacks=%d cells=%d/%d ok=%d"),
                            Pick,int32(P->DesignIndex()),int32(P->SidearmDesign),PC->FieldReserve(Pair.Primary),PC->FieldReserve(Pair.Sidearm),
                            Grid::Units(Pack,PryorsTrade::Plate),PlateStacks,
                            Grid::Used(Pack),PC->FieldPackCells(),int32(Passed));
                    }
                    for (int32 D=0;D<WeaponDesigns::Count;++D) Passed&=TestedDesigns.Contains(D);
                    if (Passed) { CheckingDraw=true; return; }
                    UE_LOG(LogTemp,Display,TEXT("COMBAT_KIT FAIL"));
                    FPlatformMisc::RequestExit(false);
                }
#endif
            }
        }
        TendRig(*World);
        return;
    }
    if (Shop.Open())
    {
        auto* P=Visitor(World);
        if (!P || !Shop.Available(*P) || (Shop.View==FPryorsBlockShop::EView::Shop && !Shop.Near(*P)))
            if (auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController()))
                Shop.SetView(*PC,FPryorsBlockShop::EView::Closed);
    }
    const double Now=World->GetTimeSeconds();
    if (Now<StepAt) return;
    StepAt=Now+.1;
    for (int32 I=0;I<3;++I)
        if (auto* C=Cars[I].Get(); C && !C->Seats() && FVector::Dist2D(C->GetActorLocation(),Origin)>18000)
            ReturnCar(*C,I);
    if (!bCollision && Cars[0].IsValid() && Cars[1].IsValid() &&
        Cars[0]->Integrity<100 && Cars[1]->Integrity<100 && FVector::Dist2D(Cars[0]->GetActorLocation(),Cars[1]->GetActorLocation())<700)
    {
        ++Crashes;
        bCollision=true;
        UE_LOG(LogTemp,Display,TEXT("PRYORS_BLOCK crash=%d integrity=%d,%d"),Crashes,int32(Cars[0]->Integrity),int32(Cars[1]->Integrity));
    }
    if (!bPaused && Now>=TrafficAt) Traffic(GM,false);
}

void FPryorsBlock::Walk(APryorsCharacter& Bot)
{
    if (!bReady || bPaused || Bot.Out()) return;
    auto* World=Bot.GetWorld();
    auto* GM=World->GetAuthGameMode<APryorsGameMode>();
    auto* GS=World->GetGameState<APryorsGameState>();
    auto* P=Visitor(World);
    auto* PS=P ? P->GetPlayerState<APryorsPlayerState>() : nullptr;
    if (!GM || !PS) return;
    const FVector At=Bot.GetActorLocation();
    const double Now=World->GetTimeSeconds();
    auto& A=Agents[Bot.BotNumber];
    FVector Goal=At;
    auto* Thief=PS->Profile==PryorsCity::Thief ? P : Agents[1].Pawn.Get();
    const auto* Identity=Thief ? Thief->GetPlayerState<APryorsPlayerState>() : nullptr;
    const bool Wanted=Identity && Identity->IsWanted() && Thief->OnFootNow();
    if (Bot.LuredUntil>Now && !Bot.HasCase()) Goal=Bot.LurePoint;
    else if (Bot.BotNumber==1)
    {
        if (Thief!=&Bot) Goal=Origin+FVector(-1950,510,95);
        else if (Bot.HasCase()) Goal=Ferry;
        else
        {
            Goal=!GS->bLocked ? GS->Bag : A.bCard ? Vault : Card;
            if (FVector::Dist2D(At,Goal)<145 && Now>=A.NextAction)
            {
                if (GS->bLocked && A.Cipher)
                {
                    const int32 Divisor=A.Decoded==0 ? 1 : A.Decoded==1 ? 10 : 100;
                    GM->CityAction(&Bot,A.Cipher/Divisor%10);
                }
                else GM->Interact(&Bot,GS->Revision,false);
                A.NextAction=Now+.62;
            }
        }
    }
    else if (Bot.BotNumber==2)
    {
        if (!Wanted) PatrolAt=0;
        if (Wanted && PatrolAt && Now>=PatrolAt && Caldera::CanSee(Bot,Thief->GetActorLocation()))
        {
            Goal=Thief->GetActorLocation();
            if (FVector::Dist(Goal,At)<190 && Now>=A.NextAction)
                GM->CityAction(&Bot,0);
        }
        else Goal=Origin+FVector(2110+290*FMath::Sin((Now-EnterAt)*.85),435,95);
    }
    else
    {
        Goal=A.bParcel ? Depot : Dispatch;
        if (Wanted && Now>=A.NextReport && Now>=A.NextAction && !PatrolAt)
            GM->CityAction(&Bot,4);
        else if (FVector::Dist2D(Goal,At)<140 && Now>=A.NextAction)
            GM->CityAction(&Bot,0);
    }
    // Route around either end of the central wall when following a visitor.
    const FVector Here=At-Origin,There=Goal-Origin;
    if (Here.X*There.X<0 && (FMath::Abs(Here.Y)<535 || FMath::Abs(There.Y)<535 || Here.Y*There.Y<0))
    {
        const double Side=There.Y<0 ? -1. : 1.;
        Goal=Origin+FVector((Here.X<0 ? -1. : 1.)*(Here.Y*Side<530 ? 310. : -310.),Side*620,95);
    }
    const FVector Direction=(Goal-At).GetSafeNormal2D();
    if (FVector::Dist2D(At,Goal)>52)
    {
        Bot.SetActorRotation(FRotator(0,Direction.Rotation().Yaw,0));
        Bot.AddMovementInput(Direction,1,true);
    }
}

// A target bot lent to the player's squad from the admin menu: it follows and revives its mates.
bool FPryorsBlock::SquadFollow(APryorsCharacter& Bot)
{
    auto* World=Bot.GetWorld();
    auto* GM=World->GetAuthGameMode<APryorsGameMode>();
    if (!GM || !Bot.OnFootNow()) return Bot.Downed();
    if (Bot.Patient) return true;
    APryorsCharacter* Lead=nullptr;
    APryorsCharacter* Hurt=nullptr;
    for (TActorIterator<APryorsCharacter> It(World);It;++It)
    {
        if (*It==&Bot || It->Out() || !Bot.SquadMate(**It)) continue;
        if (It->Downed()) { if (!It->Rescuer) Hurt=*It; }
        else if (!It->IsBot()) Lead=*It;
    }
    auto* Goal=Hurt ? Hurt : Lead;
    if (!Goal) return false;
    const FVector Way=Goal->GetActorLocation()-Bot.GetActorLocation();
    const FRotator Facing(0,Way.Rotation().Yaw,0);
    Bot.SetActorRotation(FMath::RInterpConstantTo(Bot.GetActorRotation(),Facing,World->GetDeltaSeconds(),540));
    if (Way.Size2D()<=(Hurt ? 120. : 260.))
    {
        if (Hurt) GM->SquadInteract(&Bot);
        return true;
    }
    Bot.AddMovementInput(Way.GetSafeNormal2D(),1.f,true);
    return true;
}

void FPryorsBlock::Roam(APryorsCharacter& Bot)
{
    // The guards of My Base think for themselves.
    if (bHome || !bReady || bPaused || Bot.Out() || HoldRig(Bot)) return;
    if (Bot.SquadId() && SquadFollow(Bot)) return;
    const double Now=Bot.GetWorld()->GetTimeSeconds();
    auto& A=Agents[Bot.BotNumber];
    // The deadline also covers a blocked path, so a bot never pushes against a parked car for long.
    if (Now>=A.NextAction)
    {
        const double Radius=LabRoam*FMath::Sqrt(FMath::FRand());
        A.Goal=Spawn(Bot.BotNumber)+FRotator(0,FMath::FRandRange(0.,360.),0).Vector()*Radius;
        A.NextAction=Now+FMath::FRandRange(.9,2.2);
    }
    const FVector Way=A.Goal-Bot.GetActorLocation();
    if (Way.SizeSquared2D()<900) return;
    const FRotator Facing(0,Way.Rotation().Yaw,0);
    Bot.SetActorRotation(FMath::RInterpConstantTo(Bot.GetActorRotation(),Facing,Bot.GetWorld()->GetDeltaSeconds(),540));
    // Ease into the goal, otherwise the stopping distance carries the bot out of its circle.
    Bot.AddMovementInput(Way.GetSafeNormal2D(),FMath::Clamp(Way.Size2D()/150.,.25,1.),true);
}

void FPryorsBlock::GoToTargets(APryorsPlayerController& PC)
{
    if (!PC.HasAuthority() || !bReady || !Shop.bLab) return;
    if (bHome) { Announce(PC.GetWorld(),TEXT("Only available in TestZone")); return; }
    auto* P=Cast<APryorsCharacter>(PC.GetPawn());
    const auto Say=[&](const FString& Line)
    {
        if (PryorsAlpha::Active(PC.GetWorld())) PC.CityNotice(Line);
        else Announce(PC.GetWorld(),Line);
    };
    if (!P || !P->OnFootNow())
    {
        Say(TEXT("Exit the car to go to the targets"));
        return;
    }
    P->GetCharacterMovement()->StopMovementImmediately();
    if (!P->TeleportTo(TargetAccess,FRotator::ZeroRotator))
    {
        Say(TEXT("Target access is occupied"));
        return;
    }
    PC.SetControlRotation(FRotator::ZeroRotator);
    PC.ClientSetRotation(FRotator::ZeroRotator,true);
    if (auto* Game=PC.GetWorld()->GetAuthGameMode<APryorsGameMode>()) EnsurePractice(*Game);
    Say(FString::Printf(TEXT("Targets   /   %d bots with vests"),LabLast-LabFirst+1));
}

bool FPryorsBlock::Input(APryorsPlayerController& PC,const FKey& Key)
{
    auto* World=PC.GetWorld();
    if (auto* Operation=World->GetAuthGameMode<APryorsHardcoreMode>())
    {
        if (!PryorsKeys::Is(EPryorsAction::Leave,Key)) return false;
        if (auto* Player=Visitor(World)) Operation->Eliminate(Player);
        return true;
    }
    if (PryorsArena::Active(World))
    {
        if (!PryorsKeys::Is(EPryorsAction::Leave,Key)) return false;
        UGameplayStatics::OpenLevel(&PC,TEXT("/Game/Pryors/Maps/Menu"),true);
        return true;
    }
    if (PryorsAlpha::Active(World))
    {
        // The server scopes practice actions to the requesting tester.
        if (PryorsKeys::Is(EPryorsAction::Leave,Key))
        {
            UGameplayStatics::OpenLevel(&PC,TEXT("/Game/Pryors/Maps/Menu"),true,TEXT("Alpha"));
            return true;
        }
        if (Shop.Input(PC,Key)) return true;
        if (!PC.AdminMode()) return false;
        if (!PryorsKeys::Is(EPryorsAction::Flight,Key)) return false;
        auto* P=Cast<APryorsCharacter>(PC.GetPawn());
        if (P && !P->Ride && !P->Out())
            Announce(World,PC.ToggleAdminFlight(*P) ? TEXT("Noclip · Point the camera and move forward") : TEXT("Noclip off"));
        return true;
    }
    auto* GM=World->GetAuthGameMode<APryorsGameMode>();
    if (!GM || !bReady) return false;
    if (Shop.Input(PC,Key)) return true;
    if (PC.AdminMode() && PryorsKeys::Is(EPryorsAction::Flight,Key))
    {
        auto* P=Visitor(World);
        if (!P || P->Ride || P->Out()) return true;
        Announce(World,PC.ToggleAdminFlight(*P) ? TEXT("Noclip · Point the camera and move forward") : TEXT("Noclip off"));
    }
    else if (PryorsKeys::Is(EPryorsAction::Leave,Key))
        UGameplayStatics::OpenLevel(&PC,TEXT("/Game/Pryors/Maps/Menu"));
    else return false;
    return true;
}
