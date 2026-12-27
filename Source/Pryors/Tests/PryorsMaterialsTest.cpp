#if !UE_BUILD_SHIPPING
#include "PryorsContact.h"
#include "PryorsPanelAudio.h"
#include "PryorsGlass.h"
#include "Sound/SoundWave.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "TimerManager.h"

namespace PryorsMaterialsTest
{
    void Start(UWorld* World)
    {
        using namespace PryorsContact;
        auto* Mesh=NewObject<UStaticMeshComponent>(World);
        const FHitResult Hit(nullptr,Mesh,FVector::ZeroVector,FVector::UpVector);
        bool Ok=true;
        struct FCheck { const TCHAR* Name; uint8 Kind; };
        for (const FCheck Check : {FCheck{TEXT("M_brick"),Brick},FCheck{TEXT("M_paving"),Stone},
            FCheck{TEXT("M_timber"),Wood},FCheck{TEXT("M_steel"),Metal},FCheck{TEXT("M_pane"),Glass},
            FCheck{TEXT("M_glass"),Glass},FCheck{TEXT("M_foam"),Unmapped}})
        {
            auto* Material=LoadObject<UMaterialInterface>(nullptr,*(FString(TEXT("/Game/Pryors/Art/Palette/"))+Check.Name));
            Mesh->SetMaterial(0,Material);
            const uint8 Kind=Surface(Hit,true);
            Ok&=Material && Kind==Check.Kind;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_MATERIAL %s kind=%d expected=%d"),Check.Name,Kind,Check.Kind);
        }
        for (const int32 Model : {11,12,17})
        {
            const auto* Pane=PryorsGlass::Find(Model);
            Ok&=Pane && SmallPane((Pane->Left[1]-Pane->Left[0])*(Pane->Height[1]-Pane->Height[0]))==(Model!=11);
        }
        Ok&=Look(GlassDebris)==Glass && Look(SmallGlass)==Glass && !SmallPane(6000.) && SmallPane(5999.);
        auto* BrickImpact=LoadObject<USoundWave>(nullptr,TEXT("/Game/Pryors/Audio/Materials11/Brick1.Brick1"));
        for (const bool Small : {true,false})
        {
            int32 Counts[3]={};
            for (int32 I=0;I<128;++I)
            {
                auto* Wave=UPryorsPanelAudio::GlassBreak(World,Small);
                if (!Wave) continue;
                Ok&=BrickImpact && Wave->SoundClassObject && Wave->SoundClassObject==BrickImpact->SoundClassObject;
                Ok&=Wave->GetPathName().StartsWith(TEXT("/Game/Pryors/Audio/GlassBreaks/Real/"));
                if (!Small && Wave->GetName()==TEXT("Large3")) ++Counts[2];
                if (Wave->GetName()==(Small ? TEXT("Small1") : TEXT("Large1"))) ++Counts[0];
                if (Wave->GetName()==(Small ? TEXT("Small2") : TEXT("Large2"))) ++Counts[1];
            }
            Ok&=Counts[0]>0 && Counts[1]>0 && Counts[0]+Counts[1]+Counts[2]==128 && (Small || Counts[2]>0);
            UE_LOG(LogTemp,Display,TEXT("GLASS_BREAK small=%d first=%d second=%d third=%d"),int32(Small),Counts[0],Counts[1],Counts[2]);
        }
        Ok&=!UPryorsPanelAudio::Play(World,Unmapped,false,false,false);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_MATERIALS mapping=%s"),Ok ? TEXT("PASS") : TEXT("FAIL"));
        if (FParse::Param(FCommandLine::Get(),TEXT("PryorsGlassSpatialProbe")))
        {
            for (int32 I=0;I<9;++I)
            {
                FTimerHandle Timer;
                World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,I]()
                {
                    auto* PC=World->GetFirstPlayerController();
                    APawn* Pawn=PC ? PC->GetPawn() : nullptr;
                    if (!Pawn || !Pawn->IsLocallyControlled()) return;
                    FVector Eye;
                    FRotator View;
                    PC->GetPlayerViewPoint(Eye,View);
                    const float Range=I==8 ? 6000.f : I%4<2 ? 300.f : 3600.f;
                    const FVector Point=Eye+View.RotateVector(FVector(0,I%2 ? Range : -Range,0));
                    const bool Heard=UPryorsPanelAudio::PlayAt(Pawn,Point,I<4 ? SmallGlass : uint8(Glass),false,I==1);
                    UE_LOG(LogTemp,Display,TEXT("GLASS_SPATIAL event=%d heard=%d"),I,int32(Heard));
                }),2.f+2.f*I,false);
            }
            return;
        }
        struct FEvent { uint8 Kind; int32 Takes; bool Panel=false,Tyre=false,Lamp=false; };
        constexpr FEvent Events[]={{Metal,2},{Metal,4,true},{Wood,3},{Brick,3},{Stone,3},
            {Glass,3},{Metal,4,true,true},{SmallGlass,3},{Glass,2,true,false,true}};
        float At=.5f;
        for (const FEvent Event : Events)
        {
            for (int32 I=0;I<=Event.Takes;++I)
            {
                FTimerHandle Timer;
                World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World,Event,I]()
                {
                    const bool Vehicle=Event.Panel || (Event.Kind==Glass && I%2!=0);
                    if (!UPryorsPanelAudio::Play(World,Event.Kind,Event.Tyre,Event.Lamp,Vehicle))
                        UE_LOG(LogTemp,Error,TEXT("PRYORS_MATERIALS missing sound"));
                }),At,false);
                At+=I==0 ? 1.5f : .19f;
            }
            At+=.49f;
        }
    }
}
#endif
