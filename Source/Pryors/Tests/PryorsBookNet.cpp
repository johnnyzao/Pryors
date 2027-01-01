#if !UE_BUILD_SHIPPING
#include "PryorsBout.h"
#include "PryorsAlpha.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Crc.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsAdminMenu.h"
#include "PryorsPlayerState.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

// One listen player and three guests. Exercise the private RPCs from their actual owners.
void APryorsBout::ProbeBook()
{
    using namespace PryorsBoutRules;
    const double Now=GetWorld()->GetTimeSeconds();
    auto* Local=Cast<APryorsPlayerController>(GetWorld()->GetFirstPlayerController());
    auto* Me=Local ? Cast<APryorsCharacter>(Local->GetPawn()) : nullptr;
    auto* Desk=Local ? APryorsFightDesk::For(*Local) : nullptr;
    static int32 Tried=0;
    static bool Late=false,Visited=false,Quit=false;
    static int32 Order=0;
    static double Again=0;
    const int32 Spot=Me ? PlaceFor(*Me) : -1;
    const bool Returning=FParse::Param(FCommandLine::Get(),TEXT("BookReturn"));
    if (Returning)
    {
        if (Desk && Spot>=0 && !Visited) { Desk->Visit(); Visited=true; }
        if (Desk && !Quit && Desk->Purse==50 && (Desk->Available==9700 || Desk->Available==10650))
        {
            Quit=true;
            Desk->ServerOrder(3,-1,50);
            UE_LOG(LogTemp,Display,TEXT("BOOK_NET returning owner balance confirmed"));
        }
        return;
    }
    if (Desk && Me && Serial==1 && Desk->OwnStake && Spot<0)
    {
        const FVector At=GetActorTransform().InverseTransformPosition(Me->GetActorLocation());
        if (At.X< -450 && At.X> -980 && At.Z<150)
        {
            Me->AddMovementInput(-GetActorForwardVector());
            if (Me->GetCharacterMovement()->IsMovingOnGround() && Me->GetVelocity().Size2D()>30 && !Quit)
            {
                UE_LOG(LogTemp,Display,TEXT("BOOK_NET owner walking after ejection"));
                Quit=true;
            }
        }
    }
    if (Desk && Me && Taking() && Seconds<=18)
    {
        if (Side(*Me)>=0 && Tried!=Serial) { Tried=Serial; Desk->ServerOrder(Serial,0,500); }
        if (Spot>=0)
        {
            if (!Visited) { Desk->Visit(); Visited=true; }
            if (Now>=Again)
            {
                auto Change=[&](int32 Amount)
                {
                    ++Order;
                    Again=Now+.35;
                    Desk->ServerOrder(Desk->Revision,-1,Amount);
                };
                if (!Order && Desk->Purse==10250)
                {
                    Change(500);
                    Desk->ServerOrder(0,-1,500);
                }
                else if (Order==1 && Desk->Purse==9750 && Desk->Available==500) Change(-250);
                else if (Order==2 && Desk->Purse==10000 && Desk->Available==250) Change(10000);
                else if (Order==3 && !Desk->Purse && Desk->Available==10250) Change(50);
                else if (Order==4 && Serial==2 && Desk->OwnStake==500 && Seconds<=14) Change(-50);
            }
            if (Order==4 && Now>=Again && Desk->Available==10250 && !Desk->OwnStake && Seconds<=16 && Tried!=Serial)
            {
                Tried=Serial;
                Desk->ServerOrder(Serial,Spot==0 ? 0 : 1,500);
            }
            if (Order==5 && Spot==0 && Desk->Available==9700 && Desk->Purse==50 && !Late)
            {
                Late=true;
                UE_LOG(LogTemp,Display,TEXT("BOOK_NET disconnect"));
                FPlatformMisc::RequestExit(false);
            }
        }
    }
    if (!Late && Serial==1 && Desk && Spot==2 && !Desk->OwnStake && Phase==uint8(EPhase::Count))
    {
        Late=true;
        UE_LOG(LogTemp,Display,TEXT("BOOK_NET fresh late attempt"));
        Desk->ServerOrder(Serial,1,100);
    }
    if (!HasAuthority()) return;
    static int32 Step=0;
    static double StartAt=-1,NextHit=0;
    static TWeakObjectPtr<APryorsCharacter> People[4];
    static TWeakObjectPtr<APryorsPlayerController> Players[4];
    static FString Keys[2];
    static FVector Landing;
    static bool Reconnected=false;
    auto Fail=[&](const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("BOOK_NET FAIL %s step=%d"),Why,Step);
        Step=6;
    };
    if (Step==6) return;
    TArray<APryorsPlayerController*> PCs;
    if (Local) PCs.Add(Local);
    for (TActorIterator<APryorsPlayerController> It(GetWorld());It;++It)
        if (*It!=Local && It->GetPawn() && APryorsFightDesk::For(**It)) PCs.Add(*It);
    auto Put=[&](int I,FVector Where)
    {
        People[I]->SetActorLocation(GetActorTransform().TransformPosition(Where),false,nullptr,ETeleportType::TeleportPhysics);
        People[I]->ForceNetUpdate();
    };
    if (Step==0)
    {
        if (PCs.Num()!=4 || !Me) return;
        if (StartAt<0) StartAt=Now;
        if (Now-StartAt<4) return;
        for (int I=0;I<4;++I)
        {
            Players[I]=PCs[I];
            People[I]=CastChecked<APryorsCharacter>(PCs[I]->GetPawn());
            People[I]->bHolstered=true;
            People[I]->EquipUntil=People[I]->ReloadUntil=0;
            if (I>=2)
            {
                PCs[I]->ServerAdminItem(FPryorsAdminMenu::CashStack,10000,{},TEXT("Money"),false);
                if (PCs[I]->PocketCash()!=10000 || PCs[I]->SafeCash)
                {
                    UE_LOG(LogTemp,Error,TEXT("BOOK_NET FAIL backpack setup ready=%d admin=%d notes=%d"),int32(PCs[I]->FieldReady()),int32(PCs[I]->AdminMode()),PCs[I]->PocketCash());
                    Step=6;
                    return;
                }
                PCs[I]->SafeCash=250;
            }
        }
        for (int I : {0,3}) PryorsAlpha::JoinTeam(*GetWorld(),*Players[I]->GetPlayerState<APryorsPlayerState>(),0);
        Put(0,{-90,0,105});
        Put(1,{90,0,105});
        Put(2,{0,-562,340});
        Put(3,{0,562,340});
        Step=1;
        UE_LOG(LogTemp,Display,TEXT("BOOK_NET placed balances=0,0,10250,10250"));
    }
    else if (Step==1 && Taking() && Seconds<=12)
    {
        if (Bank.Book.Bets.size()!=1) return Fail(TEXT("teammate or first bet"));
        for (int I=2;I<4;++I)
        {
            auto* D=APryorsFightDesk::For(*Players[I]);
            if (!D || !Bank.Rows.IsValidIndex(D->Account) || Players[I]->PocketCash() || Players[I]->SafeCash)
                return Fail(TEXT("exchange conservation"));
            const auto& Row=Bank.Rows[D->Account];
            if (Row.Wallet.Pending!=(I==2 ? 500 : 0) || Row.Wallet.Chips+Row.Wallet.Pending!=10250 ||
                Row.Wallet.Notes || Row.Wallet.Delivered || Row.Wallet.Revision!=3) return Fail(TEXT("owner stake"));
            Keys[I-2]=Row.Key;
        }
        // A guest who gains a proof must not use the wallet bound before that proof.
        auto* PS=Players[3]->GetPlayerState<APryorsPlayerState>();
        auto* D=APryorsFightDesk::For(*Players[3]);
        const FString Id=PS->SocialPlayerId;
        const double Until=PS->ProofUntil;
        PS->SocialPlayerId=TEXT("review"); PS->ProofUntil=FPlatformTime::Seconds()+10;
        D->ServerOrder(3,-1,-50);
        PS->SocialPlayerId=Id; PS->ProofUntil=Until;
        if (Bank.Rows[D->Account].Wallet.Revision!=3) return Fail(TEXT("changed identity spent"));
        Bank.Reply(*D);
        // A visitor with no transactions must leave no durable row. Exercise the engine parser too.
        FPryorsFightBank Scratch;
        Scratch.Path=Bank.Path+TEXT(".names-test");
        TArray<FPryorsFightBank::FRow> Visitors;
        Visitors.AddDefaulted_GetRef().Key=FGuid::NewGuid().ToString();
        if (!Scratch.Commit(Visitors) || !Scratch.Open() || !Scratch.Rows.IsEmpty()) return Fail(TEXT("visitor persisted"));
        Scratch.Lock.Reset();
        const FString LedgerLine=Keys[0]+TEXT(",0,500,0\n");
        for (const FString& Bad : {LedgerLine+LedgerLine,FString(TEXT("bad,0,500,0\n"))})
        {
            const FString Raw=LexToString(FCrc::StrCrc32(*Bad))+TEXT("|")+Bad;
            FString After;
            if (!FFileHelper::SaveStringToFile(Raw,*Scratch.Path) || Scratch.Open() ||
                !FFileHelper::LoadFileToString(After,*Scratch.Path) || After!=Raw) return Fail(TEXT("invalid account accepted"));
        }
        Put(2,{0,150,103});
        Step=2;
    }
    else if (Step==2 && FVector::Dist2D(People[2]->GetActorLocation(),GetActorLocation())>400)
    {
        auto* Move=People[2]->GetCharacterMovement();
        if (!Move->IsMovingOnGround() || !Move->CurrentFloor.IsWalkableFloor()) return;
        if (Landing.IsZero()) Landing=People[2]->GetActorLocation();
        if (FVector::Dist2D(Landing,People[2]->GetActorLocation())<65) return;
        Put(2,{0,-562,340});
        UE_LOG(LogTemp,Display,TEXT("BOOK_NET server walkable and walked"));
        Step=3;
    }
    else if (Step==3 && Fighting())
    {
        Players[0]->UnPossess();
        Players[1]->UnPossess();
        Step=7;
    }
    else if (Step==7 && Phase==uint8(EPhase::Over))
    {
        if (Rules.Winner!=-1 || Bank.Rows.Num()!=2) return Fail(TEXT("double departure"));
        for (const auto& Row : Bank.Rows) if (Row.Wallet.Pending || Row.Wallet.Chips!=10250) return Fail(TEXT("refund"));
        for (int I=0;I<2;++I)
        {
            Players[I]->Possess(People[I].Get());
            People[I]->bHolstered=true;
            Put(I,{I ? 90. : -90.,0,105});
        }
        PryorsAlpha::JoinTeam(*GetWorld(),*Players[3]->GetPlayerState<APryorsPlayerState>(),PryorsAlpha::SoloChoice);
        for (int J=0;J<1000 && Players[3]->GrantFieldAmmo(0);++J) {}
        if (Players[3]->HasRoomFor(PryorsFieldGrid::Cash,50)) return Fail(TEXT("backpack still has space"));
        UE_LOG(LogTemp,Display,TEXT("BOOK_NET both left and refunded 10250,10250"));
        Step=4;
    }
    else if (Step==4 && Serial==2)
    {
        for (auto* PC : PCs)
        {
            if (PC==Players[0].Get() || PC==Players[1].Get() || PC==Players[3].Get() || PC==Players[2].Get()) continue;
            if (!PC->FieldReady()) continue;
            auto* D=APryorsFightDesk::For(*PC);
            if (!D) continue;
            if (D->Account==INDEX_NONE)
            {
                People[2]=CastChecked<APryorsCharacter>(PC->GetPawn());
                People[2]->bHolstered=true;
                Put(2,{0,-562,340});
                continue;
            }
            const auto& Row=Bank.Rows[D->Account];
            if (Row.Key!=Keys[0] || Row.Wallet.Notes!=50 || Row.Wallet.Delivered || PC->PocketCash() || PC->SafeCash ||
                Row.Wallet.Chips!=9700 || Row.Wallet.Pending!=500) return Fail(TEXT("return account"));
            Reconnected=true;
        }
        if (!Reconnected || !Fighting() || Now<NextHit) return;
        NextHit=Now+.5;
        Bank.bFailPayment=true;
        Land(*Fighters[0],*Fighters[1],50);
        if (Rules.Phase!=EPhase::Over) return;
        if (Bank.Due!=0 || Bank.Book.Bets.size()!=2) return Fail(TEXT("forced replacement failure"));
        Bank.Lock.Reset();
        Bank.bFailPayment=false;
        for (int Pass=0;Pass<2;++Pass)
        {
            if (!Bank.Open() || Bank.Rows.Num()!=2) return Fail(TEXT("reopen result"));
            for (int I=0;I<2;++I)
            {
                const auto* Row=Bank.Rows.FindByPredicate([&](const auto& Entry){return Entry.Key==Keys[I];});
                if (!Row || Row->Wallet.Chips!=(I ? 9700 : 10650) || Row->Wallet.Notes!=50 ||
                    Row->Wallet.Pending || Row->Wallet.Delivered || Row->Wallet.Revision!=4) return Fail(TEXT("saved owner"));
            }
            if (!Pass) Bank.Lock.Reset();
        }
        Bank.Due=-2;
        Bank.Book.Bets.clear();
        UE_LOG(LogTemp,Display,TEXT("BOOK_NET PASS by owner 10700+9750+50=20500 after failed save and two opens"));
        Step=6;
    }
}
#endif
