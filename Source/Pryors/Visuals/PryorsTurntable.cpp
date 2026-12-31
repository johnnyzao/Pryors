#include "PryorsTurntable.h"
#include "PryorsSceneryMesh.h"

#include "PryorsBlock.h"
#include "PryorsCar.h"
#include "../Commerce/PryorsPryorsBundle.h"
#include "PryorsCharacter.h"
#include "PryorsConnection.h"
#include "PryorsHUDPen.h"
#include "PryorsFleetMeshes.h"
#include "PryorsGameState.h"
#include "PryorsKeys.h"
#include "PryorsStore.h"

#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/PackageName.h"
#include "UnrealClient.h"

namespace
{
    constexpr float CarReach=4500.f;      // the car is neither built nor drawn beyond this
    constexpr double DiscTop=9.;           // height of the disc
    constexpr float IdleTurn=14.f;         // degrees per second
}

APryorsTurntable::APryorsTurntable()
{
    PrimaryActorTick.bCanEverTick=true;
    auto* Origin=CreateDefaultSubobject<USceneComponent>(TEXT("Origin"));
    SetRootComponent(Origin);
    Plate=CreateDefaultSubobject<USceneComponent>(TEXT("Plate"));
    Plate->SetupAttachment(Origin);
    Disc=CreateDefaultSubobject<UPryorsSceneryMesh>(TEXT("Disc"));
    Disc->SetupAttachment(Plate);
    Disc->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Disc->SetCastShadow(false);
    Disc->LDMaxDrawDistance=CarReach;
    // Stops shots only. The ropes of the room keep people out.
    Hull=CreateDefaultSubobject<UBoxComponent>(TEXT("Hull"));
    Hull->SetupAttachment(Plate);
    Hull->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    Hull->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
    Hull->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
    Hull->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Hull->SetGenerateOverlapEvents(false);
    Hull->SetCanEverAffectNavigation(false);
    // The only lamp of the town with a shadow, and only for whoever is inside the shop.
    Lamp=CreateDefaultSubobject<USpotLightComponent>(TEXT("Lamp"));
    Lamp->SetupAttachment(Origin);
    Lamp->SetRelativeLocation(FVector(0,0,340));
    Lamp->SetRelativeRotation(FRotator(-90,0,0));
    Lamp->SetIntensityUnits(ELightUnits::Candelas);
    Lamp->SetIntensity(60.f);
    Lamp->SetLightColor(FLinearColor(1.f,.95f,.88f));
    Lamp->SetInnerConeAngle(30.f);
    Lamp->SetOuterConeAngle(62.f);
    Lamp->SetAttenuationRadius(700.f);
    Lamp->SetSourceRadius(60.f);
    Lamp->MaxDrawDistance=1500.f;
    Lamp->MaxDistanceFadeRange=300.f;
    // Beside the kiosk, over the ropes.
    Eye=CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
    Eye->SetupAttachment(Origin);
    const FVector From(-420,230,185);
    Eye->SetRelativeLocation(From);
    Eye->SetRelativeRotation((FVector(0,0,62)-From).Rotation());
    Eye->SetFieldOfView(72.f);
}

void APryorsTurntable::Tick(float Dt)
{
    Super::Tick(Dt);
    auto* World=GetWorld();
    auto* PC=World ? Cast<APryorsPlayerController>(World->GetFirstPlayerController()) : nullptr;
    const auto* State=World ? World->GetGameState<APryorsGameState>() : nullptr;
    if (!PC || !PC->IsLocalController() || !State || !State->Block) return;
    auto& Shop=State->Block->Shop;
    Watch(*PC,Shop);
    if (Shop.View==FPryorsBlockShop::EView::Cars || Shop.View==FPryorsBlockShop::EView::Showroom)
    {
        if (Shop.Shown!=Shop.Row) Shop.ShownSkin=INDEX_NONE;
        Shop.Shown=Shop.Row;
    }
    const bool bNear=PC->GetPawn() && FVector::DistSquared(PC->GetPawn()->GetActorLocation(),GetActorLocation())<FMath::Square(CarReach);
    SetActorTickInterval(bNear || bWatched ? 0.f : .5f);
    if (!bNear && !bWatched) return;
    if (!Disc->GetStaticMesh() && FPackageName::DoesPackageExist(TEXT("/Game/Pryors/Art/Town/SM_Room_Disc")))
        Disc->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Pryors/Art/Town/SM_Room_Disc.SM_Room_Disc")));
    if (Shop.Shown>=0 && Shop.Shown<APryorsCar::CivilianCount) Park(APryorsCar::GarageCars[Shop.Shown],Shop.SkinOn(Shop.Shown));
    if (Coat!=Shop.ShownCoat)
    {
        Coat=Shop.ShownCoat;
        for (const auto& Piece:Pieces) APryorsCar::PaintPiece(Piece,Coat);
    }
    Turn(*PC,Shop,Dt);
}

