#include "PryorsGame.h"
#include "PryorsBodyMesh.h"
#include "PryorsViewArms.h"
#include "PryorsConnection.h"
#include "PryorsBlockShop.h"
#include "PryorsTradeRules.h"
#include "PryorsAccessories.h"
#include "PryorsCaldeira.h"
#include "PryorsCity.h"
#include "PryorsEstaleiro.h"
#include "PryorsViewHandling.h"
#include "PryorsWearPack.h"
#include "PryorsRunnerAppearance.h"
#include "PryorsStreet.h"
#if !UE_BUILD_SHIPPING
void PryorsStreetRunTick(class APryorsCharacter& Runner);
#endif
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "PryorsContact.h"
#include "PryorsSfx.h"
#include "PryorsPanelAudio.h"
#include "PryorsWeaponAudio.h"
#include "TimerManager.h"
#if !UE_BUILD_SHIPPING
namespace PryorsGestoTest { void Network(APryorsCharacter&,const FPryorsGesto10&,bool,bool); void Tick(APryorsCharacter&,const FPryorsGesto10&,UStaticMeshComponent&,UStaticMesh*); }
namespace PryorsConsumeTest { void Tick(APryorsCharacter&); }
namespace PryorsPoseMotionTest { void Tick(APryorsCharacter&); }
namespace PryorsDownPoseTest { void Tick(APryorsCharacter&); }
namespace PryorsAimPoseTest
{
    void Tick(APryorsCharacter&);
}
#endif

namespace
{
    constexpr int32 EstaloTakeCount=2;
    void LoadEstaloTakes(TArray<TObjectPtr<USoundBase>>& Cues,const FString& Key)
    {
        for (int32 Take=0;Take<EstaloTakeCount;++Take)
            Cues.Add(PryorsSfx::Load(*FString::Printf(TEXT("Lambda0_%s_%d"),*Key,Take)));
    }

    USoundBase* EstaloTake(const TArray<TObjectPtr<USoundBase>>& Cues,int32 Index)
    {
        const int32 First=Index*EstaloTakeCount;
        if (!Cues.IsValidIndex(First+EstaloTakeCount-1)) return nullptr;
        const int32 Take=FMath::RandRange(0,EstaloTakeCount-1);
        USoundBase* Cue=Cues[First+Take];
        return Cue ? Cue : Cues[First+(1-Take)].Get();
    }
}

void APryorsCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(APryorsCharacter,bAimPose,COND_SkipOwner);
    DOREPLIFETIME_CONDITION(APryorsCharacter,bLeftHold,COND_SkipOwner);
    DOREPLIFETIME(APryorsCharacter,bHolstered);
    DOREPLIFETIME(APryorsCharacter,bCompact);
    DOREPLIFETIME_CONDITION(APryorsCharacter,bTucked,COND_SimulatedOnly);
    DOREPLIFETIME(APryorsCharacter,PrimaryDesign);
    DOREPLIFETIME(APryorsCharacter,Pendant);
    DOREPLIFETIME(APryorsCharacter,AccessorySet);
    DOREPLIFETIME(APryorsCharacter,Utility);
    DOREPLIFETIME(APryorsCharacter,ThrowAt);
    DOREPLIFETIME_CONDITION(APryorsCharacter,PreparedUtility,COND_SkipOwner);
    DOREPLIFETIME(APryorsCharacter,BlindUntil);
    DOREPLIFETIME(APryorsCharacter,GasUntil);
    DOREPLIFETIME(APryorsCharacter,BurnUntil);
    DOREPLIFETIME_CONDITION(APryorsCharacter,UtilityReady,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(APryorsCharacter,Charge,COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(APryorsCharacter,SpareCharge,COND_OwnerOnly);
    DOREPLIFETIME(APryorsCharacter,ReloadUntil);
    DOREPLIFETIME(APryorsCharacter,EquipUntil);
    DOREPLIFETIME(APryorsCharacter,BotNumber);
    DOREPLIFETIME(APryorsCharacter,bBotEast);
    DOREPLIFETIME(APryorsCharacter,HP);
    DOREPLIFETIME(APryorsCharacter,Armor);
    DOREPLIFETIME(APryorsCharacter,PlateVest);
    DOREPLIFETIME(APryorsCharacter,KOs);
    DOREPLIFETIME(APryorsCharacter,ReturnAt);
    DOREPLIFETIME(APryorsCharacter,bKnocked);
    DOREPLIFETIME(APryorsCharacter,DownHP);
    DOREPLIFETIME(APryorsCharacter,DownAt);
    DOREPLIFETIME(APryorsCharacter,Rescuer);
    DOREPLIFETIME(APryorsCharacter,RescueStart);
    DOREPLIFETIME(APryorsCharacter,RescueEnd);
    DOREPLIFETIME(APryorsCharacter,Patient);
    DOREPLIFETIME(APryorsCharacter,ShieldUntil);
    DOREPLIFETIME(APryorsCharacter,UseStart);
    DOREPLIFETIME(APryorsCharacter,Consuming);
    DOREPLIFETIME(APryorsCharacter,ConsumeStart);
    DOREPLIFETIME(APryorsCharacter,ConsumeEnd);
    DOREPLIFETIME(APryorsCharacter,Ride);
    DOREPLIFETIME(APryorsCharacter,RideSeat);
    DOREPLIFETIME(APryorsCharacter,NetworkLowMove);
}

double APryorsCharacter::Clock() const
{
    const auto* GS=GetWorld()->GetGameState<APryorsGameState>();
    return GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

void APryorsCharacter::RefreshPractice()
{
    bAimPose=false;
    bHolstered=false;
    ReloadUntil=EquipUntil=ServerReady=0;
    ResetLowMove();
    Charge=PryorsAccessories::Capacity(PryorsFps::Primary.Capacity,PryorsAccessories::Kit(AccessorySet,PrimaryDesign));
    SpareCharge=PryorsAccessories::Capacity(PryorsFps::Compact.Capacity,PryorsAccessories::Kit(AccessorySet,1));
}
void APryorsCharacter::Swap(){ ServerSwap(); }
void APryorsCharacter::Reload(){ ServerReload(); }
void APryorsCharacter::ServerSwap_Implementation()
{
    if (Utility) { ServerUtility_Implementation(0); return; }
    if (const auto* Shop=FPryorsBlockShop::For(*this); Shop && !Shop->bLab) return;
    if (!OnFootNow() || HasCase() || ReloadUntil || Clock()<EquipUntil) return;
    if (const auto* PC=Cast<APryorsPlayerController>(GetController()); PC && PC->FieldReady() &&
        !PC->FieldOwnsDesign(bCompact ? PrimaryDesign : 1)) return;
    bCompact=!bCompact;
    bHolstered=false;
    EquipUntil=Clock()+.47;
    ForceNetUpdate();
}
void APryorsCharacter::ServerDesign_Implementation(uint8 Choice,bool bToggle)
{
    if (const auto* PC=Cast<APryorsPlayerController>(GetController()); PC && !PC->FieldOwnsDesign(Choice)) return;
    if (const auto* S=FPryorsBlockShop::For(*this); S && !S->bLab && !S->Slots.Contains(Choice)) return;
    if (Utility) return;
    if (Choice>=Estaleiro::Count || !OnFootNow() || HasCase() || ReloadUntil || Clock()<EquipUntil) return;
    {
        if (Choice==DesignIndex())
        {
            if (!bToggle && !bHolstered) return;
            bHolstered=!bHolstered;
            if (bHolstered) { bAimPose=false; EndAim(); }
            ForceNetUpdate();
            return;
        }
        bCompact=Choice==1;
        if (!bCompact)
        {
            PrimaryDesign=Choice;
            Charge=FMath::Min(Charge,Capacity());
        }
    }
    bHolstered=false;
    EquipUntil=Clock()+.47;
    ForceNetUpdate();
}
void APryorsCharacter::ServerPendant_Implementation()
{
    if (!OnFootNow() || HasCase()) return;
    Pendant=(Pendant+1)%UE_ARRAY_COUNT(Estaleiro::Tags);
    ForceNetUpdate();
}
void APryorsCharacter::ServerReload_Implementation()
{
    if (Utility || FPryorsBlockShop::EmptyHands(*this)) return;
    if (!OnFootNow() || HasCase() || ReloadUntil || Clock()<EquipUntil ||
        !PryorsFps::ReloadAmount(Ammo(),Capacity(),Capacity())) return;
    ReloadUntil=Clock()+PryorsFps::MatchSlot(bCompact).ReloadSeconds;
    ForceNetUpdate();
}
void APryorsCharacter::LoadRig()
{
    auto Sound=[](const TCHAR* Name)
    {
        return PryorsSfx::Load(Name);
    };
    for (const auto& Style:Estaleiro::Designs)
    {
        Models.Add(LoadObject<UStaticMesh>(nullptr,*Style.MeshPath()));
        ModelSounds.Add(Sound(Style.Asset));
    }
    Click=Sound(TEXT("Latch"));
    HurtCue=Sound(TEXT("Hurt"));
    Ping=Sound(TEXT("Ping"));
    Chime=Sound(TEXT("Chime"));
    if (PryorsSfx::CanPlay(GetWorld()))
        if (auto* Bank=GetWorld()->GetSubsystem<UPryorsPanelAudio>()) Bank->Prepare();
    if (GetNetMode()!=NM_DedicatedServer)
    {
        for (int32 Design=0;Design<Estaleiro::Count;++Design)
        {
            LoadEstaloTakes(EstaloShots,FString::Printf(TEXT("shot%d"),Design));
            LoadEstaloTakes(EstaloReloads,FString::Printf(TEXT("reload%d"),Design));
        }
        for (const TCHAR* Key : PryorsWeaponAudio::PolpaReloads)
            PolpaReloads.Add(PryorsSfx::Load(Key));
        for (const auto& Takes : PryorsWeaponAudio::PolpaImpacts)
            for (const TCHAR* Key : Takes)
                PolpaImpacts.Add(PryorsSfx::Load(Key));
    }
    auto* Body=LoadObject<USkeletalMesh>(nullptr,
        PryorsStreet::Driver);
    GetMesh()->SetSkeletalMesh(Body);
    if (GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender() && PryorsStreet::Available())
        PryorsStreet::Hide(*GetMesh());
    Arms->SetSkeletalMesh(Body);
    Prop->AttachToComponent(Arms,FAttachmentTransformRules::SnapToTargetNotIncludingScale,TEXT("HandGrip_R"));
    OuterProp->AttachToComponent(GetMesh(),FAttachmentTransformRules::SnapToTargetNotIncludingScale,TEXT("HandGrip_R"));
    Arms->HideBoneByName(TEXT("neck_01"),PBO_None);
    Arms->HideBoneByName(TEXT("thigh_l"),PBO_None);
    Arms->HideBoneByName(TEXT("thigh_r"),PBO_None);
    for (const FString Name : {FString("Rifle"),FString("Pistol")})
    {
        const FString Base=TEXT("/Game/Characters/Mannequins/Anims/")+Name+TEXT("/");
        for (const FString& Clip : {TEXT("MF_")+Name+TEXT("_Idle_ADS"),TEXT("Jog/MF_")+Name+TEXT("_Jog_Fwd"),
                                    TEXT("MM_")+Name+TEXT("_Reload"),TEXT("MM_")+Name+TEXT("_Equip")})
            Motions.Add(LoadObject<UAnimSequence>(nullptr,*(Base+Clip)));
    }
    Motions.Add(LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle")));
    Motions.Add(LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd")));
}

FVector APryorsCharacter::EquipmentAnchor() const
{
    return FPryorsReloadView::Anchor(*Prop,DesignIndex());
}

void APryorsCharacter::UpdateRig(float Dt)
{
    const auto* Identity=GetPlayerState<APryorsPlayerState>();
    const bool Local=IsLocallyControlled() && !IsBot(), Carry=HasCase() || FPryorsBlockShop::EmptyHands(*this) ||
        (Identity && Identity->Profile==PryorsCity::Civil);
#if !UE_BUILD_SHIPPING
    static const bool bTestConsume=FParse::Param(FCommandLine::Get(),TEXT("PryorsConsumeTest"));
    if (bTestConsume) PryorsConsumeTest::Tick(*this);
    static const bool bTestAim=FParse::Param(FCommandLine::Get(),TEXT("PryorsAimPoseTest"));
    if (bTestAim && Local && GetNetMode()==NM_Standalone) PryorsAimPoseTest::Tick(*this);
    static const bool bTestMotion=FParse::Param(FCommandLine::Get(),TEXT("PryorsPoseMotionTest"));
    if (bTestMotion && Local && GetNetMode()==NM_Standalone) PryorsPoseMotionTest::Tick(*this);
    static const bool bTestDown=FParse::Param(FCommandLine::Get(),TEXT("PryorsDownPoseTest"));
    if (bTestDown && Local && GetNetMode()==NM_Standalone) PryorsDownPoseTest::Tick(*this);
    if (Local && GetNetMode()==NM_Standalone) PryorsStreetRunTick(*this);
#endif
    const bool bStreet=PryorsStreet::Available();
    if (bStreet) UpdateStreet(Local);
    if (GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender())
    {
        if (Identity && VisiblePack!=Identity->MarketPack)
        {
            PryorsWearPack::Apply(this,Identity->MarketPack);
            VisiblePack=Identity->MarketPack;
            if (Local && VisiblePack && FootAudio.Started)
                FootAudio.Play(this,FPryorsFootAudio::Pack);
        }
        if (Local)
        {
            PryorsRunnerAppearance::Atelier(Eyes.Get());
            if (!bStreet && !bPlainArms) bPlainArms=PryorsRunnerAppearance::PlainArms(*Arms);
        }
    }
    const double Now=Clock();
    const float Speed=GetVelocity().Size2D();
    const bool bSliding=Sliding();
    const bool bLowAction=bSliding;
    const bool bWorldView=!Local || !bShowingFirstPerson;
    const bool Running=!bLowAction && (bWorldView ? Speed>85 : Speed>620 && !bAiming && !bFiring);
    const double Age=Now-ThrowAt;
    const bool Releasing=!Utility && !Carry && Age>=0. && Age<.36;
    // A held throw settles behind the shoulder. A tap still gets a brief wind-up.
    const bool WindUp=PreparingThrow() || (Releasing && Age<.055);
    ThrowPull=FMath::FInterpConstantTo(ThrowPull,WindUp ? 1.f : 0.f,Dt,Releasing ? 11.f : 4.5f);
    ThrowSwing=Releasing ? float(FMath::SmoothStep(.055,.155,Age)*(1.-FMath::SmoothStep(.17,.36,Age))) : 0.f;
    // A supply in use stows the weapon and takes the free-hand pose of the compact clip.
    // Reviving a squad mate also stows the weapon and frees both hands.
    const bool bReviving=OnFootNow() && Patient!=nullptr;
    const bool bConsuming=ShowConsumeGesture() || bReviving;
    const int32 Model=Utility || Releasing || bConsuming || bCompact ? 1 : 0;
    // The cocaine draw starts as the sniff ends, before the server's EquipUntil arrives (PryorsTradeUse.cpp).
    const double DrawUntil=!bConsuming && Consuming==PryorsTrade::Cocaine && Now>=ConsumeEnd ?
        FMath::Max(EquipUntil,ConsumeEnd+PryorsTrade::CocaineDraw) : EquipUntil;
    const int32 Action=Releasing ? 0 : ReloadUntil>Now ? 2 : DrawUntil>Now ? 3 : Running ? 1 : 0;
    const int32 BasePose=Model*4;
    // The sniff's own windows fade out before and after the hand reaches the nose: underneath, the arms take the
    // empty-handed clips, not the compact hold, which would grip a hidden weapon with both hands.
    const bool bFreeHands=Carry || (bConsuming && SupplyInHand()==PryorsTrade::Cocaine);
    const int32 Pose=bFreeHands ? (Speed>100 ? 9 : 8) : BasePose+Action;
    const int32 Design=DesignIndex();
    const auto& Style=Estaleiro::Designs[Design];
    const bool bGun=!Utility && !Releasing && !Carry && !bConsuming;
    TuckBlend=bGun && Action<2 ? FMath::FInterpConstantTo(TuckBlend,bTucked ? 1.f : 0.f,Dt,12.f) : 0.f;
    const float ActionSeconds=Action==2 ? float(PryorsFps::MatchSlot(bCompact).ReloadSeconds) : .47f;
    const double ActionEnd=Action==2 ? ReloadUntil : DrawUntil;
    const float Phase=Action>=2 ? FMath::Clamp(1.f-float(ActionEnd-Now)/ActionSeconds,0.f,1.f) : 0.f;
    // The support hand closes round the weapon while it is held ready; reloads and draws keep their clip.
    if (auto* View=Cast<UPryorsViewArms>(Arms.Get()))
    {
        View->Held=Prop;
        View->Design=Design;
        View->Support=FMath::FInterpConstantTo(View->Support,Local && bGun && Action<2 ? 1.f : 0.f,Dt,7.f);
    }
    const int32 DisplayId=Releasing ? 100 : Utility ? 100+Utility : Design;
    const uint8 Kit=Utility || Releasing ? 0 : ActiveKit();
    auto& Gesture=CastChecked<UPryorsBodyMesh>(GetMesh())->Gesto;
    const bool bWorldGesture=(!Local || !bShowingFirstPerson) && OnFootNow() && !HasCase() &&
        !Utility && !Releasing && !bConsuming && Action!=2 && GetNetMode()!=NM_DedicatedServer;
    if ((!bWorldGesture && Gesture.Initialized) || LastPose==INDEX_NONE)
    {
        Gesture={};
        // A supply in use leaves the hand empty: afterwards the weapon is drawn again with the same gesture
        // as a weapon switch, instead of reappearing already held.
        if (bConsuming) Gesture.Initialized=true;
        else OuterProp->SetVisibility(!Carry,true);
    }
    if (bWorldGesture) Gesture.Tick(Carry ? INDEX_NONE : Design,Dt);
    // Keep the outgoing world mesh and its attachments until the hand is empty.
    const int32 WorldDesign=Gesture.Model==INDEX_NONE ? Design : Gesture.Model;
    const uint8 WorldKit=WorldDesign==Design ? Kit : PryorsAccessories::Kit(AccessorySet,WorldDesign);
    if (DisplayId!=LastModel || Pendant!=LastPendant || LastKit!=Kit || Gesture.Shown!=WorldDesign)
    {
        Gesture.Shown=WorldDesign;
        Prop->SetStaticMesh(Models[Design]);
        Estaleiro::AttachModel(Prop,Design);
        OuterProp->SetStaticMesh(Models[WorldDesign]);
        Estaleiro::AttachModel(OuterProp,WorldDesign,true);
        Estaleiro::SetTag(LocalTag,Design,Pendant);
        Estaleiro::SetTag(RemoteTag,WorldDesign,Pendant);
        if (Utility || Releasing)
        {
            LocalTag->SetStaticMesh(nullptr);
            RemoteTag->SetStaticMesh(nullptr);
            for (auto* Item : {Prop.Get(),OuterProp.Get()})
            {
                Item->SetStaticMesh(Releasing ? nullptr : Caldeira::Model(Utility-1));
                Item->SetRelativeLocationAndRotation(FVector(3,0,4),FRotator(5,104,-9));
            }
        }
        if (GetNetMode()!=NM_DedicatedServer)
        {
            if (Local) PryorsAccessories::Apply(Prop,Design,Kit,true,true);
            PryorsAccessories::Apply(OuterProp,WorldDesign,WorldKit,false,true);
        }
        LastKit=Kit;
        LastModel=DisplayId;
        LastPendant=Pendant;
    }
    if ((ReloadAudioStart.IsValid() || ReloadAudio.IsValid()) &&
        (!Local || !bGun || (Action!=2 && Now<ReloadAudioUntil))) StopReloadAudio();
    if (Pose!=LastPose)
    {
        const int32 PreviousPose=LastPose;
        AnimStart=Now;
        LastPose=Pose;
        // A new weapon clip (reload, equip, the other weapon model) starts in one frame. Ease the upper body
        // into it; the empty-handed carry clips are eased by the motion player.
        if (PreviousPose>=0 && (PreviousPose<8 || Pose<8))
            CastChecked<UPryorsBodyMesh>(GetMesh())->BeginPoseBlend(PreviousPose%4==2 && PreviousPose<8 ? .22 : .16);
        Arms->SetVisibility(Local && !Carry,true);
        OuterProp->SetVisibility(!Carry,true);
        if (Local && bGun && Action==2)
            PlayReloadAudio(Design,Phase,ActionSeconds);
        else if (Local && !Carry && Action==3)
            FootAudio.Play(this,FPryorsFootAudio::Equip);
        for (auto* Part : {Arms.Get(),GetMesh()})
        {
            if (Part==Arms && !Local) continue;
            // The local view carries the jog through the camera-relative pose below.
            // Keep the third-person jog for the runner's actual stride.
            const bool bLocalReady=Part==Arms && bGun && Action<2;
            if (bLocalReady && (PreviousPose==Model*4 || PreviousPose==Model*4+1)) continue;
            // Share the compact jog on the world mesh only. Keep the logical pose
            // per model so the transition back to its own idle still blends.
            const bool bWorldJog=Part==GetMesh() && bGun && Action==1 && Motions[5].Get();
            const int32 ClipIndex=bWorldJog ? 5 : bLocalReady ? Model*4 : Pose;
            const bool bStride=Part==GetMesh() && Gesture.Active() && Action==3;
            auto* Clip=Motions[bStride ? 8+int32(Running) : ClipIndex].Get();
            if (!Clip) continue;
            if (Part==GetMesh() && Action<2 && !Carry && PreviousPose==BasePose+1-Action)
                CastChecked<UPryorsBodyMesh>(Part)->BeginStrideBlend();
            // Preserve the foot cycle when switching between the two jogging clips.
            float CycleTime=-1.f;
            if (Part==GetMesh() && Gesture.Active() && (Clip==Motions[5].Get() || Clip==Motions[9].Get()))
            {
                if (auto* Node=Part->GetSingleNodeInstance())
                {
                    auto* Prior=Node->GetCurrentAsset();
                    if (Prior==Clip) continue;
                    if (Prior && (Prior==Motions[5].Get() || Prior==Motions[9].Get()))
                        CycleTime=FMath::Fmod(Part->GetPosition(),.6f);
                }
            }
            Part->PlayAnimation(Clip,Action<2 || Carry || bStride);
            if (CycleTime>=0.f) Part->SetPosition(CycleTime,false);
            if (Action>=2 && !Carry && !bStride) Part->SetPosition(Phase*Clip->GetPlayLength(),false);
            const float Rate=Action>=2 ? Clip->GetPlayLength()/ActionSeconds : 1.f;
            Part->SetPlayRate(Carry || bStride ? 1.f : Rate);
        }
    }
    if (GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender())
    {
        const float State=bGun && Action==2 ? Phase : -1.f;
        if (Local) ViewReload.Update(*Prop,Design,State,true);
        WorldReload.Update(*OuterProp,WorldDesign,State,false);
    }
    if (Running && Action==1 && !HasCase()) GetMesh()->SetPlayRate(FMath::Clamp(float(Speed/450.),.55f,1.85f));
    bool bEvaluateBody=FApp::CanEverRender();
#if !UE_BUILD_SHIPPING
    static const bool bMotionCheck=FParse::Param(FCommandLine::Get(),TEXT("PryorsMotionCheck"));
    // The standalone pose test samples the local skeleton even under NullRHI.
    bEvaluateBody|=bMotionCheck || (bTestAim && Local && GetNetMode()==NM_Standalone);
#endif
    // The dedicated server judges head shots against this pose (PryorsShot::HeadVolume), so it holds the
    // weapon the way every client draws it. Left out, it tested an idle with the weapon down: the head sat
    // ~15 cm from where the shooter saw it and shots at its edge missed.
    if (bEvaluateBody || GetNetMode()==NM_DedicatedServer)
    {
        CastChecked<UPryorsBodyMesh>(GetMesh())->bMotionFree=Carry && !HasCase() && !bConsuming && !Gesture.Active();
        // Empty hands and a lowered weapon share the gait's torso. Keeping it through the draw and the holster
        // stops the chest from swapping clips at the start of a draw and snapping back when the holster ends.
        CastChecked<UPryorsBodyMesh>(GetMesh())->SetCarry((bGun || Carry) && !HasCase() && Action!=2 && !bRagdoll,Dt);
        UpdateLowPose(Dt);
        // The held model follows the view pitch, so the shoulder view and other players
        // see the barrel on the line of fire instead of the idle clip's level hold.
        const bool bReady=bGun && Action<2 && !bSliding && !bRagdoll;
        auto* Body=CastChecked<UPryorsBodyMesh>(GetMesh());
        // Over the left shoulder the body holds the weapon left-handed. Consumables and the case keep their right-hand poses.
        const bool bHandHold=!ShowConsumeGesture() && !HasCase();
        const float LeftHold=bHandHold ? (Local ? .5f*(1.f-Shoulder.Side()) : bLeftHold ? 1.f : 0.f) : 0.f;
        Body->SetHandMirror(LeftHold,Dt,false);
        // While mirrored the body places the model itself (see UPryorsBodyMesh::HeldModel).
        const bool bPlaced=LeftHold>0.f || Body->HandMirror()>0.f;
        Body->HeldGrip=Estaleiro::BodyGrip(WorldDesign);
        Body->AimChest=Model ? 12.f : 30.f;
        if (bPlaced!=(OuterProp->GetAttachSocketName()==NAME_None))
        {
            Body->HeldModel=OuterProp;
            if (bPlaced) OuterProp->AttachToComponent(GetMesh(),FAttachmentTransformRules::KeepRelativeTransform,NAME_None);
            else
            {
                OuterProp->AttachToComponent(GetMesh(),FAttachmentTransformRules::SnapToTargetNotIncludingScale,TEXT("HandGrip_R"));
                Estaleiro::AttachModel(OuterProp,WorldDesign,true);
            }
        }
        Body->SetAim(FRotator::NormalizeAxis(GetBaseAimRotation().Pitch)*(1.f-TuckBlend),bReady ? 1.f : 0.f,
            Body->HeldGrip.GetRotation(),Dt,Local);
        // Shooting on the move: the torso holds the sight pose over the stepping legs.
        // The simulated proxy must also raise and lower the pose without a shot.
        const double ShotAt=Local ? LastShotAt : RemoteAt;
        const bool bShooting=bReady && !Sprinting() && (Now-ShotAt<PryorsFps::ShotHold || (Local ? (bFiring || bAiming) : bAimPose));
        // Short visible kick for the shoulder view and other players, scaled by the model's recoil.
        const float Recoil=bReady ? Style.Motion*FMath::Square(FMath::Clamp(1.f-float(Now-ShotAt)/.13f,0.f,1.f)) : 0.f;
        Body->SetShootPose(Motions[Model*4].Get(),bShooting ? 1.f : 0.f,Recoil,Dt);
    }
    // The weapon comes back once the runner is up again, not while still on one knee.
    const bool bStow=Downed() || Tumbling() || bReviving || CastChecked<UPryorsBodyMesh>(GetMesh())->IsRising(Clock()+.15);
    // Knocked: no weapon in either view, the camera arms appear only for the syringe.
    if (Downed() && Local)
    {
        const bool bInject=ShowConsumeGesture();
        if (Arms->IsVisible()!=bInject) Arms->SetVisibility(bInject,true);
    }
    UpdateConsume(Carry);
    if (GetNetMode()!=NM_DedicatedServer)
    {
        auto* Stowing=CastChecked<UPryorsBodyMesh>(GetMesh());
        if (bStow)
        {
            if (OuterProp->IsVisible()) OuterProp->SetVisibility(false,true);
            if (Prop->IsVisible()) Prop->SetVisibility(false,true);
            if (BodySupply && !ShowConsumeGesture() && BodySupply->IsVisible()) BodySupply->SetVisibility(false);
        }
        // Back on the feet or done reviving: the next update redraws the weapon and the camera arms.
        else if (Stowing->bStowed) LastPose=INDEX_NONE;
        Stowing->bStowed=bStow;
    }
    // Knocked, reviving or rising: the draw gesture must not bring the weapon back early.
    if (bWorldGesture && !bStow && OuterProp->IsVisible()!=Gesture.Visible())
        OuterProp->SetVisibility(Gesture.Visible(),true);
#if !UE_BUILD_SHIPPING
    static const bool bNetTest=FParse::Param(FCommandLine::Get(),TEXT("PryorsGestoNet"));
    if (bNetTest) PryorsGestoTest::Network(*this,Gesture,OuterProp->IsVisible(),Local ? bAiming : bAimPose);
#endif
    if (!Local) return;
#if !UE_BUILD_SHIPPING
    static const bool bGestoTest=FParse::Param(FCommandLine::Get(),TEXT("PryorsGestoTest"));
    if (bGestoTest && GetNetMode()==NM_Standalone)
        PryorsGestoTest::Tick(*this,Gesture,*OuterProp,Models[WorldDesign]);
#endif
    if (!bSeated && OnFootNow() && !Carry && !bStow && !Arms->IsVisible()) Arms->SetVisibility(true,true);
    // The third-person leg cycle remains active while walking with the sight raised.
    const bool Zoom=bAiming && (Action==0 || Action==1) && !Carry && !bSliding && !bConsuming;
    Aim=FMath::Lerp(Aim,Zoom ? 1.f : 0.f,1.f-FMath::Exp(-19.f*Dt));
    if (Aim>.999f) Aim=1;
    if (Aim<.001f) Aim=0;
    // Keep a single reference pose while the sight is raised. Recoil animates separately.
    if (Action==0 && !Carry && Arms->IsPlaying() && Arms->GetPlayRate()!=0 && Zoom)
    {
        Arms->SetPosition(0,false);
        Arms->SetPlayRate(0);
    }
    else if (!Zoom && Action==0 && Arms->GetPlayRate()==0) Arms->SetPlayRate(1);
    // Critical damping keeps slide entry and recovery continuous across frame rates.
    const float TargetSlide=bSliding ? 1.f : 0.f;
    const float Omega=TargetSlide>0 ? 23.f : 16.f;
    const float SlideDecay=FMath::Exp(-Omega*Dt);
    const float DeltaSlide=SlideBlend-TargetSlide;
    const float SlideImpulse=SlideSpeed+Omega*DeltaSlide;
    SlideBlend=TargetSlide+(DeltaSlide+SlideImpulse*Dt)*SlideDecay;
    SlideSpeed=(SlideSpeed-Omega*SlideImpulse*Dt)*SlideDecay;
    CrouchBlend=FMath::Lerp(CrouchBlend,bIsCrouched ? 1.f : 0.f,1.f-FMath::Exp(-15*Dt));
    const bool Grounded=GetCharacterMovement()->IsMovingOnGround();
    const float Stride=Grounded ? FMath::Min(1.f,float(Speed/640.)) : 0.f;
    FootWeight=FMath::Lerp(FootWeight,Stride,1.f-FMath::Exp(-12*Dt));
    if(Grounded) Gait=FMath::Fmod(Gait+Dt*FMath::Min(Speed,860.f)*(.016f+.004f*CrouchBlend),2*PI);
    const float Weight=FootWeight*(1-Aim)*(1-SlideBlend)*(1-.47f*CrouchBlend);
    const float Bob=Weight*(FMath::Sin(Gait)+.14f*FMath::Sin(3*Gait));
    const float Lift=Weight*(FMath::Cos(2*Gait)-.18f*FMath::Sin(4*Gait));
    const float Settle=(SlideBlend+.014f*SlideSpeed)*(1-Aim);
    const float Duck=CrouchBlend*(1-SlideBlend)*(1-Aim);
    // Critically damped return, integrated analytically so the kick survives low frame rates.
    const float Frequency=4.08f/Style.Recovery;
    const float Impulse=KickSpeed+Frequency*Kick;
    const float Damping=FMath::Exp(-Frequency*Dt);
    Kick=(Kick+Impulse*Dt)*Damping;
    KickSpeed=(KickSpeed-Frequency*Impulse*Dt)*Damping;
    const float Sprint=FMath::SmoothStep(.875f,1.f,FootWeight)*(1.f-Aim)*(1.f-SlideBlend)*(1.f-CrouchBlend);
    const float Run=bGun ? Sprint*(1.f-FMath::Clamp(Kick*1.6f,0.f,1.f)) : 0.f;
    Eyes->SetFieldOfView(FMath::FInterpTo(Eyes->FieldOfView,BaseFov-(Style.Zoom+PryorsAccessories::Zoom(Kit))*Aim+
        5.f*SlideBlend+4.f*(bGun ? Run : float(Running)),Dt,17));
    float EyeZ=FMath::FInterpTo(float(Eyes->GetRelativeLocation().Z),
        LowEyeHeight()+(MovementSpread()>0 ? Lift*.7f+Kick*.7f : 0.f),Dt,20);
    {
        // Knocked, standing up or kneeling to revive: the eyes follow the body, measured from the floor.
        const auto* Standing=GetClass()->GetDefaultObject<ACharacter>();
        const float Upright=Standing->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()+68.f;
        const float Floor=CastChecked<UPryorsBodyMesh>(GetMesh())->DownEye(*this,Upright);
        if (Floor>=0.f) EyeZ=Floor-GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
    }
    // Lying, kneeling or standing back up, the head is off the capsule's axis: the eyes go with it.
    const FVector Ahead=CastChecked<UPryorsBodyMesh>(GetMesh())->DownEyeAhead();
    Eyes->SetRelativeLocation(FVector(Ahead.X,Ahead.Y,EyeZ));
    const FVector Velocity=GetActorTransform().InverseTransformVectorNoScale(GetVelocity());
    const float Free=1.f-Aim;
    Lean=FMath::FInterpTo(Lean,float(Velocity.Y/560.)*Free,Dt,10);
    Inertia=FMath::FInterpTo(Inertia,float(Velocity.X/860.)*Free,Dt,8);
    if (PrevVertical<-180 && GetCharacterMovement()->IsMovingOnGround())
        Dip=FMath::Min(2.3f,-PrevVertical*.004f)*Free;
    PrevVertical=Velocity.Z;
    Dip*=FMath::Exp(-11*Dt);
    const auto& View=PryorsViewHandling::Profiles[Design];
    const float ActionWeight=Action>=2 ? FMath::Square(FMath::Sin(PI*Phase)) : 0.f;
    const float Handling=ActionWeight*(1.f-.26f*FMath::Sin(2*PI*Phase));
    const float Empty=Action==2 && Ammo()==0 ? Handling : 0.f;
    const float SprintPose=Run*(1.f-ActionWeight);
    const float Ready=1.f-Aim;
    const float Tilt=(Settle*(bGun ? View.SlideRoll : 12.f)+Duck*2.7f+Bob*1.6f-2.7f*Lean)*Ready+
        Handling*6.f+(bGun ? View.ReadyRoll*Ready+SprintPose*6.f : 0.f);
    const float Recoil=Kick*(1-.90f*Aim);
    const float FollowThrough=FMath::Clamp(-KickSpeed*.018f,-.5f,.5f)*(1-Aim);
    const FRotator Rotation(2+Recoil*View.RecoilPitch-Aim*2-Dip*.9f-Inertia*1.7f-Settle*4+FollowThrough-
        SprintPose*View.RunPitch-Empty*1.8f,
        (bCompact ? -94.f : -95.f)+(bCompact ? 3.94f : 8.67f)*Aim-Sway*.45f*Free-Lean*1.2f-SprintPose*5.f,Tilt);
    // The wrist rotates below the lens. Compensate for the vertical arc so
    // both the glove and the model remain in frame during the low poses.
    const float FrameLift=bGun ? (bCompact ? 5.2f : 4.7f)*SprintPose + 6.f*Settle : 0.f;
    const FVector Offset(-4-Recoil*3+(bCompact ? 0 : 13)*Aim-Inertia*1.2f+Handling*2,
        (bCompact ? 2.f : 1.f)-(bCompact ? 15.4f : 19.5f)*Aim+Bob*.9f-Sway*Free-Lean*1.3f+Settle*3.1f+SprintPose*2.5f,
        (bCompact ? -175.f : -164.f)+Aim*(bCompact ? 9.f : 7.4f)+Lift*(.60f+.36f*SprintPose)+Recoil*1.6f+FrameLift-Dip-
        Handling*View.ReloadDip-Empty*1.35f-Settle*3.6f-Duck*1.3f-(bGun ? View.ReadyDrop*Ready+View.RunDrop*SprintPose : 0.f));
    // Camera-space offsets for the two reference poses, independent of resolution.
    const FVector Centre=bCompact ? FVector(0,.53,3.10) : FVector(0,1.40,.27);
    const FQuat Alignment=FRotator(bCompact ? 0. : -1.08*Aim,bCompact ? 0. : .45*Aim,0).Quaternion();
    const FVector Pivot(0,0,145);
    // The lens overlay sits above the solid surface of each display model.
    const FVector ViewOffset=Offset+Centre*Aim+Pivot-Rotation.RotateVector(Pivot)-
        FVector(0,0,Aim*((bCompact ? 5.f : 11.f)+PryorsAccessories::Top(Design,Kit,0)));
    const FQuat Fold=FRotator(-19.*TuckBlend,-24.*TuckBlend,9.*TuckBlend).Quaternion();
    Arms->SetRelativeLocationAndRotation(Fold.RotateVector(Alignment.RotateVector(ViewOffset))+
        FVector(-17,5,4)*TuckBlend,Fold*Alignment*Rotation.Quaternion());
    if (Utility || Releasing)
    {
        const float Raise=FMath::Clamp(float(EquipUntil-Now)*4.f,0.f,1.f);
        const float Travel=Releasing ? float(Age/.36) : 0.f;
        const float Reach=ThrowSwing;
        const float Back=FMath::SmoothStep(0.f,1.f,ThrowPull);
        const float Lower=Releasing ? 18*Travel*Travel : 7*Raise;
        const FQuat Draw=FRotator(19*Back,12*Back,-9*Back).Quaternion();
        const FVector Origin(-6-Inertia+Bob+14*Reach-13*Back,2-Lean-5*Reach+8*Back,-163+Lift-Dip-Lower+7*Reach+8*Back);
        Arms->SetRelativeLocationAndRotation(Origin+Pivot-Draw.RotateVector(Pivot),
            Draw*FRotator(2-(Releasing ? 0.f : 7*Raise),-89-Sway*.45f,Tilt-4*Reach).Quaternion());
    }
    PoseConsumeView();
    if (bGun) Flash->SetWorldLocation(MuzzlePoint(bShowingFirstPerson));
    Flash->SetIntensity(7.f*FMath::Square(FMath::Max(0.f,(Pulse-.44f)/.56f)));
}

void APryorsCharacter::PlayReloadAudio(int32 Design,float Phase,float Seconds)
{
    StopReloadAudio();
    if (!PryorsSfx::CanPlay(GetWorld())) return;
    const int32 Slot=PryorsWeaponAudio::ReloadSlot(Design,Ammo()==0);
    auto* Cue=PolpaReloads.IsValidIndex(Slot) ? PolpaReloads[Slot].Get() : nullptr;
    if (!Cue) Cue=EstaloTake(EstaloReloads,Design);
    if (Cue)
    {
        // Play the original take at its authored speed. Let shorter takes enter later so
        // their final mechanical contact lands near the corresponding animation accent.
        constexpr float FoleyTail=.14f;
        const float Cycle=Cue->GetDuration()-FoleyTail;
        if (Cycle>0.f)
        {
            const float Delay=FMath::Max(0.f,Seconds-Cycle)*PryorsWeaponAudio::ReloadAccent(Design)-Seconds*Phase;
            ReloadAudioUntil=ReloadUntil;
            if (Delay>0.f)
            {
                GetWorldTimerManager().SetTimer(ReloadAudioStart,FTimerDelegate::CreateWeakLambda(this,[this,Cue]()
                {
                    ReloadAudioStart.Invalidate();
                    if (OnFootNow() && ReloadUntil==ReloadAudioUntil)
                        ReloadAudio=UGameplayStatics::SpawnSound2D(this,Cue,.75f);
                }),Delay,false);
            }
            else if (-Delay<Cue->GetDuration())
                ReloadAudio=UGameplayStatics::SpawnSound2D(this,Cue,.75f,1.f,-Delay);
            return;
        }
    }
    if (Click) UGameplayStatics::PlaySound2D(this,Click,.74f);
}

void APryorsCharacter::RunnerImpact_Implementation(FVector_NetQuantize10 Point,bool bHead,uint8 Take)
{
    if (!PryorsSfx::CanPlay(GetWorld()) || Take>1) return;
    // The local attacker already hears the reliable 2D confirmation. Layering
    // the spatial body impact on top made nearby hits louder than distant ones.
    if (bConfirmSound && IsLocallyControlled() && !IsBot()) return;
    const int32 Slot=(bHead ? 2 : 0)+Take;
    if (!PolpaImpacts.IsValidIndex(Slot) || !PolpaImpacts[Slot]) return;
    const auto* PC=GetWorld()->GetFirstPlayerController();
    const auto* Listener=PC ? PC->GetPawnOrSpectator() : nullptr;
    if (!Listener) return;
    const float Gain=1.05f*FMath::Clamp(1.f-float(FVector::Distance(Listener->GetActorLocation(),Point))/5000.f,0.f,1.f);
    if (Gain>0.f) UGameplayStatics::PlaySoundAtLocation(this,PolpaImpacts[Slot],Point,Gain);
}

void APryorsCharacter::StopReloadAudio()
{
    if (ReloadAudioStart.IsValid()) GetWorldTimerManager().ClearTimer(ReloadAudioStart);
    if (auto* Voice=ReloadAudio.Get()) Voice->FadeOut(.025f,0.f);
    ReloadAudio.Reset();
}

FVector APryorsCharacter::MuzzlePoint(bool bView) const
{
    const int32 Design=DesignIndex();
    if (!bView) return PryorsAccessories::Muzzle(*OuterProp,Design);
    const FVector Point=PryorsAccessories::Muzzle(*Prop,Design);
    // First-person art is drawn compressed towards the lens. Use the same transform so the
    // streak leaves the barrel on screen instead of from its unscaled world position.
    const auto* PC=Cast<APlayerController>(Controller);
    return PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraCacheView().TransformWorldToFirstPerson(Point,false) : Point;
}

void APryorsCharacter::EmitPulse()
{
    UPryorsPanelAudio::NoteLocalShot(GetWorld());
    Pulse=1;
    LastShotAt=Clock();
    const int32 Index=DesignIndex();
    const auto& Design=Estaleiro::Designs[Index];
    const float Motion=MovementSpread();
    if (Motion==0) { Kick*=.18f; KickSpeed*=.18f; }
    KickSpeed+=63.f*Design.Motion*(.17f/Design.Recovery)*(1-.46f*Aim)*PryorsFps::VisualKick(Motion);
    const float Gain=PryorsAccessories::Gain(ActiveKit());
    if (auto* Cue=EstaloTake(EstaloShots,Index))
    {
        UGameplayStatics::PlaySound2D(this,Cue,1.05f*Gain);
        return;
    }
    USoundBase* Cue=ModelSounds[Index];
    if (!Cue) return;
    // The original cue uses a separate reflection inside the garage.
    const FVector Here=GetActorLocation();
    const float Room=FMath::Clamp(float((-11300-Here.X)/420.),0.f,1.f)*
        FMath::Clamp(float((1300-FMath::Abs(FMath::Abs(Here.Y)-11500))/270.),0.f,1.f);
    if (Room>0 && Clock()-LastEcho>.09)
    {
        LastEcho=Clock();
        FTimerHandle Tail;
        GetWorldTimerManager().SetTimer(Tail,FTimerDelegate::CreateWeakLambda(this,[this,Room,Cue,Gain](){
            if (IsLocallyControlled()) UGameplayStatics::PlaySound2D(this,Cue,.09f*Room*Gain,.86f);
        }),.067f,false);
    }
    UGameplayStatics::PlaySound2D(this,Cue,.9f*Gain,FMath::FRandRange(.974f,1.026f));
}

void APryorsCharacter::RemotePulse_Implementation(const TArray<FVector_NetQuantize>& EndPoints)
{
    if (GetNetMode()==NM_DedicatedServer) return;
    const bool Local=IsLocallyControlled() && !IsBot();
    if (FApp::CanEverRender())
    {
        auto* Camera=GetWorld()->GetFirstPlayerController();
        const auto* Viewer=Camera ? Cast<APryorsCharacter>(Camera->GetPawn()) : nullptr;
        auto* State=GetWorld()->GetGameState<APryorsGameState>();
        if (Viewer && State)
        {
            // Start at the barrel the viewer actually sees: the camera model in first person,
            // the model in the body's hands in the shoulder view and for everyone else.
            const FVector Origin=MuzzlePoint(Local && bShowingFirstPerson);
            for (const auto& EndPoint:EndPoints) State->ShowTrail(Origin,EndPoint,DesignIndex());
        }
    }
    if (Local) return;
    RemoteAt=Clock();
    auto* PC=GetWorld()->GetFirstPlayerController();
    const APawn* Listener=PC ? PC->GetPawn() : nullptr;
    if (!Listener) return;
    const float Distance=FVector::Distance(Listener->GetActorLocation(),GetActorLocation());
    if (Distance>4900) return;
    const int32 Index=DesignIndex();
    const float Gain=.7f*PryorsAccessories::Gain(ActiveKit())*(1-Distance/5000);
    if (auto* Cue=EstaloTake(EstaloShots,Index))
        UGameplayStatics::PlaySoundAtLocation(this,Cue,GetActorLocation(),Gain);
    else if (ModelSounds.IsValidIndex(Index) && ModelSounds[Index])
        UGameplayStatics::PlaySoundAtLocation(this,ModelSounds[Index],GetActorLocation(),Gain,FMath::FRandRange(.95f,1.02f));
}

void APryorsCharacter::Impact_Implementation(FVector_NetQuantize10 Point,FVector_NetQuantizeNormal Normal,uint8 Surface,bool bFixed,bool bCarPanel,bool bTyre,bool bLamp)
{
    if (GetNetMode()==NM_DedicatedServer) return;
    const uint8 Visual=(Surface==PryorsContact::Brick || Surface==PryorsContact::Unmapped) ? uint8(PryorsContact::Stone) : Surface;
    if (Visual>=PryorsContact::Count) return;
    auto* PC=GetWorld()->GetFirstPlayerController();
    const auto* Viewer=PC ? Cast<APryorsCharacter>(PC->GetPawn()) : nullptr;
    if (!Viewer || FVector::DistSquared(Viewer->GetActorLocation(),Point)>FMath::Square(5400.)) return;
    PryorsContact::Show(GetWorld(),Point,Normal,Visual,bFixed);
    if (!IsLocallyControlled()) return;
    UPryorsPanelAudio::Play(this,Surface,bTyre,bLamp,bCarPanel);
}
