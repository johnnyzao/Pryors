#include "PryorsFilm.h"
#include "PryorsText.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FileMediaSource.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "MediaPlayer.h"
#include "MediaTexture.h"
#include "UObject/StrongObjectPtr.h"
#include "UnrealClient.h"

namespace
{
    // One decoder per yard, independent of the booking intro and other PIE worlds.
    struct FProjection
    {
        TWeakObjectPtr<UStaticMeshComponent> Panel;
        TStrongObjectPtr<UMediaPlayer> Player{NewObject<UMediaPlayer>()};
        TStrongObjectPtr<UFileMediaSource> Source{NewObject<UFileMediaSource>()};
        TStrongObjectPtr<UMediaTexture> Texture{NewObject<UMediaTexture>()};
        float Rate=1,Applied=1;
        bool Portuguese=false;
        FTimespan Resume=FTimespan::Zero();
#if !UE_BUILD_SHIPPING
        FString Probe;
        double Previous=0;
        int32 Shot=0;
#endif

        void Open()
        {
            Portuguese=PryorsText::Portuguese();
            Panel->SetVisibility(false);
            Player->Close();
            Applied=1;
            Source->SetFilePath(FPaths::ProjectContentDir()/(Portuguese ? TEXT("Movies/Pipas_pt.mp4") : TEXT("Movies/Pipas_en.mp4")));
            if (Source->Validate()) Player->OpenSource(Source.Get());
        }

        bool Tick(float)
        {
            if (!Panel.IsValid() || !Panel->IsRegistered() || !Panel->GetWorld() || Panel->GetWorld()->bIsTearingDown)
            {
                Player->Close();
                return false;
            }
            if (Portuguese!=PryorsText::Portuguese())
            {
                Resume=Player->GetTime();
                Open();
            }
            if (Player->IsPlaying() && Resume>FTimespan::Zero())
            {
                Player->Seek(Resume);
                Resume=FTimespan::Zero();
            }
            if (Player->IsPlaying() && !FMath::IsNearlyEqual(Rate,Applied))
            {
                if (Player->SetRate(Rate)) Applied=Rate;
                else if (Rate>1 && Player->SupportsSeeking())
                {
                    const double Length=Player->GetDuration().GetTotalSeconds();
                    if (Length>0) Player->Seek(FTimespan::FromSeconds(FMath::Fmod(Player->GetTime().GetTotalSeconds()+.1*(Rate-1),Length)));
                }
            }
            // The painted fallback is behind this panel and stays visible on failure.
            const bool Visible=Player->IsPlaying() && Texture->GetWidth()>1;
            if (Panel->IsVisible()!=Visible)
            {
                Panel->SetVisibility(Visible);
                UE_LOG(LogTemp,Display,TEXT("PIPAS_FILM visible=%d language=%s time=%.2f"),Visible,Portuguese ? TEXT("pt") : TEXT("en"),Player->GetTime().GetTotalSeconds());
            }
#if !UE_BUILD_SHIPPING
            if (Visible && !Probe.IsEmpty())
            {
                const double Time=Player->GetTime().GetTotalSeconds();
                constexpr double Marks[]={4.4,8.,14.8,27.,45.};
                if (Shot<UE_ARRAY_COUNT(Marks) && Time>=Marks[Shot])
                {
                    FScreenshotRequest::RequestScreenshot(Probe/FString::Printf(TEXT("frame%d.png"),Shot),true,false);
                    ++Shot;
                }
                if (Previous>46 && Time<2)
                {
                    UE_LOG(LogTemp,Display,TEXT("PIPAS_FILM loop %.3f -> %.3f"),Previous,Time);
                    FPlatformMisc::RequestExit(false);
                }
                Previous=Time;
            }
#endif
            return true;
        }
    };
    TWeakPtr<FProjection> CurrentFilm;
}

void PryorsFilm::SetSpeed(UWorld* World,float Rate)
{
    if (auto Film=CurrentFilm.Pin(); Film && Film->Panel.IsValid() && Film->Panel->GetWorld()==World)
        Film->Rate=FMath::RoundToFloat(Rate*10.f)/10.f;
}

void PryorsFilm::Project(AActor& Owner,const FTransform& Transform)
{
    if (!FApp::CanEverRender() || Owner.GetNetMode()==NM_DedicatedServer || FParse::Param(FCommandLine::Get(),TEXT("NoPipasFilm"))) return;
    auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Pryors/Movies/M_PipasFilm.M_PipasFilm"));
    if (!Base) return;
    auto Film=MakeShared<FProjection>();
#if !UE_BUILD_SHIPPING
    FParse::Value(FCommandLine::Get(),TEXT("PipasFilmProbe="),Film->Probe);
#endif
    Film->Player->PlayOnOpen=true;
    Film->Player->SetLooping(true);
    Film->Texture->NewStyleOutput=true;
    Film->Texture->SetMediaPlayer(Film->Player.Get());
    Film->Texture->UpdateResource();
    auto* Surface=UMaterialInstanceDynamic::Create(Base,&Owner);
    Surface->SetTextureParameterValue(TEXT("Film"),Film->Texture.Get());
    Surface->SetVectorParameterValue(TEXT("Light"),FLinearColor(1.0f,.94f,.84f));
    auto* Panel=NewObject<UStaticMeshComponent>(&Owner);
    Panel->SetupAttachment(Owner.GetRootComponent());
    Panel->SetRelativeTransform(Transform);
    Panel->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));
    Panel->SetMaterial(0,Surface);
    Panel->SetCollisionProfileName(TEXT("NoCollision"));
    Panel->SetCastShadow(false);
    Panel->SetVisibility(false);
    Panel->RegisterComponent();
    Film->Panel=Panel;
    CurrentFilm=Film;
    Film->Open();
    FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Film](float Dt){ return Film->Tick(Dt); }),.1f);
}
