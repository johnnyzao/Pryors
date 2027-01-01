#include "PryorsHomeMode.h"

#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/Paths.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHomeKeyRack.h"
#include "PryorsNeighbourhood.h"
#include "PryorsOnline.h"
#include "PryorsPortoItems.h"
#include "PryorsSceneryMesh.h"
#include "TimerManager.h"
#include "UnrealClient.h"

// Two separate sessions on the same isolated profile. Drive the actual station,
// inventory hit tests and pointer handlers, then check the world and disk.
struct FPryorsKeyRackProbe
{
    using FBase=PryorsCity::FBase;
    using EZone=PryorsFieldInventoryUI::EZone;
    static constexpr uint8 Route[]={PryorsPortoItems::R02,PryorsPortoItems::B02,PryorsPortoItems::R04,
        PryorsPortoItems::B08,PryorsPortoItems::C05};
    FString Folder;
    bool bReturning=false;
    int32 Step=0,Bad=0;
    FTimerHandle Timer;

    void Check(bool bPass,const TCHAR* Label)
    {
        Bad+=!bPass;
        UE_LOG(LogTemp,Display,TEXT("PORTO_RACK %s %s"),bPass ? TEXT("ok") : TEXT("FAIL"),Label);
    }

    bool Press(APryorsPlayerController& PC,FPryorsHomePanel& Page,EZone Zone,int32 Cell)
    {
        if (!Page.IsOpen() || Page.Page!=FPryorsHomePanel::EPage::KeyRack) return false;
        const auto Screen=Page.ItemsView(FVector2D(-1,-1));
        for (int32 Y=4;Y<684;Y+=8)
            for (int32 X=4;X<1216;X+=8)
            {
                const FVector2D At(X,Y);
                const auto Hit=PryorsFieldInventoryUI::Hit(Screen,1216,684,At);
                if (Hit.Zone!=Zone || Hit.Cell!=Cell) continue;
                Page.ItemsPointer(PC,1216,684,At,true,false);
                Page.ItemsPointer(PC,1216,684,At,false,false);
                return true;
            }
        return false;
    }

    void Inspect(UWorld& World,bool bStored)
    {
        FBase Saved;
        bool bMatches=Saved.Load() && Saved.House==1;
        const auto Hooks=PryorsHomeKeyRack::Stored(Saved);
        const auto& Pack=Saved.Rooms[FBase::Backpack];
        bMatches&=Saved.Rooms[0].Num()==(bStored ? 5 : 0) && Saved.Rooms[1].IsEmpty() &&
            Pack.Num()==(bStored ? 1 : 6) && PryorsFieldGrid::Units(Pack,PryorsPortoItems::H01)==1;
        for (int32 I=0;I<UE_ARRAY_COUNT(Route);++I)
            bMatches&=Hooks[I]==(bStored ? Route[I] : 0) && PryorsFieldGrid::Units(Pack,Route[I])==int32(!bStored);
        Check(bMatches,bStored ? TEXT("saved on hooks, goods still in pack") : TEXT("pack holds every item once"));
        int32 Displays=0,Details=0;
        TSet<FString> Names;
        for (TActorIterator<AActor> It(&World);It;++It)
            if (It->ActorHasTag(TEXT("HomeRackKeys")))
            {
                ++Displays;
                TInlineComponentArray<UPryorsSceneryMesh*> Keys(*It);
                for (auto* Key : Keys) if (UStaticMesh* Mesh=Key->GetStaticMesh()) Names.Add(Mesh->GetName());
                TInlineComponentArray<UInstancedStaticMeshComponent*> Pieces(*It);
                for (auto* Batch : Pieces) Details+=Batch->GetInstanceCount();
            }
        Check(bStored ? Displays==1 && Names.Num()==4 && Names.Contains(TEXT("R02")) && Names.Contains(TEXT("B02")) &&
            Names.Contains(TEXT("R04")) && Names.Contains(TEXT("B08")) && Details>=5*16+4 : Displays==0,
            bStored ? TEXT("four imported keys, five rings and a card on the wall") : TEXT("no carried key on the wall"));
    }

