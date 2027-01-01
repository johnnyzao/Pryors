#include "PryorsFieldCache.h"
#include "PryorsFieldProbe.h"
#include "Engine/GameViewportClient.h"
#include "InputKeyEventArgs.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsGameMode.h"
#include "PryorsTrade.h"
#include "Components/InstancedStaticMeshComponent.h"

// One remote player, one server-owned cache. Only the server creates items.
static void TickMountNet(APryorsCharacter& Runner,APryorsPlayerController& PC)
{
    using namespace PryorsFieldInventoryUI;
    UWorld* World=Runner.GetWorld();
    if (!World->GetMapName().EndsWith(TEXT("TestZone"))) return;
    FString Bind;
    if (World->GetNetMode()==NM_ListenServer &&
        (!FParse::Value(FCommandLine::Get(),TEXT("MULTIHOME="),Bind) || Bind!=TEXT("127.0.0.1"))) return;
    if (World->GetNetMode()==NM_Client && World->URL.Host!=TEXT("127.0.0.1")) return;
    static int32 Phase=0;
    if (Phase==3) return;
    if (World->GetNetMode()==NM_ListenServer)
    {
        static TWeakObjectPtr<APryorsFieldCache> Cache;
        static int32 Original=0;
        for (TActorIterator<APryorsCharacter> It(World);It;++It)
        {
            auto* Guest=Cast<APryorsPlayerController>(It->GetController());
            if (!Guest || Guest==&PC || !Guest->FieldReady() || !It->OnFootNow()) continue;
            if (!Phase)
            {
                static const double Start=World->GetTimeSeconds();
                if (World->GetTimeSeconds()-Start<4.) return;
                for (const auto& Entry:Guest->EquippedKit()) if (Entry.Cell==0) Original=Entry.Id;
                if (!Original) return;
                FPryorsFieldItem Gun{940003,PryorsFieldGrid::WeaponBase+2,0,false};
                Gun.Loaded=2;
                Cache=APryorsFieldCache::Create(*World,APryorsFieldCache::Person,
                    It->GetActorLocation()+It->GetActorForwardVector()*100-FVector(0,0,50),TEXT("Mount test"),{Gun});
                Phase=1;
                UE_LOG(LogTemp,Display,TEXT("MOUNT_NET original=%d"),Original);
            }
            if (Cache.IsValid() && Cache->Stock.Num()==1 && Cache->Stock[0].Id==Original &&
                It->PrimaryDesign==2 && It->Charge==2)
            {
                UE_LOG(LogTemp,Display,TEXT("MOUNT_NET server returned=%d rounds=2"),Original);
                Phase=3;
            }
        }
        return;
    }
    if (World->GetNetMode()!=NM_Client) return;
    static int32 Before=0,MountTicket=0;
    const auto View=PC.FieldView();
    if (!Phase)
    {
        for (const auto& Entry:PC.EquippedKit()) if (Entry.Cell==0) Before=Entry.Id;
        if (!Before) return;
        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
            if (It->Title==TEXT("Mount test") && It->CanReach(Runner))
            {
                MountTicket=PryorsFieldProbe::OpenBag(PC,*It);
                Phase=1;
                return;
            }
    }
    if (View.Mode!=EMode::Loot || View.External.Num()!=1) return;
    if (Phase==1 && View.External[0].Id==940003)
    {
        PC.ServerFieldMove(MountTicket,940003,uint8(EZone::Equipment),0);
        PC.ServerFieldMove(MountTicket,940003,uint8(EZone::Equipment),0);
        Phase=2;
    }
    if (Phase==2 && View.External[0].Id==Before && Runner.PrimaryDesign==2 && Runner.Charge==2)
        for (const auto& Entry:PC.EquippedKit()) if (Entry.Cell==0 && Entry.Id==940003)
        {
            UE_LOG(LogTemp,Display,TEXT("MOUNT_NET client returned=%d rounds=2"),Before);
            Phase=3;
        }
}

