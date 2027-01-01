// Standalone bank rehearsal. Never awards persistent equipment or touches a city save.
#if !UE_BUILD_SHIPPING
#include "PortoMotion.h"
namespace PortoLocal
{
    enum EPart { Pass, Tool, Lift, Return, Door, Mounted, Gold, Relic, Count };
    struct FRun
    {
        TArray<TWeakObjectPtr<AActor>> Parts[Count];
        bool HasPass=false,HasTool=false,HasGold=false,HasRelic=false,Complete=false;
        bool Held=false,Opened=false,Started=false;
        FMotion Motion;
        uint32 Shots=0;
        float Drilled=0.f,Travel=0.f;
        double Side=1.;
        FVector Anchor=FVector::ZeroVector;
        FString Hint;
        float Hold=0.f;
        int32 Step=0;
        double Since=0.;
        bool SimHeld=false;
        void Hide(EPart Id)
        {
            for (auto& Ref:Parts[Id]) if (AActor* A=Ref.Get())
            {
                A->SetActorEnableCollision(false);
                A->SetActorHiddenInGame(true);
            }
        }
        void Find(UWorld* W)
        {
            static const FName Tags[]={TEXT("PortoPass"),TEXT("PortoDrill"),TEXT("PortoLift"),
                TEXT("PortoReturn"),TEXT("PortoDoor"),TEXT("PortoMounted"),TEXT("PortoGold"),TEXT("PortoRelic")};
            for (TActorIterator<AActor> It(W);It;++It)
            {
                for (int32 I=0;I<Count;++I)
                    if (It->ActorHasTag(Tags[I])) Parts[I].Add(*It);
            }
            if (!Ready()) return;
            for (TActorIterator<AActor> It(W);It;++It) Motion.Identify(**It);
            UE_LOG(LogTemp,Display,TEXT("PORTO_MOTION leaves=%d"),Motion.Leaves.Num());
            for (int32 I=0;I<Count;++I)
                UE_LOG(LogTemp,Display,TEXT("PORTO_RAID %s parts=%d"),*Tags[I].ToString(),Parts[I].Num());
            Hide(Mounted);
            for (const auto& Ref:Parts[Door])
                if (AActor* A=Ref.Get()) if (auto* C=A->GetRootComponent())
                    if (C->Mobility!=EComponentMobility::Movable) C->SetMobility(EComponentMobility::Movable);
        }
        bool Ready() const
        {
            for (const auto& Group:Parts) if (Group.IsEmpty()) return false;
            return true;
        }
    };
    static TMap<TWeakObjectPtr<UWorld>,FRun> Runs;

    static bool Move(APryorsCharacter& P,APryorsPlayerController& C,const FVector& To,double Yaw)
    {
        const FRotator Facing(0.,Yaw,0.);
        if (!P.TeleportTo(To,Facing,false,false)) return false;
        P.GetCharacterMovement()->StopMovementImmediately();
        C.SetControlRotation(Facing);
        return true;
    }

    static void BeginRide(FRun& R,APryorsCharacter& P,APryorsPlayerController& C,bool Up)
    {
        auto& M=R.Motion;
        M.Elapsed=0.;
        M.Crossed=false;
        M.Failed=false;
        M.Ascending=Up;
        M.UpperOpened=M.LowerOpened=false;
        if (!Up) M.Read=false;
        C.SetIgnoreMoveInput(true);
        P.GetCharacterMovement()->StopMovementImmediately();
    }