    void Tick(APryorsHomeMode& Mode)
    {
        UWorld& World=*Mode.GetWorld();
        auto* PC=Cast<APryorsPlayerController>(World.GetFirstPlayerController());
        auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
        if (!Player || !PC->FieldReady()) return;
        auto& Floor=Mode.PlantationFloor;
        auto& Page=Floor.Home;
        const auto Frame=PryorsNeighbourhood::KeyRack();
        const auto Facing=(-Frame.GetRotation().GetForwardVector()).Rotation();
        const auto Shot=[&](const TCHAR* Name){FScreenshotRequest::RequestScreenshot(Folder/Name,true,false);};
        switch (Step++)
        {
        case 0:
            Inspect(World,bReturning);
            Check(!PryorsNeighbourhood::CanUseKeyRack(*Player),TEXT("unavailable at the street entrance"));
            Check(Player->TeleportTo(Frame.TransformPosition(FVector(108,-22,-35)),Facing),TEXT("approach the rack"));
            PC->SetControlRotation(Facing);
            break;
        case 1: case 2: case 3:
        {
            FVector Eye; FRotator Rotation;
            PC->GetPlayerViewPoint(Eye,Rotation);
            PC->SetControlRotation((Frame.GetLocation()-Eye).Rotation());
            break;
        }
        case 4:
            Check(Floor.Focus.Station==PryorsPlantation::EStation::KeyRack && PryorsNeighbourhood::CanUseKeyRack(*Player),
                TEXT("the reticle selects the rack in the house"));
            Shot(TEXT("station.png"));
            break;
        case 5: Floor.Use(); break;
        case 6:
            Check(Page.IsOpen() && Page.Page==FPryorsHomePanel::EPage::KeyRack && Page.ItemsView(FVector2D(-1,-1)).bKeyRack,
                TEXT("open rack from the physical interaction"));
            Shot(TEXT("inventory.png"));
            break;
        case 7:
            if (bReturning)
                for (int32 I=0;I<UE_ARRAY_COUNT(Route);++I) Check(Press(*PC,Page,EZone::Store,I),TEXT("withdraw one item"));
            else Check(Press(*PC,Page,EZone::Action,0),TEXT("store credentials using the inventory button"));
            Inspect(World,!bReturning);
            break;
        case 8:
            Check(Press(*PC,Page,EZone::Action,1) && !Page.IsOpen(),TEXT("close rack from inventory"));
            break;
        case 9:
            if (auto* Camera=World.SpawnActor<ACameraActor>(Frame.TransformPosition(FVector(94,0,0)),Facing))
                PC->SetViewTarget(Camera);
            break;
        // Leave time for the freshly loaded materials to finish compiling.
        case 21: Shot(TEXT("hooks.png")); break;
        case 23:
            UE_LOG(LogTemp,Display,TEXT("PORTO_RACK RESULT %s"),Bad ? TEXT("FAIL") : TEXT("PASS"));
            World.GetTimerManager().ClearTimer(Timer);
            FPlatformMisc::RequestExit(false);
            break;
        }
    }
};

void RunPryorsKeyRackProbe(APryorsHomeMode& Mode)
{
    FString Probe,User;
    const auto Root=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output"));
    if (Mode.GetNetMode()!=NM_Standalone || PryorsOnline::On() ||
        !FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),Probe) ||
        !FParse::Value(FCommandLine::Get(),TEXT("UserDir="),User) ||
        !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(Probe),Root) ||
        !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(User),Root) ||
        FPaths::GetCleanFilename(Probe)!=TEXT("rack.cmd") || !FPaths::FileExists(Probe+TEXT(".base"))) return;
    const auto Test=MakeShared<FPryorsKeyRackProbe>();
    Test->bReturning=FParse::Param(FCommandLine::Get(),TEXT("RackReturn"));
    Test->Folder=FPaths::GetPath(Probe)/(Test->bReturning ? TEXT("return") : TEXT("deposit"));
    Mode.GetWorldTimerManager().SetTimer(Test->Timer,FTimerDelegate::CreateWeakLambda(&Mode,
        [Test,&Mode](){ Test->Tick(Mode); }),.5f,true,2.f);
}
#endif
