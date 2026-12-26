#if WITH_EDITOR
#include "PryorsKoukiWorkshop.h"
#include "PryorsConnection.h"
#include "PryorsCar.h"
#include "PryorsBlock.h"
#include "PryorsCharacter.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "Materials/Material.h"
#include "HAL/IConsoleManager.h"
#include "PryorsGameState.h"
#include "Engine/GameViewportClient.h"
#include "Components/StaticMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "Framework/Application/SlateApplication.h"

static TAutoConsoleVariable<int32> KoukiDemo(TEXT("Pryors.KoukiWorkshop"),0,TEXT("Open the owned Kouki in a local TestZone."));
void StartKoukiWorkshopTest(APryorsPlayerController& PC)
{
    if (!PC.GetWorld()->GetMapName().EndsWith(TEXT("TestZone")) || PC.GetNetMode()!=NM_Standalone) return;
    KoukiDemo.AsVariable()->SetOnChangedCallback(FConsoleVariableDelegate::CreateWeakLambda(&PC,[&PC](IConsoleVariable* Var)
    {
        if (!Var->GetInt() || !PC.AdminMode() || PC.bShowMouseCursor) return;
        if (auto* Vehicle=PryorsKoukiWorkshop::Find(PC)) { PryorsKoukiWorkshop::Open(PC,*Vehicle); return; }
        auto* State=PC.GetWorld()->GetGameState<APryorsGameState>();
        if (!State || !State->Block) return;
        State->Block->Shop.DeliverCar(PC,APryorsCar::KoukiVariant,0);
        FTimerHandle Wait;
        PC.GetWorldTimerManager().SetTimer(Wait,FTimerDelegate::CreateWeakLambda(&PC,[&PC](){
            if (auto* Vehicle=PryorsKoukiWorkshop::Find(PC)) PryorsKoukiWorkshop::Open(PC,*Vehicle);
        }),2.f,false);
    }));
    if (!FParse::Param(FCommandLine::Get(),TEXT("KoukiWorkshopTest"))) return;
    FString Folder;
    if (!FParse::Value(FCommandLine::Get(),TEXT("KoukiCapture="),Folder)) return;
    FTimerHandle Start;
    PC.GetWorldTimerManager().SetTimer(Start,FTimerDelegate::CreateWeakLambda(&PC,[&PC,Folder]()
    {
        const FVector At=FPryorsBlock::Origin+FVector(-1700,8175,73);
        FActorSpawnParameters Params;
        Params.Owner=&PC;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* Car=PC.GetWorld()->SpawnActor<APryorsCar>(At,FRotator::ZeroRotator,Params);
        FKoukiBuild B;
        B.Preset(4); B.Rim=2; B.Tire=1; B.bSpoiler=B.bLip=B.bSkirts=true;
        B.Front.Height=-17; B.Front.Camber=-50; B.Front.Diameter=20; B.Front.Width=30;
        B.Rear.Height=15; B.Rear.Camber=-10; B.Rear.Diameter=10; B.Rear.Width=15;
        if (!Car || Car->InstallWorkshop(B) || !Car->SelectFleetCar(APryorsCar::KoukiVariant)) return;
        Car->SetGarageHome(At); Car->Park();
        auto Bad=B; Bad.Front.Height=-20;
        if (Car->InstallWorkshop(Bad) || PryorsKoukiWorkshop::Find(PC)!=Car) return;
        auto* Save=NewObject<UKoukiWorkshopSave>(); Save->Build=B;
        TArray<uint8> Bytes;
        if (!UGameplayStatics::SaveGameToMemory(Save,Bytes)) return;
        auto* Copy=Cast<UKoukiWorkshopSave>(UGameplayStatics::LoadGameFromMemory(Bytes));
        if (!Copy || !FKoukiBuild::StaticStruct()->CompareScriptStruct(&B,&Copy->Build,0)) return;
        for (int32 I=0;I<=5;++I) { B.Preset(I); if (!Car->InstallWorkshop(B)) return; }
        B.Preset(4);
        if (!Car->InstallWorkshop({}) || !Car->InstallWorkshop(B)) return;
        TInlineComponentArray<UStaticMeshComponent*> Pieces(Car);
        int32 Wheels=0,Painted=0;
        for (auto* C:Pieces)
        {
            for (auto Tag:C->ComponentTags) if (Tag.ToString().StartsWith(TEXT("Roda_"))) ++Wheels;
            for (int32 I=0;I<C->GetNumMaterials();++I)
                if (auto* M=C->GetMaterial(I); M && GetNameSafe(M->GetBaseMaterial()).Contains(TEXT("Kouki"))) ++Painted;
        }
        UE_LOG(LogTemp,Display,TEXT("KOUKI geometry wheels=%d materials=%d"),Wheels,Painted);
        PryorsKoukiWorkshop::Open(PC,*Car,false);
        if (Car->WorkshopOperator.IsValid()) { UE_LOG(LogTemp,Error,TEXT("KOUKI bench allowed outside home")); return; }
        PryorsKoukiWorkshop::Open(PC,*Car);
        const FTransform Anchor=Car->GetActorTransform();
        Car->AddActorWorldOffset(FVector(15,0,0));
        FTimerHandle Shot,Done;
        PC.GetWorldTimerManager().SetTimer(Shot,FTimerDelegate::CreateWeakLambda(Car,[Folder](){
            FScreenshotRequest::RequestScreenshot(Folder/TEXT("workshop.png"),true,false);
        }),4.f,false);
        PC.GetWorldTimerManager().SetTimer(Done,FTimerDelegate::CreateWeakLambda(Car,[Car,&PC,Wheels,Painted,Anchor](){
            auto* P=Cast<APryorsCharacter>(PC.GetPawn());
            if (!P || P->Ride || Wheels!=4 || !Painted || !PC.bShowMouseCursor)
            {
                UE_LOG(LogTemp,Error,TEXT("KOUKI probe FAIL invalid vehicle or viewport"));
                FPlatformMisc::RequestExit(false);
                return;
            }
            const bool Fixed=Car->WorkshopOperator.Get()==&PC && Anchor.Equals(Car->GetActorTransform());
            FSlateApplication::Get().ProcessKeyDownEvent(FKeyEvent(EKeys::Escape,FModifierKeysState(),0,false,0,0));
            const bool Released=!Car->WorkshopOperator.IsValid() && !PC.bShowMouseCursor;
            UE_LOG(LogTemp,Display,TEXT("KOUKI stand fixed=%d released=%d"),int32(Fixed),int32(Released));
            Car->Driver=P; P->Ride=Car;
            const bool Locked=!Car->InstallWorkshop({});
            for (int32 I=0;I<120;++I)
            {
                Car->InputTime=Car->GetWorld()->GetTimeSeconds(); Car->Gas=1.f;Car->Brake=false;Car->Turn=I>80?.25f:0.f;
                Car->Tick(1.f/60.f);
            }
            UE_LOG(LogTemp,Display,TEXT("KOUKI probe %s speed=%.1f materials=%d"),Fixed && Released && Locked && Car->Speed>200 && Car->Workshop.Rim==2 ? TEXT("PASS"):TEXT("FAIL"),Car->Speed,Painted);
            FPlatformMisc::RequestExit(false);
        }),7.f,false);
    }),5.f,false);
}
#endif
