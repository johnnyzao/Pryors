#include "PryorsFieldCache.h"
#include "Engine/GameViewportClient.h"
#include "InputKeyEventArgs.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsGameMode.h"
#include "PryorsTrade.h"
#include "Components/InstancedStaticMeshComponent.h"

// Only under -PryorsDamageNet -PryorsDropNet in the local TestZone test room.
static void TickDropNet(APryorsCharacter& Runner)
{
    using namespace PryorsFieldInventoryUI;
    UWorld* World=Runner.GetWorld();
    auto* PC=Cast<APryorsPlayerController>(Runner.GetController());
    if (!PC || !Runner.IsLocallyControlled() || !PC->FieldReady()) return;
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
