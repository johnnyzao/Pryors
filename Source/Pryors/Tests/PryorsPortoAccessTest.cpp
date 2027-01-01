#include "PryorsPortoLoot.h"

#if !UE_BUILD_SHIPPING
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsInventoryTypes.h"
#include "PryorsPortoItems.h"
#include "PryorsPortoSales.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "TimerManager.h"

namespace PortoAccessTest
{
    using namespace PryorsPortoItems;
    constexpr uint8 Loot=uint8(PryorsInventory::EMode::Loot),Pack=uint8(PryorsInventory::EZone::Pack);
    constexpr uint8 Route[]={R02,W03};

    // Assisted standing positions only. Access, reveal, debit and transfer
    // all go through the same authority functions as ordinary gameplay.
    static bool Approach(APryorsCharacter& Runner,APryorsFieldCache& Box)
    {
        const auto Move=[&](const FVector& Point)
        {
            const FRotator Facing(0,(Box.Handle()-Point).Rotation().Yaw,0);
            if (!Runner.TeleportTo(Point,Facing)) return false;
            Runner.GetCharacterMovement()->StopMovementImmediately();
            return Box.CanReach(Runner);
        };
        if (const auto* Lock=Cast<APryorsPortoLock>(&Box); Lock && Move(Lock->Approach)) return true;
        const FVector At=Box.Handle();
        FCollisionQueryParams Query(SCENE_QUERY_STAT(PortoAccessVisit),false,&Runner);
        for (double Radius:{112.,150.,90.,175.})
        for (int32 I=0;I<16;++I)
        {
            const FVector Side=At+FRotator(0,I*22.5,0).Vector()*Radius;
            FHitResult Hit;
            if (!Runner.GetWorld()->LineTraceSingleByChannel(Hit,Side+FVector(0,0,10),Side-FVector(0,0,190),
                ECC_Pawn,Query) || Hit.ImpactPoint.Z>At.Z-5 || Hit.ImpactNormal.Z<.95 ||
                Cast<APryorsFieldCache>(Hit.GetActor())) continue;
            if (Move(Hit.ImpactPoint+FVector(0,0,97))) return true;
        }
        return false;
    }

    static int32 Count(const APryorsPlayerController& PC,uint8 Kind)
    {
        return PryorsFieldGrid::Units(PC.SeizablePack(),Kind);
    }

    static int32 Physical(const APryorsFieldCache& Box,uint8 Kind)
    {
        const auto* Item=Box.Stock.FindByPredicate([Kind](const FPryorsFieldItem& Each){return Each.Kind==Kind;});
        return Item ? Item->Id : 0;
    }

    struct FCheck
    {
        FTimerHandle Timer;
        TMap<uint8,TWeakObjectPtr<APryorsPortoLock>> Locks;
        TWeakObjectPtr<APryorsFieldCache> Main,Spare;
        int32 Phase=0,Index=0,Request=9800;
        double Deadline=0;

        void Fail(UWorld& World,const TCHAR* Why)
        {
            UE_LOG(LogTemp,Error,TEXT("PORTO_ACCESS FAIL phase=%d step=%d reason=%s"),Phase,Index,Why);
            World.GetTimerManager().ClearTimer(Timer);
        }

