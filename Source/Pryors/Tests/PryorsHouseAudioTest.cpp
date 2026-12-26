#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "Audio.h"
#include "AudioDevice.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "PryorsConnection.h"
#include "PryorsHomeDoors.h"
#include "PryorsNeighbourhood.h"
#include "PryorsRaid.h"

// Capture the real moving doors in My Base, on a private test profile with the garage shut.
struct FPryorsHouseAudioProbe
{
    TWeakObjectPtr<UWorld> Scene;
    FPryorsHomeDoors Leaves;
    FPryorsRaid Visit;
    int32 Door=INDEX_NONE,Step=0;
    double Time=-4;

    bool Finish(bool Good)
    {
        UE_LOG(LogTemp,Display,TEXT("HOUSE_AUDIO %s step=%d"),Good ? TEXT("PASS") : TEXT("FAIL"),Step);
        FPlatformMisc::RequestExit(false);
        return false;
    }

    bool Tick(float Dt)
    {
        using namespace PryorsNeighbourhoodPlan;
        UWorld* World=Scene.Get();
        if (!World) return false;
        Time+=Dt;
        if (Time<0) return true;
        auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
        auto Device=World->GetAudioDevice();
        if (!PC || !Device.IsValid()) return Finish(false);
        const int32 Kind=PryorsNeighbourhood::Chosen();
        const auto Listen=[PC](FVector Point)
        {
            PC->SetAudioListenerOverride(nullptr,Point+FVector(100,200,40),FRotator(0,-90,0));
        };
        if (Step==0)
        {
            FDoorway List[MostDoors];
            const int32 N=Doorways(Kind,List);
            for (int32 I=0;I<N;++I) if (List[I].bGate) { Door=I; break; }
            UE_LOG(LogTemp,Display,TEXT("HOUSE_AUDIO choice=%d garage=%d"),PryorsNeighbourhood::ResidenceChoice(),Door);
            if (Door==INDEX_NONE) return Finish(false);
            Listen(Leaves.Aim(Kind,Door,false).At);
            Device->StartRecording(nullptr,12.f);
            Time=0;
            ++Step;
        }
        if ((Step==1 && Time>=1) || (Step==2 && Time>=3.5))
        {
            if (!Leaves.Use(*PC,Door)) return Finish(false);
            ++Step;
        }
        Leaves.Tick(*World,Dt);
        if (Step==3 && Time>=6)
        {
            if (Leaves.Moving(Door) || Leaves.Open()) return Finish(false);
            Visit.Raid.Begin(PryorsRaidRules::Trials[FMath::Min(Kind,2)]);
            Visit.Frame=PryorsNeighbourhood::PlotFrame(Visit.Raid.Plot);
            Listen(Visit.Frame.TransformPosition(FVector(0,Home[Visit.Raid.Kind].Deep/2,1.2)*100));
            Visit.Raid.GateAt=PryorsRaidRules::GateSeconds;
            ++Step;
        }
        if (Step==4)
        {
            Visit.Raid.Now=Time-6;
            Visit.TickGate(*World);
        }
        if (Time<11) return true;
        PC->ClearAudioListenerOverride();
        float Channels=0,Hz=0;
        const auto& Data=Device->StopRecording(nullptr,Channels,Hz);
        if (Channels<1 || Hz<1 || Data.Num()<Channels*Hz*10 || Visit.GateStep!=2) return Finish(false);
        TArray<int16> PCM;
        PCM.Reserve(Data.Num());
        for (float V : Data) PCM.Add(int16(FMath::Clamp(V,-1.f,1.f)*32767.f));
        TArray<uint8> Wav;
        SerializeWaveFile(Wav,reinterpret_cast<const uint8*>(PCM.GetData()),PCM.Num()*2,int32(Channels),int32(Hz));
        return Finish(FFileHelper::SaveArrayToFile(Wav,*(FPaths::ProjectSavedDir()/TEXT("HouseAudio.wav"))));
    }

    static void Run(UWorld* World)
    {
        FString User;
        if (!World || World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("Menu")) ||
            !FParse::Param(FCommandLine::Get(),TEXT("HouseAudioTest")) || !FParse::Value(FCommandLine::Get(),TEXT("UserDir="),User) ||
            !FPaths::IsUnderDirectory(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()),
                FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("output")))) return;
        auto Probe=MakeShared<FPryorsHouseAudioProbe>();
        Probe->Scene=World;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Probe](float Dt){ return Probe->Tick(Dt); }));
    }
};

static FAutoConsoleCommandWithWorld HouseAudioTest(TEXT("Pryors.TestHouseAudio"),TEXT("Record a garage cycle and a raid gate."),
    FConsoleCommandWithWorldDelegate::CreateStatic(&FPryorsHouseAudioProbe::Run));
#endif
