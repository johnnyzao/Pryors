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

namespace BankReview
{
    static bool IsBankMap(const UWorld& World)
    {
        const FString Name=World.GetMapName();
        return Name==TEXT("FozPortoLocalTestZone") || Name==TEXT("DouroPortoLocalTestZone") || Name==TEXT("CarmoPortoLocalTestZone") || Name==TEXT("Bolhao80PortoLocalTestZone") || Name==TEXT("Imperial108PortoLocalTestZone") || Name==TEXT("R2PortoLocalTestZone");
    }

    // One visit on an explicitly requested local launch. Leave the regular TestZone spawn unchanged.
    static FDelayedAutoRegisterHelper RegisterVisit(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("BankReview"))) return;
        if (FApp::IsUnattended() && FParse::Param(FCommandLine::Get(),TEXT("BankWalkTest")))
        {
            static FDelegateHandle WalkHandle;
            WalkHandle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
            {
                if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                    !IsBankMap(*World) || World->GetTimeSeconds()<3.) return;
                auto* PC=World->GetFirstPlayerController();
                auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
                if (!Pawn) return;
                static constexpr double Targets[][2]={{-2670,-480},{-2160,0},{-1510,0},{-810,0}};
                static constexpr double Bolhao[][2]={{-5550,-480},{-5160,0},{-2940,0},{-810,0}};
                const auto& Route=(World->GetMapName()==TEXT("Bolhao80PortoLocalTestZone") || World->GetMapName()==TEXT("Imperial108PortoLocalTestZone") || World->GetMapName()==TEXT("R2PortoLocalTestZone")) ? Bolhao : Targets;
                static int32 Index=0;
                const FVector Here=Pawn->GetActorLocation();
                const FVector Delta(Route[Index][0]-Here.X,Route[Index][1]-Here.Y,0);
                if (Delta.Size()<55 && FMath::Abs(Here.Z-5600)<45)
                {
                    UE_LOG(LogTemp,Display,TEXT("BANK_WALK checkpoint %d %s"),Index,*Here.ToString());
                    if (++Index==4)
                    {
                        FWorldDelegates::OnWorldPostActorTick.Remove(WalkHandle);
                        UE_LOG(LogTemp,Display,TEXT("BANK_WALK PASS"));
                    }
                    return;
                }
                Pawn->AddMovementInput(Delta.GetSafeNormal(),1.f,true);
            });
        }
        if (FApp::IsUnattended() && FParse::Param(FCommandLine::Get(),TEXT("ImperialTour")))
        {
            FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float Dt)
            {
                if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                    World->GetMapName()!=TEXT("Imperial108PortoLocalTestZone") || World->GetTimeSeconds()<3.2) return;
                auto* PC=World->GetFirstPlayerController();
                auto* Pawn=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
                if (!Pawn) return;
                struct FMark { double X,Y,Yaw,Pitch,Hold; };
                static constexpr FMark Route[]={
                    {-6440,-492,25,5,0},{-5550,-482,14,6,0},{-5150,-80,15,4,0},
                    {-4750,-70,0,2,0},{-4380,-165,-42,-16,1.3},{-4140,-120,-4,4,0},
                    {-3380,0,12,16,0},{-2850,40,25,9,0},{-2350,150,22,0,0},
                    {-2050,424,45,-8,1.25},{-1920,200,-28,-2,0},{-1690,15,-18,0,0},
                    {-1290,15,0,6,0},{-930,10,39,-4,1.1},{-785,0,2,18,1.1},
                    {-410,0,0,14,0},{300,0,0,15,0},{852,0,4,6,.2},
                    {847,148,88,-7,.6},{839,565,118,-11,0},{839,938,158,-15,1.2},
                    {839,1350,95,-7,0},{853,1950,90,-5,.35},{756,1990,164,-6,.5},
                    {302,1990,158,-8,0},{-285,1990,159,-7,0},{-718,1990,153,-5,0},
                    {-718,2470,100,-6,0},{-718,2925,94,-8,.45},{-539,2960,51,-17,1.6}
                };
                static int32 Step=0;
                static double Wait=0;
                static double Last=0;
                if(Step>=UE_ARRAY_COUNT(Route)) return;
                const auto& M=Route[Step];
                const FVector Here=Pawn->GetActorLocation();
                const FVector D(M.X-Here.X,M.Y-Here.Y,0);
                const auto R=FMath::RInterpTo(PC->GetControlRotation(),FRotator(M.Pitch,M.Yaw,0),Dt,2.55f);
                PC->SetControlRotation(R);
                if(World->GetTimeSeconds()-Last>1.5)
                {
                    Last=World->GetTimeSeconds();
                    UE_LOG(LogTemp,Display,TEXT("TOUR_TRACK %d %.2f %s"),Step,Last,*Here.ToString());
                }
                if(D.Size2D()<30 || Wait>0)
                {
                    Wait+=Dt;
                    if(Wait>=M.Hold)
                    {
                        UE_LOG(LogTemp,Display,TEXT("TOUR_MARK %d %.2f %s"),Step,World->GetTimeSeconds(),*Here.ToString());
                        Wait=0;
                        ++Step;
                    }
                    return;
                }
                Pawn->AddMovementInput(D.GetSafeNormal(),FMath::Clamp(D.Size2D()/105.,.62,.97),true);
            });
        }



        if (FApp::IsUnattended() && FParse::Param(FCommandLine::Get(),TEXT("R2Cross")))
        {
            FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
            {
                if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                    World->GetMapName()!=TEXT("R2PortoLocalTestZone") || World->GetTimeSeconds()<4.) return;
                auto* PC=World->GetFirstPlayerController();
                auto* A=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
                if(!A) return;
                static TWeakObjectPtr<APryorsCharacter> Other;
                static int32 Pass=0;
                static double Start=-1;
                static bool Met=false;
                if(Pass>=4) return;
                const int32 S=Pass%2 ? -1 : 1;
                const double YA=S*(Pass>=2?1425.:1305.);
                const double YB=S*(Pass>=2?1305.:1425.);
                if(!Other.IsValid()) Other=World->SpawnActor<APryorsCharacter>(A->GetClass(),FVector(3570,YB,6200),FRotator::ZeroRotator);
                auto* B=Other.Get();
                if(!B) return;
                if(Start<0)
                {
                    B->GetCharacterMovement()->bRunPhysicsWithNoController=true;
                    if(!A->TeleportTo(FVector(4200,YA,6200),FRotator(0,180,0)) ||
                       !B->TeleportTo(FVector(3570,YB,6200),FRotator::ZeroRotator)) return;
                    for(auto* P:{A,B}) {P->GetCharacterMovement()->StopMovementImmediately(); P->GetCharacterMovement()->SetMovementMode(MOVE_Walking);}
                    Start=World->GetTimeSeconds();
                    Met=false;
                    return;
                }
                const FVector U=A->GetActorLocation(),V=B->GetActorLocation();
                if(FMath::Abs(U.X-V.X)<22 && FMath::Abs(U.Z-V.Z)<5 && FMath::Abs(U.Y-YA)<10 && FMath::Abs(V.Y-YB)<10)
                    Met=true;
                if(U.X>3585) A->AddMovementInput(-FVector::ForwardVector,.8f,true);
                if(V.X<4185) B->AddMovementInput(FVector::ForwardVector,.8f,true);
                if((U.X<=3585 && V.X>=4185) || World->GetTimeSeconds()-Start>7)
                {
                    UE_LOG(LogTemp,Display,TEXT("R2_CROSS %d %s %s %s"),Pass,Met && U.X<=3585 && V.X>=4185 ? TEXT("PASS"):TEXT("FAIL"),*U.ToString(),*V.ToString());
                    ++Pass;
                    Start=-1;
                }
            });
        }
        if (FApp::IsUnattended() && FParse::Param(FCommandLine::Get(),TEXT("R2Tour")))
        {
            FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float Dt)
            {
                if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                    World->GetMapName()!=TEXT("R2PortoLocalTestZone") || World->GetTimeSeconds()<3.2) return;
                auto* PC=World->GetFirstPlayerController();
                auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
                if(!P) return;
                struct FSpot { double X,Y,Yaw,Pitch,Hold; };
                static constexpr FSpot Path[]={
                    {-6440,-492,25,5,0},{-5550,-482,14,6,0},{-5150,-80,15,4,0},
                    {-4750,-70,0,2,0},{-4380,-165,-42,-16,1.3},{-4140,-120,-4,4,0},
                    {-3380,0,12,16,0},{-2850,0,26,8,.5},{-2200,0,0,0,0},
                    {-1450,0,-29,-6,.65},{-760,0,-6,9,0},{100,0,16,14,0},
                    {550,0,23,20,.7},{1200,0,8,7,0},{1700,0,47,-5,.55},
                    {1700,650,80,-6,0},{1700,1360,45,-4,0},{2500,1360,8,-4,0},
                    {3500,1360,0,-7,0},{4040,1410,35,-6,.4},{4040,2100,90,3,.4},
                    {4200,2100,0,-6,.6},{4200,1360,-90,0,.4},{3570,1360,180,-6,.5},
                    {3570,800,-115,-9,0},{3570,120,180,-12,1.8},{3570,-650,-134,-6,0},
                    {3570,-1400,-77,-5,0},{3570,-1850,-5,-5,.8},{3850,-1850,0,-5,.6},
                    {3850,-1850,180,-7,3.8},{3270,-1850,180,-6,.4},{3270,-1320,97,-4,0},
                    {3270,-650,144,-5,.4},{2930,-460,175,-5,0},{2380,-460,200,-7,1.5}};
                static int32 I=0;
                static double Held=0,Last=0;
                if(I>=UE_ARRAY_COUNT(Path)) return;
                const auto& T=Path[I];
                const FVector H=P->GetActorLocation(),D(T.X-H.X,T.Y-H.Y,0);
                PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(),FRotator(T.Pitch,T.Yaw,0),Dt,2.9f));
                if(World->GetTimeSeconds()-Last>1.0)
                {
                    Last=World->GetTimeSeconds();
                    UE_LOG(LogTemp,Display,TEXT("R2_TRACK %d %.2f %s"),I,Last,*H.ToString());
                }
                if(D.Size2D()<17 || Held>0)
                {
                    Held+=Dt;
                    if(Held>=T.Hold)
                    {
                        UE_LOG(LogTemp,Display,TEXT("R2_MARK %d %.2f %s"),I,World->GetTimeSeconds(),*H.ToString());
                        Held=0;
                        ++I;
                    }
                    return;
                }
                P->AddMovementInput(D.GetSafeNormal(),FMath::Clamp(D.Size2D()/85.,.52,.98),true);
            });
        }

        if (FParse::Param(FCommandLine::Get(),TEXT("R2Links")))
        {
            FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
            {
                if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                    World->GetMapName()!=TEXT("R2PortoLocalTestZone") || World->GetTimeSeconds()<3.) return;
                auto* PC=World->GetFirstPlayerController();
                auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
                if (!P) return;
                const FVector Here=P->GetActorLocation();
                if (FApp::IsUnattended() && FParse::Param(FCommandLine::Get(),TEXT("TestBankFlights")))
                {
                    static int32 Index=0;
                    static double Started=0;
                    if(Index>=20) return;
                    const double S=Index<10?1.:-1.;
                    const double H=(Index/5)%2==0?4900.:5600.;
                    if(Index%5==0)
                    {
                        if(P->TeleportTo(FVector(4040,S*1459,H),FRotator(0,S*90,0)))
                        {
                            ++Index;
                            Started=World->GetTimeSeconds();
                        }
                        return;
                    }
                    static constexpr int32 Positions[][2]={{0,0},{4040,2100},{4200,2100},{4200,1459},{3570,1459}};
                    const auto& T=Positions[Index%5];
                    FVector Delta(T[0]-Here.X,S*T[1]-Here.Y,0);
                    if (Delta.Size2D()<20 || World->GetTimeSeconds()-Started>8)
                    {
                        UE_LOG(LogTemp,Display,TEXT("R2_FLIGHT %d %s %s"),Index,Delta.Size2D()<20 ? TEXT("PASS"):TEXT("BLOCKED"),*Here.ToString());
                        ++Index;
                        Started=World->GetTimeSeconds();
                    }
                    else P->AddMovementInput(Delta.GetSafeNormal(),0.74f,true);
                    return;
                }



                const bool Test=FApp::IsUnattended() && FParse::Param(FCommandLine::Get(),TEXT("R2LinkTest"));
                static int32 Step=0;
                static double Next=4;
                if(Test && (Step>=12 || World->GetTimeSeconds()<Next)) return;
                if(Test && Step%6==0)
                {
                    if(P->TeleportTo(FVector(3850,Step<6 ? 1850 : -1850,5600),FRotator(0,180,0))) ++Step;
                    Next=World->GetTimeSeconds()+.6;
                    return;
                }
                if (FMath::Abs(Here.X-3850)>72 || FMath::Abs(FMath::Abs(Here.Y)-1850)>96) return;
                int32 Direction=PC->WasInputKeyJustPressed(EKeys::PageUp) ? 1 : (PC->WasInputKeyJustPressed(EKeys::PageDown) ? -1 : 0);
                if(Test) Direction=(Step%6==1 || Step%6>=4) ? 1 : -1;
                if(FApp::IsUnattended() && FParse::Param(FCommandLine::Get(),TEXT("R2Tour")) && Here.Y<0 && Here.Z>5200)
                {
                    static double Entered=-1;
                    if(Entered<0) Entered=World->GetTimeSeconds();
                    if(World->GetTimeSeconds()-Entered>(Here.Z>5900?2.2:3.5)) Direction=-1;
                }
                if (!Direction) return;
                const int32 Floor=Here.Z<5200 ? 0 : (Here.Z>5900 ? 2 : 1);
                const int32 Goal=Floor+Direction;
                if (Goal<0 || Goal>2) return;
                constexpr double Levels[]={4900,5600,6200};
                if(P->TeleportTo(FVector(3850,Here.Y>0 ? 1850 : -1850,Levels[Goal]),FRotator(0,180,0)))
                {
                    P->GetCharacterMovement()->StopMovementImmediately();
                    PC->SetControlRotation(FRotator(0,180,0));
                    UE_LOG(LogTemp,Display,TEXT("R2_LINK %d %d %s"),Floor,Goal,*P->GetActorLocation().ToString());
                    if(Test) {++Step; Next=World->GetTimeSeconds()+.7;}
                }
            });
        }


        static FDelegateHandle VisitHandle;
        VisitHandle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (!World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                !IsBankMap(*World) || World->GetTimeSeconds()<2.) return;
            const auto* State=World->GetGameState<APryorsGameState>();
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* Runner=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Runner || !State || !State->Block || !State->Block->Shop.bLab || (!FApp::IsUnattended() && !PC->FieldReady())) return;
            const FVector Street=FVector((World->GetMapName()==TEXT("Bolhao80PortoLocalTestZone") || World->GetMapName()==TEXT("Imperial108PortoLocalTestZone") || World->GetMapName()==TEXT("R2PortoLocalTestZone")) ? -7110 : -4110,-480,5602);
            if (!Runner->TeleportTo(Street,FRotator(0,12,0))) return;
            Runner->GetCharacterMovement()->StopMovementImmediately();
            PC->SetControlRotation(FRotator(6,12,0));
            FWorldDelegates::OnWorldPostActorTick.Remove(VisitHandle);
            UE_LOG(LogTemp,Display,TEXT("BANK_REVIEW player on the square"));
        });
    });
}
#endif
