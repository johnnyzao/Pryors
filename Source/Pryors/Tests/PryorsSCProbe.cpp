#include "PryorsPremiumStore.h"
#if !UE_BUILD_SHIPPING
#include "PryorsAdminMenu.h"
#include "PryorsConnection.h"
#include "PryorsGallery.h"
#include "PryorsMenu.h"
#include "PryorsHomeMode.h"
#include "PryorsHomeStore.h"
#include "PryorsRiver.h"
#include "PryorsCar.h"
#include "PryorsInventoryTypes.h"
#include "PryorsHomePanel.h"
#include "PryorsHouseRules.h"
#include "PryorsProfile.h"
#include "PryorsHomeGuards.h"
#include "PryorsEvolution.h"
#include "PryorsNeighbourhood.h"
#include "PryorsKeys.h"
#include "PryorsCharacter.h"
#include "Plantation/PryorsPlantationStore.h"
#include "PryorsOnline.h"
#include "PryorsMaps.h"
#include "GameFramework/Pawn.h"
#include "../Commerce/PryorsLocalCommerce.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "UObject/UObjectIterator.h"

struct FPryorsSCProbe
{
    static void Check(bool Ok,const TCHAR* Stage)
    {
        if (!Ok)
        {
            UE_LOG(LogTemp,Error,TEXT("SC_PROBE FAIL %s"),Stage);
            FPlatformMisc::RequestExit(false);
        }
    }

