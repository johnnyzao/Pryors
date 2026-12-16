#include "PryorsConnection.h"
#include "PryorsText.h"
#include "PryorsAdminMenu.h"
#include "PryorsAlphaNet.h"
#include "PryorsFonts.h"
#include "PryorsSettings.h"
#include "Misc/ConfigCacheIni.h"
#include "PryorsGame.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "TimerManager.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Text/STextBlock.h"

void UPryorsConnection::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
#if !UE_BUILD_SHIPPING
    FPryorsAlphaNet::Start(*this);
#endif
    GEngine->OnNetworkFailure().AddWeakLambda(this,[this](UWorld* World,UNetDriver* Driver,
        ENetworkFailure::Type Type,const FString& Error)
    {
        if (World && World->GetGameInstance()!=GetGameInstance()) return;
        if (Driver && Driver->NetDriverName!=NAME_GameNetDriver && Driver->NetDriverName!=NAME_PendingNetDriver) return;
        if (World && World->GetNetMode()==NM_ListenServer) return;
        // AGameSession also checks MaxPlayers between PreLogin and InitNewPlayer.
        const bool bVersion=Type==ENetworkFailure::OutdatedClient || Type==ENetworkFailure::OutdatedServer;
        const bool bFull=Error.Contains(PryorsConnection::Full) || Error.Contains(TEXT("Server full."));
        if (!bFull && Notice==PryorsConnection::Full) return;
        if (!bVersion && Notice==PryorsConnection::Version) return;
        Notice=bFull ? PryorsConnection::Full : bVersion ? PryorsConnection::Version :
            Type==ENetworkFailure::PendingConnectionFailure ? TEXT("Could not join the match.") :
            TEXT("Connection to the host lost.");
        UE_LOG(LogTemp,Display,TEXT("PRYORS_CONNECTION %s %s"),bFull ? TEXT("FULL") : bVersion ? TEXT("VERSION") : TEXT("LOST"),*Notice);
    });
    // Other default maps may have no gameplay HUD. Keep the notice above their UI.
    FCoreUObjectDelegates::PostLoadMapWithWorld.AddWeakLambda(this,[this](UWorld* World)
    {
        if (Notice.IsEmpty() || !World || World->GetGameInstance()!=GetGameInstance() ||
            World->GetNetMode()!=NM_Standalone || World->GetAuthGameMode<APryorsGameMode>()) return;
#if !UE_BUILD_SHIPPING
        UE_LOG(LogTemp,Display,TEXT("PRYORS_CONNECTION RETURN map=%s"),*World->GetOutermost()->GetName());
#endif
        if (!FApp::CanEverRender()) return;
        auto* Viewport=World->GetGameViewport();
        if (!Viewport) return;
        const auto Banner=SNew(SBorder).Visibility(EVisibility::HitTestInvisible)
            .HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(12)
            .BorderImage(FCoreStyle::Get().GetBrush("NoBorder"))
            [
                SNew(SBorder).Padding(12).BorderBackgroundColor(FLinearColor(.02f,.04f,.08f))
                [
                    SNew(STextBlock).Font(PryorsType::Font(PryorsType::EFace::Text,11)).ColorAndOpacity(FLinearColor::White)
                    .Text(FText::FromString(PryorsText::Show(Notice==PryorsConnection::Version ? Notice :
                        Notice+TEXT("   Check the address and try again."))))
                ]
            ];
        Viewport->AddViewportWidgetContent(Banner,100);
        Notice.Reset();
        FTimerHandle Expire;
        World->GetTimerManager().SetTimer(Expire,FTimerDelegate::CreateWeakLambda(Viewport,[Viewport,Banner](){
            Viewport->RemoveViewportWidgetContent(Banner);
        }),20.f,false);
    });
}

void UPryorsConnection::Deinitialize()
{
    if (GEngine) GEngine->OnNetworkFailure().RemoveAll(this);
    FCoreUObjectDelegates::PostLoadMapWithWorld.RemoveAll(this);
    Super::Deinitialize();
}

void APryorsPlayerController::PawnLeavingGame()
{
    // The engine destroys the pawn before AController::Destroyed calls Logout.
    if (auto* Mode=GetWorld()->GetAuthGameMode<APryorsGameMode>()) Mode->LeavePlay(this);
    Super::PawnLeavingGame();
}

void APryorsPlayerController::BeginPlay()
{
    Super::BeginPlay();
    if (!IsLocalController()) return;
    bShowMouseCursor=false;
    SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
#if !UE_BUILD_SHIPPING
    bAdminMode=GetNetMode()==NM_Standalone;
#else
    bAdminMode=GetNetMode()==NM_Standalone && GetWorld() && GetWorld()->URL.HasOption(TEXT("Admin"));
#endif
    if (bAdminMode) Admin=MakeShared<FPryorsAdminMenu>();
    if (GetNetMode()!=NM_Standalone)
        GetGameInstance()->GetSubsystem<UPryorsConnection>()->Notice.Reset();
#if !UE_BUILD_SHIPPING
    if (FParse::Value(FCommandLine::Get(),TEXT("PryorsBayProbe="),ProbePath) && !ProbePath.IsEmpty())
        GetWorldTimerManager().SetTimer(ProbeTimer,this,&APryorsPlayerController::Probe,.25f,true);
#endif
}
