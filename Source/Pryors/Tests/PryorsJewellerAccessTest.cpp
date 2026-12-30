#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldGrid.h"
#include "PryorsGameState.h"
#include "PryorsHomeDoors.h"
#include "PryorsInteraction.h"
#include "PryorsKeys.h"
#include "PryorsLegendaryEntrance.h"
#include "Heists/PryorsJewellerDisplay.h"
#include "PryorsLegendaryJeweller.h"
#include "PryorsFieldCache.h"
#include "PryorsFieldInventoryUI.h"
#include "Engine/StaticMesh.h"
#include "UnrealClient.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/HUD.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/PlatformMisc.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"

namespace
{
    // Visit the actual TestZone actors. Only the starting positions and the wrong key are fixtures.
    struct FJewellerAccessTest
    {
        enum EStep { Locate, Street, ApproachDoor, NoKey, WrongKey, Collect, Remote, Unlock, CheckPassage,
            Enter, Inspect, AimDetail, Detail, AimBack, LookBack,
            AimWorkshop, Workshop, AimWindow, Window, BlockedWindow, VerifyWindow, StandAtItem, Direct, Counter, Strike, Search, CollectLoot, LeaveShop, Refill, Done };
        EStep Step=Locate;
        double Since=0.;
        TWeakObjectPtr<APryorsLegendaryEntrance> Door,Pickup;
        TWeakObjectPtr<APryorsJewellerDisplay> Samples[4];
        int32 Sample=0;
        bool Review=false;
        FString Folder;
        TWeakObjectPtr<APryorsFieldCache> Case;
        TWeakObjectPtr<ACameraActor> Camera;

        void Finish(const TCHAR* Result)
        {
            UE_LOG(LogTemp,Display,TEXT("JEWELLER_ACCESS %s step=%d"),Result,int32(Step));
            Step=Done;
            FPlatformMisc::RequestExit(false);
        }

