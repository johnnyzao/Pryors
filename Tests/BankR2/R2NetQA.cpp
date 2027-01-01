#include "CoreMinimal.h"
#include "Engine/NetDriver.h"
#include "Engine/NetConnection.h"
#include "GameFramework/PlayerState.h"
#include "PryorsCharacter.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "Misc/CommandLine.h"
#if !UE_BUILD_SHIPPING
namespace R2NetQA
{
static FDelayedAutoRegisterHelper Hook(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
{
    FString Clock;
    if(!FApp::IsUnattended() || !FParse::Value(FCommandLine::Get(),TEXT("R2NetClock="),Clock)) return;
    FWorldDelegates::OnWorldPostActorTick.AddLambda([Clock](UWorld* W,ELevelTick,float)
    {
        if(!W || !W->IsGameWorld() || W->GetMapName()!=TEXT("R2PortoLocalTestZone")) return;
        const bool Server=W->GetNetMode()==NM_DedicatedServer;
        if(!Server && W->GetNetMode()!=NM_Client) return;
        static int64 Epoch=0;
        static int Index=-1;
        static int Dir=0;
        static double Last=-1;
        const int64 Now=FDateTime::UtcNow().GetTicks();
        TArray<APryorsCharacter*> Players;
        for(TActorIterator<APryorsCharacter> It(W);It;++It)
            if(It->GetPlayerState() && (!Server || Cast<APlayerController>(It->GetController()))) Players.Add(*It);
        if(!Epoch)
        {
            if(Server)
            {
                if(Players.Num()!=2 || W->GetTimeSeconds()<5) return;
                Epoch=Now+50000000;
                FFileHelper::SaveStringToFile(LexToString(Epoch),*Clock);
            }
            else
            {
                FString S;
                if(!FFileHelper::LoadFileToString(S,*Clock)) return;
                Epoch=FCString::Atoi64(*S);
                if(!Epoch) return;
            }
            UE_LOG(LogTemp,Display,TEXT("DUAL READY server=%d players=%d"),int(Server),Players.Num());
        }
        const double Time=double(Now-Epoch)/10000000.;
        if(Time<0 || Index>=4) return;
        const int Round=int(Time/8.);
        if(Round>=4){Index=4;UE_LOG(LogTemp,Display,TEXT("DUAL DONE"));return;}
        const double T=Time-8.*Round;
        if(Index!=Round)
        {
            Index=Round;Dir=0;
            if(Server && Players.Num()==2)
            {
                for(int i=0;i<2;++i)
                {
                    auto* P=Players[i];
                    const FVector Start(i?3570:4200,(Round%2?-1:1)*((i^(Round/2))?1425:1305),6200);
                    const FRotator R(0,i?0:180,0);
                    P->GetCharacterMovement()->StopMovementImmediately();
                    const bool Ok=P->TeleportTo(Start,R);
                    CastChecked<APlayerController>(P->GetController())->ClientSetLocation(Start,R);
                    P->ForceNetUpdate();
                    UE_LOG(LogTemp,Display,TEXT("DUAL RESET %d %d %d"),Round,i,int(Ok));
                }
            }
        }
        if(!Server)
        {
            auto* PC=W->GetFirstPlayerController();
            auto* P=PC?Cast<APryorsCharacter>(PC->GetPawn()):nullptr;
            if(P && T>=2.0 && T<6.8)
            {
                const auto Pos=P->GetActorLocation();
                if(!Dir && FMath::Abs(Pos.Z-6194)<10 && FMath::Abs(Pos.X-3885)>260) Dir=Pos.X>3885?-1:1;
                if((Dir<0 && Pos.X>3585) || (Dir>0 && Pos.X<4185)) P->AddMovementInput(FVector::ForwardVector*Dir,.68f,true);
            }
        }
        if(Time-Last<.015 || Players.Num()!=2) return;
        Last=Time;
        static int LastSecond=-1;
        if(int(Time)!=LastSecond)
        {
            LastSecond=int(Time);
            auto* ND=W->GetNetDriver();
            if(ND)
            {
                const auto& Sim=ND->PacketSimulationSettings;
                UE_LOG(LogTemp,Display,TEXT("DUAL SIM %d %d %d %d"),LastSecond,Sim.PktLag,Sim.PktLagVariance,Sim.PktLoss);
                if(!Server && ND->ServerConnection)
                {
                    const auto* C=ND->ServerConnection.Get();
                    UE_LOG(LogTemp,Display,TEXT("DUAL PACKETS %d %d %d %d %d"),LastSecond,C->InTotalPackets,C->InTotalPacketsLost,C->OutTotalPackets,C->OutTotalPacketsLost);
                }
                if(Server) for(auto* Pawn:Players) UE_LOG(LogTemp,Display,TEXT("DUAL PING %d %.1f"),LastSecond,Pawn->GetPlayerState()->GetPingInMilliseconds());
            }
        }
        for(auto* P:Players)
        {
            const auto V=P->GetActorLocation();
            UE_LOG(LogTemp,Display,TEXT("DUAL POS %d %.4f %d %.2f %.2f %.2f"),Index,T,int(P->GetLocalRole()),V.X,V.Y,V.Z);
        }
    });
});
}
#endif
