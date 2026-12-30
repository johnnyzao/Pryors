#if !UE_BUILD_SHIPPING
#include "PryorsBout.h"
#include "PryorsCharacter.h"
#include "PryorsGameState.h"
#include "PryorsKeys.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "UnrealClient.h"

// One TestZone server and two rendered clients, with the real buttons. The first fighter punches all the time.
// The second one holds the guard in the first round and drops it in the next. Tests/BoutNet.ps1.
void APryorsBout::Probe()
{
    using namespace PryorsBoutRules;
    static bool bDone=false,bPlaced=false,bOver=false;
    static double Joined=-1.,Began=-1.;
    if (bDone) return;
    const double Now=GetWorld()->GetTimeSeconds();
    const auto Say=[&](bool bGood,const TCHAR* Who,const FString& Facts)
    {
        bDone=true;
        UE_LOG(LogTemp,Display,TEXT("BOUT_NET %s role=%s %s"),bGood ? TEXT("PASS") : TEXT("FAIL"),Who,*Facts);
    };
    // The longest frames of each peer once the fight is on, so a freeze shows with its cause beside it in the log.
    static double Before=0.,Worst=0.;
    const double Real=FPlatformTime::Seconds(),Gap=Before>0. ? (Real-Before)*1000. : 0.;
    Before=Real;
    if (Phase>=uint8(EPhase::Fight))
    {
        if (Gap>70.) UE_LOG(LogTemp,Display,TEXT("BOUT_NET long frame ms=%.0f phase=%d left=%.2f"),Gap,int32(Phase),Rules.Left);
        Worst=FMath::Max(Worst,Gap);
    }
    if (HasAuthority())
    {
        TArray<APryorsCharacter*> People;
        for (TActorIterator<APryorsCharacter> It(GetWorld());It;++It) if (!It->IsBot() && It->GetController() && It->GetPlayerState()) People.Add(*It);
        if (People.Num()<2) return;
        if (Joined<0.) Joined=Now;
        if (!bPlaced)
        {
            if (Now-Joined<4.) return;
            for (int32 I=0;I<2;++I)
            {
                auto& P=*People[I];
                P.bHolstered=true;
                P.EquipUntil=P.ReloadUntil=0.;
                P.HP=77;
                P.SetActorLocation(GetActorLocation()+FVector(I ? 90. : -90.,0,110),false,nullptr,ETeleportType::TeleportPhysics);
                P.ForceNetUpdate();
            }
            bPlaced=true;
            Began=Now;
            UE_LOG(LogTemp,Display,TEXT("BOUT_NET placed"));
            return;
        }
        if (Rules.Phase==EPhase::Over && !bOver)
        {
            bOver=true;
            bSeenWrong|=Rules.Side[Rules.Winner].Wins!=RoundsToWin;
        }
        if (bOver && Rules.Phase!=EPhase::Over)
        {
            bool bBack=true;
            for (auto* P : People) bBack&=P->HP==77 && !P->Downed() && !P->Out();
            Say(!bSeenWrong && bBack && SeenGuarded>0 && SeenSpent>0 && SeenOpen>0,TEXT("server"),
                FString::Printf(TEXT("guarded=%d out_of_breath=%d open=%d restored=%d wrong=%d worst_ms=%.0f"),SeenGuarded,SeenSpent,SeenOpen,int32(bBack),int32(bSeenWrong),Worst));
        }
        else if (Now-Began>150.) Say(false,TEXT("server"),TEXT("timeout"));
        return;
    }
    auto* PC=GetWorld()->GetFirstPlayerController();
    auto* Me=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    if (!Me) return;
    static int32 MySide=INDEX_NONE,Frames=0,Punches=0,Low=100;
    static double Next=0.;
    static bool bFire=false,bAim=false,bFought=false,bSawGuard=false;
    const auto Key=[&](EPryorsAction Action,bool bDown)
    {
        PC->InputKey(FInputKeyEventArgs(GetWorld()->GetGameViewport()->Viewport,FInputDeviceId::CreateFromInternalId(0),
            PryorsKeys::Get(Action),bDown ? IE_Pressed : IE_Released,bDown ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
    };
    const int32 I=Side(*Me);
    if (Fighting() && I!=INDEX_NONE && Fighters[1-I])
    {
        MySide=I;
        bFought=true;
        // A picture of the fight goes to the folder of the player.
        if (Frames==40) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("fight.png"),true,false);
        ++Frames;
        Low=FMath::Min(Low,Me->HP);
        auto& Other=*Fighters[1-I];
        FRotator Look=(Other.GetActorLocation()-Me->GetActorLocation()).Rotation();
        Look.Pitch=0;
        PC->SetControlRotation(Look);
        if (I==0)
        {
            // Close enough to reach, whatever the last exchange did to the distance.
            if (FVector::Dist2D(Other.GetActorLocation(),Me->GetActorLocation())>95.) Me->AddMovementInput(Look.Vector());
            bSawGuard|=Other.FistGuard() && Other.BoxingGuard()==1.f;
            if (Now>=Next) { bFire=!bFire; Key(EPryorsAction::Fire,bFire); if (bFire) ++Punches; Next=Now+(bFire ? .08 : .58); }
        }
        else
        {
            const bool bWant=!Wins[0] && !Wins[1];
            if (bWant!=bAim) { bAim=bWant; Key(EPryorsAction::Aim,bAim); }
            bSawGuard|=Me->FistGuard() && Me->BoxingGuard()==1.f;
        }
        return;
    }
    if (bFire) { bFire=false; Key(EPryorsAction::Fire,false); }
    if (bFought && Phase<uint8(EPhase::Count))
        Say(bSawGuard && Frames>30 && (MySide==0 ? Punches>3 : Low<60) && Me->HP==77,MySide ? TEXT("guard") : TEXT("puncher"),
            FString::Printf(TEXT("frames=%d punches=%d saw_guard=%d lowest=%d hp=%d worst_ms=%.0f"),Frames,Punches,int32(bSawGuard),Low,Me->HP,Worst));
}
#endif