        static void Use(APryorsPlayerController& PC)
        {
            const FKey Key=PryorsKeys::Get(EPryorsAction::Use);
            PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key,IE_Pressed,1.f));
            PC.InputKey(FInputKeyEventArgs::CreateSimulated(Key,IE_Released,0.f));
        }

        bool Passage(APryorsCharacter& Runner,bool bOpen) const
        {
            const auto* Capsule=Runner.GetCapsuleComponent();
            const FVector Centre=Door->GetActorLocation()+FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+8.);
            const FVector Approach(0,105,0);
            FHitResult Hit;
            const bool Blocked=Runner.GetWorld()->SweepSingleByChannel(Hit,Centre+Approach,Centre-Approach,
                FQuat::Identity,Capsule->GetCollisionObjectType(),Capsule->GetCollisionShape(),
                FCollisionQueryParams(SCENE_QUERY_STAT(JewellerPassage),false,&Runner),
                FCollisionResponseParams(Capsule->GetCollisionResponseToChannels()));
            UE_LOG(LogTemp,Display,TEXT("JEWELLER_ACCESS open=%d blocker=%s"),int32(bOpen),*GetNameSafe(Hit.GetActor()));
            return bOpen ? !Blocked : Blocked && Hit.GetActor()==Door.Get();
        }

        void Tick(UWorld* World,ELevelTick TickType,float)
        {
            if (Step==Done || !World || TickType!=LEVELTICK_All || !World->IsGameWorld() ||
                World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("TestZone"))) return;
            const double Now=World->GetTimeSeconds(),Age=Now-Since;
            if (!Review && Age>90.) return Finish(TEXT("FAIL timeout"));
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            auto* State=World->GetGameState<APryorsGameState>();
            if (!State || !Runner || !PC->FieldReady() || Now<3.) return;
            if (FScreenshotRequest::IsScreenshotRequested()) return;
            const FVector Centre=FPryorsBlock::Origin+PryorsLegendaryJeweller::Centre;
            if (Review)
            {
                // The normal TestZone start and inventory are unchanged. Walk up to the actual key.
                Runner->SetActorLocationAndRotation(Centre+FVector(0,2120,105),FRotator(0,-90,0),false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(FRotator(1,-90,0));
                UE_LOG(LogTemp,Display,TEXT("JEWELLER_REVIEW at street"));
                Step=Done;
                return;
            }
            const auto View=[&](FVector Eye,FVector Look)
            {
                Camera->SetActorLocationAndRotation(Centre+Eye,(Look-Eye).Rotation());
                PC->SetViewTarget(Camera.Get());
                if (auto* HUD=PC->GetHUD()) HUD->bShowHUD=false;
            };
            const auto Capture=[&](const TCHAR* Name)
            {
                if (!Folder.IsEmpty()) FScreenshotRequest::RequestScreenshot(Folder/Name,false,false);
            };
            const auto Hold=[&](bool Down)
            {
                const FKey Key=PryorsKeys::Get(EPryorsAction::Use);
                PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f));
            };

            const FVector Threshold=Centre+FVector(0,1238,4);
            const FVector Stand=Centre+FVector(-159,1292,98);
            const auto Keys=[&](){return PryorsFieldGrid::Units(PC->SeizablePack(),PryorsFieldGrid::LegendaryHouseKey);};
            const auto Approach=[&](FVector Point)
            {
                Runner->SetActorLocationAndRotation(Point,FRotator(0,-90,0),false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(FRotator(-10,-90,0));
            };
            const auto Focus=[&](APryorsLegendaryEntrance* Target)
            {
                PC->SetControlRotation((Target->Focus()-FPryorsInteractionRay(*Runner).Origin).Rotation());
                return Age>.5 && APryorsLegendaryEntrance::Nearby(*Runner)==Target;
            };
            if (Step!=Locate && (!Door.IsValid() || !Pickup.IsValid())) return Finish(TEXT("FAIL lost actor"));
            bool Locked=false;
            switch (Step)
            {
            case Locate:
            {
                int32 Doors=0,KeysOnStand=0;
                for (TActorIterator<APryorsLegendaryEntrance> It(World);It;++It)
                {
                    if (It->GetActorLocation().Equals(Threshold,1.)) { Door=*It; ++Doors; }
                    if (It->GetActorLocation().Equals(Stand,1.)) { Pickup=*It; ++KeysOnStand; }
                }
                if (!Doors || !KeysOnStand) return;
                if (Doors!=1 || KeysOnStand!=1 || Keys() || !Door->GetActorForwardVector().Equals(FVector(0,1,0),.01))
                    return Finish(TEXT("FAIL placement or starting inventory"));
                const auto* Panel=Door->FindComponentByClass<UStaticMeshComponent>();
                const auto* Key=Pickup->FindComponentByClass<UStaticMeshComponent>();
                if (!Panel || !Panel->GetStaticMesh() || !Panel->IsVisible() || !Key || !Key->GetStaticMesh() || !Key->IsVisible())
                    return Finish(TEXT("FAIL missing door or key mesh"));
                if (!Folder.IsEmpty())
                {
                    Camera=World->SpawnActor<ACameraActor>();
                    if (!Camera.IsValid()) return Finish(TEXT("FAIL camera"));
                    Camera->GetCameraComponent()->SetFieldOfView(94.f);
                    Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
                    Approach(Centre+FVector(-2060,1680,105));
                    View({-143,3310,281},{-25,1238,305});
                }
                break;
            }
            case Street:
                if (Age<4.2) return;
                Capture(TEXT("street.png"));
                break;
            case ApproachDoor:
                PC->SetViewTarget(Runner);
                if (auto* HUD=PC->GetHUD()) HUD->bShowHUD=true;
                Approach(Threshold+FVector(0,112,100));
                break;
            case NoKey:
            case WrongKey:
            {
                if (!Focus(Door.Get())) return;
                const FString Reason=Door->Prompt(*Runner,Locked);
                const double PreviousNotice=PC->MessageUntil;
                Use(*PC);
                if (!Locked || !PC->bMessageRefused || PC->CityMessage!=Reason || (Step==WrongKey && PC->MessageUntil<=PreviousNotice) ||
                    Keys() || !Passage(*Runner,false)) return Finish(TEXT("FAIL unkeyed entry"));
                if (Step==NoKey)
                {
                    const uint8 Wrong=PryorsFieldGrid::PurpleHouseKey;
                    if (!PC->GrantHeistItem(Wrong) || !PryorsFieldGrid::Units(PC->SeizablePack(),Wrong))
                        return Finish(TEXT("FAIL wrong-key fixture"));
                    UE_LOG(LogTemp,Display,TEXT("JEWELLER_ACCESS wrong_kind=%d"),int32(Wrong));
                }
                else Approach(Stand+FVector(0,105,3));
                break;
            }
            case Collect:
            {
                if (!Focus(Pickup.Get())) return;
                PC->ServerUseLoose(State->Revision^1,Pickup.Get());
                if (Keys()) return Finish(TEXT("FAIL stale request"));
                Use(*PC);
                if (Keys()!=1) return Finish(TEXT("FAIL key pickup"));
                PC->ServerUseLoose(State->Revision,Pickup.Get());
                const auto* Key=Pickup->FindComponentByClass<UStaticMeshComponent>();
                if (Keys()!=1 || !Key || Key->IsVisible())
                    return Finish(TEXT("FAIL duplicate pickup"));
                Approach(Threshold+FVector(0,265,100));
                break;
            }
            case Remote:
                PC->ServerUseLoose(State->Revision,Door.Get());
                Approach(Threshold+FVector(0,112,100));
                break;
            case Unlock:
                PC->SetControlRotation((Door->Focus()-FPryorsInteractionRay(*Runner).Origin).Rotation());
                if (Age<FPryorsHomeDoors::OpenSeconds+.2) return;
                if (!Passage(*Runner,false)) return Finish(TEXT("FAIL distant entry"));
                if (APryorsLegendaryEntrance::Nearby(*Runner)!=Door.Get()) return Finish(TEXT("FAIL door focus"));
                Door->Prompt(*Runner,Locked);
                if (Locked) return Finish(TEXT("FAIL key rejected"));
                Use(*PC);
                break;
            case CheckPassage:
                if (Age<FPryorsHomeDoors::OpenSeconds+.2) return;
                if (!Passage(*Runner,true) || Keys()!=1 || APryorsLegendaryEntrance::Nearby(*Runner)==Door.Get())
                    return Finish(TEXT("FAIL open passage or key retention"));
                // Sweep at walking step height, clear of the four-centimetre granite sill.
                Approach(Threshold+FVector(0,112,106));
                Runner->SetActorLocation(Centre+FVector(0,1050,110),true);
                if (Runner->GetActorLocation().Y>Centre.Y+1120) return Finish(TEXT("FAIL walking through doorway"));
                break;
            case Enter:
            {
                using namespace PryorsLegendaryJeweller;
                int32 Trays=0,Safe=0,Loose=0;
                for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                {
                    const FVector P=It->GetActorLocation()-Centre;
                    if (!PryorsLegendaryJeweller::OnPlot(P+PryorsLegendaryJeweller::Centre)) continue;
                    if (It->HeistSite==-10 || It->HeistSite==-9)
                    {
                        if (PryorsFieldGrid::Units(It->Stock,PryorsTownLoot::Diamonds)!=1)
                            return Finish(TEXT("FAIL safe stock"));
                        ++Safe;
                        continue;
                    }
                    if (It->HeistSite!=-14) continue;
                    if (!It->HasGlass() || It->Stock.Num()!=4) return Finish(TEXT("FAIL case or stock"));
                    const auto* Set=Stock(12,P+PryorsLegendaryJeweller::Centre);
                    static const FName Tags[]={TEXT("LegendaryTrayLeft"),TEXT("LegendaryTrayInnerLeft"),
                                               TEXT("LegendaryTrayInnerRight"),TEXT("LegendaryTrayRight")};
                    for (int32 I=0;I<4;++I)
                    {
                        if (PryorsFieldGrid::Units(It->Stock,Set->Picks[I].Kind)!=1)
                            return Finish(TEXT("FAIL tray mismatch"));
                        if (!Folder.IsEmpty())
                        {
                            const auto* Mesh=It->FindComponentByTag<UStaticMeshComponent>(Tags[I]);
                            if (!Mesh || !Mesh->GetStaticMesh() || !Mesh->IsVisible())
                                return Finish(TEXT("FAIL missing display item"));
                        }
                    }
                    if (P.Equals(FVector(-348,720,4),1.)) Case=*It;
                    ++Trays;
                }
                const FVector Targets[]={{-300,1190,119},{-1740,485,156},{-420,816,82},{-1200,-1153,105}};
                for (TActorIterator<APryorsJewellerDisplay> It(World);It;++It)
                {
                    const FVector P=It->GetActorLocation()-Centre;
                    const auto* Mesh=It->FindComponentByClass<UStaticMeshComponent>();
                    if (!Mesh || !Mesh->GetStaticMesh() || !Mesh->IsVisible() || It->IsTaken())
                        return Finish(TEXT("FAIL missing loose item"));
                    for (int32 I=0;I<4;++I)
                        if (P.Equals(Targets[I],4.)) Samples[I]=*It;
                    ++Loose;
                }
                if (Trays<CaseCount || Safe<SafeCount || Loose<LooseCount)
                {
                    if (Age<25.) return;
                    UE_LOG(LogTemp,Error,TEXT("JEWELLER_ACCESS found %d cases %d safes %d loose"),Trays,Safe,Loose);
                    return Finish(TEXT("FAIL stock missing"));
                }
                if (Trays!=CaseCount || Safe!=SafeCount || Loose!=LooseCount || !Case.IsValid())
                    return Finish(TEXT("FAIL duplicate stock"));
                for (const auto& Item:Samples) if (!Item.IsValid()) return Finish(TEXT("FAIL sample positions"));
                // Every exposed piece needs a collision-free standing position on the shop side.
                // Use the same sight line and distance checks as a real server transfer.
                const auto* Capsule=Runner->GetCapsuleComponent();
                const FCollisionQueryParams Params(SCENE_QUERY_STAT(JewellerStandingRoom),false,Runner);
                const FCollisionResponseParams Response(Capsule->GetCollisionResponseToChannels());
                const double StandingHeight=Capsule->GetScaledCapsuleHalfHeight()+6.;
                int32 Reachable=0;
                for (TActorIterator<APryorsJewellerDisplay> It(World);It;++It)
                {
                    bool Found=false;
                    const FVector P=It->Focus()-Centre;
                    for (double Radius:{155.,125.,95.})
                    {
                        for (int32 Angle=0;Angle<360;Angle+=30)
                        {
                            const FVector Local=FVector(P.X,P.Y,StandingHeight)+FRotator(0,Angle,0).Vector()*Radius;
                            if (FMath::Abs(Local.X)>1725 || FMath::Abs(Local.Y)>1175) continue;
                            const FVector At=Centre+Local;
                            if (World->OverlapBlockingTestByChannel(At,FQuat::Identity,Capsule->GetCollisionObjectType(),
                                Capsule->GetCollisionShape(),Params,Response)) continue;
                            Approach(At);
                            if (It->CanReach(*Runner)) { Found=true; break; }
                        }
                        if (Found) break;
                    }
                    if (!Found)
                    {
                        UE_LOG(LogTemp,Error,TEXT("JEWELLER_ACCESS unreachable kind=%d at %s"),It->ItemKind(),*P.ToString());
                        return Finish(TEXT("FAIL unreachable display"));
                    }
                    ++Reachable;
                }
                UE_LOG(LogTemp,Display,TEXT("JEWELLER_ACCESS reachable=%d"),Reachable);
                for (double Sign : {-1.,1.})
                    for (double X : {300.,700.,1100.,1500.})
                    {
                        const FVector Glass=Centre+FVector(Sign*X,1238,148);
                        if (!World->LineTraceTestByChannel(Glass+FVector(0,90,0),Glass-FVector(0,90,0),ECC_Pawn,
                            FCollisionQueryParams(SCENE_QUERY_STAT(SealedJewellerWindow),false,Runner)))
                            return Finish(TEXT("FAIL window"));
                    }
                UE_LOG(LogTemp,Display,TEXT("JEWELLER_ACCESS windows=sealed cases=%d stock=%d safes=%d loose=%d"),
                    Trays,Trays*4,Safe,Loose);
                // Remain in the doorway, out of the three interior camera views.
                Approach(Centre+FVector(-78,1450,105));
                if (Camera.IsValid()) View({-606,1045,178},{193,-150,114});
                break;
            }
            case Inspect:
                if (Age<3.6) return;
                Capture(TEXT("interior.png"));
                break;
            case AimDetail:
                if (Camera.IsValid()) View({-247,741,131},{-348,720,74});
                break;
            case Detail:
                if (Age<1.) return;
                Capture(TEXT("tray.png"));
                break;
            case AimBack:
                if (Camera.IsValid()) View({214,-440,175},{-68,935,156});
                break;
            case LookBack:
                if (Age<1.) return;
                Capture(TEXT("reverse.png"));
                break;
            case AimWorkshop:
                if (Camera.IsValid()) View({-1256,-582,169},{-1195,-1160,110});
                break;
            case Workshop:
                if (Age<1.) return;
                Capture(TEXT("workshop.png"));
                break;
            case AimWindow:
                Approach(Centre+FVector(-940,1502,105));
                if (Camera.IsValid()) View({-356,983,148},{-300,1190,127});
                break;
            case Window:
                if (Age<1.) return;
                Capture(TEXT("window.png"));
                break;
            case BlockedWindow:
                PC->SetViewTarget(Runner);
                Approach(Centre+FVector(-300,1336,105));
                break;
            case VerifyWindow:
                if (Age<.5) return;
                PC->ServerUseLoose(State->Revision,Samples[0].Get());
                if (Samples[0]->IsTaken()) return Finish(TEXT("FAIL theft through exterior glass"));
                break;
            case StandAtItem:
            {
                const FVector Positions[]={{-300,1057,105},{-1602,485,105},{-420,939,105},{-1200,-1006,105}};
                const double Yaws[]={90.,180.,-90.,-90.};
                Runner->SetActorLocationAndRotation(Centre+Positions[Sample],FRotator(0,Yaws[Sample],0),
                    false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(FRotator(-14,Yaws[Sample],0));
                break;
            }
            case Direct:
            {
                auto* Item=Samples[Sample].Get();
                PC->SetControlRotation((Item->Focus()-FPryorsInteractionRay(*Runner).Origin).Rotation());
                if (Age<1.) return;
                UE_LOG(LogTemp,Display,TEXT("JEWELLER_ACCESS sample=%d kind=%d reach=%d"),Sample,Item->ItemKind(),Item->CanReach(*Runner));
                if (!Item->IsTaken() && APryorsJewellerDisplay::Nearby(*Runner)!=Item) return Finish(TEXT("FAIL physical aim"));
                static double AskedAt=-1.;
                static int32 Count=0;
                if (AskedAt<0.)
                {
                    Count=PryorsFieldGrid::Units(PC->SeizablePack(),Item->ItemKind());
                    AskedAt=Now;
                    Use(*PC);
                    return;
                }
                // The piece leaves its place as the hand gets to it.
                if (Now-AskedAt<.7) return;
                AskedAt=-1.;
                if (!Item->IsTaken()) return Finish(TEXT("FAIL pickup input"));
                // Replaying the same request cannot grant the item twice.
                PC->ServerUseLoose(State->Revision,Item);
                if (!Item->IsTaken() || Item->FindComponentByClass<UStaticMeshComponent>()->IsVisible() ||
                    PryorsFieldGrid::Units(PC->SeizablePack(),Item->ItemKind())!=Count+1)
                    return Finish(TEXT("FAIL physical transfer"));
                if (++Sample<4)
                {
                    Step=StandAtItem;
                    Since=Now;
                    return;
                }
                UE_LOG(LogTemp,Display,TEXT("JEWELLER_ACCESS direct=4"));
                break;
            }
            case Counter:
                PC->SetViewTarget(Runner);
                if (auto* HUD=PC->GetHUD()) HUD->bShowHUD=true;
                Runner->SetActorLocationAndRotation(Centre+FVector(-228,720,105),FRotator(0,180,0),false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(FRotator(-25,180,0));
                break;
            case Strike:
                PC->SetControlRotation((Case->Handle()-FPryorsInteractionRay(*Runner).Origin).Rotation());
                if (Age<1.) return;
                if (APryorsFieldCache::Nearby(*Runner)!=Case.Get()) return Finish(TEXT("FAIL counter focus"));
                Hold(true);
                break;
            case Search:
                if (Age<Case->OpenSeconds()+6.5 || (!Case->Closed().IsEmpty() && Age<15.)) return;
                Hold(false);
                if (!Case->FurnitureState || !PC->FieldOpen() || !Case->Closed().IsEmpty())
                    return Finish(TEXT("FAIL glass or reveal"));
                if (!Folder.IsEmpty()) FScreenshotRequest::RequestScreenshot(Folder/TEXT("loot.png"),true,false);
                break;
            case CollectLoot:
                {
                    // Reopen the already searched case on a known request, then use the normal move RPC.
                    constexpr int32 Request=14208;
                    const int32 Before=PryorsFieldGrid::Units(PC->SeizablePack(),PryorsTownLoot::Ring);
                    const auto* Ring=Case->Stock.FindByPredicate([](const FPryorsFieldItem& Item){return Item.Kind==PryorsTownLoot::Ring;});
                    if (!Ring) return Finish(TEXT("FAIL no ring"));
                    const int32 ItemId=Ring->Id;
                    PC->ServerFieldAccess(Request,uint8(PryorsFieldInventoryUI::EMode::Loot),Case.Get());
                    PC->ServerFieldMove(Request,ItemId,uint8(PryorsFieldInventoryUI::EZone::Pack),INDEX_NONE);
                    if (Case->Stock.Num()!=3 || PryorsFieldGrid::Units(PC->SeizablePack(),PryorsTownLoot::Ring)!=Before+1)
                        return Finish(TEXT("FAIL transfer"));
                    UE_LOG(LogTemp,Display,TEXT("JEWELLER_ACCESS ring=1 remaining=3"));
                }
                PC->CloseFieldInventory();
                break;
            case LeaveShop:
                if (Age<1.) return;
                for (const auto& Item:Samples) if (!Item->IsTaken()) return Finish(TEXT("FAIL early display refill"));
                if (!Case->FurnitureState || Case->Stock.Num()!=3) return Finish(TEXT("FAIL early case refill"));
                Approach(Centre+FVector(0,3340,105));
                break;
            case Refill:
                if (Age<3.) return;
                for (const auto& Item:Samples) if (Item->IsTaken()) return Finish(TEXT("FAIL display refill"));
                if (Case->FurnitureState || Case->Stock.Num()!=4) return Finish(TEXT("FAIL refill"));
                return Finish(TEXT("PASS"));
            default:
                return;
            }
            Since=Now;
            Step=EStep(int32(Step)+1);
        }
    };

    FDelayedAutoRegisterHelper RegisterJewellerAccessTest(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        const TCHAR* Args=FCommandLine::Get();
        const bool Review=FParse::Param(Args,TEXT("LegendaryJewellerReview"));
        if (!Review && (!FParse::Param(Args,TEXT("JewellerAccessTest")) || !FParse::Param(Args,TEXT("unattended")) ||
            !FParse::Param(Args,TEXT("multiprocess")))) return;
        static FJewellerAccessTest Test;
        Test.Review=Review;
        if (!Review) FParse::Value(Args,TEXT("JewellerShots="),Test.Folder);
        FWorldDelegates::OnWorldPostActorTick.AddRaw(&Test,&FJewellerAccessTest::Tick);
    });
}
#endif