    static void Run(APlayerController& PC)
    {
        FString Path;
        if (!FParse::Param(FCommandLine::Get(),TEXT("TideProbe")) ||
            !FParse::Value(FCommandLine::Get(),TEXT("SCProfile="),Path) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(Path),FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        const FString Dir=FPaths::GetPath(Path);
        if (!FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),FPaths::ConvertRelativePathToFull(Dir))) return;
        FTimerHandle Timer;
        PC.GetWorldTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(&PC,[&PC,Dir,Step=0]() mutable
        {
            auto& Wallet=PryorsSC::Get();
            auto Shot=[&Dir](const FString& Name) { FScreenshotRequest::RequestScreenshot(Dir/(Name+TEXT(".png")),true,false); };
            auto Key=[&PC](FKey Press)
            {
                for (bool Down:{true,false})
                    PC.InputKey(FInputKeyEventArgs(PC.GetWorld()->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        Press,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            };
            ++Step;
            static bool Returned=false;
            const bool Carry=FParse::Param(FCommandLine::Get(),TEXT("CarriedNotesProbe"));
            if (Carry && Returned)
            {
                PryorsCity::FBase Saved;
                Check(Saved.Load() && Saved.PackNotes==125000 && Saved.AvailableNotes()+Saved.Safe==156000 &&
                    PryorsHouseRules::Rent(Saved,1) && Saved.Save() && Saved.Load() &&
                    Saved.PackNotes==5000 && Saved.Credits==31000,TEXT("bridge rent and reopen"));
                UE_LOG(LogTemp,Display,TEXT("SC_PROBE DONE bridge 125000 rent 120000 remaining 5000 home 31000"));
                FPlatformMisc::RequestExit(false);
                return;
            }
            if (auto* Menu=Cast<APryorsGallery>(&PC))
            {
                if (PC.GetWorld()->URL.GetOption(TEXT("SCBack="),nullptr))
                {
                    Check(Menu->Store.bOpen && Menu->Store.Finish==1 && !Wallet.Owns(1) && Wallet.Balance()==PryorsSC::MaxBalance-1200,TEXT("trial return"));
                    UE_LOG(LogTemp,Display,TEXT("SC_PROBE DONE balance=%d"),Wallet.Balance());
                    FPlatformMisc::RequestExit(false);
                    return;
                }
                if (Step==1) Shot(TEXT("menu"));
                if (Step==2)
                {
                    Menu->OpenStore(0,true);
                    Check(Menu->Store.bOpen,TEXT("menu entry"));
                }
                if (Step==3) { Shot(TEXT("case")); return; }
                if (Step==4)
                {
                    Menu->Store=PryorsStoreCase::FCase();
                    PryorsPremiumStore::Open(*Menu);
                    return;
                }
                if (Step<5) return;
                UPryorsPremiumStore* UI=nullptr;
                for (TObjectIterator<UPryorsPremiumStore> It;It;++It)
                    if (It->GetOwningPlayer()==Menu && It->IsInViewport()) UI=*It;
                if (!UI) { Check(false,TEXT("widget")); return; }
                using A=UPryorsPremiumStore::EAction;
                using D=UPryorsPremiumStore::EDialog;
                switch (Step)
                {
                case 5: Shot(TEXT("store")); break;
                case 6: Check(Wallet.Balance()==PryorsSC::MaxBalance,TEXT("opening balance")); UI->Activate(A::Buy,0); Check(UI->Dialog==D::Confirm,TEXT("buy")); break;
                case 7: Shot(TEXT("confirm")); break;
                case 10: UI->Submit(); Check(Wallet.Balance()==PryorsSC::MaxBalance-1200 && Wallet.Owns(0),TEXT("purchase")); break;
                case 11: Shot(TEXT("receipt")); break;
                case 12: UI->Activate(A::Equip); Check(Wallet.Equipped(0),TEXT("equip")); UI->Activate(A::Inspect); break;
                case 14: Check(UI->Inspection!=nullptr,TEXT("3D")); Shot(TEXT("inspect")); break;
                case 15: UI->Back(); UI->Activate(A::Page,3); break;
                case 16: Shot(TEXT("collection")); break;
                case 17: UI->Back(); APryorsHomeMode::Travel(Menu); break;
                }
                return;
            }
            if (PC.GetWorld()->URL.GetOption(TEXT("SCTrial="),nullptr))
            {
                if (Step==4)
                {
                    auto* Practice=Cast<APryorsPlayerController>(&PC);
                    Check(Practice && Practice->FieldReady(),TEXT("TestZone backpack"));
                    Shot(TEXT("trial"));
                }
                if (Step==5) Key(EKeys::Escape);
                return;
            }
            auto* Home=Cast<APryorsPlayerController>(&PC);
            if (!Home || !Home->Admin) { Check(false,TEXT("base")); return; }
            auto& Admin=*Home->Admin;
            if (FParse::Param(FCommandLine::Get(),TEXT("CarriedNotesProbe")))
            {
                if (!Home->FieldReady()) return;
                if (PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>())
                {
                    auto& Old=PryorsProfile::Local();
                    Old.Credits=33000;
                    PryorsCity::FBase Saved;
                    Check(PryorsProfile::Save() && Saved.Load() && Saved.Credits==33000,TEXT("legacy imported"));
                    auto Stale=Saved;
                    Check(Home->GiveBanknotes(25000)==25000 && !Stale.Save(),TEXT("stale writer refused"));
                    Check(Saved.Load() && Saved.Credits==33000 && Saved.PackNotes==25000 && Saved.PayNotes(27000) &&
                        Saved.Save() && Saved.Load() && Saved.AvailableNotes()==31000,TEXT("legacy only once"));
                    using namespace PryorsFieldGrid;
                    FPryorsFieldItem OldCash;
                    OldCash.Kind=Cash;
                    OldCash.Count=25000;
                    Check(PryorsHomeStore::StoreCargo(Saved,OldCash) && Saved.Save() && Saved.Load() &&
                        Saved.Load() && Saved.PackNotes==25000 && !Units(Saved.Rooms[Saved.Backpack],Cash),TEXT("old bridge cargo once"));
                    Check(Home->GiveBanknotes(100000)==100000 && Saved.Load() && Saved.PackNotes==125000,TEXT("ready for city"));
                    auto* Mode=PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>();
                    auto* Body=CastChecked<APryorsCharacter>(Home->GetPawn());
                    auto* Car=PC.GetWorld()->SpawnActor<APryorsCar>();
                    Car->SetOwner(Home);
                    for (bool Raid : {false,true})
                    {
                        if (Raid) Mode->Raid.Start(*Home,0);
                        Body->Ride=Car;
                        Car->Driver=Body;
                        Home->FieldAuthorityMode=uint8(PryorsInventory::EMode::Vehicle);
                        Home->FieldTarget=Car;
                        const auto* Stack=Home->FieldPack.FindByPredicate([](const auto& Item){return Item.Kind==Cash;});
                        const int32 Id=Stack ? Stack->Id : 0;
                        const uint8 To=uint8(PryorsInventory::EZone::External);
                        Check(Id && Home->CanAccessFieldTarget(*Body) &&
                            !Home->MoveFieldItem(Home->FieldAuthorityRequest,Id,To,0) &&
                            !Home->SplitFieldItem(Home->FieldAuthorityRequest,Id,To,0,5000),TEXT("home boot protected"));
                        if (Raid) Check(Home->GiveBanknotes(10000)<0,TEXT("no practice raid grant"));
                        Body->Ride=nullptr;
                        Car->Driver=nullptr;
                        if (Raid) Mode->Raid.Stop(*Home);
                        Check(Home->PocketCash()==125000 && !Units(Car->FieldStock,Cash) && Saved.Load() &&
                            Saved.AvailableNotes()+Saved.Safe==156000,TEXT("raid and boot conservation"));
                    }
                    UGameplayStatics::OpenLevel(&PC,FName(TEXT("/Game/Pryors/Maps/PortoGaia")),true,TEXT("Admin?Profile=0"));
                    return;
                }
                if (!Home->bHasBase) return;
                using namespace PryorsFieldGrid;
                Check(Home->Purse()==125000 && Home->CleanNotes==125000 && Home->Wallet.Credits==31000 &&
                    Home->Wallet.PackNotes==0 && Home->LastSavedBase==Home->Wallet.Encode(),TEXT("carried once to city"));
                auto* Body=CastChecked<APryorsCharacter>(Home->GetPawn());
                auto* Car=PC.GetWorld()->SpawnActor<APryorsCar>();
                const auto& Gate=PryorsRiver::Gates[0];
                Car->SetActorLocation(Gate.Point()-Gate.Inward()*100.,false,nullptr,ETeleportType::TeleportPhysics);
                Car->Driver=Body;
                Body->Ride=Car;
                Car->SetOwner(Home);
                Home->FieldAuthorityMode=uint8(PryorsInventory::EMode::Vehicle);
                Home->FieldTarget=Car;
                const auto* Stack=Home->FieldPack.FindByPredicate([](const auto& Item){return Item.Kind==Cash;});
                Check(Stack && Home->MoveFieldItem(Home->FieldAuthorityRequest,Stack->Id,uint8(PryorsInventory::EZone::External),0) &&
                    Units(Car->FieldStock,Cash)==25000 && Home->Purse()==100000,TEXT("city boot works"));
                Home->RiverVehicle=Car;
                Home->RiverPrevious=Gate.Point()+Gate.Inward()*100.;
                Home->RiverTime=PC.GetWorld()->GetTimeSeconds();
                Returned=true;
                Check(Home->LeavePorto(*Body) && !Units(Car->FieldStock,Cash) && !Home->PocketCash() &&
                    Home->Wallet.AvailableNotes()+Home->Wallet.Safe==156000,TEXT("bridge conservation"));
                return;
            }
            if (FParse::Param(FCommandLine::Get(),TEXT("AdminCityMoneyProbe")))
            {
                if (!Home->bHasBase || !Home->FieldReady() || !Home->GetPawn()) { Step=0; return; }
                auto* Body=CastChecked<APryorsCharacter>(Home->GetPawn());
                if (Step==1)
                {
                    Check(Home->UsesNotes() && Home->Wallet.Credits==500000 && !Home->Purse(),TEXT("city carry only"));
                    Body->SetActorLocation(PryorsMaps::Market(PC.GetWorld(),Body->GetActorLocation()),false,nullptr,ETeleportType::TeleportPhysics);
                    Home->ServerTrade(PryorsTrade::Duffel2,false,false);
                    Check(!Home->Wallet.Pack && Home->Wallet.Credits==500000,TEXT("home money refused"));
                    Check(Home->GrantFieldCash(5000),TEXT("carry 5000"));
                    Home->TradeMenu(true,false);
                    return;
                }
                if (Step==2) { Shot(TEXT("market")); return; }
                Home->TradeMenu(false,false);
                Home->ServerTrade(PryorsTrade::Duffel2,false,false);
                Check(!Home->Purse() && Home->Wallet.Pack==PryorsTrade::Duffel2 && Home->Wallet.Credits==500000 &&
                    !Home->bVaultRejected && Home->LastSavedBase==Home->Wallet.Encode(),TEXT("city market debit"));
                Check(Home->GiveBanknotes(25000)==25000,TEXT("death stake"));
                Home->ClearFieldLoot(Body,true,true);
                Check(!Home->PocketCash() && Home->Wallet.Credits==500000 && !Home->bVaultRejected,TEXT("death loses backpack"));
                UE_LOG(LogTemp,Display,TEXT("SC_PROBE DONE city=%d home=%d"),Home->Purse(),Home->Wallet.Credits);
                FPlatformMisc::RequestExit(false);
                return;
            }
            if (FParse::Param(FCommandLine::Get(),TEXT("AdminMoneyProbe")))
            {
                static int32 Phase=0;
                auto* Body=Cast<APryorsCharacter>(Home->GetPawn());
                if (!Body || !Home->FieldReady()) { Step=0; return; }
                PryorsCity::FBase Saved;
                auto Give=[&](int32 Amount)
                {
                    const int32 Before=Home->PocketCash();
                    Admin.SetOpen(*Home,true);
                    Check(Admin.Find(FPryorsAdminMenu::CashStack,Amount),TEXT("money row"));
                    Admin.Input(*Home,EKeys::Enter,IE_Pressed);
                    Check(Home->PocketCash()==Before+Amount && Saved.Load() && Saved.PackNotes==Home->PocketCash(),TEXT("saved banknotes"));
                    Admin.SetOpen(*Home,false);
                };
                if (!Phase)
                {
                    const auto Sign=PryorsNeighbourhood::RentalSign(1);
                    const auto Out=Sign.GetUnitAxis(EAxis::Y);
                    if (Step==1)
                    {
                        Check(Saved.Load() && !Saved.House && !Saved.AvailableNotes(),TEXT("fresh vault"));
                        Give(100000);
                        Give(25000);
                        Admin.SetOpen(*Home,true);
                        Check(Admin.Find(FPryorsAdminMenu::CashStack,0),TEXT("fill row"));
                    }
                    if (Step==2) Shot(TEXT("economy"));
                    if (Step==3)
                    {
                        Admin.SetOpen(*Home,false);
                        const auto* Stack=Home->FieldPack.FindByPredicate([](const auto& Item){return Item.Kind==PryorsFieldGrid::Cash;});
                        Check(Stack && Home->MoveToFieldPouch(*Body,Home->FieldPack,*Stack,INDEX_NONE) &&
                            Home->SyncLocalNotes() && Saved.Load() && Saved.Pouch==25000 && Saved.PackNotes==100000,TEXT("physical pouch"));
                        Check(PryorsHouseRules::Apply(Saved,PryorsHouseRules::EMove::PouchOut) && Saved.Save(),TEXT("deposit"));
                        Check(Body->TeleportTo(Sign.GetLocation()+Out*155-FVector(0,0,43),(-Out).Rotation()),TEXT("stand by rental"));
                        PC.SetControlRotation((-Out).Rotation());
                    }
                    if (Step>=4 && Step<=6)
                    {
                        FVector Eye; FRotator View;
                        PC.GetPlayerViewPoint(Eye,View);
                        PC.SetControlRotation((Sign.GetLocation()-Eye).Rotation());
                    }
                    if (Step==7) Key(PryorsKeys::Get(EPryorsAction::Use));
                    if (Step==8)
                    {
                        Check(PC.GetWorld()->GetAuthGameMode<APryorsHomeMode>()->PlantationFloor.Modal(),TEXT("rental panel"));
                        Shot(TEXT("plot"));
                    }
                    if (Step==9) { ++Phase; Key(EKeys::E); }
                    return;
                }
                const int32 Expected[]={0,5000,0,0,50000};
                Check(Saved.Load() && Saved.AvailableNotes()==Expected[Phase] && Saved.House==(Phase==4 ? 5 : Phase) &&
                    Saved.RentalPlot==1 && Saved.PackNotes==Home->PocketCash(),TEXT("reopened house"));
                if (Phase==4)
                {
                    Check(PryorsHomeGuards::Take(Saved,PryorsHomeGuards::Clock()) && Saved.Save(),TEXT("guard"));
                    Check(Saved.Load() && Saved.PackNotes==44000 && PryorsEvolution::Buy(Saved,0,0) && Saved.Save(),TEXT("weapon"));
                    auto& Funds=PryorsPlantation::LocalWallet();
                    auto& Farm=PryorsPlantation::GetStore(Funds);
                    const auto Now=FDateTime::UtcNow().ToUnixTimestamp();
                    PryorsPlantation::Report Summary{};
                    Check(Farm.Open(Now,Summary) && Farm.Execute(Now,{PryorsPlantation::Action::Upgrade,0},Funds),TEXT("plantation"));
                    Check(Home->SyncLocalNotes() && Saved.Load() && Saved.PackNotes==34500 && Home->PocketCash()==34500,TEXT("one debit each"));
                    const int32 Added=Home->GiveBanknotes(0);
                    Check(Added>0 && Home->GiveBanknotes(10000)==0 && Saved.Load() && Saved.PackNotes==34500+Added,TEXT("fill once"));
                    for (const auto& Item : Home->FieldPack)
                        if (Item.Kind==PryorsFieldGrid::Cash) Check(Item.Count<=25000,TEXT("stack size"));
                    UE_LOG(LogTemp,Display,TEXT("SC_PROBE DONE house=%d after purchases=34500 filled=%d"),Saved.House,Saved.PackNotes);
                    FPlatformMisc::RequestExit(false);
                    return;
                }
                if (Phase==1) { Give(100000); Give(25000); Give(25000); Give(25000); }
                if (Phase==2) { Give(250000); Give(100000); Give(100000); }
                if (Phase==3) Give(500000);
                FPryorsHomePanel Panel;
                Panel.Open(*Home,FPryorsHomePanel::EPage::House);
                Panel.ProbePurchase(*Home,Phase);
                ++Phase;
                Check(Saved.Load() && Saved.AvailableNotes()==Expected[Phase],TEXT("house debit"));
                UE_LOG(LogTemp,Display,TEXT("SC_PROBE phase=%d balance=%d"),Phase,Saved.AvailableNotes());
                if (Panel.IsOpen()) { Panel.Close(*Home); APryorsHomeMode::Travel(Home); }
                return;
            }
            if (Step==1)
            {
                Key(EKeys::K);
                Check(Admin.bOpen,TEXT("K"));
                Check(Admin.Find(FPryorsAdminMenu::CashStack,500000),TEXT("money row"));
                for (const auto& Item : Admin.Items)
                    Check(Item.Category!=FPryorsAdminMenu::Economy || Item.Kind==FPryorsAdminMenu::CashStack,TEXT("notes only"));
                Check(Admin.Title()==TEXT("Economy") && Admin.Rows().Num()==1,TEXT("economy"));
                Admin.Input(*Home,EKeys::Left,IE_Pressed);
                Check(Admin.Current() && Admin.Current()->Entry()->Index==250000,TEXT("previous stack amount"));
                Admin.Input(*Home,EKeys::Right,IE_Pressed);
                Check(Admin.Current() && Admin.Current()->Entry()->Index==500000,TEXT("selected stack amount"));
            }
            if (Step==2) Shot(TEXT("admin"));
            if (Step==3)
            {
                Key(EKeys::Enter);
                Check(Wallet.Balance()==PryorsSC::MaxBalance-1200,TEXT("separate store balance"));
                Admin.SetOpen(*Home,false);
            }
            if (Step==5)
            {
                Key(EKeys::F6);
                Check(!PryorsPremiumStore::IsOpen(),TEXT("no base shortcut"));
                PryorsPremiumStore::Open(PC);
            }
            if (Step==6)
            {
                for (TObjectIterator<UPryorsPremiumStore> It;It;++It)
                    if (It->GetOwningPlayer()==Home && It->IsInViewport())
                    {
                        It->Activate(UPryorsPremiumStore::EAction::Item,1);
                        It->Activate(UPryorsPremiumStore::EAction::Trial);
                        return;
                    }
                Check(false,TEXT("trial entry"));
            }
        }),.75f,true,2.5f);
    }
};
void RunPryorsSCProbe(APlayerController& PC) { FPryorsSCProbe::Run(PC); }
#endif
