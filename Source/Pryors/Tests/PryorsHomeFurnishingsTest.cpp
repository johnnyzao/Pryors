#include "CoreMinimal.h"
#if WITH_EDITOR
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "PryorsAdminMenu.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeMode.h"
#include "PryorsKeys.h"
#include "PryorsNeighbourhood.h"
#include "PryorsRaidRules.h"
#include "UnrealClient.h"

// Compare the actual registered furnishings in plot space, including visibility and collision.
namespace PryorsRaidInteriorTest
{
    static TArray<FString> Snapshot(UWorld& World,const FTransform& Frame)
    {
        TArray<FString> Rows;
        for (TActorIterator<AActor> It(&World);It;++It)
        {
            if (!It->ActorHasTag(TEXT("HomeFurnishings")) || !It->GetActorTransform().Equals(Frame,.01)) continue;
            TInlineComponentArray<UStaticMeshComponent*> Pieces(*It);
            for (auto* Part : Pieces)
            {
                if (!Part->IsRegistered() || !Part->GetStaticMesh()) continue;
                const FString Name=Part->GetStaticMesh()->GetName();
                if (Name.StartsWith(TEXT("SM_SmallSafe_"))) continue; // Private safe animation.
                const FTransform Local=Part->GetComponentTransform().GetRelativeTransform(Frame);
                const FVector P=Local.GetTranslation();
                const FRotator R=Local.Rotator();
                Rows.Add(FString::Printf(TEXT("%s %d %d %d %d %d %d %d %d"),*Name,int32(Part->IsVisible()),int32(Part->GetCollisionEnabled()),
                    FMath::RoundToInt32(P.X*10),FMath::RoundToInt32(P.Y*10),FMath::RoundToInt32(P.Z*10),
                    FMath::RoundToInt32(R.Pitch),FMath::RoundToInt32(R.Yaw+360)%360,FMath::RoundToInt32(R.Roll+360)%360));
            }
        }
        Rows.Sort();
        return Rows;
    }

    static int32 CheckSet(const TArray<FString>& Rows,int32 Choice)
    {
        const auto Count=[&](const TCHAR* Prefix)
        {
            int32 Total=0;
            for (const auto& Row : Rows) if (Row.StartsWith(Prefix)) ++Total;
            return Total;
        };
        int32 Errors=0;
        for (const TCHAR* Key : {TEXT("SM_HomeMicrowave_Body "),TEXT("SM_HomeMissionBoard_Board "),
             TEXT("SM_HomeSet_EntryMat "),TEXT("SM_HomeSet_Hooks "),TEXT("SM_HomeSet_Shoes "),
             TEXT("SM_HomeSupper_Meter "),TEXT("SM_HomeSupper_Pan "),TEXT("SM_HomeCooker_Body "),
             TEXT("SM_HomeExtractor "),TEXT("SM_HomeSet_Shirt "),TEXT("SM_HomeSet_Floor ")})
            Errors+=Count(Key)!=1;
        const int32 Basins=Choice==2 ? 2 : Choice==4 ? 3 : 1;
        for (const TCHAR* Key : {TEXT("SM_HomeSet_Roll "),TEXT("SM_HomeSet_Brush "),
             TEXT("SM_HomeDressing_Mirror "),TEXT("SM_HomeDressing_Shards ")})
            Errors+=Count(Key)!=Basins;
        const int32 Dinner=Choice==0 || Choice==5 ? 0 : 1;
        for (const TCHAR* Key : {TEXT("SM_HomeSupper_Table "),TEXT("SM_HomeSupper_Glasses "),TEXT("SM_HomeSupper_Shards ")})
            Errors+=Count(Key)!=Dinner;
        Errors+=Count(TEXT("SM_HomeSet_Wardrobe "))!=(Choice==0 ? 0 : Choice==4 ? 2 : 1);
        Errors+=Count(TEXT("SM_HomePatina_Enamel "))!=(Choice==0 ? 0 : 1);
        return Errors;
    }

