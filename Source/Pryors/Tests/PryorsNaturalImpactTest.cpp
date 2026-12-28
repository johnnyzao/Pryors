#if !UE_BUILD_SHIPPING
#include "PryorsContact.h"
#include "PryorsBulletSurface.h"
#include "PryorsNaturalImpact.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "TimerManager.h"
#include "UnrealClient.h"

namespace
{
    void TestNaturalImpacts(UWorld* World)
    {
        if (!World || !World->GetMapName().EndsWith(TEXT("TestZone")) || World->GetNetMode()!=NM_Standalone ||
            !FParse::Param(FCommandLine::Get(),TEXT("NaturalImpactTest"))) return;
        FTimerHandle Start;
        World->GetTimerManager().SetTimer(Start,FTimerDelegate::CreateWeakLambda(World,[World]()
        {
            using namespace PryorsContact;
            using FX=FNaturalImpact;
            const auto* PC=World->GetFirstPlayerController();
            if (!PC || !PC->PlayerCameraManager) return;
            const auto* Camera=PC->PlayerCameraManager.Get();
            const auto View=Camera->GetCameraRotation();
            const auto Eye=Camera->GetCameraLocation();
            Prepare(World);
            TActorIterator<APryorsContactFX> It(World);
            if (!It) return;
            auto* Pool=*It;
            auto* Mesh=Pool->FindComponentByClass<UDynamicMeshComponent>();
            bool OK=Mesh && Mesh->GetMaterial(0) && Mesh->GetMesh()->VertexCount()==4*(FX::Pieces+FX::Clouds);
            struct FCase { uint8 Kind; bool Panel,Tyre,Lamp; FX::EFinish Expected; };
            const FCase Cases[]={
                {Brick,false,false,false,FX::Wall},{Stone,false,false,false,FX::Rock},
                {Wood,false,false,false,FX::Timber},{Metal,false,false,false,FX::Steel},
                {Glass,false,false,false,FX::Pane},{Metal,true,false,false,FX::Panel},
                {SmallGlass,true,false,false,FX::Window},{Metal,true,true,false,FX::Tyre},
                {Metal,true,false,true,FX::Lamp},{Unmapped,false,false,false,FX::Unknown}
            };
            for (int32 I=0;I<UE_ARRAY_COUNT(Cases);++I)
            {
                const auto& C=Cases[I];
                const FVector At=Eye+View.RotateVector(FVector(380,(I%5-2)*113,I<5 ? 102 : -20));
                OK &= FX::Finish(C.Kind,C.Panel,C.Tyre,C.Lamp)==C.Expected;
                Show(World,At,-View.Vector(),C.Kind,C.Panel,C.Tyre,C.Lamp);
                OK &= Pool->LastPoint.Equals(At) && Pool->LastKind==Look(C.Kind);
            }
            OK &= PryorsBulletSurface::Debris(PryorsBulletSurface::Render)==Brick &&
                  PryorsBulletSurface::Original(PryorsBulletSurface::Masonry)==Unmapped;
            FTimerHandle Capture,Done;
            World->GetTimerManager().SetTimer(Capture,FTimerDelegate::CreateWeakLambda(Pool,[Pool,Mesh,OK]()
            {
                const bool Rendered=OK && Mesh->IsVisible() && Pool->ChipCount()>0;
                UE_LOG(LogTemp,Display,TEXT("NATURAL_PROBE profiles=10 rendered=%d pieces=%d"),int32(Rendered),Pool->ChipCount());
                FString Path;
                if (FParse::Value(FCommandLine::Get(),TEXT("NaturalCapture="),Path))
                    FScreenshotRequest::RequestScreenshot(Path,false,false);
            }),.09f,false);
            World->GetTimerManager().SetTimer(Done,FTimerDelegate::CreateWeakLambda(Pool,[Pool,Mesh,OK]()
            {
                const bool Clean=OK && !Mesh->IsVisible() && Pool->ChipCount()==0 && !Pool->IsActorTickEnabled();
                UE_LOG(LogTemp,Display,TEXT("NATURAL_PROBE clean=%d"),int32(Clean));
                FPlatformMisc::RequestExit(false);
            }),3.5f,false);
        }),3.f,false);
    }
    FAutoConsoleCommandWithWorld NaturalProbe(TEXT("Pryors.TestNaturalImpacts"),TEXT("Check local bullet effects in TestZone."),
        FConsoleCommandWithWorldDelegate::CreateStatic(&TestNaturalImpacts));
}
#endif
