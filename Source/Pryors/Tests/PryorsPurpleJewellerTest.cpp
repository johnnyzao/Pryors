#if !UE_BUILD_SHIPPING
#include "PryorsPurpleJeweller.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsFieldCache.h"
#include "PryorsFieldGrid.h"
#include "PryorsFieldInventoryUI.h"
#include "PryorsHomeDoors.h"
#include "PryorsInteraction.h"
#include "PryorsTownLootRules.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "HAL/PlatformMisc.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "UnrealClient.h"

namespace
{
    namespace Grid=PryorsFieldGrid;
    namespace Stock=PryorsTownLoot;
    using FShop=APryorsPurpleJeweller;

    struct FShopVisit
    {
        const FVector Centre=FShop::Centre();
        enum EStage { Start, Street, Approach, Locked, WrongKey, RightKey, Opening, Inside, Cases, CloseUp, ShowTray,
            Counter, Glass, Search, CollectRing, CheckTray, Walk, Reach, Wall, StrongRoom, Window, Stocked, Pick,
            Check, Empty, Finish, AtBullion, OpenBullion, TakeBullion, CheckBullion, Report, Done };
        EStage Stage=Start;
        double Since=0.;
        FString Folder;
        TWeakObjectPtr<ACameraActor> Camera;
        TWeakObjectPtr<FShop> Shop;
        TWeakObjectPtr<APryorsFieldCache> Left,Bullion;
        int32 Index=0,Before=0;

        static int32 InTray(const AActor& Owner)
        {
            int32 Count=0;
            for (int32 I=0;I<4;++I)
            {
                const auto* Mesh=Owner.FindComponentByTag<UStaticMeshComponent>(FName(TEXT("JewellerPiece"),I+1));
                if (Mesh && Mesh->IsVisible() && Mesh->GetStaticMesh()) ++Count;
            }
            return Count;
        }

        static FVector Stand(int32 Slot)
        {
            FVector P=FShop::Focus(Slot)-FShop::Centre();
            P.Z=105;
            if (Slot<=36) P.Y+=114.;
            else if (Slot<=108) P.X-=FMath::Sign(P.X)*112.;
            else P.Y-=114.;
            return P;
        }

        void End(const TCHAR* What)
        {
            UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER %s stage=%d item=%d"),What,int32(Stage),Index);
            Stage=Done;
            FPlatformMisc::RequestExit(false);
        }

