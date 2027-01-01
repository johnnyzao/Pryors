#include "PryorsConnection.h"
#include "PryorsPracticeCargo.h"
#include "PryorsPortoSales.h"
#include "PryorsArena.h"
#include "PryorsMaps.h"
#include "PryorsKeys.h"
#include "PryorsInteraction.h"
#include "PryorsLootGesture.h"
#include "PryorsCharacter.h"
#include "PryorsHomeMode.h"
#include "PryorsText.h"
#include "PryorsLootReveal.h"
#include "PryorsFieldCache.h"
#include "PryorsAdminMenu.h"
#include "PryorsBlock.h"
#include "PryorsGameState.h"
#include "PryorsTestTown.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Misc/FileHelper.h"
#include "Misc/CoreDelegates.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInterface.h"

#if !UE_BUILD_SHIPPING
namespace PryorsPoseSkin
{
    void Dump(APryorsCharacter&,USkeletalMeshComponent&,const FString&,const TCHAR*,int32,double);
}
#endif

namespace CashDeskSim
{
    using namespace PryorsCashRules;
    // A bundle on the table is worth two full stacks of the backpack.
    static_assert(Stack==2*PryorsFieldGrid::CashStack);
    FVector Slot(int32 Index)
    {
        const Spot& Place=Spots[FMath::Clamp(Index,0,Slots)];
        return FVector(Place.X,Place.Y,Place.Z);
    }
    void Add(UInstancedStaticMeshComponent& Mesh,int32 Amount,int32 Index,FVector Base)
    {
        for (int32 I=0;Amount>0;++I,Amount-=Unit)
        {
            FRandomStream Random(412+Index*31+I);
            const double Scale=Fraction(Amount);
            const FVector Shift(Random.FRandRange(-.16f,.16f),Random.FRandRange(-.2f,.2f),Thickness*I);
            Mesh.AddInstance(FTransform(FRotator(0,90.+Random.FRandRange(-2.f,2.f),0),Base+Shift,FVector(1,1,Scale)));
        }
    }
    // A full stack on the table is one light mesh. The detailed bundles stay for the remainder.
    void AddBrick(UInstancedStaticMeshComponent& Mesh,int32 Index)
    {
        FRandomStream Random(412+Index*31);
        const FVector Shift(Random.FRandRange(-.1f,.1f),Random.FRandRange(-.12f,.12f),0);
        Mesh.AddInstance(FTransform(FRotator(0,(Index%2 ? 270. : 90.)+Random.FRandRange(-.8f,.8f),0),Slot(Index)+Shift));
    }
    void Draw(UInstancedStaticMeshComponent& Bricks,UInstancedStaticMeshComponent& Notes,const Layout& Stock)
    {
        Bricks.ClearInstances();
        Notes.ClearInstances();
        for (int32 I=0;I<=Slots;++I)
            if (Stock.Whole(I)) AddBrick(Bricks,I);
            else Add(Notes,Stock.Worth(I),I,Slot(I));
    }
}

int32 APryorsPlayerController::PocketCash() const
{
    int32 Total=0;
    for (const auto& Item:FieldPack)
        if (Item.Kind==PryorsFieldGrid::Cash) Total+=Item.Count;
    return Total;
}

bool APryorsPlayerController::TakeCash(int32 Amount)
{
    if (!HasAuthority() || GetNetMode()!=NM_Standalone || Amount<=0 || Amount>CashDeskSim::Grab || CashBalance<Amount ||
        !FieldReady() || !AdminMode() || !GrantFieldCash(Amount)) return false;
    CashBalance-=Amount;
    bCashDirty=true;
    UE_LOG(LogTemp,Display,TEXT("CASH_TRANSFER delta=%d table=%d available=%d"),-Amount,CashBalance,PocketCash());
    return true;
}

bool APryorsPlayerController::CashKey(FKey Key,EInputEvent Event)
{
    if (Event==IE_Released || !bCashNear || !CashDesk.IsValid() || (Admin && Admin->bOpen)) return false;
    if (!PryorsKeys::Is(EPryorsAction::Use,Key)) return false;
    if (!CashAmount) CashPressed=GetWorld()->GetTimeSeconds();
    bCashAgain=CashAmount>0;
    bCashTaking=bCashHeld=true;
    return true;
}

bool APryorsPlayerController::CanPickUpNow() const
{
    return !EmptyingShelf.IsValid() && !GetWorldTimerManager().IsTimerActive(ReachTimer) && GetWorld()->GetTimeSeconds()>=NextDirectPickup;
}

void APryorsPlayerController::RecordPickup()
{
    NextDirectPickup=GetWorld()->GetTimeSeconds()+PryorsLootReveal::ReachCycle;
}

