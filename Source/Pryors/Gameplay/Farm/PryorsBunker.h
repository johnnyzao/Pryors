#pragma once

#include "CoreMinimal.h"
#include "PryorsFarmStations.h"
#include "PryorsFarmPanel.h"

class AHUD;
class APryorsPlayerController;
class UCanvas;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;

// Owned by the private HomeMode. No persistent references across level travel.
struct FPryorsBunker
{
    void Tick(APryorsPlayerController& PC,float Dt);
    void Draw(AHUD& HUD,UCanvas& Canvas,APryorsPlayerController& PC);
    bool Contains(FVector Position) const;
    bool Modal() const { return Panel.IsOpen() || Passage>0.f; }
    void Use() { bUse=true; }

private:
    PryorsFarm::FStations Layout;
    PryorsFarm::FFocus Focus;
    FPryorsFarmPanel Panel;
    bool bUse=false,bReady=false,bReported=false,bDescending=false;
    float Passage=0,NoticeSeconds=0;
    FString Notice;
    PryorsFarm::Time LastRead=-1;
    TWeakObjectPtr<AActor> Entrance,Room,Fixtures,Stock;
    TWeakObjectPtr<UInstancedStaticMeshComponent> Plants[6];
    TArray<TWeakObjectPtr<UStaticMeshComponent>> Rotors;
    int32 Structure=-1;
    uint64 Stages=MAX_uint64;
    int Stored[9]{},OnBench=-1,Fill=-1;

    void BuildEntrance(UWorld& World);
    void BuildRoom(UWorld& World);
    void LeaveRoom();
    void Refresh(UWorld& World,const PryorsFarm::State& Farm);
    void Transition(APryorsPlayerController& PC,float Dt);
    void Interact(APryorsPlayerController& PC,PryorsFarm::Store& Farm,PryorsFarm::Time Now);
};
