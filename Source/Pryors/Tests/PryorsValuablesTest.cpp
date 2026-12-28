#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsWatchmakerPlan.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsFieldGrid.h"
#include "PryorsInteraction.h"
#include "PryorsLegendaryEntrance.h"
#include "PryorsValuables.h"
#include "PryorsValuablesPlan.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "UnrealClient.h"

namespace
{
    namespace Plan=PryorsValuablesPlan;
    constexpr int32 TableSlots=UE_ARRAY_COUNT(Plan::Items);
    static_assert(TableSlots>=2);

    FVector CollectorOrigin()
    {
        return FPryorsBlock::Origin+Plan::Centre;
    }

    void VisitCollector(APryorsPlayerController& PC,APryorsCharacter& Pawn)
    {
        Pawn.GetCharacterMovement()->StopMovementImmediately();
        Pawn.SetActorLocationAndRotation(CollectorOrigin()+FVector(0,-3820,110),FRotator(0,90,0),
            false,nullptr,ETeleportType::TeleportPhysics);
        PC.SetControlRotation(FRotator(6,90,0));
        UE_LOG(LogTemp,Display,TEXT("COLLECTOR_VISIT position=%s"),*Pawn.GetActorLocation().ToString());
    }

    void QueueCollectorVisit()
    {
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float)
        {
            if (!GEngine) return true;
            for (const FWorldContext& Context:GEngine->GetWorldContexts())
            {
                UWorld* World=Context.World();
                if (!World || Context.WorldType!=EWorldType::Game || World->GetTimeSeconds()<2.) continue;
                if (World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("TestZone"))) return false;
                auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
                auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
                if (!Pawn || !PC->FieldReady()) return World->GetTimeSeconds()<30.;
                VisitCollector(*PC,*Pawn);
                return false;
            }
            return true;
        }));
    }
    FAutoConsoleCommand CollectorVisit(TEXT("Pryors.Collector"),TEXT("Visit the Collector house in standalone TestZone."),
        FConsoleCommandDelegate::CreateStatic(&QueueCollectorVisit));

    // Test the actual placed actors. Only the starting positions, test wall and inspection camera are fixtures.
    struct FValuablesTest
    {
        enum EStep { Find, Street, Court, Facade, DoorStand, DoorAim, DoorUse, DoorCheck, FloorStand, FloorShot,
            InspectRooms, CaseStand, Obstruct, Blocked, Detail, Restore, Aim, Press, Release, Taken, Retry, ReleaseRetry, Inspect,
            Empty, VisitTable, TableDetail, TableRestore, TableAim, TablePress, TableRelease, TableTaken,
            Inventory, Backpack, Report, Done };
        EStep Step=Find;
        FString Folder;
        double Since=0.;
        TWeakObjectPtr<APryorsJewelleryCase> Case,Pair[2];
        TWeakObjectPtr<AActor> Wall;
        TWeakObjectPtr<APryorsLegendaryEntrance> Door,KeyStand;
        TWeakObjectPtr<ACameraActor> Camera;
        bool ShowHUD=true,Watchmaker=false;
        int32 DoorStep=0,FloorIndex=0,ViewIndex=0;
        bool Posed=false;
        int32 Picked=0;
        int32 StockIds[TableSlots]={};
        TArray<FPryorsFieldItem> CaseItems;

        void Finish(const TCHAR* Result)
        {
            UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES %s step=%d"),Result,int32(Step));
            Step=Done;
            FPlatformMisc::RequestExit(false);
        }

        static bool Visible(const UStaticMeshComponent* Part)
        {
            return Part && Part->IsRegistered() && Part->IsVisible() && !Part->bHiddenInGame && Part->GetStaticMesh();
        }

        static bool Carried(const APryorsPlayerController& PC,int32 Id,uint8 Kind,int32 Count)
        {
            return PC.SeizablePack().ContainsByPredicate([=](const auto& Item)
                { return Item.Id==Id && Item.Kind==Kind && Item.Count==Count; });
        }

        // Check the actual visible components, so an imported but unattached mesh cannot pass.
        bool CheckState(const APryorsPlayerController& PC,bool Full) const
        {
            const auto* Root=Cast<UStaticMeshComponent>(Case->GetRootComponent());
            const FString Base=TEXT("/Game/Pryors/Environments/Interiors/LegendaryValuables/SM_Valuables_");
            if (Case->AActor::IsHidden() || !Visible(Root) || !Root->GetComponentScale().Equals(FVector::OneVector,.01) ||
                Root->GetStaticMesh()->GetPathName()!=Base+TEXT("Case.SM_Valuables_Case")) return false;
            TInlineComponentArray<UStaticMeshComponent*> Parts(Case.Get());
            const int32 Count=Full ? 3 : 0;
            bool Ok=Case->Stock.Num()==Count && Case->Shown().Num()==Count && !PC.FieldOpen();
            for (const auto& Item:CaseItems)
            {
                const auto* Shown=Case->FindShown(Item.Id);
                Ok&=(Full ? Shown && Shown->Kind==Item.Kind : Carried(PC,Item.Id,Item.Kind,Item.Count));
            }
            struct FPiece { uint8 Kind; const TCHAR* Name; };
            constexpr FPiece Pieces[]={{65,TEXT("Watch")},{117,TEXT("Ring")},{120,TEXT("Necklace")}};
            for (const auto& Piece:Pieces)
            {
                const FString Path=Base+Piece.Name+TEXT(".SM_Valuables_")+Piece.Name;
                int32 Models=0;
                for (auto* Part:Parts)
                {
                    if (!Visible(Part) || Part->GetStaticMesh()->GetPathName()!=Path) continue;
                    ++Models;
                    Ok&=Part->GetAttachParent()==Root && Part->GetRelativeTransform().Equals(FTransform::Identity,.01);
                }
                const int32 Stock=PryorsFieldGrid::Units(Case->Stock,Piece.Kind);
                const int32 Pack=PryorsFieldGrid::Units(PC.SeizablePack(),Piece.Kind);
                Ok&=Models==int32(Full) && Stock==int32(Full) && Pack==int32(!Full);
                UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES step=%d kind=%d models=%d stock=%d pack=%d"),
                    int32(Step),int32(Piece.Kind),Models,Stock,Pack);
            }
            return Ok;
        }

        // Every live stock ID belongs to one place only. The first pair have distinct kinds absent
        // from the starting kit and case, so a transfer must keep the original ID without stacking.
        bool CheckTables(const APryorsPlayerController& PC)
        {
            TSet<int32> Ids,Slots;
            if (Watchmaker) return true;
            for (const auto& Item:PC.SeizablePack())
            {
                if (Ids.Contains(Item.Id)) return false;
                Ids.Add(Item.Id);
            }
            for (const auto& Item:Case->Stock)
            {
                if (Item.Id<=0 || Ids.Contains(Item.Id)) return false;
                Ids.Add(Item.Id);
            }
            for (TActorIterator<APryorsJewelleryCase> It(Case->GetWorld());It;++It)
            {
                const int32 Index=It->PlanIndex;
                if (Index==INDEX_NONE) continue;
                if (Index<0 || Index>=TableSlots || Slots.Contains(Index)) return false;
                Slots.Add(Index);
                const auto& Expected=Plan::Items[Index];
                const auto* Root=Cast<UStaticMeshComponent>(It->GetRootComponent());
                const bool Gone=Index<Picked;
                if (Index<2)
                {
                    Pair[Index]=*It;
                    const int32 Units=PryorsFieldGrid::Units(PC.SeizablePack(),Expected.Kind);
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES slot=%d kind=%d shown=%d pack=%d"),
                        Index,int32(Expected.Kind),It->Shown().Num(),Units);
                    if (Units!=(Gone ? Expected.Count : 0)) return false;
                }
                if (Gone)
                {
                    if (!It->bBare || Visible(Root) || !It->Stock.IsEmpty() || !It->Shown().IsEmpty() ||
                        !Carried(PC,StockIds[Index],Expected.Kind,Expected.Count)) return false;
                    continue;
                }
                if (!It->IsShelf() || It->bBare || It->AActor::IsHidden() || !Visible(Root) ||
                    It->Stock.Num()!=1 || It->Shown().Num()!=1)
                {
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES missing slot=%d kind=%d"),Index,int32(Expected.Kind));
                    return false;
                }
                const auto& Item=It->Stock[0];
                const auto* Shown=It->FindShown(Item.Id);
                if (Item.Id<=0 || Ids.Contains(Item.Id) || !Shown || Shown->Kind!=Expected.Kind ||
                    Item.Kind!=Expected.Kind || Item.Count!=Expected.Count) return false;
                Ids.Add(Item.Id);
                if (!StockIds[Index]) StockIds[Index]=Item.Id;
                if (StockIds[Index]!=Item.Id) return false;
                const auto Box=Root->GetStaticMesh()->GetBoundingBox().TransformBy(Root->GetComponentTransform());
                FVector Foot=Box.GetCenter();
                Foot.Z=Box.Min.Z;
                // The Lighthouse frame leans in its source mesh. Its rotated box extends below the frame.
                if (Expected.Kind==126)
                    Foot=It->GetActorLocation()+FRotator(0,Expected.Yaw-90.,0).RotateVector(FVector(0,.3116,-3.222));
                if (Step==Press)
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES placed=%d id=%d kind=%d count=%d mesh=%s foot=%s"),
                        Index,Item.Id,int32(Item.Kind),Item.Count,*Root->GetStaticMesh()->GetName(),
                        *(Foot-FPryorsBlock::Origin).ToString());
                if (!Foot.Equals(FPryorsBlock::Origin+Expected.At,1.))
                {
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES slot=%d foot=%s expected=%s"),
                        Index,*(Foot-FPryorsBlock::Origin).ToString(),*Expected.At.ToString());
                    return false;
                }
            }
            UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES slots=%d picked=%d first=%d second=%d"),
                Slots.Num(),Picked,StockIds[0],StockIds[1]);
            return Slots.Num()==TableSlots && !PC.FieldOpen();
        }

        void Tick(UWorld* World,ELevelTick TickType,float)
        {
            if (Step==Done || !World || TickType!=LEVELTICK_All || !World->IsGameWorld() ||
                World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("TestZone"))) return;
            const double Now=World->GetTimeSeconds(), Age=Now-Since;
            if (Age>30.) return Finish(Step==Find ? TEXT("FAIL missing player or case") : TEXT("FAIL timeout"));
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Pawn || !PC->FieldReady() || Now<3. || FScreenshotRequest::IsScreenshotRequested()) return;
            if (Step!=Find && (!Case.IsValid() || !Camera.IsValid())) return Finish(TEXT("FAIL lost actor"));
            const FVector Table=FPryorsBlock::Origin+(Watchmaker ? PryorsWatchmaker::JewelleryTable() : Plan::CaseAt);
            const FRotator Facing(0,Watchmaker ? -90.f : Plan::CaseYaw,0);
            const auto Shot=[&](const TCHAR* Name){ FScreenshotRequest::RequestScreenshot(Folder/Name,false,false); };
            const auto Key=[&](FKey Button,bool Down)
            {
                PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f));
            };
            const auto SetCamera=[&](bool Close)
            {
                if (auto* HUD=PC->GetHUD()) HUD->bShowHUD=ShowHUD && !Close;
                if (Close) PC->SetViewTarget(Camera.Get());
                else PC->SetViewTarget(Pawn);
            };
            const auto StandAt=[&](const FVector& Surface,const FRotator& Front,double Range)
            {
                const FVector At=Surface+Front.RotateVector(FVector(Range,62,28));
                Pawn->SetActorLocationAndRotation(At,(-Front.Vector()).Rotation(),false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(FRotator(-29,Front.Yaw+180.,0));
            };
            const auto Go=[&](EStep Next){ Step=Next; Since=Now; };
            switch (Step)
            {
            case Find:
                for (TActorIterator<APryorsJewelleryCase> It(World);It;++It)
                    if (It->PlanIndex==INDEX_NONE && It->GetActorLocation().Equals(Table,1.))
                    {
                        if (Case.IsValid()) return Finish(TEXT("FAIL duplicate cache"));
                        Case=*It;
                    }
                if (!Case.IsValid()) return;
                if (!Case->IsShelf() || !Case->GetActorForwardVector().Equals(Facing.Vector(),.01))
                    return Finish(TEXT("FAIL case placement"));
                CaseItems=Case->Stock;
                Camera=World->SpawnActor<ACameraActor>();
                if (!Camera.IsValid()) return Finish(TEXT("FAIL inspection camera"));
                Camera->GetCameraComponent()->SetFieldOfView(94.f);
                Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
                if (auto* HUD=PC->GetHUD()) ShowHUD=HUD->bShowHUD;
                if (Watchmaker) return Go(CaseStand);
                for (TActorIterator<APryorsLegendaryEntrance> It(World);It;++It)
                {
                    const FVector At=It->GetActorLocation()-CollectorOrigin();
                    if (At.Equals(FVector(0,-1540,8),1.)) Door=*It;
                    if (At.Equals(FVector(-230,-1590,108),1.)) KeyStand=*It;
                }
                if (!Door.IsValid() || !KeyStand.IsValid()) return Finish(TEXT("FAIL missing door or key"));
                VisitCollector(*PC,*Pawn);
                break;
            case Street:
                if (Age<1.5) return;
                Shot(TEXT("street.png"));
                Camera->SetActorLocationAndRotation(CollectorOrigin()+FVector(0,-4310,409),
                    FVector(0,2770,102).Rotation());
                break;
            case Court:
                SetCamera(true);
                if (Age<1.25) return;
                Shot(TEXT("facade.png"));
                break;
            case Facade:
                if (Age<1.25)
                {
                    Camera->SetActorLocationAndRotation(CollectorOrigin()+FVector(-1950,-4475,1420),
                        FVector(1670,3640,-878).Rotation());
                    return;
                }
                Shot(TEXT("estate.png"));
                break;
            case DoorStand:
            case DoorAim:
            case DoorUse:
            case DoorCheck:
            {
                if (!Door.IsValid() || !KeyStand.IsValid()) return Finish(TEXT("FAIL lost entrance"));
                auto* Target=DoorStep==1 ? KeyStand.Get() : Door.Get();
                if (Step==DoorStand)
                {
                    SetCamera(false);
                    const FVector At=Target->GetActorLocation()+FVector(0,-115,DoorStep==1 ? 2 : 102);
                    Pawn->SetActorLocationAndRotation(At,FRotator(0,90,0),false,nullptr,ETeleportType::TeleportPhysics);
                    PC->SetControlRotation(FRotator(0,90,0));
                }
                else if (Step==DoorAim)
                {
                    PC->SetControlRotation((Target->Focus()-FPryorsInteractionRay(*Pawn).Origin).Rotation());
                    if (Age<(DoorStep==1 ? 2.7 : 1.)) return;
                    if (DoorStep!=2) Shot(DoorStep ? TEXT("key.png") : TEXT("locked.png"));
                }
                else if (Step==DoorUse)
                {
                    bool Locked=false;
                    Target->Prompt(*Pawn,Locked);
                    if (Locked!=(DoorStep==0) || APryorsLegendaryEntrance::Nearby(*Pawn)!=Target)
                        return Finish(TEXT("FAIL door or key focus"));
                    Key(EKeys::E,true);
                    Key(EKeys::E,false);
                }
                else
                {
                    if (Age<1.2) return;
                    const FVector Focus=Door->Focus(), Offset=Door->GetActorForwardVector()*55.;
                    const FCollisionQueryParams Trace(SCENE_QUERY_STAT(CollectorDoor),false,Pawn);
                    const bool Closed=World->SweepTestByChannel(Focus-Offset,Focus+Offset,FQuat::Identity,ECC_Pawn,
                        Pawn->GetCapsuleComponent()->GetCollisionShape(),Trace);
                    const int32 Keys=PryorsFieldGrid::Units(PC->SeizablePack(),PryorsFieldGrid::LegendaryHouseKey);
                    UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES entrance=%d keys=%d closed=%d"),DoorStep,Keys,int32(Closed));
                    if (Closed!=(DoorStep<2) || Keys!=int32(DoorStep>0)) return Finish(TEXT("FAIL entrance"));
                    if (++DoorStep<3) return Go(DoorStand);
                    Shot(TEXT("open.png"));
                }
                break;
            }
            case FloorStand:
            {
                const FVector At=CollectorOrigin()+FVector(0,-1140,8+450*FloorIndex);
                Pawn->SetActorLocationAndRotation(At+FVector(0,0,110),FRotator(0,90,0),false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(FRotator(-5,90,0));
                break;
            }
            case FloorShot:
            {
                if (Age<1.2) return;
                const double Z=Pawn->GetActorLocation().Z-Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
                UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES floor=%d feet=%.1f"),FloorIndex,Z);
                if (!Pawn->GetCharacterMovement()->IsMovingOnGround() || FMath::Abs(Z-8.-450.*FloorIndex)>6.)
                    return Finish(TEXT("FAIL missing floor"));
                Shot(FloorIndex ? TEXT("upstairs.png") : TEXT("hall.png"));
                if (++FloorIndex<2) return Go(FloorStand);
                for (int32 I=0;I<24;++I)
                {
                    const double T=(I+.5)/24.;
                    const FVector At=CollectorOrigin()+FVector(0,-450.+960.*T,8.+450.*T);
                    const FVector Up(0,0,38);
                    const FCollisionQueryParams Trace(SCENE_QUERY_STAT(CollectorStairs),false,Pawn);
                    FHitResult Hit;
                    if (!World->LineTraceSingleByChannel(Hit,At+Up,At-Up,ECC_Pawn,Trace) ||
                        FMath::Abs(Hit.ImpactPoint.Z-At.Z)>3. || !Pawn->GetCharacterMovement()->IsWalkable(Hit))
                        return Finish(TEXT("FAIL stair slope"));
                }
                break;
            }
            case InspectRooms:
            {
                struct FView { FVector From,To; const TCHAR* Name; };
                static const FView Views[]={
                    {{190,-1370,200},{0,-20,385},TEXT("gallery.png")},
                    {{1430,510,211},{1460,730,95},TEXT("gold.png")},
                    {{-1350,-1150,646},{-1500,-752,551},TEXT("auction.png")},
                    {{-1435,-890,711},{-1505,-752,556},TEXT("collection.png")},
                    {{1000,-390,648},{1630,-1050,546},TEXT("suite.png")}
                };
                const FView& View=Views[ViewIndex];
                if (!Posed)
                {
                    Camera->SetActorLocationAndRotation(CollectorOrigin()+View.From,(View.To-View.From).Rotation());
                    SetCamera(true);
                    Posed=true;
                    Since=Now;
                    return;
                }
                if (Age<1.) return;
                Shot(View.Name);
                Posed=false;
                if (++ViewIndex<int32(UE_ARRAY_COUNT(Views))) return Go(InspectRooms);
                break;
            }
            case CaseStand:
                SetCamera(false);
                Camera->SetActorLocationAndRotation(Table+Facing.RotateVector(FVector(24,6,34)),
                    Facing.RotateVector(FVector(-24,-6,-27)).Rotation());
                StandAt(Table,Facing,120.);
                break;
            case Obstruct:
            {
                if (Age<.5) return;
                if (!Case->CanReach(*Pawn)) return Finish(TEXT("FAIL initial reach"));
                Wall=World->SpawnActor<AActor>();
                if (!Wall.IsValid()) return Finish(TEXT("FAIL test wall"));
                auto* Panel=NewObject<UBoxComponent>(Wall.Get());
                Wall->SetRootComponent(Panel);
                Panel->SetBoxExtent(FVector(3,120,125));
                Panel->SetCollisionProfileName(TEXT("BlockAll"));
                Panel->RegisterComponent();
                Wall->SetActorLocationAndRotation(Table+Facing.Vector()*55.,Facing);
                break;
            }
            case Blocked:
                if (Age<.3) return;
                if (!Wall.IsValid() || Case->CanReach(*Pawn)) return Finish(TEXT("FAIL through test wall"));
                Wall->Destroy();
                UE_LOG(LogTemp,Display,TEXT("PRYORS_VALUABLES test_wall_blocked=1"));
                SetCamera(true);
                break;
            case Detail:
                if (Age<1.5) return;
                Shot(TEXT("case-full.png"));
                break;
            case Restore:
                SetCamera(false);
                break;
            case Aim:
                if (PC->GetViewTarget()!=Pawn) return;
                // Re-aim from the real shoulder camera as the arm retracts under the ceiling.
                PC->SetControlRotation((Table+FVector(0,0,9)-FPryorsInteractionRay(*Pawn).Origin).Rotation());
                if (Age<1.) return;
                Shot(TEXT("player-before.png"));
                break;
            case Press:
                if (!CheckState(*PC,true)) return Finish(TEXT("FAIL initial case or inventory"));
                if (!CheckTables(*PC)) return Finish(TEXT("FAIL initial table layout"));
                if (!Case->CanReach(*Pawn)) return Finish(TEXT("FAIL inside reach"));
                if (PC->GetViewTarget()!=Pawn || APryorsFieldCache::Nearby(*Pawn)!=Case.Get())
                    return Finish(TEXT("FAIL reticle focus"));
                Key(EKeys::E,true);
                break;
            case Release:
                Key(EKeys::E,false);
                break;
            case Taken:
                if (Age<1.5 || (!Case->Stock.IsEmpty() && Age<5.)) return;
                Shot(TEXT("player-after.png"));
                break;
            case Retry:
                if (!CheckState(*PC,false)) return Finish(TEXT("FAIL first E"));
                if (APryorsFieldCache::Nearby(*Pawn)!=Case.Get()) return Finish(TEXT("FAIL retry focus"));
                Key(EKeys::E,true);
                break;
            case ReleaseRetry:
                Key(EKeys::E,false);
                break;
            case Inspect:
                if (Age<1.5) return;
                if (!CheckState(*PC,false)) return Finish(TEXT("FAIL repeat E"));
                SetCamera(true);
                break;
            case Empty:
                if (Age<1.) return;
                Shot(TEXT("case-empty.png"));
                if (Watchmaker) return Go(Inventory);
                break;
            case VisitTable:
            {
                if (!CheckTables(*PC)) return Finish(TEXT("FAIL case affected loose stock"));
                const FVector Mid=FPryorsBlock::Origin+(Plan::Items[0].At+Plan::Items[1].At)*.5;
                const FRotator Front(0,-90,0);
                StandAt(Mid,Front,105.);
                const FVector Eye=Mid+Front.Vector()*55.+FVector(0,0,75);
                Camera->SetActorLocationAndRotation(Eye,(Mid-Eye).Rotation());
                break;
            }
            case TableDetail:
                if (Age<1.) return;
                Shot(Picked==0 ? TEXT("table-before.png") : Picked==1 ? TEXT("table-first.png") : TEXT("table-both.png"));
                break;
            case TableRestore:
                SetCamera(false);
                if (Picked==2) return Go(Inventory);
                break;
            case TableAim:
                if (!Pair[Picked].IsValid()) return Finish(TEXT("FAIL missing target"));
                if (PC->GetViewTarget()!=Pawn) return;
                PC->SetControlRotation((Pair[Picked]->GetRootComponent()->Bounds.Origin-
                    FPryorsInteractionRay(*Pawn).Origin).Rotation());
                if (Age<1. || (Age<3. && APryorsFieldCache::Nearby(*Pawn)!=Pair[Picked].Get())) return;
                Shot(Picked ? TEXT("player-second.png") : TEXT("player-first.png"));
                break;
            case TablePress:
                if (!Pair[Picked].IsValid() || PC->GetViewTarget()!=Pawn ||
                    APryorsFieldCache::Nearby(*Pawn)!=Pair[Picked].Get()) return Finish(TEXT("FAIL loose focus"));
                Key(EKeys::E,true);
                break;
            case TableRelease:
                Key(EKeys::E,false);
                break;
            case TableTaken:
                if (Age<1.5) return;
                ++Picked;
                if (!CheckTables(*PC) || !CheckState(*PC,false)) return Finish(TEXT("FAIL loose transfer"));
                if (APryorsFieldCache::Nearby(*Pawn)==Pair[Picked-1].Get()) return Finish(TEXT("FAIL loose retake"));
                SetCamera(true);
                return Go(TableDetail);
            case Inventory:
                SetCamera(false);
                Key(EKeys::B,true);
                Key(EKeys::B,false);
                break;
            case Backpack:
                if (Age<.8) return;
                if (!PC->FieldOpen()) return Finish(TEXT("FAIL inventory view"));
                Shot(TEXT("backpack.png"));
                break;
            case Report:
                return Finish(TEXT("PASS"));
            default:
                return;
            }
            Since=Now;
            Step=EStep(int32(Step)+1);
        }
    };

    FDelayedAutoRegisterHelper RegisterValuablesTest(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        static FValuablesTest Test;
        const TCHAR* Args=FCommandLine::Get();
        if (FParse::Param(Args,TEXT("CollectorReview"))) QueueCollectorVisit();
        Test.Watchmaker=FParse::Param(Args,TEXT("WatchmakerValuables"));
        if (FParse::Param(Args,TEXT("unattended")) && FParse::Param(Args,TEXT("multiprocess")) &&
            FParse::Value(Args,TEXT("ValuablesCapture="),Test.Folder) && !Test.Folder.IsEmpty())
            FWorldDelegates::OnWorldPostActorTick.AddRaw(&Test,&FValuablesTest::Tick);
    });
}
#endif