        bool Inspect(UWorld& World,APryorsCharacter& Runner)
        {
            TSet<int32> Ids;
            TMap<uint8,int32> Seen;
            int32 Leads=0,Reached=0;
            TMap<uint8,uint8> Parents;
            TSet<int32> Buildings;
            for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
            {
                auto* Lock=Cast<APryorsPortoLock>(*It);
                bool bReward=false,bSource=false,bHasKey=false;
                for (const auto& Entry:It->Stock)
                {
                    const auto* Row=Find(Entry.Kind);
                    if (!Row)
                    {
                        bReward|=PryorsFieldGrid::SaleValue(Entry)>0;
                        continue;
                    }
                    bSource=true;
                    if (!Entry.Id || Entry.Count!=1 || Entry.bAdminSample || Entry.bPersonal || Ids.Contains(Entry.Id) ||
                        PryorsFieldGrid::FencePrice(Entry,PryorsPortoSales::Inventory,1)!=Row->Value) return false;
                    Ids.Add(Entry.Id);
                    ++Seen.FindOrAdd(Entry.Kind);
                    if (Row->Lead)
                    {
                        const auto* Lead=Find(Row->Lead);
                        if (!Lead || Lead->Source!=Row->Source || !IsCredential(Lead->Kind) ||
                            IsCredential(Row->Kind)) return false;
                        ++Leads;
                    }
                    if (!IsCredential(Row->Kind))
                    {
                        if (!Lock || Row->Source!=Lock->AccessKind) return false;
                        continue;
                    }
                    if (bHasKey) return false;
                    bHasKey=true;
                    if (Lock) Parents.Add(Row->Kind,Lock->AccessKind);
                    else
                    {
                        if ((It->HeistSite==0 && It->FurnitureIndex!=1 && It->FurnitureIndex!=2) || It->bBare) return false;
                        Buildings.Add(It->HeistSite);
                        if (Row->Kind==R02)
                        {
                            if (!Main.IsValid()) Main=*It;
                            else Spare=*It;
                        }
                    }
                    UE_LOG(LogTemp,Display,TEXT("PORTO_ACCESS hiding=%s site=%d piece=%d parent=%d"),
                        Row->Ref,int32(It->HeistSite),int32(It->FurnitureIndex),Lock ? int32(Lock->AccessKind) : 0);
                }
                if (bSource || Lock)
                {
                    if (It->FurnitureState || It->OpenSeconds()<=0 || !Approach(Runner,**It))
                    {
                        UE_LOG(LogTemp,Error,TEXT("PORTO_ACCESS unreachable=%s"),*It->Title);
                        return false;
                    }
                    if (!Lock) continue;
                    FVector Pin;
                    if (!bReward || Locks.Contains(Lock->AccessKind) ||
                        !UPryorsPortoLoot::Destination(&World,Lock->AccessKind,Pin) ||
                        !Pin.Equals(Lock->GetActorLocation(),1.)) return false;
                    Locks.Add(Lock->AccessKind,Lock);
                    ++Reached;
                }
            }
            for (const FItem& Item:Items)
                if (Seen.FindRef(Item.Kind)!=(Item.Kind==R02 ? 2 : 1))
                {
                    UE_LOG(LogTemp,Error,TEXT("PORTO_ACCESS bad_count=%s actual=%d"),Item.Ref,Seen.FindRef(Item.Kind));
                    return false;
                }
            for (const auto& Edge:Parents)
            {
                uint8 Cursor=Edge.Key;
                for (int32 Depth=0;Parents.Contains(Cursor);++Depth)
                {
                    if (Depth>=KeyCount) return false;
                    Cursor=Parents.FindChecked(Cursor);
                }
            }
            if (Buildings.Num()<3 || !Main.IsValid() || !Spare.IsValid() ||
                Main->HeistSite==Spare->HeistSite) return false;
            UE_LOG(LogTemp,Display,TEXT("PORTO_ACCESS inspected=%d physical=%d reachable=%d leads=%d"),
                Seen.Num(),Ids.Num(),Reached,Leads);
            return Main.IsValid() && Spare.IsValid() && Reached==KeyCount && Leads==6 && Ids.Num()==61;
        }

        static bool Take(APryorsPlayerController& PC,APryorsFieldCache& Box,int32 Number,uint8 Kind)
        {
            const int32 Id=Physical(Box,Kind);
            if (!Id || Box.IsHidden(Id) || Count(PC,Kind)) return false;
            PC.ServerFieldMove(Number,Id,Pack,INDEX_NONE);
            PC.ServerFieldMove(Number,Id,Pack,INDEX_NONE);
            return Count(PC,Kind)==1 && !Physical(Box,Kind);
        }