    static int32 Check(UWorld& World)
    {
        const auto Home=Snapshot(World,FTransform::Identity);
        const int32 Choice=PryorsNeighbourhood::ResidenceChoice();
        int32 Errors=CheckSet(Home,Choice);
        for (const auto& Trial : PryorsRaidRules::Trials)
        {
            const int32 Plot=PryorsNeighbourhood::TrialIndex(Trial.Plot);
            const auto Frame=PryorsNeighbourhood::PlotFrame(Plot);
            const bool Vacant=PryorsNeighbourhood::Vacant(Plot);
            const auto Before=Snapshot(World,Frame);
            PryorsNeighbourhood::ShowRaid(World,Plot,true);
            const auto Inside=Snapshot(World,Frame);
            const bool Same=Trial.Kind==PryorsNeighbourhood::Chosen();
            Errors+=CheckSet(Inside,Same ? Choice : Trial.Kind);
            Errors+=Vacant ? !Before.IsEmpty() : Before!=Inside;
            if (Same) Errors+=Home!=Inside;
            PryorsNeighbourhood::ShowRaid(World,Plot,false);
            Errors+=Snapshot(World,Frame)!=Before || Snapshot(World,FTransform::Identity)!=Home;
            UE_LOG(LogTemp,Display,TEXT("RAID_INTERIOR plot=%d before=%d inside=%d resident=%d errors=%d"),
                Plot,Before.Num(),Inside.Num(),Home.Num(),Errors);
        }
        return Errors;
    }
}

// Keep the normal third-person camera and exercise the real input path in a disposable home.
static FAutoConsoleCommandWithWorld HomeFurnishingsTest(TEXT("Pryors.TestFurnishings"),TEXT("Check use priority in a furnished home."),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
            !FParse::Param(FCommandLine::Get(),TEXT("FurnishingsTest")) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [Scene=TWeakObjectPtr<UWorld>(World),Cover=TWeakObjectPtr<UStaticMeshComponent>(),
             Aim=FVector::ZeroVector,Phase=0,Errors=0,Next=1.5](float) mutable
        {
            auto* W=Scene.Get();
            if (!W) return false;
            auto* PC=Cast<APryorsPlayerController>(W->GetFirstPlayerController());
            auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Player || !W->GetGameViewport() || W->GetTimeSeconds()<Next) return true;
            const auto Press=[&](FKey Key)
            {
                for (bool Down : {true,false})
                    PC->InputKey(FInputKeyEventArgs(W->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
                        Key,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
            };
            const auto Use=PryorsKeys::Get(EPryorsAction::Use);
            if (!Phase)
            {
                Errors+=PryorsRaidInteriorTest::Check(*W);
                for (TActorIterator<AActor> It(W);It && !Cover.IsValid();++It)
                {
                    if (!It->ActorHasTag(TEXT("HomeFurnishings")) || !It->GetActorLocation().IsNearlyZero()) continue;
                    TInlineComponentArray<UStaticMeshComponent*> Pieces(*It);
                    for (auto* Part : Pieces)
                        if (Part->GetStaticMesh() && Part->GetStaticMesh()->GetFName()==TEXT("SM_HomeMissionBoard_Cover"))
                        {
                            Cover=Part;
                            Aim=Part->GetComponentLocation()-FVector(0,0,26.5);
                            FVector Feet=Aim+Part->GetForwardVector()*110;
                            Feet.Z=97;
                            Errors+=!Player->TeleportTo(Feet,(-Part->GetForwardVector()).Rotation());
                            PC->SetControlRotation((-Part->GetForwardVector()).Rotation());
                            break;
                        }
                }
            }
            if (!Cover.IsValid())
            {
                UE_LOG(LogTemp,Error,TEXT("FURNISHINGS missing cover"));
                FPlatformMisc::RequestExit(false);
                return false;
            }
            if (Phase==1 || Phase==4)
            {
                FVector Eye;
                FRotator Rotation;
                PC->GetPlayerViewPoint(Eye,Rotation);
                PC->SetControlRotation((Aim-Eye).Rotation());
            }
            if (Phase==2) Press(PryorsKeys::Get(EPryorsAction::Admin));
            if (Phase==3)
            {
                Errors+=!PC->Admin || !PC->Admin->bOpen;
                Press(Use);
                if (PC->Admin && PC->Admin->bOpen) Press(EKeys::Escape);
            }
            if (Phase==5)
            {
                Errors+=(PC->Admin && PC->Admin->bOpen) || !Cover->IsVisible();
                Press(Use);
            }
            if (Phase==6)
            {
                Errors+=Cover->IsVisible();
                const FTransform Start=PryorsNeighbourhood::Start();
                Errors+=!Player->TeleportTo(Start.GetLocation()+FVector(0,0,130),Start.Rotator());
            }
            if (Phase==7) Press(Use);
            if (Phase==8) Errors+=Cover->IsVisible();
            UE_LOG(LogTemp,Display,TEXT("FURNISHINGS phase=%d admin=%d covered=%d errors=%d"),
                Phase,PC->Admin && PC->Admin->bOpen,Cover->IsVisible(),Errors);
            if (++Phase==9)
            {
                FPlatformMisc::RequestExit(false);
                return false;
            }
            Next=W->GetTimeSeconds()+.8;
            return true;
        }));
    }));
#endif
