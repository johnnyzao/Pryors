#include "CoreMinimal.h"

#if WITH_EDITOR && !UE_BUILD_SHIPPING
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Misc/App.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "RenderTimer.h"
#include "RHIStats.h"
#include "PryorsCharacter.h"
#include "PryorsStreet.h"
#include "UnrealClient.h"

// Opt-in Development study. No player look, profile, wardrobe catalogue or default asset is written.
namespace CutFenceStudy
{
    static constexpr int32 Plan[]={0,1,1,0,0,1,1,0,1,0,0,1,1,0,0,1};
    static constexpr int32 Warm=45, Samples=150;
    struct FSession
    {
        FString Folder,Rows,Mode;
        TWeakObjectPtr<ACameraActor> Camera;
        TWeakObjectPtr<USkeletalMeshComponent> Drivers[2],Parts[2][2];
        FVector Origin;
        float Length=0,Speed=365,Range=158,Angle=0,OffsetX=0,OffsetY=0,Height=0,Spacing=55;
        int32 Frame=0;
        double Last=0;
        bool Done=false;

        void End(bool Good)
        {
            Done=true;
            UE_LOG(LogTemp,Display,TEXT("FENCE %s mode=%s frames=%d"),Good ? TEXT("PASS") : TEXT("FAILED"),*Mode,Frame);
            FPlatformMisc::RequestExit(false);
        }