    static void Ride(FRun& R,APryorsCharacter& P,APryorsPlayerController& C,float Delta)
    {
        auto& M=R.Motion;
        M.Elapsed+=Delta;
        const double T=M.Elapsed;
        const double Time=T-(M.Ascending ? 0. : .52);
        if (!M.Ascending && T<1.)
            if (AActor* Card=R.Parts[Pass][0].Get()) M.Swipe(*Card,R.Side,T);
        const int32 Landing=R.Side>0 ? 1 : -1;
        const double Out=FMotion::Ramp(Time,0.,.61)*(1.-FMotion::Ramp(Time,1.,1.61));
        const double In=FMotion::Ramp(Time,1.33,1.83)*(1.-FMotion::Ramp(Time,2.24,2.9));
        M.Slide(Landing,M.Ascending ? In : Out);
        M.Slide(0,M.Ascending ? Out : In);
        if (C.PlayerCameraManager && Time>.72)
        {
            const float Fade=float(FMotion::Ramp(Time,.72,1.18)*(1.-FMotion::Ramp(Time,1.72,2.10)));
            C.PlayerCameraManager->SetManualCameraFade(Fade,FLinearColor::Black,false);
        }
        if (!M.Crossed && Time>=1.43)
        {
            M.Crossed=true;
            M.Failed=P.Out() || P.Downed() || !(M.Ascending ?
                Move(P,C,{477,R.Side*1470,5605},180.) : Move(P,C,{-1050,0,4905},0.));
        }
        if (Time<2.9) return;
        M.Elapsed=-1.;
        C.SetIgnoreMoveInput(false);
        if (C.PlayerCameraManager) C.PlayerCameraManager->StopCameraFade();
        if (M.Failed) { C.CityNotice(TEXT("Lift obstructed"),true); return; }
        ++M.Trips;
        if (M.Ascending)
        {
            R.Complete=R.HasRelic && R.HasGold;
            C.CityNotice(R.Complete ? TEXT("Heist complete / Gold and golden rabelo") : TEXT("Banking hall"));
        }
        else C.CityNotice(TEXT("Basement / Vault ahead"));
        UE_LOG(LogTemp,Display,TEXT("PORTO_MOTION trip=%d read=%d upper=%d lower=%d"),M.Trips,int32(M.Read),int32(M.UpperOpened),int32(M.LowerOpened));
    }

    // Exercise the same input mapping and checks as a player. Only the approaches are staged.
    static void Check(FRun& R,APryorsCharacter& P,APryorsPlayerController& C,double Now)
    {
        if (R.Step<0 || Now<2.) return;
        const auto Key=[&](bool Down)
        {
            if (Down==R.SimHeld) return;
            R.SimHeld=Down;
            C.InputKey(FInputKeyEventArgs::CreateSimulated(PryorsKeys::Get(EPryorsAction::Use),
                Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f));
        };
        const auto Finish=[&](bool Ok)
        {
            Key(false);
            UE_LOG(LogTemp,Display,TEXT("PORTO_RAID %s step=%d time=%.2f pos=%s"),Ok?TEXT("PASS"):TEXT("FAIL"),R.Step,Now,*P.GetActorLocation().ToString());
            R.Step=-1;
            FPlatformMisc::RequestExit(false);
        };
        if (!R.Ready() || Now>65.) { Finish(false); return; }
        static const FVector Spots[]={
            {481,1570,5605},{943,1494,6205},{481,1570,5605},{-260,0,4905},
            {-1120,150,4905},{-248,858,5605},{481,1570,5605},{-260,0,4905},
            {-260,0,4905},{345,196,4905},{345,-196,4905},{-1120,150,4905}};
        if (!R.Since)
        {
            static const double Angles[]={12.,0.,-9.,0.,160.,180.,12.,0.,0.,90.,-90.,160.};
            if (!Move(P,C,Spots[R.Step],Angles[R.Step])) { Finish(false); return; }
            R.Since=Now;
        }
        const double Age=Now-R.Since;
        static const FString Folder=[]
        {
            FString Dir;
            FParse::Value(FCommandLine::Get(),TEXT("PortoRaidShots="),Dir);
            return Dir;
        }();
        const auto Shot=[&](uint32 Bit,const TCHAR* Name)
        {
            if (Folder.IsEmpty() || (R.Shots&Bit) || FScreenshotRequest::IsScreenshotRequested()) return;
            R.Shots|=Bit;
            FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,Name),false,false);
        };
        if (R.Step==2 && Age>.51) Shot(1,TEXT("card.png"));
        if (R.Step==2 && Age>1.31) Shot(2,TEXT("lift.png"));
        if (R.Step==8 && Age>2.1) Shot(4,TEXT("drill.png"));
        if (R.Step==8 && Age>9.6) Shot(8,TEXT("open.png"));
        if (R.Step==9 && Age>.45) Shot(16,TEXT("gold.png"));
        if (R.Step==11 && Age>3.22) Shot(32,TEXT("guards.png"));
        const double Duration=R.Step==8 ? 8.6 : R.Step==7 ? .8 : .24;
        Key(Age>.15 && Age<.15+Duration);
        const bool LiftStep=R.Step==2 || R.Step==4 || R.Step==6 || R.Step==11;
        if (Age<Duration+(R.Step==8 ? 2.4 : LiftStep ? 3.75 : .53)) return;
        if (LiftStep && (R.Motion.Elapsed>=0. || !R.Motion.Read || !R.Motion.UpperOpened ||
            !R.Motion.LowerOpened || R.Motion.Leaves.Num()!=6)) { Finish(false); return; }
        const double Z=P.GetActorLocation().Z;
        bool Ok=false;
        switch (R.Step)
        {
        case 0: Ok=!R.HasPass && Z>5500 && C.CityMessage==TEXT("Bank pass required"); break;
        case 1: Ok=R.HasPass; break;
        case 2: case 6: Ok=Z<5100 && P.GetActorLocation().X < -900; break;
        case 3: Ok=!R.HasTool && R.Drilled==0 && C.CityMessage==TEXT("Drill required"); break;
        case 4: Ok=Z>5500 && !R.Complete; break;
        case 5: Ok=R.HasTool; break;
        case 7: Ok=R.Drilled>0 && R.Drilled<2 && !R.Opened; break;
        case 8:
        {
            FHitResult Hit;
            const auto* Capsule=P.GetCapsuleComponent();
            Ok=R.Motion.BitEngaged && R.Opened && !P.GetWorld()->SweepSingleByChannel(Hit,FVector(-260,0,4905),FVector(250,0,4905),
                FQuat::Identity,Capsule->GetCollisionObjectType(),Capsule->GetCollisionShape(),
                FCollisionQueryParams(SCENE_QUERY_STAT(PortoPassage),false,&P),
                FCollisionResponseParams(Capsule->GetCollisionResponseToChannels()));
            break;
        }
        case 9: Ok=R.HasGold && !R.HasRelic; break;
        case 10: Ok=R.HasRelic && !R.Complete; break;
        case 11: Finish(R.Complete && Z>5500); return;
        }
        if (!Ok) { Finish(false); return; }
        UE_LOG(LogTemp,Display,TEXT("PORTO_RAID checked=%d"),R.Step);
        ++R.Step;
        R.Since=0.;
    }
}