// Both clients request the same last item after both panels have received it.
static void TickLastBag(APryorsCharacter& Runner,APryorsPlayerController& PC)
{
    using namespace PryorsFieldInventoryUI;
    UWorld* World=Runner.GetWorld();
    static int32 Phase=0,Ticket=0,LastId=0;
    if (Phase==3 || !World->GetMapName().EndsWith(TEXT("TestZone"))) return;
    if (World->GetNetMode()==NM_ListenServer)
    {
        FString Bind;
        if (!FParse::Value(FCommandLine::Get(),TEXT("MULTIHOME="),Bind) || Bind!=TEXT("127.0.0.1")) return;
        TArray<APryorsPlayerController*> Guests;
        for (TActorIterator<APryorsPlayerController> It(World);It;++It)
            if (*It!=&PC && It->FieldReady() && Cast<APryorsCharacter>(It->GetPawn())) Guests.Add(*It);
        if (Guests.Num()!=2) return;
        if (!Phase)
        {
            static const double Start=World->GetTimeSeconds();
            if (World->GetTimeSeconds()-Start<5.) return;
            for (int32 I=0;I<2;++I)
            {
                auto* Body=CastChecked<APryorsCharacter>(Guests[I]->GetPawn());
                Guests[I]->ClearFieldLoot(Body,false,true);
                Body->SetActorLocation(Runner.GetActorLocation()+FVector(100,I ? 90 : -90,0),false,nullptr,ETeleportType::TeleportPhysics);
            }
            World->GetAuthGameMode<APryorsGameMode>()->Eliminate(&Runner);
            Phase=1;
        }
    }
    else if (World->GetNetMode()!=NM_Client || World->URL.Host!=TEXT("127.0.0.1")) return;
    APryorsFieldCache* Bag=nullptr;
    for (TActorIterator<APryorsFieldCache> It(World);It;++It)
        if (It->Kind==APryorsFieldCache::Person)
        {
            if (Bag) { UE_LOG(LogTemp,Error,TEXT("LAST_BAG duplicate")); Phase=3; return; }
            Bag=*It;
        }
    if (World->GetNetMode()==NM_ListenServer)
    {
        if (Phase==1 && Bag)
        {
            // Simulate previous looting, leaving one non-stackable item.
            const auto* Vest=Bag->Stock.FindByPredicate([](const auto& Entry){return PryorsFieldGrid::IsVest(Entry.Kind);});
            if (!Vest) return;
            LastId=Vest->Id;
            Bag->Stock.RemoveAll([](const auto& Entry){return Entry.Id!=LastId;});
            Bag->RevealAll();
            UE_LOG(LogTemp,Display,TEXT("LAST_BAG one id=%d"),LastId);
            Phase=2;
        }
        else if (Phase==2 && !Bag)
        {
            int32 Owners=0;
            for (TActorIterator<APryorsPlayerController> It(World);It;++It)
                for (const auto& Item : It->SeizablePack()) if (Item.Id==LastId) ++Owners;
            UE_LOG(LogTemp,Display,TEXT("LAST_BAG removed owners=%d"),Owners);
            Phase=3;
        }
        return;
    }
    if (!Phase && Bag && Bag->CanReach(Runner))
    {
        Ticket=PryorsFieldProbe::OpenBag(PC,Bag);
        Phase=1;
    }
    if (!Phase) return;
    const auto View=PC.FieldView();
    if (Phase==1 && Bag && View.Mode==EMode::Loot && View.External.Num()==1 && PC.bShowMouseCursor)
    {
        LastId=View.External[0].Id;
        UE_LOG(LogTemp,Display,TEXT("LAST_BAG open id=%d"),LastId);
        Phase=2;
    }
    if (Phase!=2) return;
    static bool Sent=false;
    FString Folder;
    if (!Sent && FParse::Value(FCommandLine::Get(),TEXT("DropFolder="),Folder) &&
        FPaths::FileExists(FPaths::Combine(Folder,TEXT("take.flag"))))
    {
        Sent=true;
        PC.ServerFieldMove(Ticket,LastId,uint8(EZone::Pack),INDEX_NONE);
    }
    if (!Bag && !PC.FieldOpen() && !PC.bShowMouseCursor && !View.Dragged)
    {
        static const double Closed=World->GetTimeSeconds();
        if (World->GetTimeSeconds()-Closed<1.) return;
        const bool Kept=PC.SeizablePack().ContainsByPredicate([](const auto& Item){return Item.Id==LastId;});
        UE_LOG(LogTemp,Display,TEXT("LAST_BAG closed kept=%d"),int32(Kept));
        Phase=3;
    }
}