bool APryorsPlayerController::ReachesOn(const APryorsCharacter& Runner) const
{
    const double Age=Runner.Clock()-ShelfSince;
    return ShelfSince>=0 && PryorsLootReveal::ReachGoesOn(Age,ShelfTurn+1) && Runner.ShotAge()>=Age;
}

bool APryorsPlayerController::CanReachNow(const APryorsCharacter& Runner) const
{
    if (EmptyingShelf.IsValid() || GetWorldTimerManager().IsTimerActive(ReachTimer)) return false;
    const double Wait=ReachesOn(Runner) ? ShelfSince+PryorsLootReveal::ReachTouch(ShelfTurn+2)-Runner.Clock() : PryorsLootReveal::ReachTouch(1);
    return GetWorld()->GetTimeSeconds()+Wait>=NextDirectPickup-.01;
}

void APryorsPlayerController::BeginReach(const APryorsCharacter& Runner)
{
    if (ReachesOn(Runner)) ++ShelfTurn;
    else
    {
        ShelfSince=Runner.Clock();
        ShelfTurn=0;
    }
    NextDirectPickup=GetWorld()->GetTimeSeconds()+ShelfSince+PryorsLootReveal::ReachTouch(ShelfTurn+2)-Runner.Clock();
}

void APryorsPlayerController::TakeAtContact(APryorsCharacter& Runner,TFunction<bool()> Take)
{
    BeginReach(Runner);
    const double Asked=Runner.Clock(),Wait=ShelfSince+PryorsLootReveal::ReachTouch(ShelfTurn+1)-Asked;
    GetWorldTimerManager().SetTimer(ReachTimer,FTimerDelegate::CreateWeakLambda(this,
        [this,Asked,Hand=TWeakObjectPtr<APryorsCharacter>(&Runner),Take=MoveTemp(Take)]()
        {
            auto* Owner=Hand.Get();
            if (Owner && GetPawn()==Owner && !Owner->Out() && !Owner->Downed() && Owner->ShotAge()>=Owner->Clock()-Asked && Take()) return;
            ShelfSince=-1;
            if (Owner) Owner->StopSweep();
        }),FMath::Max(.001f,float(Wait)),false);
}

void APryorsPlayerController::HoldDirectLoot(bool bPayment)
{
    const double Now=GetWorld()->GetTimeSeconds();
    if (!bHoldingLoot) LootHeldSince=Now;
    bHoldingLoot=true;
    bHoldingPayment=bPayment;
    // During the gesture the next object is asked for again until the server answers with one more stroke.
    const auto* Runner=Cast<APryorsCharacter>(GetPawn());
    const bool bReaching=Runner && Runner->Loot.Start>=0 && Runner->Loot.Cancelled<0;
    LootAsked=bReaching ? Runner->Loot.Strokes : 0;
    NextLootRequest=Now+(bReaching ? PryorsLootReveal::ReachRetry : PryorsLootReveal::ReachCycle);
}

void APryorsPlayerController::PileTick(APryorsCharacter& Runner)
{
    if (!bHoldingLoot && PileAsked<0) return;
    const auto* State=GetWorld()->GetGameState<APryorsGameState>();
    const double Now=GetWorld()->GetTimeSeconds();
    const bool bCityLoot=State && !State->Block && State->bCity && PryorsMaps::IsCity(GetWorld());
    if (!State || (!State->Block && !bCityLoot) || !FieldReady() || FieldOpen() || Trading() || SaleStart>=0 ||
        bSettingsOpen || bMapOpen || (Admin && Admin->bOpen) || !Runner.OnFootNow() ||
        Runner.Out() || Runner.Downed() || Runner.HasCase() || Runner.ShotAge()<Now-LootHeldSince ||
        (bMessageRefused && Now<MessageUntil))
    {
        bHoldingLoot=false;
        PileAsked=-1;
        return;
    }
    if (PileAsked>=0)
    {
        auto* Cart=PendingCart.Get();
        if (!Cart || Now-PileAsked>PryorsLootReveal::DragPatience || APryorsFieldCache::Nearby(Runner)!=Cart)
        {
            PileAsked=-1;
            bHoldingLoot=false;
        }
        else if (PryorsLootGesture::Stands(Runner))
        {
            PileAsked=-1;
            HoldDirectLoot(false);
            ServerEmptyShelf(Cart);
        }
        return;
    }
    // One object at a time: the next one is asked for once the hand has the last.
    const auto& Loot=Runner.Loot;
    const bool bReaching=Loot.Start>=0 && Loot.Cancelled<0;
    if (bReaching && Now-Loot.Start<PryorsLootReveal::ReachTouch(Loot.Strokes)+PryorsLootReveal::ReachAgain) return;
    if (Now<NextLootRequest && (!bReaching || LootAsked==Loot.Strokes)) return;
    // Never repeat a delivery, deposit, door, lock or inventory interaction.
    if (bHoldingPayment)
    {
        if (PryorsArena::Active(GetWorld()))
        {
            if (PryorsArena::Near(Runner)!=PryorsArena::Collect) { bHoldingLoot=false; return; }
            HoldDirectLoot(true);
            ServerArena(PryorsArena::Collect,INDEX_NONE);
        }
        else if (PryorsMaps::IsTwin(GetWorld()))
        {
            if (auto* Counter=PryorsPortoSales::CashAt(Runner))
            {
                HoldDirectLoot(true);
                ServerFieldAccess(0,PryorsPortoSales::CollectRequest,Counter);
            }
            else bHoldingLoot=false;
        }
        else if (!PryorsPracticeCargo::TryUse(*this,Runner,true)) bHoldingLoot=false;
    }
    else if (!TryDirectLoot(Runner,State->Revision,true))
        bHoldingLoot=false;
}

