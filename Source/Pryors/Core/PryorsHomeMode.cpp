#include "PryorsHomeMode.h"
#include "PryorsBlock.h"
#include "PryorsHomeGuards.h"
#include "PryorsLoading.h"
#include "PryorsOnline.h"
#include "Plantation/PryorsPlantationStore.h"
#include "Misc/FileHelper.h"
#include "HAL/PlatformProcess.h"
#include "PryorsPlayerState.h"
#include "PryorsGameState.h"
#include "PryorsCharacter.h"
#include "PryorsHUD.h"
#include "PryorsConnection.h"
#include "PryorsAdminMenu.h"
#include "PryorsNeighbourhood.h"
#include "PryorsHomeKitchen.h"
#include "PryorsHomeSecrets.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/Controller.h"
#include "UnrealClient.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

APryorsHomeMode::APryorsHomeMode() {}

bool APryorsHomeMode::Fell(APryorsCharacter& Body)
{
    auto* Home=Body.GetWorld()->GetAuthGameMode<APryorsHomeMode>();
    if (Home)
    {
        if (auto* PC=Cast<APryorsPlayerController>(Body.GetController())) PC->ExpireAdminWeapons(Body);
        Home->Raid.Fell(Body);
    }
    return Home!=nullptr;
}

bool APryorsHomeMode::Raiding(const UWorld* World)
{
    const auto* Home=World ? World->GetAuthGameMode<APryorsHomeMode>() : nullptr;
    return Home && Home->Raid.IsOn();
}

bool APryorsHomeMode::Practice(const UWorld* World)
{
    return World && (World->GetMapName().EndsWith(TEXT("TestZone")) || World->GetAuthGameMode<APryorsHomeMode>());
}

double APryorsHomeMode::LowestRoad(const UWorld* World)
{
    // Pipas uses the hit on its local ground for driving, rollovers and stepping out.
    if (const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr; State && State->bLobby)
        return -WORLD_MAX;
    return World && World->GetAuthGameMode<APryorsHomeMode>() ? PryorsNeighbourhood::Lowest()-300 : -1;
}

void APryorsHomeMode::Fall(APryorsCharacter* Victim) { if (Victim) Fell(*Victim); }
void APryorsHomeMode::Eliminate(APryorsCharacter* Victim,bool) { if (Victim) Fell(*Victim); }

void APryorsHomeMode::ResetRunner(APryorsCharacter* Player,bool bNewLife)
{
    // The street and the plantation lie below the height that brings a player back in the other maps. Tick looks after real falls.
    if (!Player || Player->IsBot() || (!bNewLife && (Raid.IsOn() || Player->GetActorLocation().Z<-180))) return;
    Super::ResetRunner(Player,bNewLife);
    const FRotator Facing=PryorsNeighbourhood::Start().Rotator();
    Player->SetActorRotation(Facing);
    if (auto* PC=Player->GetController()) PC->SetControlRotation(Facing);
}

void APryorsHomeMode::Travel(UObject* Context)
{
    PryorsLoading::Going(PryorsLoading::EPlace::Home);
    // Reuse the empty, lit level with a playable controller instead of the gallery.
    UGameplayStatics::OpenLevel(Context,TEXT("/Game/Pryors/Maps/Menu"),true,TEXT("game=/Script/Pryors.PryorsHomeMode"));
}

