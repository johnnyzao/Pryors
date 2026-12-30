#if !UE_BUILD_SHIPPING
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsCar.h"
#include "InputKeyEventArgs.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "TimerManager.h"
#include "HAL/IConsoleManager.h"

namespace PryorsExitArm
{
    // No argument: a car with both shoulders. Bike: both motorcycles. Press: the sight, then the
    // trigger, pressed .05 s after the exit and again at rest, as the measure of a normal raise.
    void Start(const TArray<FString>& Args,UWorld* World)
    {
        const bool bBike=Args.Contains(TEXT("Bike")), bPress=Args.Contains(TEXT("Press"));
        if (!World || World->GetNetMode()!=NM_Standalone || !World->GetMapName().EndsWith(TEXT("TestZone"))) return;
        FTimerHandle Timer;
        World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,bBike,bPress]()
        {
            static int32 Take=0, Phase=0;
            static double At=0.;
            static TWeakObjectPtr<APryorsCar> Car;
            static uint64 Frame=0;
            static bool bPressed=false;
            if (Frame==GFrameCounter || Take>=26) return;
            Frame=GFrameCounter;
            auto* PC=Cast<APryorsPlayerController>(World->GetFirstPlayerController());
            auto* P=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            const double Now=World->GetTimeSeconds();
            if (!P || Now<3. || !PC->FieldReady()) return;
            const FVector Base(-14200,-11500,3500);
            const int32 Design=(Take+7)%13;
            if (!Phase)
            {
                if (!Take)
                {
                    auto* Floor=World->SpawnActor<AActor>();
                    auto* Box=NewObject<UBoxComponent>(Floor);
                    Floor->SetRootComponent(Box);
                    Box->SetBoxExtent(FVector(9000,9000,20));
                    Box->SetCollisionProfileName(TEXT("BlockAll"));
                    Box->SetWorldLocation(Base-FVector(0,0,20));
                    Box->RegisterComponent();
                }
                P->SetActorLocation(Base+FVector(0,600,98));
                if (!PC->EquipTestZoneItem(*P,Design)) return;
                P->PerspectiveOptions.ShoulderMode=Take>=13 && !bBike && !bPress ? PryorsSettings::EShoulderMode::Left : PryorsSettings::EShoulderMode::Right;
                Phase=1;
                At=Now;
            }
            else if (Phase==1 && Now-At>1.)
            {
                Car=World->SpawnActor<APryorsCar>(Base+FVector(0,0,73),FRotator::ZeroRotator);
                if (!Car.IsValid() || !Car->SelectFleetCar(bBike ? (Take>=13 ? 9 : 8) : 7)) { FPlatformMisc::RequestExit(false); return; }
                P->Ride=Car.Get();
                P->RideSeat=0;
                Car->TakeWheel(P);
                Phase=2;
                At=Now;
            }
            else if (Phase>=2)
            {
                if (Phase==2) Car->Speed=969;
                if (Phase==3 && bPress)
                {
                    const double Age=Now-At;
                    const bool bDown=(Age>=.05 && Age<.55) || (Age>=2. && Age<2.5);
                    if (bDown!=bPressed)
                    {
                        bPressed=bDown;
                        PC->InputKey(FInputKeyEventArgs::CreateSimulated(Take>=13 ? EKeys::LeftMouseButton : EKeys::RightMouseButton,
                            bDown ? IE_Pressed : IE_Released,bDown ? 1.f : 0.f));
                    }
                }
                if (Phase==3 || Now-At>.7)
                {
                    FString Row;
                    for (const TCHAR* Name:{TEXT("clavicle_l"),TEXT("upperarm_l"),TEXT("lowerarm_l"),TEXT("hand_l"),TEXT("upperarm_r"),TEXT("lowerarm_r"),TEXT("hand_r")})
                    {
                        const auto Bone=P->GetMesh()->GetSocketTransform(FName(Name),RTS_Component);
                        const auto Q=Bone.GetRotation();
                        const auto X=Bone.GetLocation();
                        Row+=FString::Printf(TEXT(" %.6f %.6f %.6f %.6f %.2f %.2f %.2f"),Q.X,Q.Y,Q.Z,Q.W,X.X,X.Y,X.Z);
                    }
                    UE_LOG(LogTemp,Display,TEXT("EXIT_ARM %d %d %.5f %d%s"),Take,P->DesignIndex(),Phase==2 ? 0. : Now-At,int32(P->Ride!=nullptr),*Row);
                }
                if (Phase==2 && Now-At>.7)
                {
                    P->Dismount(false,FRotator::ZeroRotator);
                    Phase=3;
                    At=Now;
                }
                else if (Phase==3 && Now-At>(bPress ? 2.8 : 1.1))
                {
                    Car->Destroy();
                    Phase=0;
                    if (++Take==26) { UE_LOG(LogTemp,Display,TEXT("EXIT_ARM_DONE")); FPlatformMisc::RequestExit(false); }
                }
            }
        }),.005f,true);
    }
    FAutoConsoleCommandWithWorldAndArgs Command(TEXT("Pryors.TestExitArm"),TEXT("Trace moving dismounts with every weapon."),
        FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Start));
}
#endif