void APryorsTurntable::Watch(APryorsPlayerController& PC,FPryorsBlockShop& Shop)
{
    using EView=FPryorsBlockShop::EView;
    const auto* Runner=Cast<APryorsCharacter>(PC.GetPawn());
    if (Shop.View==EView::Showroom && (!Runner || !FPryorsBlockShop::Available(*Runner) || !Shop.AtCars(*Runner)))
        Shop.SetView(PC,EView::Closed);
    const bool bOpen=Shop.View==EView::Showroom;
    if (bOpen==bWatched) return;
    bWatched=bOpen;
    if (bOpen) PC.SetViewTargetWithBlend(this,.35f,VTBlend_Cubic);
    else if (PC.GetViewTarget()==this && PC.GetPawn()) PC.SetViewTargetWithBlend(PC.GetPawn(),.3f,VTBlend_Cubic);
}

void APryorsTurntable::Park(int32 Variant,int32 Skin)
{
    // The meshes are prepared in the background. The previous car stays until the next one is ready.
    if ((Variant==Parked && Skin==ParkedSkin) || !PryorsFleetMeshes::PrepareGarageCar(Variant)) return;
    Parked=Variant;
    ParkedSkin=Skin;
    for (const auto& Piece:Pieces) if (Piece) Piece->DestroyComponent();
    Pieces.Reset();
    Coat=INDEX_NONE;
    const bool bShown=APryorsCar::Display(Variant,*Plate,Pieces,Skin);
    for (const auto& Piece:Pieces)
    {
        Piece->AddRelativeLocation(FVector(0,0,DiscTop));
        Piece->SetCullDistance(CarReach);
    }
    const FVector Extent=APryorsCar::FleetExtent(Variant);
    // The extent is measured from the pivot, 73 cm above the floor.
    const double High=73.+Extent.Z;
    Hull->SetBoxExtent(FVector(Extent.X,Extent.Y,High*.5));
    Hull->SetRelativeLocation(FVector(0,0,DiscTop+High*.5));
    Hull->SetCollisionEnabled(bShown ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
}

void APryorsTurntable::Turn(APryorsPlayerController& PC,FPryorsBlockShop& Shop,float Dt)
{
    // The controller swallows the keys while a shop is open, so the button is read from the window.
    const auto* Player=PC.GetLocalPlayer();
    const auto* Window=Player && Player->ViewportClient ? Player->ViewportClient->Viewport : nullptr;
    if (!bWatched || !Window || !Window->KeyState(EKeys::LeftMouseButton)) Shop.bTurning=false;
    if (!Shop.bTurning)
    {
        Held.Reset();
        Rest=FMath::Max(0.f,Rest-Dt);
        if (Rest<=0) Plate->AddLocalRotation(FRotator(0,IdleTurn*Dt,0));
        return;
    }
    const double X=PryorsStore::Pointer(PC).X;
    if (Held.IsSet()) Plate->AddLocalRotation(FRotator(0,(Held.GetValue()-X)*.4,0));
    Held=X;
    Rest=2.5f;
}

namespace PryorsTurntable
{
    namespace
    {
        constexpr float BarX=320,BarY=600,BarW=640,BarH=60,Mid=BarY+BarH*.5f;
        constexpr float ArrowW=44,NameX=BarX+8+ArrowW,NameW=200,NextX=NameX+NameW;
        constexpr float CoatX=NextX+ArrowW+34,CoatStep=34;
        constexpr float BuyW=136,BuyX=BarX+BarW-BuyW-12;
        // The drawings lie on their own plate over the bar, only for the cars that have one.
        constexpr float SkinW=132,SkinH=36,SkinY=BarY-SkinH-8;
        float SkinX(int32 Count) { return 640-SkinW*Count*.5f; }
        bool In(FVector2D P,float X,float Y,float W,float H) { return P.X>=X && P.Y>=Y && P.X<X+W && P.Y<Y+H; }
        // The motorcycles have a single colour.
        bool Painted(int32 Row) { return Row>=0 && Row<APryorsCar::CivilianCount && APryorsCar::IsFourWheeled(APryorsCar::GarageCars[Row]); }
    }

    TArray<int32,TInlineAllocator<4>> Skins(int32 Row)
    {
        TArray<int32,TInlineAllocator<4>> Out;
        if (Row<0 || Row>=APryorsCar::CivilianCount) return Out;
        for (int32 I=1;I<APryorsCar::Skins().Num();++I) if (PryorsSC::WearableSkin(I,APryorsCar::GarageCars[Row])) Out.Add(I);
        return Out;
    }

    FHit Under(FVector2D Pt,int32 Row)
    {
        const auto Drawn=Skins(Row);
        for (int32 I=0;I<Drawn.Num();++I)
            if (In(Pt,SkinX(Drawn.Num())+SkinW*I,SkinY,SkinW,SkinH)) return {EZone::Skin,INDEX_NONE,Drawn[I]};
        if (!In(Pt,BarX,BarY,BarW,BarH)) return {};
        if (In(Pt,BarX+8,BarY,ArrowW,BarH)) return {EZone::Previous};
        if (In(Pt,NextX,BarY,ArrowW,BarH)) return {EZone::Next};
        if (In(Pt,BuyX,BarY,BuyW,BarH)) return {EZone::Buy};
        const int32 Coat=FMath::FloorToInt32((Pt.X-CoatX+CoatStep*.5)/CoatStep);
        if (Painted(Row) && APryorsCar::Coats().IsValidIndex(Coat)) return {EZone::Coat,Coat};
        return {EZone::Bar};
    }

    void Draw(const PryorsHUDCanvas::FHUDText& Board,const APryorsPlayerController& PC,const FPryorsBlockShop& Shop)
    {
        using namespace PryorsHUDCanvas;
        FHUDPen B{{Board}};
        B.Scale=FMath::Min(B.Canvas.SizeX/1280.f,B.Canvas.SizeY/720.f);
        if (B.Scale<=0 || Shop.Row<0 || Shop.Row>=APryorsCar::CivilianCount) return;
        // The frame of the menus is centred on the screen, whatever its shape.
        const float X0=(B.Canvas.SizeX/B.Scale-1280)*.5f,Y0=(B.Canvas.SizeY/B.Scale-720)*.5f;
        const auto Over=Under(PryorsStore::Pointer(PC),Shop.Row);
        B.Panel(X0+BarX,Y0+BarY,BarW,BarH,Night.CopyWithNewOpacity(.92f),8);
        const auto Arrow=[&](float X,float Side,bool bOver)
        {
            const FLinearColor Tone=bOver ? Sand : Paper;
            B.Line(X0+X-4*Side,Y0+Mid-9,X0+X+5*Side,Y0+Mid,Tone,3);
            B.Line(X0+X+5*Side,Y0+Mid,X0+X-4*Side,Y0+Mid+9,Tone,3);
        };
        Arrow(BarX+8+ArrowW*.5f,-1,Over.Zone==EZone::Previous);
        Arrow(NextX+ArrowW*.5f,1,Over.Zone==EZone::Next);
        B.Say(APryorsCar::FleetName(APryorsCar::GarageCars[Shop.Row]),X0+NameX+NameW*.5f,Y0+Mid,20,Paper,NameW-8,1);
        const int32 Worn=Shop.SkinOn(Shop.Row);
        if (const auto Drawn=Skins(Shop.Row);!Drawn.IsEmpty())
        {
            const float Left=X0+SkinX(Drawn.Num());
            B.Panel(Left,Y0+SkinY,SkinW*Drawn.Num(),SkinH,Night.CopyWithNewOpacity(.92f),8);
            for (int32 I=0;I<Drawn.Num();++I)
            {
                const bool bOn=Drawn[I]==Worn,bOver=Over.Zone==EZone::Skin && Over.Skin==Drawn[I];
                if (bOn) B.Panel(Left+SkinW*I+4,Y0+SkinY+4,SkinW-8,SkinH-8,Sand,6);
                B.Say(APryorsCar::Skins()[Drawn[I]].Name,Left+SkinW*(I+.5f),Y0+SkinY+SkinH*.5f,17,bOn ? Night : bOver ? Sand : Paper,SkinW-20,1);
            }
        }
        if (Painted(Shop.Row))
            for (int32 I=0;I<APryorsCar::Coats().Num();++I)
            {
                const float X=X0+CoatX+CoatStep*I;
                const bool bOn=!Worn && I==Shop.ShownCoat,bOver=Over.Zone==EZone::Coat && Over.Coat==I;
                B.Panel(X-13,Y0+Mid-13,26,26,bOn ? Sand : bOver ? Paper : Steel,13);
                B.Panel(X-10.5f,Y0+Mid-10.5f,21,21,FLinearColor::FromSRGBColor(APryorsCar::Coats()[I].Swatch),10.5f);
            }
        const float Push=Over.Zone==EZone::Buy ? 4.f : 0.f;
        B.Round(X0+BuyX+Push,Y0+BarY+10,BuyW,BarH-20);
        B.Say(TEXT("Buy"),X0+BuyX+Push+BuyW*.42f,Y0+Mid,19,Night,0,1);
        const float Next=B.Key(X0+BarX,Y0+686,PryorsKeys::Name(EPryorsAction::Use),TEXT("Close"),14);
        B.Say(TEXT("Drag to rotate"),Next,Y0+686,14,Paper);
    }
}