void APryorsHomeMode::InitGameState()
{
    Super::InitGameState();
    auto* GS=GetGameState<APryorsGameState>();
    GS->Block=MakeShared<FPryorsBlock>();
    GS->Block->bHome=GS->Block->Shop.bLab=true;
    // There is no case to carry here.
    GS->Bag=FVector(0,0,-1e6);
#if !UE_BUILD_SHIPPING
    FString PlantationPath, PlantationPhase;
    if (FParse::Param(FCommandLine::Get(),TEXT("PlantationCapture")) &&
        FParse::Param(FCommandLine::Get(),TEXT("PlantationFull")) &&
        FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),PlantationPath) && !PlantationPath.IsEmpty())
    {
        using namespace PryorsPlantation;
        auto& Account=LocalWallet();
        auto& Plantation=GetStore(Account);
        const auto Now=FDateTime::UtcNow().ToUnixTimestamp();
        Report Summary{};
        Receipt Supplies{"10000000-0000-4000-8000-000000000003",{}};
        Supplies.Items.Cuttings=11;
        Supplies.Items.Cards[0]=1;
        bool Ok=Plantation.Open(Now,Summary) && Plantation.Receive(Supplies);
        for (int I : {0,0,1,2,3,4,5}) Ok=Ok && Plantation.Execute(Now,{Action::Upgrade,I},Account);
        for (int I=0;I<12;++I) Ok=Ok && Plantation.Execute(Now,{Action::Plant,I},Account);
        Ok=Ok && Plantation.Execute(Now,{Action::Learn,0},Account);
        for (int I=0;I<3;++I) Ok=Ok && Plantation.Execute(Now,{Action::Craft,0},Account);
        Ok=Ok && Plantation.Open(Now+363*60,Summary) && Plantation.Open(Now,Summary);
        UE_LOG(LogTemp,Display,TEXT("PLANTATION_FULL ok=%d bags=%d parts=%d"),int32(Ok),Plantation.View().Bags,Plantation.View().Locker[0]);
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("PlantationTest")) &&
        FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),PlantationPath) && !PlantationPath.IsEmpty() &&
        FParse::Value(FCommandLine::Get(),TEXT("PlantationPhase="),PlantationPhase))
    {
        const bool Ok=[&]() -> bool
        {
            using namespace PryorsPlantation;
            if (PlantationPhase==TEXT("before") || PlantationPhase==TEXT("after") ||
                PlantationPhase==TEXT("recover") || PlantationPhase==TEXT("verify"))
            {
                struct FProbeWallet final : Wallet
                {
                    FString File,Phase;
                    bool Read(int& Amount) override
                    {
                        FString Value;
                        if (!FFileHelper::LoadFileToString(Value,*File)) return false;
                        Amount=FCString::Atoi(*Value);
                        return true;
                    }
                    bool Write(int Amount)
                    {
                        return FFileHelper::SaveStringToFile(FString::FromInt(Amount),*File,
                            FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
                    }
                    bool Debit(int Before,int After) override
                    {
                        if (Before!=10000 || After!=5000 || (Phase==TEXT("after") && !Write(After))) return false;
                        UE_LOG(LogTemp,Display,TEXT("PLANTATION_PAUSED %s"),*Phase);
                        FPlatformProcess::Sleep(30.f);
                        return Phase==TEXT("after");
                    }
                };
                static FProbeWallet ProbeWallet;
                ProbeWallet.File=PlantationPath+TEXT(".balance");
                ProbeWallet.Phase=PlantationPhase;
                const bool Buying=PlantationPhase==TEXT("before") || PlantationPhase==TEXT("after");
                if (Buying && !ProbeWallet.Write(10000)) return false;
                auto& TestStore=GetStore(ProbeWallet);
                Report Changes{};
                if (!TestStore.Open(1800000000,Changes)) return false;
                if (!Buying) return true;
                TestStore.Execute(1800000000,{Action::Upgrade,0},ProbeWallet);
                return false;
            }
            auto& Account=LocalWallet();
            auto& Plantation=GetStore(Account);
            Report R{};
            constexpr Time StartUtc=1800000000;
            if (PlantationPhase==TEXT("pairbag"))
            {
                const Time Stamp=FDateTime::UtcNow().ToUnixTimestamp();
                Receipt Supply{"10000000-0000-4000-8000-000000000009",{}};
                Supply.Items.Bags=1;
                return Plantation.Open(Stamp,R) && Plantation.Receive(Supply) &&
                    Plantation.Execute(Stamp,{Action::Pack,0},Account) && Plantation.View().Cargo.Bags==1;
            }

            const bool Seed=PlantationPhase==TEXT("seed");
            const Time T=Seed ? StartUtc : StartUtc+36000;
            if (!Plantation.Open(T,R)) return false;
            if (Seed)
                return Plantation.View().Depot.Cuttings==1 && Plantation.Execute(T,{Action::Plant,0},Account)
                    && Plantation.View().Depot.Cuttings==0 && Plantation.View().Pots[0].Ready==T+3600;
            const State& S=Plantation.View();
            if (S.Bags!=8 || S.Leaves!=8 || S.Pots[0].Harvests!=8) return false;
            Receipt First{"10000000-0000-4000-8000-000000000001",{}};
            First.Items.Cuttings=1;
            if (PlantationPhase==TEXT("resume"))
            {
                if (S.Depot.Cuttings || !Plantation.Receive(First)) return false;
                Receipt Next{"10000000-0000-4000-8000-000000000002",{}};
                Next.Items.Plans[0]=1;
                if (!Plantation.Receive(Next)) return false;
            }
            else if (S.Depot.Cuttings!=1) return false;
            if (!Plantation.Receive(First) || Plantation.View().Depot.Cuttings!=1) return false;
            if (PlantationPhase==TEXT("restore")) return Plantation.View().Depot.Plans[0]==1;
            if (PlantationPhase==TEXT("replay"))
            {
                if (!Plantation.Execute(T,{Action::CollectBag},Account) ||
                    !Plantation.Execute(T,{Action::Pack,0},Account)) return false;
                Receipt Trip{};
                if (!Plantation.Depart(Trip) || Trip.Items.Bags!=1 || !Plantation.Resolve(Trip.Id,false)) return false;
                Plantation.Resolve(Trip.Id,false);
                return Plantation.View().Depot.Bags==1 && !Plantation.View().Cargo.Bags;
            }
            return PlantationPhase==TEXT("resume");
        }();
        UE_LOG(LogTemp,Display,TEXT("%s %s"),Ok ? TEXT("PLANTATION_PASS") : TEXT("PLANTATION_FAIL"),*PlantationPhase);
        FPlatformMisc::RequestExit(false);
        return;
    }
#endif

    PryorsNeighbourhood::Build(*GetWorld());
}

