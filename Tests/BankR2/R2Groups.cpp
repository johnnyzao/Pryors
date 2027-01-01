#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsGameState.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"

#include "GameFramework/GameModeBase.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerState.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace BankNetProbe
{
    // One local dedicated server and independent client processes. Only the
    // start time is shared on disk. Movement uses normal client prediction.
    static void Tick(UWorld* W,ELevelTick,float)
    {
        if(!W || !W->IsGameWorld() || W->GetMapName()!=TEXT("R2PortoLocalTestZone")) return;
        const bool Server=W->GetNetMode()==NM_DedicatedServer;
        if(!Server && W->GetNetMode()!=NM_Client) return;
        int32 N=0;
        FParse::Value(FCommandLine::Get(),TEXT("R2Peers="),N);
        if(N!=4 && N!=8) return;
        static const FString File=[](){
            FString Log;
            FParse::Value(FCommandLine::Get(),TEXT("abslog="),Log);
            return FPaths::GetPath(Log)/TEXT("phase.txt");
        }();
        const int64 Now=FDateTime::UtcNow().GetTicks()/10000;
        static int64 Start=0,Next=0,Last=0;
        static int32 Round=-1;
        static bool Done=false;
        if(Done) return;
        if(FParse::Param(FCommandLine::Get(),TEXT("R2Entry")))
        {
            // Observe the natural join without using any of the crossing setup.
            TArray<APryorsCharacter*> Live;
            for(TActorIterator<APryorsCharacter> It(W);It;++It)
                if(!It->IsBot() && It->GetPlayerState() && (!Server || (It->GetController() && Cast<APlayerController>(It->GetController()) && Cast<APlayerController>(It->GetController())->GetNetConnection())))
                    Live.Add(*It);
            static int32 Joined=-1;
            if(Joined!=Live.Num())
            {
                Joined=Live.Num();
                UE_LOG(LogTemp,Display,TEXT("R2ENTRY LIVE %d"),Joined);
            }
            if(Joined!=N)return;
            if(!Start)
            {
                if(Server)
                {
                    Start=Now+5000;
                    FFileHelper::SaveStringToFile(FString::Printf(TEXT("start=%lld"),Start),*File);
                }
                else
                {
                    FString Line;
                    if(!FFileHelper::LoadFileToString(Line,*File) || !FParse::Value(*Line,TEXT("start="),Start))return;
                }
            }
            const int64 Elapsed=Now-Start;
            if(!Server && Elapsed>=0 && Elapsed<1250)
            {
                auto* PC=W->GetFirstPlayerController();
                if(auto* Pawn=PC?Cast<APryorsCharacter>(PC->GetPawn()):nullptr)
                    Pawn->AddMovementInput(FVector::ForwardVector,.7f,true);
            }
            if(Now>Last+175)
            {
                Last=Now;
                for(auto* P:Live)
                    UE_LOG(LogTemp,Display,TEXT("R2ENTRY POS t=%lld id=%d east=%d local=%d %s"),Elapsed,P->GetPlayerState()->GetPlayerId(),int(P->East()),int(P->IsLocallyControlled()),*P->GetActorLocation().ToString());
            }
            if(Elapsed>5500)
            {
                UE_LOG(LogTemp,Display,TEXT("R2ENTRY DONE count=%d"),Joined);
                Done=true;
            }
            return;
        }


        if(!Server)
        {
            auto* PC=W->GetFirstPlayerController();
            auto* P=PC?Cast<APryorsCharacter>(PC->GetPawn()):nullptr;
            if(!P || !P->GetPlayerState()) return;
            static int64 Poll=0;
            static int32 Sign=0;
            static double Goal=0;
            if(Now>Poll)
            {
                Poll=Now+120;
                FString Line;
                int32 R=-1;
                int64 T=0;
                if(FFileHelper::LoadFileToString(Line,*File) && FParse::Value(*Line,TEXT("round="),R) &&
                    FParse::Value(*Line,TEXT("start="),T) && R>Round)
                {
                    Start=T; Round=R; Sign=0;
                }
            }
            if(Round<0 || Now<Start || Now>Start+6000) return;
            const FVector H=P->GetActorLocation();
            if(Sign==0)
            {
                if(FMath::Abs(H.Z-6194)>30 || FMath::Abs(FMath::Abs(H.Y)-1365)>85) return;
                Sign=H.X<3885?1:-1;
                Goal=H.X+Sign*465.;
                UE_LOG(LogTemp,Display,TEXT("R2NET START r=%d id=%d t=%lld %s"),Round,P->GetPlayerState()->GetPlayerId(),Now-Start,*H.ToString());
            }
            if((Goal-H.X)*Sign>6) P->AddMovementInput(FVector(Sign,0,0),.78f,true);
            if(Now>Last+200)
            {
                Last=Now;
                for(TActorIterator<APryorsCharacter> It(W);It;++It)
                    if(It->GetPlayerState() && !It->IsBot())
                        UE_LOG(LogTemp,Display,TEXT("R2NET OBS r=%d t=%lld id=%d %s"),Round,Now-Start,It->GetPlayerState()->GetPlayerId(),*It->GetActorLocation().ToString());
            }
            return;
        }
        // Keep the sole square spawn vacant while the loopback peers connect.
        // This only runs during staging, before any measured traversal.
        if(Round<0)
        {
            int32 Slot=0;
            for(auto It=W->GetPlayerControllerIterator();It;++It)
            {
                auto* PC=It->Get();
                if(!PC || !PC->GetNetConnection() || !PC->GetPlayerState<APlayerState>()) continue;
                if(!PC->GetPawn() && W->GetAuthGameMode()) W->GetAuthGameMode()->RestartPlayer(PC);
                if(APawn* Pawn=PC->GetPawn();Pawn && Pawn->GetActorLocation().X<-6000)
                {
                    if(Pawn->TeleportTo(FVector(3570,-800+200*Slot,6200),FRotator::ZeroRotator))
                    {
                        Pawn->ForceNetUpdate();
                        UE_LOG(LogTemp,Display,TEXT("R2NET STAGED slot=%d"),Slot);
                    }
                }
                ++Slot;
            }
        }

        TArray<APryorsCharacter*> Players;
        for(auto It=W->GetPlayerControllerIterator();It;++It)
        {
            auto* PC=It->Get();
            auto* P=PC?Cast<APryorsCharacter>(PC->GetPawn()):nullptr;
            if(P && PC->GetNetConnection() && P->GetPlayerState() && !P->IsBot()) Players.Add(P);
        }
        static int32 Count=-1;
        if(Players.Num()!=Count)
        {
            Count=Players.Num();Next=Now+4000;
            UE_LOG(LogTemp,Display,TEXT("R2NET CONNECTIONS %d"),Count);
        }
        if(Count!=N || Now<Next) return;
        Players.Sort([](const APryorsCharacter& A,const APryorsCharacter& B){
            if(A.East()!=B.East()) return !A.East();
            return A.GetPlayerState()->GetPlayerId()<B.GetPlayerState()->GetPlayerId();
        });
        static int64 Times[8];
        static FVector Positions[8];
        if(Start==0)
        {
            if(++Round==4)
            {
                UE_LOG(LogTemp,Display,TEXT("R2NET DONE peers=%d"),Count);
                Done=true;return;
            }
            for(int32 I=0;I<N;++I)
            {
                Players[I]->TeleportTo(FVector(3570,-800+200*I,6200),FRotator::ZeroRotator);
                Players[I]->GetCharacterMovement()->StopMovementImmediately();
            }
            for(int32 I=0;I<N;++I)
            {
                const int32 Team=I/(N/2),Slot=I%(N/2);
                const int32 Dir=(Team^(Round&1))?-1:1;
                const int32 Side=((Slot%2)^(Round/2))?-1:1;
                const double X=3885-Dir*(166.+133.*(Slot/2));
                const double Y=Side*(Team?1425.:1305.);
                Times[I]=-1;
                Positions[I]=FVector(X,Y,6200);
                auto* P=Players[I];
                const bool Ok=P->TeleportTo(Positions[I],FRotator(0,Dir>0?0:180,0));
                P->GetCharacterMovement()->StopMovementImmediately();
                P->ForceNetUpdate();
                UE_LOG(LogTemp,Display,TEXT("R2NET SET r=%d id=%d group=%d east=%d ok=%d %s"),Round,P->GetPlayerState()->GetPlayerId(),Team,int(P->East()),int(Ok),*P->GetActorLocation().ToString());
            }
            Start=Now+3000;
            FFileHelper::SaveStringToFile(FString::Printf(TEXT("round=%d start=%lld"),Round,Start),*File);
            return;
        }
        if(Now<Start) return;
        const bool Sample=Now>=Last+100;
        if(Sample) Last=Now;
        for(int32 I=0;I<N;++I)
        {
            const FVector H=Players[I]->GetActorLocation();
            const int32 Id=Players[I]->GetPlayerState()->GetPlayerId();
            const double Progress=(H.X-Positions[I].X)*(Positions[I].X<3885?1.:-1.);
            if(Sample) UE_LOG(LogTemp,Display,TEXT("R2NET POS r=%d t=%lld id=%d %s"),Round,Now-Start,Id,*H.ToString());
            if(Times[I]<0 && Progress>=445 && FMath::Abs(H.Y-Positions[I].Y)<32 && FMath::Abs(H.Z-6194)<12) Times[I]=Now-Start;
            if(Now-Start>=6300) UE_LOG(LogTemp,Display,TEXT("R2NET END r=%d id=%d time=%lld cm=%.1f %s"),Round,Id,Times[I],Progress,*H.ToString());
        }
        if(Now-Start>=6300) { Start=0; Next=Now+500; }
    }
    static FDelayedAutoRegisterHelper RegisterNetwork(EDelayedRegisterRunPhase::EndOfEngineInit,[](){
        if(FApp::IsUnattended() && (FParse::Param(FCommandLine::Get(),TEXT("R2NetCross")) || FParse::Param(FCommandLine::Get(),TEXT("R2Entry"))))
            FWorldDelegates::OnWorldPostActorTick.AddStatic(&Tick);
    });
}
#endif