        void Step(UWorld& World)
        {
            auto* PC=Cast<APryorsPlayerController>(World.GetFirstPlayerController());
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Runner || World.GetTimeSeconds()<3.) return;
            if (World.GetNetMode()==NM_Client)
            {
                for (int32 I=0;I<KeyCount;++I)
                {
                    FVector Pin;
                    if (!UPryorsPortoLoot::Destination(&World,First+I,Pin)) return;
                }
                if (!Phase)
                {
                    UE_LOG(LogTemp,Display,TEXT("PORTO_ACCESS guest_directory=24"));
                    Phase=1;
                }
                for (TActorIterator<APryorsPortoLock> It(&World);It;++It)
                    if (It->AccessKind==R02 && It->FurnitureState && It->Stock.IsEmpty() && Count(*PC,R02)==1)
                    {
                        UE_LOG(LogTemp,Display,TEXT("PORTO_ACCESS guest_open=1 retained=1 private_stock=1"));
                        World.GetTimerManager().ClearTimer(Timer);
                        return;
                    }
                return;
            }
            if (!PC->FieldReady()) return;
            if (!Phase)
            {
                if (!Inspect(World,*Runner)) return Fail(World,TEXT("stock or placement"));
                Phase=1;
                return;
            }
            APryorsPlayerController* Guest=nullptr;
            for (auto It=World.GetPlayerControllerIterator();It;++It)
                if (It->Get()!=PC) Guest=Cast<APryorsPlayerController>(It->Get());
            auto* Other=Guest ? Cast<APryorsCharacter>(Guest->GetPawn()) : nullptr;
            if (!Other || !Guest->FieldReady()) return;
            const double Now=World.GetTimeSeconds();
            if (Deadline && Now>Deadline) return Fail(World,TEXT("hold or reveal timeout"));
            auto* Box=Locks.FindChecked(Route[Index]).Get();
            if (!Box) return Fail(World,TEXT("lost lock"));
            if (Phase==1)
            {
                if (!Approach(*Runner,*Box)) return Fail(World,TEXT("first approach"));
                PC->ServerFieldAccess(++Request,Loot,Box);
                PC->ServerFieldMove(Request,Physical(*Box,W03),Pack,INDEX_NONE);
                if (Box->OpeningBy.IsValid() || Box->FurnitureState || Count(*PC,W03))
                    return Fail(World,TEXT("unkeyed access"));
                if (!Approach(*Runner,*Main) || !Approach(*Other,*Spare)) return Fail(World,TEXT("starters"));
                PC->ServerFieldAccess(++Request,Loot,Main.Get());
                Guest->ServerFieldAccess(Request,Loot,Spare.Get());
                Phase=2;
                Deadline=Now+35.;
                return;
            }
            if (Phase==2)
            {
                if (!Main->FurnitureState || !Spare->FurnitureState || Main->IsHidden(Physical(*Main,R02)) ||
                    Spare->IsHidden(Physical(*Spare,R02))) return;
                if (!Take(*PC,*Main,Request,R02) || !Take(*Guest,*Spare,Request,R02))
                    return Fail(World,TEXT("starter withdrawal"));
                PC->ServerFieldAccess(++Request,0,nullptr);
                Guest->ServerFieldAccess(Request,0,nullptr);
                Phase=3;
            }
            if (Phase==3)
            {
                if (Count(*PC,Route[Index])!=1 || !Approach(*Runner,*Box)) return Fail(World,TEXT("route approach"));
                if (!Index)
                {
                    PC->ServerFieldAccess(++Request,Loot,Box);
                    PC->ServerFieldAccess(++Request,0,nullptr);
                    if (Box->OpeningBy.IsValid() || Box->FurnitureState || Count(*PC,R02)!=1)
                        return Fail(World,TEXT("cancelled key"));
                    if (!Approach(*Other,*Box)) return Fail(World,TEXT("second operator"));
                }
                PC->ServerFieldAccess(++Request,Loot,Box);
                if (!Index) Guest->ServerFieldAccess(Request,Loot,Box);
                if (Box->OpeningBy.Get()!=PC) return Fail(World,TEXT("operator"));
                Deadline=Now+35.;
                Phase=4;
                return;
            }
            if (!Box->FurnitureState) return;
            if (Count(*PC,Route[Index]) || Count(*Guest,R02)!=1) return Fail(World,TEXT("credential balance"));
            const uint8 Next=Route[Index+1];
            if (Box->IsHidden(Physical(*Box,Next))) return;
            if (!Take(*PC,*Box,Request,Next)) return Fail(World,TEXT("next item"));
            PC->ServerFieldAccess(++Request,0,nullptr);
            if (!Index)
            {
                Guest->ServerFieldAccess(Request,Loot,Box);
                Guest->ServerFieldAccess(++Request,0,nullptr);
                if (Count(*Guest,R02)!=1) return Fail(World,TEXT("second opening consumed spare"));
            }
            UE_LOG(LogTemp,Display,TEXT("PORTO_ACCESS consumed=%s acquired=%s"),Find(Route[Index])->Ref,Find(Next)->Ref);
            if (++Index==UE_ARRAY_COUNT(Route)-1)
            {
                UE_LOG(LogTemp,Display,TEXT("PORTO_ACCESS PASS refused=1 cancelled=1 contested=1 opened=1 retained=1"));
                World.GetTimerManager().ClearTimer(Timer);
                return;
            }
            Phase=3;
        }
    };

    void Start(UWorld& World)
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("unattended"))) return;
        auto Check=MakeShared<FCheck>();
        World.GetTimerManager().SetTimer(Check->Timer,FTimerDelegate::CreateWeakLambda(&World,
            [Check,&World](){Check->Step(World);}),.2f,true);
    }
}
#endif