        bool Setup(UWorld* W,APlayerController* PC,APryorsCharacter* Player)
        {
            const TCHAR* Args=FCommandLine::Get();
            FParse::Value(Args,TEXT("FenceSpeed="),Speed);
            FParse::Value(Args,TEXT("FenceRange="),Range);
            FParse::Value(Args,TEXT("FenceAngle="),Angle);
            FParse::Value(Args,TEXT("FenceX="),OffsetX);
            FParse::Value(Args,TEXT("FenceY="),OffsetY);
            FParse::Value(Args,TEXT("FenceZ="),Height);
            FParse::Value(Args,TEXT("FenceSpacing="),Spacing);
            auto* Jog=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd"));
            if (!Jog || !Player->GetMesh()->GetSkeletalMeshAsset()) return false;
            Length=Jog->GetPlayLength();
            Origin=Player->GetActorLocation()-FVector(0,0,Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
            Origin+=FVector(OffsetX,OffsetY,Height);
            UE_LOG(LogTemp,Display,TEXT("FENCE origin=%s cycle=%.4f leader=%s"),*Origin.ToString(),Length,*Player->GetMesh()->GetSkeletalMeshAsset()->GetName());
            Player->SetActorHiddenInGame(true);
            if (auto* Hud=PC->GetHUD()) Hud->bShowHUD=false;
            Camera=W->SpawnActor<ACameraActor>();
            if (!Camera.IsValid()) return false;
            Camera->GetCameraComponent()->SetFieldOfView(94);
            Camera->GetCameraComponent()->bConstrainAspectRatio=false;
            PC->SetViewTarget(Camera.Get());
            for (int32 I=0;I<2;++I)
            {
                auto* Subject=W->SpawnActor<AActor>();
                auto* Rig=NewObject<USkeletalMeshComponent>(Subject);
                Drivers[I]=Rig;
                Subject->SetRootComponent(Rig);
                Rig->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Rig->SetSkeletalMesh(Player->GetMesh()->GetSkeletalMeshAsset());
                Rig->RegisterComponent();
                Rig->PlayAnimation(Jog,true);
                Rig->SetPlayRate(0);
                PryorsStreet::Wear(*Rig,PryorsStreet::Hero(1-I));
                for (USceneComponent* Child:Rig->GetAttachChildren())
                    if (Child->ComponentHasTag(TEXT("PryorsStreet"))) Parts[I][0]=Cast<USkeletalMeshComponent>(Child);
                auto* Base=Parts[I][0].Get();
                const FString Root=FParse::Param(Args,TEXT("FenceBudget")) ?
                    TEXT("/Game/Developers/CutFenceStudy01/Budget") : TEXT("/Game/Developers/CutFenceStudy01");
                auto* Mesh=LoadObject<USkeletalMesh>(nullptr,*(Root/(I ? TEXT("SK_Fence_M") : TEXT("SK_Fence_F"))));
                if (!Base || !Mesh || Mesh->GetMaterials().Num()!=3) return false;
                UE_LOG(LogTemp,Display,TEXT("FENCE base=%s study=%s"),*GetNameSafe(Base->GetSkeletalMeshAsset()),*Mesh->GetPathName());
                auto* Suit=NewObject<USkeletalMeshComponent>(Subject);
                Parts[I][1]=Suit;
                Suit->SetupAttachment(Rig);
                Suit->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Suit->SetSkeletalMesh(Mesh);
                Suit->bReceivesDecals=Base->bReceivesDecals;
                for (int32 J=0;J<3;++J)
                {
                    const FString Name=Mesh->GetMaterials()[J].MaterialSlotName.ToString();
                    if (Name.Contains(TEXT("Skin")) || Name.Contains(TEXT("Detail")))
                    {
                        const FString Match=I ? Name : TEXT("Raven_")+Name;
                        const int32 Slot=Base->GetMaterialIndex(FName(*Match));
                        if (Slot!=INDEX_NONE) Suit->SetMaterial(J,Base->GetMaterial(Slot));
                    }
                    UE_LOG(LogTemp,Display,TEXT("FENCE slot=%s material=%s"),*Name,*GetNameSafe(Suit->GetMaterial(J)));
                }
                Suit->RegisterComponent();
                PryorsStreet::Follow(*Suit,*Rig);
                for (int32 M=0;M<2;++M) Parts[I][M]->SetForcedLOD(1);
            }
            Rows=TEXT("block,light,sample,frame_ms,game_ms,render_ms,gpu_ms,draws,primitives,raven,hush\n");
            return true;
        }

        void Tick(UWorld* World)
        {
            if (Done || !World || !World->IsGameWorld() || World->GetNetMode()!=NM_Standalone ||
                World->GetMapName()!=TEXT("TestZone") || World->GetTimeSeconds()<5.) return;
            auto* PC=World->GetFirstPlayerController();
            auto* Player=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
            if (!Player) return;
            if (Frame==0 && !Setup(World,PC,Player)) { End(false); return; }
            if (!Camera.IsValid() || !Drivers[0].IsValid() || !Drivers[1].IsValid()) { End(false); return; }
            const double Now=FPlatformTime::Seconds();
            const bool Perf=Mode==TEXT("bench"), Trial=Mode==TEXT("trial");
            const int32 Block=Warm+Samples;
            const int32 Start=Perf ? 360 : 190;
            const int32 Local=Frame-Start;
            const int32 Index=FMath::Max(0,Local)/Block, At=FMath::Max(0,Local)%Block;
            if (Perf && Index>=int32(UE_ARRAY_COUNT(Plan)))
            {
                End(FFileHelper::SaveStringToFile(Rows,*(Folder/TEXT("frames.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM));
                return;
            }
            if (!Perf && Local>=(Trial ? 27 : 224)) { End(true); return; }
            const int32 Choice=Local<0 ? int32(Frame>=Start/2) : Perf ? Plan[Index] : Trial ? int32(Local>=6) : 1;
            const int32 Step=Perf ? FMath::Max(0,At-Warm) : Trial ? FMath::Max(0,Local/3)*26 : FMath::Max(0,Local);
            // The identical 2.5 s track repeats for each measured block. No image reads while timing.
            const float T=Perf ? Step/60.f : (Step%108)/30.f;
            const FRotator Heading(0,Angle,0);
            const FVector Track=Heading.Vector();
            const FVector Side=Heading.RotateVector(FVector(0,1,0));
            const FVector Middle=Origin+Track*(810-Speed*T);
            PC->SetViewTarget(Camera.Get());
            for (int32 I=0;I<2;++I)
            {
                auto* Rig=Drivers[I].Get();
                Rig->GetOwner()->SetActorLocationAndRotation(Middle+Side*(I ? Spacing : -Spacing),FRotator(0,90+Angle,0));
                Rig->SetPosition(FMath::Fmod(T+I*.237f+Length-.033f,Length),false);
                Parts[I][0]->SetVisibility(!Choice);
                Parts[I][1]->SetVisibility(Choice!=0);
            }
            const bool Back=!Perf && Step>=108;
            const float Oblique=Perf ? 0.f : 0.13f*FMath::Sin(T*1.72f);
            const FVector Aim=Middle+FVector(0,0,92);
            const FVector Eye=Aim+Track*(Back ? Range*1.06f : -Range)+Side*(Oblique*Range)+FVector(0,0,10);
            Camera->SetActorLocationAndRotation(Eye,(Aim-Eye).Rotation());
            if (Perf && Local>=0 && At>=Warm)
            {
                Rows+=FString::Printf(TEXT("%d,%d,%d,%.5f,%.5f,%.5f,%.5f,%u,%u,%d,%d\n"),Index,Choice,At-Warm,
                    1000.*(Now-Last),FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),
                    FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),uint32(GNumDrawCallsRHI[0]),uint32(GNumPrimitivesDrawnRHI[0]),
                    int32(Parts[0][Choice]->WasRecentlyRendered(.3f)),int32(Parts[1][Choice]->WasRecentlyRendered(.3f)));
            }
            if (!Perf && Local>=0 && (Trial ? Local%3==2 : Local<216))
                FScreenshotRequest::RequestScreenshot(Folder/FString::Printf(TEXT("%s%04d.png"),*Mode,Trial ? Step/26 : Step),false,false);
            if (Frame%180==0) UE_LOG(LogTemp,Display,TEXT("FENCE frame=%d choice=%d"),Frame,Choice);
            Last=Now;
            ++Frame;
        }
    };
    static FDelayedAutoRegisterHelper Register(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("CutFenceStudy")) || !FApp::IsUnattended()) return;
        static FSession Run;
        if (!FParse::Value(FCommandLine::Get(),TEXT("FenceTask="),Run.Mode) ||
            !FParse::Value(FCommandLine::Get(),TEXT("FenceOutput="),Run.Folder)) return;
        FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* W,ELevelTick,float){ Run.Tick(W); });
    });
}
#endif
