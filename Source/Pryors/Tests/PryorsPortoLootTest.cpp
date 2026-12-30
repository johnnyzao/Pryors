#include "PryorsValuables.h"

#if !UE_BUILD_SHIPPING
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsInventoryTypes.h"
#include "PryorsPortoSales.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PryorsCharacter.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace PortoLootTest
{
    // Exercise the real use distance and line of sight without emptying all the shelves.
    struct FVisit
    {
        FTimerHandle Timer;
        TMap<FName,TArray<FVector>> Sites;
        TArray<FName> Order;
        FString Directory;
        int32 Index=0,Passed=0;
        bool bCapture=false;

        void Step(UWorld& World)
        {
            auto* PC=World.GetFirstPlayerController();
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || World.GetTimeSeconds()<4.) return;
            if (Index==Order.Num())
            {
                UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT visits=%d reachable_sites=%d"),Index,Passed);
                World.GetTimerManager().ClearTimer(Timer);
                return;
            }
            const FName Code=Order[Index];
            if (bCapture)
            {
                FScreenshotRequest::RequestScreenshot(Directory/(Code.ToString()+TEXT(".png")),false,false);
                ++Index;
                bCapture=false;
                return;
            }
            for (const FVector& Top:Sites.FindChecked(Code))
            {
                for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
                {
                    if (!It->TableKind || FVector::DistSquared(It->GetActorLocation(),Top)>FMath::Square(32.)) continue;
                    for (int32 I=0;I<8;++I)
                    {
                        const FVector Side=Top+FRotator(0,I*45.,0).Vector()*114.;
                        FHitResult Hit;
                        FCollisionQueryParams Query(SCENE_QUERY_STAT(PortoLootVisit),false,Pawn);
                        if (!World.LineTraceSingleByChannel(Hit,Side+FVector(0,0,10),Side-FVector(0,0,145),ECC_Pawn,Query)
                            || Hit.ImpactPoint.Z>Top.Z-35.) continue;
                        const FVector At=Hit.ImpactPoint+FVector(0,0,96);
                        const FRotator Facing=(Top-At).Rotation();
                        if (!Pawn->TeleportTo(At,FRotator(0,Facing.Yaw,0)) || !It->CanReach(*Pawn)) continue;
                        Pawn->GetCharacterMovement()->StopMovementImmediately();
                        PC->SetControlRotation(FRotator(-25,Facing.Yaw,0));
                        ++Passed;
                        bCapture=true;
                        UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT visited=%s"),*Code.ToString());
                        return;
                    }
                }
            }
            UE_LOG(LogTemp,Warning,TEXT("PORTO_LOOT unreachable=%s"),*Code.ToString());
            ++Index;
        }
    };

    void Visit(UWorld& World,TMap<FName,TArray<FVector>>&& Sites,const FString& Directory)
    {
        auto Run=MakeShared<FVisit>();
        Run->Directory=Directory;
        Run->Sites=MoveTemp(Sites);
        Run->Sites.GetKeys(Run->Order);
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateWeakLambda(&World,
            [Run,&World](){Run->Step(World);}),.85f,true);
    }

    struct FRun
    {
        FTimerHandle Timer;
        TWeakObjectPtr<APryorsJewelleryCase> Target;
        FString Site;
        TArray<FVector> Tops;
        int32 Id=0,HostBefore=0,GuestBefore=0,RequestedKind=0;
        bool bPlaced=false;
        double CheckAt=0;

        static int32 Units(const APryorsPlayerController& PC,uint8 Kind)
        {
            int32 Count=0;
            for (const auto& Item:PC.SeizablePack()) if (Item.Kind==Kind) Count+=Item.Count;
            return Count;
        }

        static bool Approach(UWorld& World,APryorsCharacter& Pawn,APryorsFieldCache& Item)
        {
            const bool bFurniture=Item.FurnitureIndex!=INDEX_NONE;
            const FVector P=bFurniture ? Item.Handle() : Item.GetActorLocation();
            // House drawers are anchored only 24 cm above the floor. A
            // tabletop's 35 cm drop test discards the entire walkable room.
            const double MinDrop=bFurniture ? 5. : 35.;
            FCollisionQueryParams Query(SCENE_QUERY_STAT(PortoLootApproach),false,&Pawn);
            for (double Radius:{108.,145.,86.,168.})
            for (int32 I=0;I<16;++I)
            {
                const FVector Side=P+FRotator(0,I*22.5,0).Vector()*Radius;
                FHitResult Hit;
                if (!World.LineTraceSingleByChannel(Hit,Side+FVector(0,0,10),Side-FVector(0,0,210),ECC_Pawn,Query)
                    || Hit.ImpactPoint.Z>P.Z-MinDrop || Hit.ImpactNormal.Z<.7) continue;
                const FVector At=Hit.ImpactPoint+FVector(0,0,96);
                if (!Pawn.TeleportTo(At,FRotator(0,(P-At).Rotation().Yaw,0)) || !Item.CanReach(Pawn)) continue;
                Pawn.GetCharacterMovement()->StopMovementImmediately();
                return true;
            }
            return false;
        }

        // Use the ordinary server furniture and inventory calls. No test-only
        // credential grant can mask a missing house or an inaccessible drawer.
        TWeakObjectPtr<APryorsFieldCache> Drawer;
        int32 Credential=0,KeyId=0;
        double DeniedAt=0,OpenedAt=0;
        bool bKeyReady=false;
        TWeakObjectPtr<APryorsJewelleryCase> SecondCup;
        int32 SecondId=0;
        double SecondAt=0,SharedAt=0;

        bool Refuse(UWorld& World,const TCHAR* Reason)
        {
            UE_LOG(LogTemp,Error,TEXT("PORTO_LOOT probe failed %s"),Reason);
            World.GetTimerManager().ClearTimer(Timer);
            return false;
        }

        bool OneCupRoom(APryorsPlayerController& Guest,const APryorsJewelleryCase& Item)
        {
            namespace Grid=PryorsFieldGrid;
            if (!SecondCup.IsValid()) return false;
            const int32 Cells=Guest.FieldPackCells();
            for (int32 N=Cells;N>=0;--N)
            {
                auto Pack=Guest.SeizablePack();
                int32 Next=MAX_int32-100;
                if (N && !Grid::AddUnits(Pack,Grid::Cash,N*Grid::CashStack,false,[&Next]{ return Next++; },Cells)) continue;
                if (!Grid::Insert(Pack,Item.Stock[0],INDEX_NONE,Cells)) continue;
                Pack.RemoveAll([&](const FPryorsFieldItem& Entry){return Entry.Id==KeyId;});
                if (Grid::FirstFit(Pack,SecondCup->Stock[0],0,Cells)!=INDEX_NONE) continue;
                return !N || Guest.GrantFieldCash(N*Grid::CashStack);
            }
            return false;
        }

        bool PrepareAccess(UWorld& World,APryorsPlayerController& Host,APryorsPlayerController& Guest,
                           APryorsCharacter& Other,APryorsJewelleryCase& Item)
        {
            if (bKeyReady) return true;
            if (!Item.RequiredKey) return !Credential || Refuse(World,TEXT("unexpected unlock"));
            const double Now=World.GetTimeSeconds();
            constexpr uint8 Loot=uint8(PryorsInventory::EMode::Loot),Pack=uint8(PryorsInventory::EZone::Pack);
            if (!DeniedAt)
            {
                Credential=Item.RequiredKey;
                if (Units(Host,Credential) || Units(Guest,Credential)) return Refuse(World,TEXT("unexpected key"));
                Host.ServerFieldAccess(7101,Loot,&Item);
                Host.ServerFieldMove(7101,Id,Pack,INDEX_NONE);
                Host.ServerFieldAccess(7102,0,nullptr);
                Host.ServerEmptyShelf(&Item);
                DeniedAt=Now;
                return false;
            }
            if (Now-DeniedAt<1.5) return false;
            if (Item.Stock.Num()!=1 || Item.Stock[0].Id!=Id || Item.RequiredKey!=Credential)
                return Refuse(World,TEXT("unkeyed transfer"));
            if (!OpenedAt)
            {
                for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
                {
                    if (It->HeistSite<0 || It->HeistSite>=6 || It->FurnitureIndex<0 || It->FurnitureIndex>1) continue;
                    const auto* Key=It->Stock.FindByPredicate([&](const FPryorsFieldItem& Entry){return Entry.Kind==Credential;});
                    if (!Key || !Approach(World,Other,**It)) continue;
                    Drawer=*It;
                    KeyId=Key->Id;
                    UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT drawer approach house=%d drawer=%d key=%d at=%s"),
                        It->HeistSite,It->FurnitureIndex,Credential,*Other.GetActorLocation().ToString());
                    OpenedAt=Now;
                    Guest.ServerFieldAccess(7103,Loot,*It);
                    return false;
                }
                if (Now-DeniedAt>12.) return Refuse(World,TEXT("unreachable credential"));
                return false;
            }
            if (Now-OpenedAt>35. || !Drawer.IsValid()) return Refuse(World,TEXT("house withdrawal"));
            if (!Drawer->FurnitureState || Drawer->IsHidden(KeyId)) return false;
            Guest.ServerFieldMove(7103,KeyId,Pack,INDEX_NONE);
            if (Units(Guest,Credential)!=1) return false;
            Guest.ServerFieldAccess(7104,0,nullptr);
            UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT acquired=%d id=%d house=%d drawer=%d denied=1"),
                Credential,KeyId,Drawer->HeistSite,Drawer->FurnitureIndex);
            bKeyReady=true;
            const uint8 Sibling=Item.TableKind==PryorsPortoFinds::Cup1987 ? uint8(PryorsPortoFinds::Cup2004) :
                Item.TableKind==PryorsPortoFinds::Cup2004 ? uint8(PryorsPortoFinds::Cup1987) : 0;
            if (Sibling)
            {
                for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
                    if (It->TableKind==Sibling && It->RequiredKey==Credential && It->Stock.Num()==1)
                    {
                        if (SecondCup.IsValid()) return Refuse(World,TEXT("duplicate cup"));
                        SecondCup=*It;
                        SecondId=It->Stock[0].Id;
                    }
                if (!SecondId || SecondId==Id || !OneCupRoom(Guest,Item)) return Refuse(World,TEXT("one cup capacity"));
            }
            return true;
        }

        bool VerifyAccess(UWorld& World,APryorsPlayerController& Host,APryorsPlayerController& Guest,
                          APryorsCharacter& Pawn,APryorsCharacter& Other)
        {
            if (!Credential) return true;
            if (Target->RequiredKey || Units(Guest,Credential) || Units(Host,Credential))
                return Refuse(World,TEXT("credential consumption"));
            if (SecondId)
            {
                const double Now=World.GetTimeSeconds();
                auto* Cup=SecondCup.Get();
                if (!Cup || Cup->RequiredKey) return Refuse(World,TEXT("second lock"));
                if (!SecondAt)
                {
                    if (Cup->Stock.Num()!=1 || Cup->Stock[0].Id!=SecondId ||
                        PryorsFieldGrid::FirstFit(Guest.SeizablePack(),Cup->Stock[0],0,Guest.FieldPackCells())!=INDEX_NONE)
                        return Refuse(World,TEXT("second cup should not fit"));
                    if (!Approach(World,Other,*Cup)) return Refuse(World,TEXT("guest reach"));
                    Guest.ServerEmptyShelf(Cup);
                    SecondAt=Now;
                    return false;
                }
                if (Now-SecondAt<1.5) return false;
                if (!SharedAt)
                {
                    if (Cup->Stock.Num()!=1 || Units(Guest,Cup->TableKind) || !Approach(World,Pawn,*Cup))
                        return Refuse(World,TEXT("second cup lost"));
                    Host.ServerEmptyShelf(Cup);
                    SharedAt=Now;
                    return false;
                }
                if (Now-SharedAt<2.) return false;
                Host.ServerEmptyShelf(Cup);
                if (!Cup->Stock.IsEmpty() || Units(Host,Cup->TableKind)!=1 || Units(Guest,Cup->TableKind))
                    return Refuse(World,TEXT("shared access"));
                UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT pair first=%d second=%d full=1 shared=1"),
                    int32(Target->TableKind),int32(Cup->TableKind));
            }
            UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT consumed=%d remaining=0"),Credential);
            return true;
        }

        void Step(UWorld& World)
        {
            auto* PC=Cast<APryorsPlayerController>(World.GetFirstPlayerController());
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || World.GetTimeSeconds()<2.) return;
            if (World.GetNetMode()==NM_Client)
            {
                // Repeat a real client RPC during the gesture and after removal.
                if (!Target.IsValid())
                    for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
                        if (It->TableKind && It->FindShown(Id) && It->GetRootComponent()->IsVisible() && It->CanReach(*Pawn))
                        {
                            Target=*It;
                            if (const auto* Local=PryorsPortoFinds::Find(It->TableKind))
                            {
                                const auto* Key=PryorsPortoKeys::ForSite(Local->Site);
                                if (!Key || It->Title!=Key->LockedTitle) { Refuse(World,TEXT("lock caption")); return; }
                                UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT remote_locked=%d"),int32(Key->Kind));
                            }
                            UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT remote_request id=%d kind=%d"),Id,int32(It->TableKind));
                            break;
                        }
                auto* Remote=Target.Get();
                if (!Remote) return;
                PC->ServerEmptyShelf(Remote);
                if (Remote->FindShown(Id) || !Remote->bBare || Remote->GetRootComponent()->IsVisible()) return;
                UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT remote_removed kind=%d id=%d"),int32(Remote->TableKind),Id);
                World.GetTimerManager().ClearTimer(Timer);
                return;
            }
            if (!Target.IsValid())
            {
                for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
                {
                    if (!It->TableKind || It->Stock.Num()!=1 || (RequestedKind && It->TableKind!=RequestedKind)) continue;
                    const FVector P=It->GetActorLocation();
                    if (!Tops.ContainsByPredicate([&](const FVector& Top){return FVector::DistSquared(P,Top)<FMath::Square(32.);})
                        || !Approach(World,*Pawn,**It)) continue;
                    Target=*It;
                    Id=It->Stock[0].Id;
                    UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT reachable kind=%d id=%d site=%s"),int32(It->TableKind),Id,*Site);
                    return;
                }
                UE_LOG(LogTemp,Error,TEXT("PORTO_LOOT no reachable target at %s"),*Site);
                World.GetTimerManager().ClearTimer(Timer);
                return;
            }
            if (World.GetNumPlayerControllers()!=2) return;
            APryorsPlayerController* Guest=nullptr;
            for (auto Controller=World.GetPlayerControllerIterator();Controller;++Controller)
                if (Controller->Get()!=PC) Guest=Cast<APryorsPlayerController>(Controller->Get());
            auto* Other=Guest ? Cast<APryorsCharacter>(Guest->GetPawn()) : nullptr;
            if (!Other) return;
            auto* Item=Target.Get();
            if (!bPlaced)
            {
                if (!PrepareAccess(World,*PC,*Guest,*Other,*Item)) return;
                if (!Approach(World,*Other,*Item)) return;
                HostBefore=Units(*PC,Item->TableKind);
                GuestBefore=Units(*Guest,Item->TableKind);
                bPlaced=true;
            }
            if (!Item->Stock.IsEmpty())
            {
                if (!Item->CanReach(*Other)) Approach(World,*Other,*Item);
                return;
            }
            // The guest already took this ID. Neither peer may receive it again.
            if (!CheckAt) CheckAt=World.GetTimeSeconds()+3.;
            PC->ServerEmptyShelf(Item);
            if (World.GetTimeSeconds()<CheckAt) return;
            if (!VerifyAccess(World,*PC,*Guest,*Pawn,*Other)) return;
            const int32 HostDelta=Units(*PC,Item->TableKind)-HostBefore;
            const int32 GuestDelta=Units(*Guest,Item->TableKind)-GuestBefore;
            UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT pickup kind=%d delta=%d empty=%d reachable=%d id=%d host=%d guest=%d"),
                int32(Item->TableKind),GuestDelta+HostDelta,int32(Item->Stock.IsEmpty()),
                int32(Item->CanReach(*Pawn) || Item->CanReach(*Other)),Id,HostDelta,GuestDelta);
            World.GetTimerManager().ClearTimer(Timer);
        }
    };

    // Standalone Development visit. Use normal field requests and the contact callback.
    struct FBuyerVisit
    {
        FTimerHandle Timer;
        TArray<TWeakObjectPtr<APryorsPortoSale>> Stops;
        int32 Index=0,Phase=0,Request=8200,Before=0,Quote=0;
        double Until=0;

        void Step(UWorld& World)
        {
            auto* PC=Cast<APryorsPlayerController>(World.GetFirstPlayerController());
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            const double Now=World.GetTimeSeconds();
            if (!Pawn || !PC->FieldReady() || Now<4.) return;
            const auto Fail=[&](const TCHAR* Detail)
            {
                UE_LOG(LogTemp,Error,TEXT("PORTO_BUYER FAIL stop=%d phase=%d %s"),Index,Phase,Detail);
                World.GetTimerManager().ClearTimer(Timer);
                FPlatformMisc::RequestExit(false);
            };
            if (Stops.IsEmpty())
            {
                int32 CargoCount=0;
                for (TActorIterator<APryorsPortoSale> It(&World);It;++It)
                {
                    Stops.Add(*It);
                    if (It->bCargo) ++CargoCount;
                }
                if (Stops.Num()!=6 || CargoCount!=2) return Fail(TEXT("buyer count"));
            }
            if (Index==Stops.Num())
            {
                UE_LOG(LogTemp,Display,TEXT("PORTO_BUYER PASS stops=%d"),Index);
                World.GetTimerManager().ClearTimer(Timer);
                FPlatformMisc::RequestExit(false);
                return;
            }
            auto* Target=Stops[Index].Get();
            if (!Target) return Fail(TEXT("lost counter"));
            const auto Stand=[&](const FVector& Local)
            {
                const FRotator Facing(0,Target->GetActorRotation().Yaw+180,0);
                Pawn->SetActorLocationAndRotation(Target->GetActorTransform().TransformPosition(Local),Facing,
                    false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(Facing);
                Until=Now+6.;
                ++Phase;
            };
            if (Phase==0)
            {
                Stand(FVector(145,0,96));
                return;
            }
            if (Now>Until) return Fail(TEXT("timeout"));
            if (Phase==1)
            {
                if (PryorsPortoSales::Post(*Pawn)!=Target) return;
                const uint8 Kind=Target->bCargo ? PryorsPortoSales::CargoKind : 130;
                if (!PC->GrantHeistItem(Kind)) return Fail(TEXT("test item"));
                const auto* Item=PC->SeizablePack().FindByPredicate([Kind](const FPryorsFieldItem& Entry)
                    { return Entry.Kind==Kind && !Entry.bPersonal; });
                if (!Item) return Fail(TEXT("inventory"));
                const int32 Other=Target->bCargo ? PryorsPortoSales::Inventory : PryorsPortoSales::Cargo;
                Quote=PryorsFieldGrid::FencePrice(*Item,PryorsPortoSales::PriceList(*Pawn),1);
                if (Quote<=0 || PryorsFieldGrid::FencePrice(*Item,Other,1)) return Fail(TEXT("category"));
                const int32 ItemId=Item->Id;
                const int32 Prior=FRun::Units(*PC,Kind);
                Before=PC->PocketCash();
                PC->ServerFieldAccess(++Request,uint8(PryorsInventory::EMode::Player),Target);
                PC->ServerFence(Request,{ItemId},Quote+1,{1});
                if (Target->Payment || FRun::Units(*PC,Kind)!=Prior) return Fail(TEXT("wrong quote accepted"));
                PC->ServerFence(Request,{ItemId},Quote,{1});
                if (Target->Payment!=Quote || FRun::Units(*PC,Kind)!=Prior-1 || PC->PocketCash()!=Before)
                    return Fail(TEXT("sale"));
                PC->ServerFieldAccess(++Request,0,nullptr);
                for (auto& Stop:Stops)
                    if (Stop.Get()!=Target && Stop->Payment) return Fail(TEXT("crossed payments"));
                Stand(FVector(200,-206,96));
                return;
            }
            if (Phase==2)
            {
                if (PryorsPortoSales::CashAt(*Pawn)!=Target || !PC->CanReachNow(*Pawn)) return;
                PC->ServerFieldAccess(++Request,PryorsPortoSales::CollectRequest,Target);
                ++Phase;
                return;
            }
            if (Target->Payment) return;
            PC->ServerFieldAccess(++Request,PryorsPortoSales::CollectRequest,Target);
            if (PC->PocketCash()!=Before+Quote) return Fail(TEXT("cash delta"));
            UE_LOG(LogTemp,Display,TEXT("PORTO_BUYER sold=%d cargo=%d paid=%d"),Index,int32(Target->bCargo),Quote);
            ++Index;
            Phase=0;
        }
    };

    void Start(UWorld& World,const TMap<FName,TArray<FVector>>& Sites)
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("unattended"))) return;
        if (World.GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("PryorsPortoSaleCheck")))
        {
            auto CheckBuyers=MakeShared<FBuyerVisit>();
            World.GetTimerManager().SetTimer(CheckBuyers->Timer,FTimerDelegate::CreateWeakLambda(&World,
                [CheckBuyers,&World](){CheckBuyers->Step(World);}),.25f,true);
            return;
        }
        auto Run=MakeShared<FRun>();
        if (World.GetNetMode()==NM_Client)
        {
            if (!FParse::Value(FCommandLine::Get(),TEXT("PryorsPortoLootId="),Run->Id) || !Run->Id) return;
        }
        else
        {
            FParse::Value(FCommandLine::Get(),TEXT("PryorsPortoLootKind="),Run->RequestedKind);
            if (!FParse::Value(FCommandLine::Get(),TEXT("PryorsPortoLootSite="),Run->Site) && Run->RequestedKind)
            {
                for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
                {
                    if (It->TableKind!=Run->RequestedKind) continue;
                    const FVector P=It->GetActorLocation();
                    for (const auto& Pair:Sites)
                        if (Pair.Value.ContainsByPredicate([&](const FVector& Top)
                            { return FVector::DistSquared(P,Top)<FMath::Square(32.); }))
                            Run->Site=Pair.Key.ToString();
                }
            }
            else if (Run->Site.IsEmpty())
            {
                Run->Site=TEXT("Site01");
                for (const auto& Pair:Sites)
                    if (Pair.Key.ToString().StartsWith(TEXT("PortoStock"))) { Run->Site=Pair.Key.ToString(); break; }
            }
            if (const auto* Points=Sites.Find(FName(*Run->Site))) Run->Tops=*Points;
        }
        World.GetTimerManager().SetTimer(Run->Timer,FTimerDelegate::CreateWeakLambda(&World,
            [Run,&World](){Run->Step(World);}),.25f,true);
    }
}
#endif