        void Tick(UWorld* World,ELevelTick TickType,float)
        {
            if (Stage==Done || !World || !World->IsGameWorld() || TickType!=LEVELTICK_All ||
                World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("TestZone"))) return;
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            const double Now=World->GetTimeSeconds(),Age=Now-Since;
            const bool Live=Folder.IsEmpty();
            if (!Live && Age>120.) return End(TEXT("FAIL timeout"));
            if (!Pawn || !PC->FieldReady() || Now<2. || FScreenshotRequest::IsScreenshotRequested()) return;
            const auto Place=[&](FVector Point,FRotator View)
            {
                Pawn->SetActorLocationAndRotation(Centre+Point,FRotator(0,View.Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
                PC->SetControlRotation(View);
            };
            // Only the explicit standalone review launch positions the player and supplies a test key.
            if (Live)
            {
                Place({0,-2100,106},{0,90,0});
                if (!PC->FieldCarries(Grid::PurpleHouseKey)) PC->GrantHeistItem(Grid::PurpleHouseKey);
                UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER review key=%d"),int32(PC->FieldCarries(Grid::PurpleHouseKey)));
                Stage=Done;
                return;
            }
            const auto View=[&](FVector Eye,FVector Aim)
            {
                Camera->SetActorLocationAndRotation(Centre+Eye,(Aim-Eye).Rotation());
                PC->SetViewTarget(Camera.Get());
                if (auto* HUD=PC->GetHUD()) HUD->bShowHUD=false;
            };
            const auto Play=[&]()
            {
                PC->SetViewTarget(Pawn);
                if (auto* HUD=PC->GetHUD()) HUD->bShowHUD=true;
            };
            const auto Aim=[&](FVector At){ PC->SetControlRotation((At-FPryorsInteractionRay(*Pawn).Origin).Rotation()); };
            const auto Shot=[&](const TCHAR* Name){ FScreenshotRequest::RequestScreenshot(Folder/Name,false,false); };
            const auto Use=[&](bool Down)
            {
                PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::E,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f));
            };
            const auto Crosses=[&](double X)
            {
                const auto* Capsule=Pawn->GetCapsuleComponent();
                const auto Shape=FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius(),Capsule->GetScaledCapsuleHalfHeight());
                return !World->SweepTestByChannel(Centre+FVector(X,-1520,105),Centre+FVector(X,-1200,105),
                    FQuat::Identity,ECC_Pawn,Shape,FCollisionQueryParams(SCENE_QUERY_STAT(JewellerEntry),false,Pawn));
            };
            const auto Visible=[](const AActor& Owner,const TCHAR* Name)
            {
                TInlineComponentArray<UStaticMeshComponent*> Parts(&Owner);
                for (auto* Mesh:Parts)
                    if (Mesh->IsRegistered() && Mesh->IsVisible() && Mesh->GetStaticMesh() &&
                        Mesh->GetStaticMesh()->GetName()==Name) return true;
                return false;
            };
            const auto Units=[&](uint8 Kind){return Grid::Units(PC->SeizablePack(),Kind);};
            constexpr int32 Picks[]={3,4,44,37,41,110,118,119};
            constexpr uint8 Kinds[]={Stock::Necklace,Stock::Necklace,Stock::Necklace,Grid::Watch,Stock::Diamonds,Stock::Ring,Stock::GoldBar,Grid::Cash};
            bool bLocked=false;
            switch(Stage)
            {
            case Start:
            {
                Shop=FShop::Find(World);
                if (!Shop.IsValid()) return;
                int32 Furniture=0,Trays=0,Contents=0;
                for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                {
                    if (!FShop::Inside(It->GetActorLocation())) continue;
                    ++Furniture;
                    if (It->Stock.IsEmpty()) return End(TEXT("FAIL empty container"));
                    Contents+=It->Stock.Num();
                    if (FShop::IsCounter(**It))
                    {
                        if (InTray(**It)!=4 || It->Stock.Num()!=4 || !It->HasGlass()) return End(TEXT("FAIL tray"));
                        ++Trays;
                    }
                    if ((It->GetActorLocation()-Centre).Equals({-1081,-830,4},1.)) Left=*It;
                    if ((It->GetActorLocation()-Centre).Equals({820,940,4},1.)) Bullion=*It;
                }
                if (Furniture<40) return;
                if (Furniture!=40 || Trays!=26 || Contents!=142 || !Left.IsValid() || !Bullion.IsValid() ||
                    !Visible(*Shop.Get(),TEXT("SM_PurpleJeweller_Door")) || !Visible(*Shop.Get(),TEXT("SM_PJ_Ring")) ||
                    !Visible(*Shop.Get(),TEXT("SM_PJ_PearlNecklace")) || !Visible(*Shop.Get(),TEXT("SM_PJ_SteelWatch")) ||
                    !Visible(*Shop.Get(),TEXT("SM_PJ_GoldBar"))) return End(TEXT("FAIL gallery inventory"));
                UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER furniture=%d cases=%d contents=%d"),Furniture,Trays,Contents);
                Camera=World->SpawnActor<ACameraActor>();
                if (!Camera.IsValid()) return End(TEXT("FAIL camera"));
                Camera->GetCameraComponent()->SetFieldOfView(94.f);
                Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
                Place({0,-3380,105},{0,90,0});
                View({-212,-3150,254},{0,-1400,422});
                break;
            }
            case Street:
                if (Age<1.6) return;
                Shot(TEXT("front.png"));
                break;
            case Approach:
                Play();
                Place({0,-1520,105},{-8,90,0});
                break;
            case Locked:
                Aim(FShop::Focus(0));
                if (Age<1.) return;
                FShop::Prompt(0,*PC,bLocked);
                if (!bLocked || Crosses(0) || Crosses(350) || Crosses(-350) || FShop::Nearby(*Pawn)!=0)
                    return End(TEXT("FAIL locked approach"));
                Shot(TEXT("locked.png"));
                Use(true);
                break;
            case WrongKey:
                Use(false);
                if (Crosses(0) || !PC->GrantHeistItem(Grid::LegendaryHouseKey)) return End(TEXT("FAIL no key"));
                FShop::Prompt(0,*PC,bLocked);
                if (!bLocked) return End(TEXT("FAIL legendary accepted"));
                Use(true);
                break;
            case RightKey:
                if (Age<.8) return;
                Use(false);
                if (Crosses(0) || !PC->GrantHeistItem(Grid::PurpleHouseKey)) return End(TEXT("FAIL wrong key"));
                FShop::Prompt(0,*PC,bLocked);
                if (bLocked || FShop::Nearby(*Pawn)!=0) return End(TEXT("FAIL purple refused"));
                Use(true);
                break;
            case Opening:
                if (Age<FPryorsHomeDoors::OpenSeconds+.35) return;
                Use(false);
                if (Units(Grid::PurpleHouseKey)!=1 || !Crosses(0) || !Crosses(80) || !Crosses(-80) || Crosses(350) || Crosses(-350))
                    return End(TEXT("FAIL key retention or sliding collision"));
                UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER locked=1 wrong_key=blocked purple=open windows=sealed"));
                Place({-1238,-1470,105},{-10,90,0});
                if (Shop->CanReach(*Pawn,3)) return End(TEXT("FAIL outside pickup"));
                Place({0,-1520,105},{0,90,0});
                Pawn->SetActorLocation(Centre+FVector(0,-1185,105),true);
                if (Pawn->GetActorLocation().Y<Centre.Y-1200) return End(TEXT("FAIL pawn crossing"));
                break;
            case Inside:
                Place({700,-1210,105},{-15,90,0});
                View({0,-1340,208},{0,55,143});
                break;
            case Cases:
                if (Age<1.2) return;
                Shot(TEXT("shop.png"));
                break;
            case CloseUp:
                View({-1160,-983,165},{-1020,-830,80});
                break;
            case ShowTray:
                if (Age<.8) return;
                Shot(TEXT("display.png"));
                break;
            case Counter:
                Play();
                Place({-1081,-950,105},{-16,90,0});
                break;
            case Glass:
                Aim(Centre+FVector(-1081,-847,82));
                if (Age<1.) return;
                if (APryorsFieldCache::Nearby(*Pawn)!=Left.Get()) return End(TEXT("FAIL counter focus"));
                Use(true);
                break;
            case Search:
                if (Age<Left->OpenSeconds()+.5 || !Left->Closed().IsEmpty()) return;
                Use(false);
                if (!Left->FurnitureState || InTray(*Left.Get())!=4 || !PC->FieldOpen())
                    return End(TEXT("FAIL glass loot"));
                Shot(TEXT("counter.png"));
                break;
            case CollectRing:
            {
                constexpr int32 Request=14312;
                const auto* Ring=Left->Stock.FindByPredicate([](const FPryorsFieldItem& Item){return Item.Kind==Stock::Ring;});
                if (!Ring || Units(Stock::Ring)) return End(TEXT("FAIL ring fixture"));
                PC->ServerFieldAccess(Request,uint8(PryorsFieldInventoryUI::EMode::Loot),Left.Get());
                PC->ServerFieldMove(Request,Ring->Id,uint8(PryorsFieldInventoryUI::EZone::Pack),INDEX_NONE);
                PC->CloseFieldInventory();
                break;
            }
            case CheckTray:
                if (Age<.45) return;
                if (Units(Stock::Ring)!=1 || Left->Stock.Num()!=3 || Grid::Units(Left->Stock,Grid::Watch)!=2 ||
                    InTray(*Left.Get())!=3 || Visible(*Left.Get(),TEXT("SM_PJ_Ring")) || !Visible(*Left.Get(),TEXT("SM_PJ_RingStand")))
                    return End(TEXT("FAIL ring transfer"));
                UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER ring=1 remaining=3"));
                Place({0,-1210,105},{0,90,0});
                View({-1160,-983,165},{-1020,-830,80});
                break;
            case Walk:
                if (Age<.7) return;
                Shot(TEXT("taken.png"));
                break;
            case Reach:
                for (int32 I=1;I<=123;++I)
                {
                    Place(Stand(I),{0,0,0});
                    const auto* Mesh=Shop->FindComponentByTag<UStaticMeshComponent>(FName(TEXT("JewellerLoose"),I+1));
                    if (Mesh && Mesh->GetStaticMesh() && Mesh->IsVisible() && Shop->CanReach(*Pawn,I)) continue;
                    UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER unreachable=%d"),I);
                    return End(TEXT("FAIL reach"));
                }
                if (Shop->CanReach(*Pawn,-1) || Shop->CanReach(*Pawn,124)) return End(TEXT("FAIL slot range"));
                UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER reachable=123"));
                View({-1220,-972,156},{-1445,-899,126});
                break;
            case Wall:
                if (Age<1.) return;
                Shot(TEXT("wall.png"));
                break;
            case StrongRoom:
                Place({0,980,105},{0,90,0});
                View({1000,556,192},{1000,1120,121});
                break;
            case Window:
                if (Age<1.) return;
                Shot(TEXT("vault.png"));
                break;
            case Stocked:
                View({-1210,-1232,143},{-1210,-1340,93});
                break;
            case Pick:
                if (Age<1.) return;
                Shot(TEXT("bench.png"));
                break;
            case Check:
            {
                const int32 Slot=Picks[Index];
                if (PC->GetViewTarget()!=Pawn)
                {
                    Play();
                    const FVector P=Stand(Slot);
                    Place(P,(FShop::Focus(Slot)-Centre-P-FVector(0,0,50)).Rotation());
                    Since=Now;
                    return;
                }
                Aim(FShop::Focus(Slot));
                if (Age<1.) return;
                if (FShop::Nearby(*Pawn)!=Slot) return End(TEXT("FAIL jewel focus"));
                Before=Units(Kinds[Index]);
                Use(true);
                break;
            }
            case Empty:
            {
                Use(false);
                // The piece leaves its place as the hand gets to it.
                if (Age<.7) return;
                const int32 Slot=Picks[Index];
                if (Units(Kinds[Index])!=Before+(Kinds[Index]==Grid::Cash ? 1500 : 1))
                    return End(TEXT("FAIL pickup input"));
                Shop->Use(*PC,Slot);
                const auto* Mesh=Shop->FindComponentByTag<UStaticMeshComponent>(FName(TEXT("JewellerLoose"),Slot+1));
                if (!Mesh || Mesh->IsVisible()) return End(TEXT("FAIL pickup still visible"));
                if (Units(Kinds[Index])!=Before+(Kinds[Index]==Grid::Cash ? 1500 : 1) || Shop->CanReach(*Pawn,Slot))
                    return End(TEXT("FAIL missing or duplicate"));
                UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER slot=%d kind=%d taken=1"),Slot,int32(Kinds[Index]));
                if (++Index<int32(UE_ARRAY_COUNT(Picks)))
                {
                    View({-1210,-1232,143},{-1210,-1340,93});
                    Stage=Check;
                    Since=Now;
                    return;
                }
                View({-1210,-1232,143},{-1210,-1340,93});
                break;
            }
            case Finish:
                if (Age<1.) return;
                if (InTray(*Left.Get())!=3) return End(TEXT("FAIL restock during visit"));
                Shot(TEXT("empty.png"));
                break;
            case AtBullion:
                Play();
                Place({820,820,105},{-16,90,0});
                break;
            case OpenBullion:
                Aim(Centre+FVector(820,923,82));
                if (Age<1.) return;
                if (APryorsFieldCache::Nearby(*Pawn)!=Bullion.Get() || !Visible(*Bullion.Get(),TEXT("SM_PJ_GoldBar")))
                    return End(TEXT("FAIL bullion focus"));
                Use(true);
                break;
            case TakeBullion:
                if (Age<Bullion->OpenSeconds()+.5 || !Bullion->Closed().IsEmpty()) return;
                Use(false);
                if (!PC->FieldOpen() || Grid::Units(Bullion->Stock,Stock::GoldBar)!=4) return End(TEXT("FAIL bullion stock"));
                Before=Units(Stock::GoldBar);
                PC->ServerFieldAccess(14313,uint8(PryorsFieldInventoryUI::EMode::Loot),Bullion.Get());
                PC->ServerFieldMove(14313,Bullion->Stock[0].Id,uint8(PryorsFieldInventoryUI::EZone::Pack),INDEX_NONE);
                PC->CloseFieldInventory();
                break;
            case CheckBullion:
                if (Age<.5) return;
                if (Units(Stock::GoldBar)!=Before+1 || InTray(*Bullion.Get())!=3 || InTray(*Left.Get())!=3)
                    return End(TEXT("FAIL bullion transfer"));
                UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER gold=1 remaining=3"));
                break;
            case Report:
                if (Age<.4) return;
                return End(TEXT("PASS"));
            default: return;
            }
            Since=Now;
            Stage=EStage(int32(Stage)+1);
            UE_LOG(LogTemp,Display,TEXT("PURPLE_JEWELLER stage=%d"),int32(Stage));
        }
    };

    FDelayedAutoRegisterHelper RegisterShopVisit(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        static FShopVisit Visit;
        const TCHAR* Args=FCommandLine::Get();
        if (FParse::Param(Args,TEXT("PurpleJewellerReview")) ||
            (FParse::Param(Args,TEXT("unattended")) && FParse::Param(Args,TEXT("multiprocess")) &&
            FParse::Value(Args,TEXT("PurpleJewellerCapture="),Visit.Folder) && !Visit.Folder.IsEmpty()))
            FWorldDelegates::OnWorldPostActorTick.AddRaw(&Visit,&FShopVisit::Tick);
    });
}
#endif