void APryorsHomeMode::RestartPlayer(AController* Player)
{
    // The map has no start of its own for the street: every visit begins on the lane, at the own gate.
    if (!Player || Player->IsPendingKillPending()) return;
    FTransform Feet=PryorsNeighbourhood::Start();
    Feet.AddToTranslation(FVector(0,0,100));
    RestartPlayerAtTransform(Player,Feet);
}

void APryorsHomeMode::TickBills(APryorsPlayerController& PC)
{
    if (PryorsOnline::On() || GetNetMode()!=NM_Standalone) return;
    const double Now=GetWorld()->GetTimeSeconds();
    if (!bWalletRead && Now>=NextPay)
    {
        bWalletRead=HomeAccount.Load();
        NextPay=Now+(bWalletRead ? 0 : 60);
    }
    if (!bWalletRead) return;
    // The computer shows the same money, so nothing is paid behind an open page.
    const int32 Due=PryorsHomeGuards::Next(HomeAccount),Hour=PryorsHomeGuards::Clock();
    if (Due && Due<=Hour && Now>=NextPay && !PlantationFloor.Modal())
    {
        NextPay=Now+60;
        PryorsCity::FBase Paid;
        if (Paid.Load())
        {
            const auto Pay=PryorsHomeGuards::Settle(Paid,Hour);
            if (PryorsPlantation::WithVaultWrite([&] { return Paid.Save(); }))
            {
                HomeAccount=Paid;
                const TCHAR* Told=Pay.Left ? TEXT("Guards / Not enough money at home. Unpaid guards left.") :
                    Pay.Paid ? TEXT("Guards / The week was paid with the money at home.") : nullptr;
                if (Told) PC.CityNotice(Told);
            }
        }
    }
    // Nobody walks up here while the player is below, or while another plot is raided.
    const APawn* Pawn=PC.GetPawn();
    const auto& Base=HomeAccount;
    const int32 Kind=PryorsNeighbourhood::Chosen();
    const uint32 Posts=PryorsHomeGuards::Mask(Base);
    if (!Posts || !Pawn || Kind!=Base.HouseTier() || Raid.IsOn() || PlantationFloor.Contains(Pawn->GetActorLocation()))
    {
        if (!Guards.List.IsEmpty()) Guards.Clear();
        return;
    }
    if (Guards.List.IsEmpty()) Guards.Begin(Kind,FTransform::Identity,true);
    Guards.Patrol(*GetWorld(),Posts,Now,PlantationFloor.HouseDoors().Open());
}

void APryorsHomeMode::Tick(float Dt)
{
    Super::Tick(Dt);
    if (bFurnishingsReady)
    {
        PryorsHomeKitchen::Tick(Dt);
        PryorsHomeSecrets::Tick(Dt);
    }
    if (auto* PC=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController()))
    {
        if (!Raid.Modal()) PlantationFloor.Tick(*PC,Dt);
        Raid.Tick(*PC,Dt,PlantationFloor.Modal() || PC->SettingsOpen() || PC->FieldOpen() || PC->Trading() || (PC->Admin && PC->Admin->bOpen));
        TickBills(*PC);
        if (const APawn* Body=PC->GetPawn())
        {
            const FVector Ears=Body->GetActorLocation();
            Audio.Tick(*GetWorld(),Ears,PlantationFloor.Under() || PlantationFloor.Contains(Ears),Dt);
            if (!PlantationFloor.Contains(Ears)) PryorsNeighbourhood::TickGrass(*GetWorld(),Ears);
        }
    }
    auto* Player=UGameplayStatics::GetPlayerCharacter(this,0);
    if (Player && Player->GetActorLocation().Z < PryorsNeighbourhood::Lowest()-350 && !PlantationFloor.Contains(Player->GetActorLocation()))
    {
        Player->GetCharacterMovement()->StopMovementImmediately();
        const FTransform Start=PryorsNeighbourhood::Start();
        Player->TeleportTo(Start.GetLocation()+FVector(0,0,130),Start.Rotator());
    }
}