// Only under -PryorsDamageNet -PryorsDropNet in the local TestZone test room.
static void TickDropNet(APryorsCharacter& Runner)
{
    using namespace PryorsFieldInventoryUI;
    UWorld* World=Runner.GetWorld();
    auto* PC=Cast<APryorsPlayerController>(Runner.GetController());
    if (!PC || !Runner.IsLocallyControlled() || !PC->FieldReady()) return;
    if (FParse::Param(FCommandLine::Get(),TEXT("LastBag"))) return TickLastBag(Runner,*PC);
    if (FParse::Param(FCommandLine::Get(),TEXT("PryorsMountNet"))) return TickMountNet(Runner,*PC);
    const double Now=World->GetTimeSeconds();
    static double At=0;
    static int32 Step=0;
    static TWeakObjectPtr<ACameraActor> Camera;
    if (Now<At) return;
    if (World->GetNetMode()==NM_ListenServer && Step==0)
    {
        for (TActorIterator<APryorsCharacter> It(World);It;++It)
        {
            auto* Other=Cast<APryorsPlayerController>(It->GetController());
            if (!Other || Other==PC || !Other->FieldReady() || !It->OnFootNow()) continue;
            if (!At) { At=Now+6; return; }
            Other->ClearFieldLoot(*It,false,true);
            It->SetActorLocation(Runner.GetActorLocation()+FVector(145,0,0),false,nullptr,ETeleportType::TeleportPhysics);
            // Use the ordinary room path, even when there are no notes in the pack.
            Step=1;
            World->GetAuthGameMode<APryorsGameMode>()->Eliminate(&Runner);
            UE_LOG(LogTemp,Display,TEXT("DROP_NET death=%d"),int32(Runner.Out()));
            return;
        }
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("BagExpiry")))
    {
        static double Deadline=0,LastSeen=0,AbsentSince=0;
        static TWeakObjectPtr<APryorsFieldCache> Tracked;
        static int32 Next=240;
        if (Step==9) return;
        const double ServerTime=World->GetGameState()->GetServerWorldTimeSeconds();
        APryorsFieldCache* Bag=nullptr;
        for (TActorIterator<APryorsFieldCache> Box(World);Box;++Box)
            if (Box->Kind==APryorsFieldCache::Person)
            {
                if (Bag) { UE_LOG(LogTemp,Error,TEXT("EXPIRY duplicate")); Step=9; return; }
                Bag=*Box;
            }
        if (Bag && Bag->HasAuthority())
        {
            // Keep each arriving observer within the replication radius, including late joins.
            for (TActorIterator<APryorsCharacter> Pawn(World);Pawn;++Pawn)
                if (*Pawn!=&Runner && Cast<APryorsPlayerController>(Pawn->GetController()) &&
                    FVector::DistSquared(Pawn->GetActorLocation(),Bag->GetActorLocation())>FMath::Square(500.))
                    Pawn->SetActorLocation(Bag->GetActorLocation()+FVector(-145,100,96),false,nullptr,ETeleportType::TeleportPhysics);
        }
        if (Bag && !Deadline && Bag->BagExpiresAt>0)
        {
            Deadline=Bag->BagExpiresAt;
            Tracked=Bag;
            UE_LOG(LogTemp,Display,TEXT("EXPIRY joined deadline=%.3f left=%.3f"),Deadline,Deadline-ServerTime);
        }
        if (!Deadline) return;
        if (Bag)
        {
            if (Bag!=Tracked.Get() || Bag->BagExpiresAt!=Deadline || AbsentSince)
            {
                UE_LOG(LogTemp,Error,TEXT("EXPIRY changed"));
                Step=9;
                return;
            }
            LastSeen=ServerTime;
            if (Deadline-ServerTime<=Next && Next>0)
            {
                UE_LOG(LogTemp,Display,TEXT("EXPIRY present left=%.3f"),Deadline-ServerTime);
                Next=Next>60 ? Next-60 : (Next==60 ? 5 : 0);
            }
        }
        else if (!AbsentSince)
        {
            AbsentSince=ServerTime;
            UE_LOG(LogTemp,Display,TEXT("EXPIRY removed offset=%.3f last=%.3f"),AbsentSince-Deadline,LastSeen-Deadline);
        }
        else if (ServerTime-AbsentSince>=5.)
        {
            const bool Passed=!Tracked.IsValid() && LastSeen>=Deadline-2. && AbsentSince<=Deadline+2.;
            UE_LOG(LogTemp,Display,TEXT("EXPIRY stable=%d"),int32(Passed));
            Step=9;
        }
        return;
    }
    for (TActorIterator<APryorsFieldCache> It(World);It;++It)
    {
        if (It->Kind!=APryorsFieldCache::Person) continue;
        auto* Mesh=CastChecked<UStaticMeshComponent>(It->GetRootComponent());
        if (World->GetNetMode()==NM_ListenServer)
        {
            static int32 Count=0;
            const int32 Current=PryorsFieldGrid::Units(It->Stock,PryorsTrade::MedicKit);
            if (Current!=Count)
            {
                UE_LOG(LogTemp,Display,TEXT("DROP_NET server kits=%d mesh=%s"),Current,*GetNameSafe(Mesh->GetStaticMesh()));
                Count=Current;
            }
            return;
        }
        if (World->GetNetMode()!=NM_Client || Step>=5) return;
        if (!Step)
        {
            if (!It->CanReach(Runner)) return;
            const double Remaining=It->BagExpiresAt-World->GetGameState()->GetServerWorldTimeSeconds();
            UE_LOG(LogTemp,Display,TEXT("DROP_NET timer=%d"),int32(Remaining>280. && Remaining<=301.));
            auto* Notes=It->FindComponentByClass<UInstancedStaticMeshComponent>();
            if (!Notes || Notes->GetInstanceCount()!=18 || GetNameSafe(Notes->GetStaticMesh())!=TEXT("SM_CashStack")) return;
            UE_LOG(LogTemp,Display,TEXT("DROP_NET cash=SM_CashStack instances=%d"),Notes->GetInstanceCount());
            UE_LOG(LogTemp,Display,TEXT("DROP_NET client mesh=%s slots=%d reach=1 pos=%s"),
                *GetNameSafe(Mesh->GetStaticMesh()),Mesh->GetNumMaterials(),*It->GetActorLocation().ToString());
            Camera=World->SpawnActor<ACameraActor>();
            if (!Camera.IsValid()) return;
            Camera->GetCameraComponent()->SetFieldOfView(56);
            PC->SetViewTarget(Camera.Get());
            Step=1;
        }
        if (Step==1)
        {
            static const FVector Views[]={{32,-55,49},{-32,55,49},{0,0,82},{0,-78,2},{0,78,2},
                {72,0,4},{-72,0,4},{35,-130,98},{75,-330,160},{130,-650,240}};
            static int32 Frame=0;
            if (!Camera.IsValid()) return;
            const FVector Aim=It->GetActorLocation()+FVector(0,0,10);
            if (Frame%2==0)
            {
                const FVector Eye=Aim+It->GetActorTransform().TransformVectorNoScale(Views[Frame/2]);
                Camera->SetActorLocationAndRotation(Eye,(Aim-Eye).Rotation());
                At=Now+(Frame==0 ? 3. : .45);
                ++Frame;
                return;
            }
            FString Folder;
            FParse::Value(FCommandLine::Get(),TEXT("DropFolder="),Folder);
            const FString File=Frame==1 ? FString(TEXT("duffel.png")) : FString::Printf(TEXT("angle%d.png"),Frame/2);
            FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,File),false,false);
            if (++Frame==2*UE_ARRAY_COUNT(Views)) Step=2;
            At=Now+.25;
            return;
        }
        if (Step==2)
        {
            // The final camera view aims at the bag. Exercise the normal interaction binding.
            for (const auto Event : {IE_Pressed,IE_Released})
                PC->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                    EKeys::E,Event,Event==IE_Pressed ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            PC->SetViewTarget(&Runner);
            if (Camera.IsValid()) Camera->Destroy();
            Step=3;
            At=Now+1;
            return;
        }
        const auto View=PC->FieldView();
        if (View.Mode!=EMode::Loot) return;
        const FString Name=PryorsFieldGrid::Describe(PryorsTrade::MedicKit).Name;
        if (Step==3)
        {
            for (const auto& Item:View.External)
                if (Item.Name==Name)
                {
                    UE_LOG(LogTemp,Display,TEXT("DROP_NET opened kits=%d"),Item.Count);
                    PC->ServerFieldMove(1,Item.Id,uint8(EZone::Pack),INDEX_NONE);
                    Step=4;
                    return;
                }
        }
        else if (Step==4)
        {
            for (const auto& Item:View.External) if (Item.Name==Name) return;
            for (const auto& Item:View.Pack)
                if (Item.Name==Name)
                {
                    UE_LOG(LogTemp,Display,TEXT("DROP_NET collected kits=%d"),Item.Count);
                    Step=5;
                    return;
                }
        }
    }
}