void APryorsPlayerController::CashTick(APryorsCharacter& Runner)
{
    using namespace CashDeskSim;
    UWorld* World=GetWorld();
    if (!CashDesk.IsValid())
    {
        if (CashStart<0 || !Runner.GetCharacterMovement()->IsMovingOnGround()) return;
        if (auto* Mode=World->GetAuthGameMode<APryorsHomeMode>())
        {
            // The base no longer keeps a table. Credits left on it return to the balance once.
            CashStart=-1;
            PryorsCity::FBase Current;
            if (!HasAuthority() || GetNetMode()!=NM_Standalone || !Current.Load() || Current.TableCash<=0 ||
                Current.Credits>PryorsTrade::Limit-Current.TableCash) return;
            Current.Credits+=Current.TableCash;
            Current.TableCash=0;
            if (Current.Save()) Mode->HomeAccount=Current;
            return;
        }
        if (!World->GetMapName().EndsWith(TEXT("TestZone"))) { CashStart=-1; return; }
        const auto* State=World->GetGameState<APryorsGameState>();
        if (!AdminMode() || !FieldReady() || !State || !State->Block || !State->Block->Shop.bLab) return;
        CashStart=-1;
        CashBalance=Cap;
        auto* Notes=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashStack.SM_CashStack"));
        auto* Brick=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashBrick.SM_CashBrick"));
        auto* Table=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Equipment/Cash/SM_CashTable.SM_CashTable"));
        if (!Notes || !Brick || !Table) return;
        // The desk looks away from the player, and the table is 12 cm further along than its origin.
        const FTransform Place=PryorsTestTown::CashTable();
        const FRotator Rotation(0,Place.Rotator().Yaw+180,0);
        const FVector Origin=FPryorsBlock::Origin+Place.GetLocation()-Rotation.Vector()*12.+FVector(0,0,78);
        auto* Desk=World->SpawnActor<AActor>();
        if (!Desk) return;
        auto* Root=NewObject<USceneComponent>(Desk);
        Desk->SetRootComponent(Root);
        Root->RegisterComponent();
        Desk->SetActorLocationAndRotation(Origin,Rotation);
        // The front edge stays where the approved pickup expects it, 17 cm before the desk origin.
        auto* Top=NewObject<UStaticMeshComponent>(Desk);
        Top->SetupAttachment(Root);
        Top->SetStaticMesh(Table);
        Top->SetRelativeLocationAndRotation(FVector(12,0,-78),FRotator(0,90,0));
        Top->SetCollisionProfileName(TEXT("BlockAll"));
        Top->RegisterComponent();
        auto Make=[&](UStaticMesh* Mesh)
        {
            auto* Part=NewObject<UInstancedStaticMeshComponent>(Desk);
            Part->SetupAttachment(Root);
            Part->SetStaticMesh(Mesh);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->RegisterComponent();
            return Part;
        };
        CashPile=Make(Brick);
        CashLoose=Make(Notes);
        CashDesk=Desk;
        CashStart=0;
        UE_LOG(LogTemp,Display,TEXT("CASH_DESK ready %s"),*Origin.ToString());
    }
    const FTransform Desk=CashDesk->GetActorTransform();
    const FVector Local=Desk.InverseTransformPosition(Runner.GetActorLocation());
    const double Now=World->GetTimeSeconds();
    bCashNear=Local.X>=-125 && Local.X<-20 && FMath::Abs(Local.Y)<87 && FMath::Abs(Local.Z)<50 &&
        Runner.OnFootNow() && !Runner.Out() && !Runner.Downed() && !Runner.Ride && !Trading() && !FieldOpen() &&
        !bSettingsOpen && !bMapOpen && !(Admin && Admin->bOpen) && Runner.GetCharacterMovement()->IsMovingOnGround() &&
        (bCashTaking || FPryorsInteractionRay(Runner).Score(
            Desk.TransformPosition(FVector(12,0,4)),FVector(38,75,22),Desk.GetRotation())<DBL_MAX);
    // The table changed by other means than a hand.
    if (CashLayout.Balance()!=CashBalance) { CashLayout.Set(CashBalance); bCashDirty=true; }
    auto Stop=[&]()
    {
        CashAmount=0;
        bCashTaking=bCashHeld=bCashAgain=false;
    };
    // Only taken standing still. What already left the table stays in the backpack.
    if ((bCashTaking || CashAmount) && (!bCashNear || (CashAmount && Runner.GetVelocity().Size()>PryorsLootReveal::DragMoves)))
    {
        if (CashAmount) PryorsLootGesture::Cancel(Runner);
        Stop();
    }
    // A shot called the gesture off.
    if (CashAmount && Runner.Loot.Cancelled>=0) Stop();
    // Chooses the place of the next action and tries it on a copy of the backpack. 0 when there is nothing or no room.
    const auto Choose=[&]()
    {
        CashPlace=CashLayout.Next(Local.Y,65.);
        if (CashPlace<0) CashPlace=CashLayout.Next(Local.Y,DBL_MAX);
        const int32 Amount=CashPlace<0 ? 0 : PryorsCashRules::Take(CashLayout.Worth(CashPlace));
        if (!Amount) return 0;
        auto Pack=FieldPack;
        int32 Id=MAX_int32-2;
        if (PryorsFieldGrid::AddUnits(Pack,PryorsFieldGrid::Cash,Amount,false,[&Id]{ return Id++; },FieldPackCells())) return Amount;
        ClientMessage(PryorsText::Show(TEXT("No room for the cash")));
        return 0;
    };
    if (bCashTaking && !CashAmount && CanPickUpNow())
    {
        // Somebody arriving at the table gets a moment to stop.
        if (!PryorsLootGesture::Stands(Runner)) { if (Now-CashPressed>PryorsLootReveal::DragPatience) Stop(); }
        else
        {
            CashAmount=Choose();
            if (!CashAmount) Stop();
            else
            {
                RecordPickup();
                CashStart=Now;
                CashTurn=0;
                bCashLeft=bCashAgain=false;
                PryorsLootGesture::PlayPile(Runner,1,false);
            }
        }
    }
    if (CashAmount)
    {
        const double Age=Now-CashStart;
        const int32 Strokes=CashTurn+1;
        // The money leaves the table as the hand gets to it. The gesture itself is only drawn.
        if (!bCashLeft && Age>=PryorsLootReveal::LeaveAt(0,1)+CashTurn*PryorsLootReveal::ReachCycle)
        {
            if (TakeCash(CashAmount))
            {
                CashLayout.Take(CashPlace,CashAmount);
                bCashLeft=true;
            }
            else
            {
                ClientMessage(PryorsText::Show(TEXT("No room for the cash")));
                PryorsLootGesture::Cancel(Runner);
                Stop();
            }
        }
        if (bCashLeft && CashAmount)
        {
            const bool bMore=bCashHeld || bCashAgain;
            // With the key down, the hand goes back for more from the bag.
            if (bMore && Age>=PryorsLootReveal::ReachTouch(Strokes)+PryorsLootReveal::ReachAgain && PryorsLootReveal::ReachGoesOn(Age,Strokes))
            {
                bCashAgain=false;
                if (const int32 Amount=Choose())
                {
                    CashAmount=Amount;
                    ++CashTurn;
                    NextDirectPickup=CashStart+(CashTurn+1)*PryorsLootReveal::ReachCycle;
                    bCashLeft=false;
                    PryorsLootGesture::Play(Runner,1);
                }
                else bCashHeld=false;
            }
            else if (Age>=PryorsLootReveal::ReachLength(Strokes))
            {
                // A slow frame missed the way back to the table: start again.
                if (bMore) { CashAmount=0; CashPressed=Now; }
                else Stop();
            }
        }
    }
    if (bCashDirty)
    {
        Draw(*CashPile,*CashLoose,CashLayout);
        bCashDirty=false;
        UE_LOG(LogTemp,Verbose,TEXT("CASH_DESK table=%d stacks=%d loose=%d"),CashBalance,CashPile->GetInstanceCount(),CashLoose->GetInstanceCount());
    }
#if !UE_BUILD_SHIPPING
#include "PryorsCashProbe.inl"
#endif
}