bool APryorsHomeMode::UseFurnishings()
{
    if (!bFurnishingsReady || Raid.IsOn() || Raid.Modal() || PlantationFloor.Modal() ||
        PlantationFloor.HasFocus() || PlantationFloor.Under() || PlantationFloor.Riding()) return false;
    return PryorsHomeSecrets::Use() || PryorsHomeKitchen::Use();
}

void APryorsHomeMode::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if (bFurnishingsReady)
    {
        bFurnishingsReady=false;
        PryorsHomeSecrets::End();
        PryorsHomeKitchen::End();
    }
    Super::EndPlay(EndPlayReason);
}

void APryorsHomeMode::BeginPlay()
{
    Super::BeginPlay();
    UE_LOG(LogTemp,Display,TEXT("PRYORS_HOME ready"));
#if WITH_EDITOR
    if (FParse::Param(FCommandLine::Get(),TEXT("KoukiBenchTest")))
    {
        extern void RunPryorsKoukiBenchTest(APryorsHomeMode&);
        RunPryorsKoukiBenchTest(*this);
        return;
    }
#endif
    PryorsNeighbourhood::FurnishStreet(*GetWorld());
    bFurnishingsReady=true;
#if !UE_BUILD_SHIPPING
    extern void RunPryorsHomeKitProbe(APryorsHomeMode&);
    RunPryorsHomeKitProbe(*this);
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsKeyRackTest")))
    {
        extern void RunPryorsKeyRackProbe(APryorsHomeMode&);
        RunPryorsKeyRackProbe(*this);
        return;
    }
    FString CaptureProbe;
    if (FParse::Param(FCommandLine::Get(),TEXT("PlantationCapture")) &&
        FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),CaptureProbe) && !CaptureProbe.IsEmpty())
    {
        FTimerHandle CaptureTimer;
        GetWorldTimerManager().SetTimer(CaptureTimer,FTimerDelegate::CreateWeakLambda(this,[this,CaptureProbe]()
        {
            auto* Player=UGameplayStatics::GetPlayerCharacter(this,0);
            if (!Player) return;
            Player->TeleportTo(PryorsPlantation::FStations::Hatch()+FVector(0,0,112),FRotator(0,90,0));
            FTimerHandle EnterTimer;
            GetWorldTimerManager().SetTimer(EnterTimer,FTimerDelegate::CreateWeakLambda(this,[this]()
            {
                PlantationFloor.Use();
            }),1.f,false);
            FTimerHandle PhotoTimer;
            GetWorldTimerManager().SetTimer(PhotoTimer,FTimerDelegate::CreateWeakLambda(this,[this,CaptureProbe]()
            {
                const auto* Pawn=UGameplayStatics::GetPlayerCharacter(this,0);
                const bool Inside=Pawn && PlantationFloor.Contains(Pawn->GetActorLocation());
                UE_LOG(LogTemp,Display,TEXT("PLANTATION_CAPTURE inside=%d"),int32(Inside));
                FScreenshotRequest::RequestScreenshot(CaptureProbe+TEXT(".png"),false,false);
            }),12.f,false);
        }),3.f,false);
        return;
    }
    if (!FParse::Param(FCommandLine::Get(),TEXT("GalleryTest"))) return;
    FTimerHandle Timer;
    GetWorldTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(this,[this]()
    {
        auto* PC=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController());
        auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        bool Ok=Player && Player->GetCharacterMovement()->IsMovingOnGround() && PC->AdminMode() && PC->Admin;
        auto Press=[&](FKey Key)
        {
            for (bool Down : {true,false})
                PC->InputKey(FInputKeyEventArgs(GetWorld()->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                    Key,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
        };
        if (Ok)
        {
            Press(EKeys::K);
            Ok=PC->Admin->bOpen;
            Press(EKeys::Escape);
            Press(PryorsKeys::Get(EPryorsAction::Flight));
            Ok=Ok && Player->GetCharacterMovement()->IsFlying();
            Press(PryorsKeys::Get(EPryorsAction::Flight));
            Ok=Ok && !Player->GetCharacterMovement()->IsFlying();
        }
        UE_LOG(LogTemp,Display,TEXT("PRYORS_HOME %s"),Ok ? TEXT("PASS") : TEXT("FAIL"));
        if (!Ok) { FPlatformMisc::RequestExit(false); return; }
        FString Dir;
        if (FParse::Value(FCommandLine::Get(),TEXT("GalleryShots="),Dir))
            FScreenshotRequest::RequestScreenshot(Dir/TEXT("base.png"),true,false);
        Press(EKeys::Escape);
    }),2.f,false);
#endif
}
