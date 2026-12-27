#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsFieldCache.h"
#include "PryorsTownLootRules.h"
#include "PryorsWatchmakerPlan.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/DelayedAutoRegister.h"

// Standalone TestZone, -unattended -WatchmakerTest. Probe the actual server reach test on both
// sides of each wall. The pawn is positioned for the checks, without taking a key or any loot.
namespace
{
    struct FWatchmakerFixture
    {
        int32 Model;
        const TCHAR* Mesh;
        FVector Floor;
        float Yaw;
        int32 Stacks;
        uint8 Prize;
    };

    void CheckWatchmaker(UWorld* World,ELevelTick,float)
    {
        static bool bDone=false;
        if (bDone || !World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !World->GetMapName().EndsWith(TEXT("TestZone")) || World->GetTimeSeconds()<4.) return;
        auto* PC=World->GetFirstPlayerController();
        auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Pawn || !Pawn->OnFootNow())
        {
            if (World->GetTimeSeconds()<25.) return;
            bDone=true;
            UE_LOG(LogTemp,Error,TEXT("WATCHMAKER_TEST FAIL no pawn on foot"));
            FPlatformMisc::RequestExit(false);
            return;
        }
        bDone=true;
        const FWatchmakerFixture Fixtures[]={
            {16,TEXT("SM_Desk"),       {2550,62,8},      90,3,PryorsTownLoot::Documents},
            { 0,TEXT("SM_DrawerChest"),{1720,1071,8},   -90,3,PryorsTownLoot::Ring},
            { 5,TEXT("SM_Bookcase"),   {1960,1081,8},   -90,4,PryorsTownLoot::Bottle},
            {16,TEXT("SM_Desk"),       {2550,2118,8},   -90,3,PryorsTownLoot::Phone},
            { 0,TEXT("SM_DrawerChest"),{700,1151,8},     90,3,PryorsTownLoot::Necklace},
            { 7,TEXT("SM_SmallSafe"),  {1120,2145,8},   -90,4,PryorsTownLoot::GoldBar},
            { 2,TEXT("SM_Wardrobe"),   {905,1330,8},      0,3,PryorsTownLoot::Necklace},
            {16,TEXT("SM_Desk"),       {2640,1069,428}, -90,3,PryorsTownLoot::Laptop},
            { 7,TEXT("SM_SmallSafe"),  {1710,1158,428},  90,4,PryorsTownLoot::Ring},
            { 0,TEXT("SM_DrawerChest"),{1302,1690,428},   0,3,PryorsTownLoot::Perfume},
            { 1,TEXT("SM_Nightstand"), {1218,1920,428}, 180,2,PryorsTownLoot::Ring}
        };
        const auto Point=[](FVector Local) { return FPryorsBlock::Origin+PryorsWatchmaker::At(Local); };
        const auto* Capsule=Pawn->GetCapsuleComponent();
        const float Half=Capsule->GetScaledCapsuleHalfHeight();
        const auto Body=Capsule->GetCollisionShape();
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(WatchmakerClearance),false,Pawn);
        const FVector Lift(0,0,Half+3.);
        const auto ClearPath=[&](FVector Start,FVector End)
        {
            return !World->SweepTestByChannel(Point(Start)+Lift,Point(End)+Lift,FQuat::Identity,ECC_Pawn,Body,Query);
        };
        const bool bPassage=ClearPath({1260,980,8},{1260,1250,8});
        const bool bWing=ClearPath({1500,330,8},{1500,250,8}) && ClearPath({1500,250,8},{355,250,8});
        // A deeper neighbouring house used to cut through the bed and both side tables.
        const bool bSuite=ClearPath({2590,1350,428},{2840,1350,428}) &&
            ClearPath({2450,1890,428},{2840,1890,428}) &&
            !World->LineTraceTestByChannel(Point({2510,1630,620}),Point({2960,1630,620}),ECC_Visibility,Query);

        // Check the walkable surface under each tread independently of the visible stair mesh.
        const auto FloorAt=[&](FVector Floor,double Tolerance)
        {
            const FVector Above(0,0,45);
            FHitResult Hit;
            const FVector At=Point(Floor);
            return World->LineTraceSingleByChannel(Hit,At+Above,At-Above,ECC_Pawn,Query) &&
                Pawn->GetCharacterMovement()->IsWalkable(Hit) && FMath::Abs(Hit.ImpactPoint.Z-At.Z)<=Tolerance;
        };
        const FVector Bottom(355,380,8),Top(355,1148,428),Arrival(355,1300,428);
        constexpr int32 Steps=24;
        int32 Supported=0;
        for (int32 I=0;I<Steps;++I)
        {
            const FVector Tread=FMath::Lerp(Bottom,Top,(I+.5)/Steps);
            if (FloorAt(Tread,11.)) ++Supported;
            else UE_LOG(LogTemp,Error,TEXT("WATCHMAKER_CHECK missing stair support step=%d"),I+1);
        }
        // Lift the capsule by the extra clearance of its rounded foot on the incline.
        const double Gradient=(Top.Z-Bottom.Z)/(Top.Y-Bottom.Y);
        const FVector Rise(0,0,Capsule->GetScaledCapsuleRadius()*(FMath::Sqrt(1.+Gradient*Gradient)-1.));
        const bool bStairs=Supported==Steps && FloorAt({355,250,8},3.) && ClearPath({355,250,8},Bottom+Rise) &&
            ClearPath(Bottom+Rise,Top+Rise);
        const bool bLanding=FloorAt(Arrival,3.) && ClearPath(Top+Rise,Arrival);
        // Sample each exterior wall away from furniture and doors. A window must also block use traces.
        const auto SolidWall=[&](FVector Centre,FVector Across)
        {
            const FVector From=Point(Centre-Across),To=Point(Centre+Across);
            return World->LineTraceTestByChannel(From,To,ECC_Visibility,Query) &&
                World->LineTraceTestByChannel(From,To,ECC_Pawn,Query);
        };
        const bool bWalls=SolidWall({950,11,145},{0,40,0}) && SolidWall({1490,2189,145},{0,40,0}) &&
            SolidWall({11,1400,145},{40,0,0}) && SolidWall({2989,1300,145},{40,0,0}) &&
            SolidWall({851,1250,145},{40,0,0}) && SolidWall({851,2050,145},{40,0,0});
        int32 Passed=0;
        TSet<int32> ItemIds;
        for (const auto& Expected:Fixtures)
        {
            const FVector Base=Point(Expected.Floor);
            APryorsFieldCache* Box=nullptr;
            int32 Matches=0;
            for (TActorIterator<APryorsFieldCache> It(World);It;++It)
                if (It->HeistSite==-2-Expected.Model && It->GetActorLocation().Equals(Base,1.))
                {
                    Box=*It;
                    ++Matches;
                }
            if (!Box)
            {
                UE_LOG(LogTemp,Error,TEXT("WATCHMAKER_CHECK missing model=%d local=%s"),Expected.Model,*Expected.Floor.ToString());
                continue;
            }
            bool bSolid=false;
            TInlineComponentArray<UStaticMeshComponent*> Parts(Box);
            for (const auto* Part:Parts)
                if (Part->IsVisible() && Part->GetStaticMesh() && Part->GetStaticMesh()->GetName()==Expected.Mesh &&
                    Part->GetCollisionEnabled()!=ECollisionEnabled::NoCollision && Part->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block)
                    bSolid=true;
            bool bStock=Box->Stock.Num()==Expected.Stacks && !Box->FurnitureState &&
                PryorsFieldGrid::Units(Box->Stock,Expected.Prize)==1;
            for (const auto& Item:Box->Stock)
            {
                if (Item.Id<=0 || ItemIds.Contains(Item.Id) || Item.bPersonal || Item.Count<1 ||
                    Item.Count>PryorsFieldGrid::StackLimit(Item.Kind) ||
                    !PryorsFieldGrid::CanPlace(Box->Stock,Item,Item.Cell,Item.Id)) bStock=false;
                ItemIds.Add(Item.Id);
            }
            if (Expected.Model==5)
            {
                const auto Shown=Box->Shown();
                bStock=bStock && Box->IsShelf() && Shown.Num()==Expected.Stacks;
                for (const auto& Item:Box->Stock)
                    if (!Shown.Contains(Item.Id)) bStock=false;
            }
            const FVector Forward=FRotator(0,Expected.Yaw+90.,0).Vector();
            const FVector Stand=Expected.Floor+FRotator(0,Expected.Yaw,0).Vector()*120.;
            const FVector Front=Point(Stand)+Lift;
            const bool bFree=FloorAt(Stand,3.) &&
                !World->OverlapBlockingTestByChannel(Front,FQuat::Identity,ECC_Pawn,Body,Query);
            Pawn->SetActorLocation(Front,false,nullptr,ETeleportType::TeleportPhysics);
            const bool bInside=Box->CanReach(*Pawn);
            // Still within the normal 180 cm reach, behind the facade or the dividing wall.
            Pawn->SetActorLocation(Base+Lift-Forward*120.,false,nullptr,ETeleportType::TeleportPhysics);
            const bool bThroughWall=Box->CanReach(*Pawn);
            const bool bFacing=Box->GetActorForwardVector().Equals(Forward,.001);
            if (Matches==1 && bFacing && bSolid && bStock && bFree && bInside && !bThroughWall) ++Passed;
            UE_LOG(LogTemp,Display,TEXT("WATCHMAKER_CHECK model=%d local=%s matches=%d facing=%d solid=%d items=%d stock=%d free=%d inside=%d through_wall=%d"),
                Expected.Model,*Expected.Floor.ToString(),Matches,bFacing,bSolid,Box->Stock.Num(),bStock,bFree,bInside,bThroughWall);
        }
        const bool bPass=bPassage && bWalls && bWing && bStairs && bLanding && bSuite &&
            Passed==int32(UE_ARRAY_COUNT(Fixtures)) && ItemIds.Num()==35;
        UE_LOG(LogTemp,Display,TEXT("WATCHMAKER_TEST %s fixtures=%d items=%d passage=%d walls=%d wing=%d stairs=%d support=%d landing=%d suite=%d"),
            bPass ? TEXT("PASS") : TEXT("FAIL"),Passed,ItemIds.Num(),bPassage,bWalls,bWing,bStairs,Supported,bLanding,bSuite);
        FPlatformMisc::RequestExit(false);
    }

    FDelayedAutoRegisterHelper WatchmakerTestRegistration(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("unattended")) && FParse::Param(FCommandLine::Get(),TEXT("WatchmakerTest")))
            FWorldDelegates::OnWorldTickEnd.AddStatic(&CheckWatchmaker);
    });
}
#endif