bool PortoLocalHint(UWorld* W,FVector& At,FString& Text,float& Hold)
{
    const auto* R=PortoLocal::Runs.Find(TWeakObjectPtr<UWorld>(W));
    if (!R || R->Hint.IsEmpty()) return false;
    At=R->Anchor; Text=R->Hint; Hold=R->Hold;
    return true;
}

namespace PortoLocal
{
static void AdvanceRaid(UWorld* World,float Delta)
{
    if (!World || World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("PortoLocalTestZone"))) return;
    auto* C=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
    auto* P=C ? Cast<APryorsCharacter>(C->GetPawn()) : nullptr;
    const TWeakObjectPtr<UWorld> Id(World);
    if (!Runs.Contains(Id))
    {
        for (auto It=Runs.CreateIterator();It;++It) if (!It.Key().IsValid()) It.RemoveCurrent();
        Runs.Add(Id).Find(World);
    }
    auto& R=Runs.FindChecked(Id);
    R.Hint.Reset(); R.Hold=0.f;
    if (!P || !C->IsLocalController()) return;
    if (R.Ready()) PortoGuards::Tick(World,P,R.Drilled>0.f,R.Opened,R.Complete,Delta);
    const double Now=World->GetTimeSeconds();
    static const bool Test=FParse::Param(FCommandLine::Get(),TEXT("unattended")) && FParse::Param(FCommandLine::Get(),TEXT("PortoRaidTest"));
    if (Test) Check(R,*P,*C,Now);
    if (!R.Ready()) return;
    if (R.Motion.Elapsed>=0.)
    {
        Ride(R,*P,*C,Delta);
        return;
    }
    if (R.Drilled>0.f && R.Drilled<8.f)
        if (AActor* Drill=R.Parts[Mounted][0].Get()) R.Motion.Bore(*Drill,R.Drilled,false);
    if (R.Drilled>=8.f && !R.Opened)
    {
        const float Drop=FMath::Min(600.f-R.Travel,Delta*400.f);
        for (auto& Ref:R.Parts[Door]) if (auto* A=Ref.Get()) A->AddActorWorldOffset(FVector(0,0,-Drop),false,nullptr,ETeleportType::TeleportPhysics);
        R.Travel+=Drop;
        if (R.Travel>=599.99f)
        {
            R.Opened=true;
            C->CityNotice(TEXT("Vault open / Take the gold and the rabelo"));
        }
    }
    const bool Down=PryorsKeys::Down(C,EPryorsAction::Use);
    const bool Press=(!R.Held && Down) || PryorsKeys::Pressed(C,EPryorsAction::Use);
    R.Held=Down;
    if (P->Out() || P->Downed() || C->SettingsOpen() || C->MapOpen() || C->FieldOpen() || C->Trading() || C->bShowMouseCursor) return;
    if (!R.Started && Now>1.)
    {
        C->CityNotice(TEXT("Bank pass upstairs / Drill behind the tellers"));
        R.Started=true;
    }
    const FVector Pos=P->GetActorLocation();
    const auto Near=[&](FVector Point,const TCHAR* Caption,double Radius=160.)
    {
        if (FMath::Abs(Point.Z-Pos.Z)>155. || FVector::DistSquared2D(Pos,Point)>Radius*Radius) return false;
        R.Anchor=Point; R.Hint=Caption;
        return true;
    };
    const double Side=Pos.Y>=0 ? 1. : -1.;
    if (!R.HasPass && Near({1044,1494,6178},TEXT("Take the bank pass")))
    {
        if (Press) { R.HasPass=true; R.Hide(Pass); C->CityNotice(TEXT("Bank pass collected")); }
    }
    else if (!R.HasTool && Pos.X>-415 && Near({-353,858,5582},TEXT("Take the drill")))
    {
        if (Press) { R.HasTool=true; R.Hide(Tool); C->CityNotice(TEXT("Drill collected")); }
    }
    else if (!R.Complete && Pos.X<635 && Near({606,Side*1600,5640},TEXT("Use the bank pass at the lift"),200.))
    {
        if (!Press) return;
        if (!R.HasPass) { C->CityNotice(TEXT("Bank pass required"),true); return; }
        R.Side=Side;
        BeginRide(R,*P,*C,false);
    }
    else if (Near({-1250,200,4940},TEXT("Return to the banking hall"),225.))
    {
        if (!Press) return;
        BeginRide(R,*P,*C,true);
    }
    else if (R.Drilled<8.f && Pos.X<0 && Near({-136,0,4935},TEXT("Hold Interact to drill"),198.))
    {
        if (!R.HasTool) { if (Press) C->CityNotice(TEXT("Drill required"),true); return; }
        R.Hold=float(FMath::CeilToInt32(8.f-R.Drilled));
        if (!Down) return;
        if (R.Drilled==0.f) for (auto& Ref:R.Parts[Mounted]) if (auto* A=Ref.Get()) A->SetActorHiddenInGame(false);
        const int32 Previous=FMath::CeilToInt32(R.Hold);
        R.Drilled=FMath::Min(8.f,R.Drilled+Delta);
        const int32 Left=FMath::CeilToInt32(8.f-R.Drilled);
        R.Hold=float(Left);
        if (AActor* Drill=R.Parts[Mounted][0].Get()) R.Motion.Bore(*Drill,R.Drilled,true);
        if (!Left) R.Hide(Mounted);
        else if (Press || Left!=Previous) C->CityNotice(FString::Printf(TEXT("Drill running / %d s left"),Left));
    }
    else if (R.Opened && !R.HasGold && Near({345,335,5010},TEXT("Take the gold"),204.))
    {
        if (Press) { R.HasGold=true; R.Hide(Gold); C->CityNotice(R.HasRelic ? TEXT("Return to the lift") : TEXT("Gold collected")); }
    }
    else if (R.Opened && !R.HasRelic && Near({345,-335,5010},TEXT("Take the golden rabelo"),204.))
    {
        if (Press) { R.HasRelic=true; R.Hide(Relic); C->CityNotice(R.HasGold ? TEXT("Return to the lift") : TEXT("Golden rabelo collected")); }
    }
}
}
static void TickPortoLocal(UWorld* World,float Delta)
{
    PortoLocal::AdvanceRaid(World,Delta);
}
#endif
