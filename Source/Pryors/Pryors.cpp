#include "CoreMinimal.h"
#include "Modules/ModuleManager.h"

#if WITH_EDITOR
#include "Engine/SkeletalMesh.h"
#include "Engine/SkinnedAssetCommon.h"
#include "Engine/StaticMesh.h"
#include "UObject/ObjectSaveContext.h"
#endif

#if WITH_LIVE_CODING
#include "HAL/PlatformProcess.h"
#include "ILiveCodingModule.h"
#include "Misc/App.h"
#include "Misc/CoreDelegates.h"
#include "Misc/Paths.h"
#include "Windows/WindowsHWrapper.h"

// Every open game of this project shares one Live Coding console. If the console dies while a game is still
// open, the engine makes each new game wait for it with no time limit, and that game can never end: the exit
// waits for the same thread. Each stuck process also keeps the dead console registered for the next one.
// Wake that wait before the engine shuts down. The names come from the engine's LC_PrimitiveNames.cpp.
static void ReleaseDeadLiveCodingConsole()
{
    const auto* LiveCoding=FModuleManager::GetModulePtr<ILiveCodingModule>(LIVE_CODING_MODULE_NAME);
    if (!LiveCoding || LiveCoding->HasStarted()) return;
    const FString Root=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()).ToLower();
    const FString Group=FString::Printf(TEXT("UE_%s_0x%08x_UE_LC"),FApp::GetProjectName(),GetTypeHash(Root));
    uint32 Console=0;
    if (const HANDLE Memory=OpenFileMappingW(FILE_MAP_READ,0,*(Group+TEXT("_NSM"))))
    {
        if (const void* View=MapViewOfFile(Memory,FILE_MAP_READ,0,0,sizeof(Console)))
        {
            Console=*static_cast<const uint32*>(View);
            UnmapViewOfFile(View);
        }
        CloseHandle(Memory);
    }
    // No console yet, or one that is alive and will answer. Windows can give a dead console's id to another program.
    if (!Console || (FPlatformProcess::IsApplicationRunning(Console)
        && FPlatformProcess::GetApplicationName(Console).Contains(TEXT("LiveCodingConsole")))) return;
    const HANDLE Ready=OpenEventW(SYNCHRONIZE|EVENT_MODIFY_STATE,0,*(Group+TEXT("_SR")));
    if (!Ready) return;
    UE_LOG(LogTemp,Display,TEXT("Live Coding console %u is gone. Releasing the games that wait for it."),Console);
    // Each signal wakes a single waiting game. A signal nobody took means that none is left.
    for (int32 Try=0;Try<50;++Try)
    {
        SetEvent(Ready);
        FPlatformProcess::Sleep(.02f);
        if (WaitForSingleObject(Ready,0)==WAIT_OBJECT_0) break;
    }
    CloseHandle(Ready);
    // Let the engine's own start task finish before its module goes away.
    for (int32 Try=0;Try<100 && !LiveCoding->HasStarted();++Try) FPlatformProcess::Sleep(.02f);
}
#endif

#if WITH_EDITOR && PLATFORM_WINDOWS
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GenericPlatform/GenericWindow.h"
#include "Misc/CoreDelegates.h"
#include "Misc/Paths.h"
#include "Widgets/SWindow.h"
#include "Windows/WindowsHWrapper.h"

// The development window belongs to UnrealEditor.exe and would show its icon. The packaged game takes the same file at build time.
static void ShowGameIcon()
{
    if (!IsRunningGame() || !GEngine || !GEngine->GameViewport) return;
    const TSharedPtr<SWindow> Window=GEngine->GameViewport->GetWindow();
    const TSharedPtr<FGenericWindow> Native=Window ? Window->GetNativeWindow() : nullptr;
    const HWND Handle=Native ? static_cast<HWND>(Native->GetOSWindowHandle()) : nullptr;
    if (!Handle) return;
    const FString File=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Build/Windows/Application.ico"));
    const auto Set=[&](int32 Wide,int32 High,int32 Slot,WPARAM Kind)
    {
        const HANDLE Icon=LoadImageW(nullptr,*File,IMAGE_ICON,GetSystemMetrics(Wide),GetSystemMetrics(High),LR_LOADFROMFILE);
        if (!Icon) return;
        // The engine reads the class icon again when it leaves full screen.
        SetClassLongPtrW(Handle,Slot,reinterpret_cast<LONG_PTR>(Icon));
        SendMessageW(Handle,WM_SETICON,Kind,reinterpret_cast<LPARAM>(Icon));
    };
    Set(SM_CXICON,SM_CYICON,GCLP_HICON,ICON_BIG);
    Set(SM_CXSMICON,SM_CYSMICON,GCLP_HICONSM,ICON_SMALL);
}
#endif

class FPryorsGameModule final : public FDefaultGameModuleImpl
{
#if WITH_EDITOR
    // Keep only query meshes CPU-readable in a cooked game. This
    // affects the cook, never a designer's source assets or an editor save.
    FDelegateHandle MeshSave;
    virtual void StartupModule() override
    {
        FDefaultGameModuleImpl::StartupModule();
#if WITH_LIVE_CODING
        FCoreDelegates::OnEnginePreExit.AddStatic(&ReleaseDeadLiveCodingConsole);
#endif
#if PLATFORM_WINDOWS
        FCoreDelegates::OnFEngineLoopInitComplete.AddStatic(&ShowGameIcon);
#endif
        // In editor -game the layer assets can be read before the HLOD builder
        // settings classes are registered. Cooked builds use the baked proxies.
        if (IsRunningGame())
            FModuleManager::Get().LoadModule(TEXT("WorldPartitionHLODUtilities"));
        MeshSave=FCoreUObjectDelegates::OnObjectPreSave.AddLambda([](UObject* Object,FObjectPreSaveContext Context)
        {
            if (!Context.IsCooking()) return;
            auto* Mesh=Cast<UStaticMesh>(Object);
            if (!Mesh) return;
            const auto Path=Mesh->GetPathName();
            if (Path==TEXT("/Engine/BasicShapes/Cube.Cube") ||
                Path==TEXT("/Game/Pryors/Equipment/Weapons/MX7/SM_MX7.SM_MX7"))
                Mesh->bAllowCPUAccess=true;
        });
    }
    virtual void ShutdownModule() override
    {
        FCoreUObjectDelegates::OnObjectPreSave.Remove(MeshSave);
        FDefaultGameModuleImpl::ShutdownModule();
    }
#endif
};

IMPLEMENT_PRIMARY_GAME_MODULE(FPryorsGameModule, Pryors, "Pryors");
