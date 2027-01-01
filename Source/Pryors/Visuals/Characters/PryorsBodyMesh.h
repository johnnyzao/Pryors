#pragma once

#include "Components/SkeletalMeshComponent.h"
#include "PryorsLocomotion.h"
#include "PryorsGesture10.h"
#include "PryorsMotionPlayer.h"
#include "PryorsSupportGrip.h"
#include "PryorsFreeArm.h"
#include "PryorsSkinClearance.h"
#include "PryorsPullReload.h"
#include "PryorsReloadClip.h"
#include "PryorsReloadView.h"
#include "PryorsNpcPose.h"
#include "PryorsBodyMesh.generated.h"

UCLASS()
class UPryorsBodyMesh final : public USkeletalMeshComponent
{
    GENERATED_BODY()

public:
    FPryorsGesture10 HandGesture;
    FPryorsArmChange SwapArm;
    float SurrenderLift=0.f;
#if !UE_BUILD_SHIPPING
    bool bTraceSurrender=false;
#endif
    FPryorsNpcPose NpcPose;
    TWeakObjectPtr<UAnimSequence> ReloadJog;
    float JogTime=0.f, JogWeight=0.f;
    FPryorsMotionPlayer Motion;
    bool bMotionFree=false;
    float BoxingWeight=0.f;
    // Degrees the chest stays bladed behind the sights: a stock needs the shoulder back, a pistol does not.
    float AimChest=30.f;
    // Weapon held low: the torso belongs to the gait, not to the sighting pose of the weapon clip.
    void SetCarry(bool bCarry,bool bThrowing,float Dt);
    // Visible yaw relative to the actor. The actor turns at a constant rate; the body eases into and out of it.
    void UpdateFacing(float ActorYaw,float Dt);
    double FacingOffset() const { return Facing; }
    // The turn the last finished pose was given in component space (Turned in FinalizeBoneTransform).
    double ShownTurn() const { return LastTurned; }
    double VisibleYaw() const { return LastActorYaw+Facing; }
    bool IsStrafing() const { return bStrafing; }
    void UpdateLocomotion(bool bCrouched,float Speed,float StrideYaw,const FVector& GroundVelocity,float Dt);
    void BeginStrideBlend();
    float ShoulderHeight() const;
    // Raises or lowers the torso so the held barrel follows the view pitch.
    // Grip is the model rotation relative to HandGrip_R.
    void SetAim(float Pitch,float Weight,const FQuat& Grip,float Dt,bool bInstant);
    // The camera looks from behind and above, so what it sees at its feet lies well ahead of the weapon. Followed to the end,
    // the view took the stock out of the shoulder and the weapon under the face. Past 40 degrees the body gives four tenths of it.
    static float ShownPitch(float View)
    {
        const float Pitch=FMath::Clamp(FRotator::NormalizeAxis(View),-85.f,85.f), Steep=FMath::Max(0.f,FMath::Abs(Pitch)-40.f);
        return Pitch-FMath::Sign(Pitch)*Steep*.6f;
    }
    // Looking at the ground close by: where the round lands, in component space, and how much of the way to it the weapon turns.
    FVector AimSpot=FVector::ZeroVector;
    float AimSpotShare=0;
    // Room ahead of the body axis along the sight, the length the raised weapon asks for and its part beyond the hand, in cm.
    float SightRoom=0, SightReach=0, SightBarrel=0;
    // When the sights were last asked for.
    double SightAskedAt=-10.;
    // Carry (weapon up): eased 0..1 ramp of the up carry, used outside the draw and holster
    // gesture (reloads); the gesture's own clock blends the up hold in and out.
    void SetUpCarry(bool bWant,float Dt);
    // After a reload the pose blend alone joins the two holds. Rising on its own clock under that blend, the carry
    // took the weapon down to the hip and up again.
    void JoinHolds(double Seconds);
    // Degrees the trunk turns to the side of the weapon, so that a reload fits beside a wall.
    // A pistol comes back from the reload at arm's length: the body stays turned from the wall until it is down.
    void SetWallTurn(float Degrees,float Dt,bool bPistol) { if (Degrees<=0.f && bPistol && WallTurn>0.f && LoadedAgo<.45f) return; WallTurn=FMath::FInterpTo(WallTurn,Degrees,Dt,9.f); if (Degrees<=0.f && WallTurn<.05f) WallTurn=0.f; }
    // Holds the clip's first frame on the torso, from spine_01 up, over the current legs.
    // Recoil (0..~1.4) briefly lifts the chest after a shot.
    // bCalled: a shot calls the weapon up. It is there in 50 ms, and not in the time the sights take.
    void SetShootPose(const class UAnimSequence* Clip,float Weight,float Recoil,float Dt,bool bCalled=false);
    // The streak of a round that has already left. It is drawn from the tip of the barrel once the weapon is up.
    void ShowTrail(const FVector& Contact,const FVector& Origin);
    void DrawTrail(const FVector& Contact,const FVector& Origin,int32 Design) const;
    bool Raised() const { return ShootWeight>.9f; }
    // The next frame eases from the pose on screen into whatever the new clip gives, over Seconds.
    void BeginPoseBlend(double Seconds=.2) { bPoseBlendQueued=true; PoseBlendTime=FMath::Max(.01,Seconds); }
    // Target 0 holds the weapon in the right hand, 1 mirrors the body into a left-handed hold.
    void SetHandMirror(float Target,float Dt,bool bInstant);
#if !UE_BUILD_SHIPPING
    float WorldPoseWeight() const { return ShootWeight; }
    double GestureFocus() const { return FreeArm.Focus; }
    FString DebugWeights() const
    {
        return FString::Printf(TEXT("aim=%.2f shoot=%.2f mirror=%.2f focus=%.2f still=%.2f run=%.2f stride=%.2f facing=%.1f push=%.1f,%.1f"),
            AimWeight,ShootWeight,MirrorWeight,FreeArm.Focus,CarryStill,RunWeight,CarryStride,Facing,SkinClearance.Pushed(0),SkinClearance.Pushed(1));
    }
#endif
    float HandMirror() const { return MirrorWeight; }
    // The R-880's shell by shell reload as shown (UpdateLoad). Hand and Shell are in the held model's space.
    struct FShellLoad
    {
        bool bOn=false, bEmpty=false, bStroke=false, bShell=false, bFalling=false;
        // The R-880's hand fetches two at a time: the second one, seen until it is its turn.
        bool bSecond=false;
        int32 Shells=0;
        double Until=0., Start=0., Ended=-1., Tick=0.;
        double Phase=0., Weight=0., StartWeight=0., EndWeight=0., Fore=0., Down=0., Rise=0., RiseFrom=0., Body=0., Lag=0., Back=0., Stroke=0.;
        // Weight is the hand on the shells and Fore how much of the rest of it is on the fore-end.
        FTransform Hand=FTransform::Identity, From=FTransform::Identity, Shell=FTransform::Identity, Drop=FTransform::Identity, Second=FTransform::Identity, SecondDrop=FTransform::Identity;
        FVector Speed=FVector::ZeroVector;
        // The free arm as the reload found it, joint by joint.
        TArray<FQuat> Arm;
        bool bArmRight=false;
    };
    const FShellLoad& Shells() const { return Load; }
    // The R-880's shells are on screen: loading, closing or one still falling.
    bool HandlingShells() const { return Load.bOn || Load.Ended>=0.; }
    // The same, or the pump is worked after a shot: the fore-end is a part of its own.
    bool LoadingShells() const { return HandlingShells() || ShotPump.At>=0. || ShotPump.Back>0.; }
    // How far back the R-880's fore-end is as shown, in centimetres.
    double PumpBack() const { return FMath::Max(Load.Back,ShotPump.Back); }
    // The sound of the pump, once: 1 to start it, -1 to cut it short.
    int32 TakePumpCue() { const int32 Cue=PumpCue; PumpCue=0; return Cue; }
    // The AWX's bolt is worked after a shot.
    bool WorkingBolt() const { return BoltShot.At>=0. || BoltShot.CutAt>=0.; }
    // Seconds since that shot, or where the gesture was when a reload cut it.
    double BoltSeconds() const;
    // The gesture at this frame's clock, so the part and the hand that moves it never drift a frame apart.
    PryorsBolt::FShot BoltState() const;
    double BoltWeight() const { return BoltState().Hand; }
    // The AWX's reload as shown: the support hand with the magazine. Part is its middle in the held model's space.
    struct FMagLoad
    {
        bool bOn=false;
        double Phase=0., Weight=0., Until=0., Tick=0.;
        FTransform Part=FTransform::Identity, Last=FTransform::Identity;
    };
    const FMagLoad& Mag() const { return Magazine; }
    // The hand that seats the magazine and pulls the charging handle.
    const PryorsPull::FState& Pulling() const { return Pull; }
    // The exchange before it: the support hand with the magazine or the shells, over the finished arms.
    const PryorsReloadClip::FState& Exchange() const { return Swapped; }
    // True when the body has the magazine in hand and places it itself.
    bool SetMagParts(class UStaticMeshComponent* Piece,class UStaticMeshComponent* Style,const FTransform& Bind);
    void SetShellParts(class UStaticMeshComponent* Fore,class UStaticMeshComponent* Hull,class UStaticMeshComponent* Head,
        class UStaticMeshComponent* NextHull,class UStaticMeshComponent* NextHead);
    // The held model. While it is attached to the component root, the body places it in the
    // gripping hand after the final pose, blending between the right and the mirrored left grip.
    TWeakObjectPtr<USceneComponent> HeldModel;
    // The model's own transform relative to the HandGrip_R socket.
    FTransform HeldGrip=FTransform::Identity;
    bool bRavenHands=false;
    // A weapon is out, or on its way in or out of the hands.
    bool ShowsWeapon() const { return ShootClip.IsValid(); }
    // How much of the arms the sprint has, 0 to 1.
    double SprintShare() const { return FMath::SmoothStep(0.,1.,double(CarrySprint)); }
    // A weapon is ready in the hands, outside a reload or a draw clip.
    bool bPalmsReady=false;
    // How far the firing arm is into its straighter wrist behind the sights. The model keeps its own place meanwhile.
    float FiringShare=0.f;
    // How far the K trials' own hands are closed on the weapon.
    float TrialShare=0.f, TrialReload=0.f, TrialNear=0.f, TrialHeld=0.f;
    FTransform TrialSupport;
    PryorsSupportGrip::FLowHand TrialLow;
    // How far the standard weapons' own hands of the strides are on, and whether the model has to be placed for them.
    float CarryHands=0.f;
    int32 CarryModel=INDEX_NONE;
    bool bCarryHands=false;
    // The model left the socket for those hands alone. It keeps the place the socket would give it.
    bool bCarryPlaced=false;
    // How far back along the handguard the support hand holds while walking crouched, in centimetres (KeepLowTorso).
    double LowSlide=0.;
    // AWX reload, crouched and moving: how far the hold has gone over to the bolt, 0..1.
    double LowBolt=0.;
    // How far the elbow beside the R-880's stock swings out there, in degrees.
    double LowElbow=0.;
    // The grenade in the hand: taken from the belt, held, wound up and thrown (PryorsThrowPose.inl).
    struct FThrowPose
    {
        // Seconds. The swing lets go at Release and the arm is back at the weapon at End.
        static constexpr double DrawSeconds=.25, Release=.15, End=.75;
        // The hand is at the belt here: what it holds changes.
        static constexpr double Fetch=.44;
        // 0 the weapon's own hold, 1 the grenade beside the shoulder. Pull is how far the arm is wound up.
        double Draw=0., Pull=0.;
        // Seconds since the forward swing began, negative before it.
        double Time=-1.;
        // The utility in the hand as shown, one-based like APryorsCharacter::Utility.
        uint8 Shown=0;
        // Bodies differ in the hand. bGun: a weapon was in it before the grenade.
        bool bHush=false, bGun=false, bSwap=false;
        bool Active() const { return Draw>0. || Time>=0.; }
        // Swing is the time in the throw or negative. True when the pose is cut short and needs a blend.
        bool Tick(uint8 Utility,double Swing,double InPull,bool bCut,double Dt);
        // The shown grenade relative to the HandGrip_R socket.
        FTransform Grip() const;
    };
    FThrowPose Throw;
    TWeakObjectPtr<AActor> RiderTickSource;
    float RiderSupport=0.f, RiderLiftLag=0.f, RiderCompression=0.f;
    bool bWasRefreshed=false;
    // Knockdown, crawl, revive and syringe (PryorsDownPose.inl). Integrated on the game thread.
    // Velocity is in the body frame: +Y front, +X the runner's left.
    void UpdateDown(const class APryorsCharacter& Runner,const FVector& Velocity,float Dt);
    // Eye height above the floor while knocked, standing up or kneeling to revive; negative otherwise.
    float DownEye(const class APryorsCharacter& Runner,float Standing) const;
    float ReviveKneelWeight() const { return ReviveWeight*ReviveKneel; }
    float ReviveBlend() const { return ReviveWeight; }
    // Standing back up from the knock, or helping a revived squad mate up.
    bool IsRising(double Now) const;
    const APryorsCharacter* RescueCameraPartner() const;
    // Where the eyes sit over the floor while a Downed clip owns the body: the head's offset from the
    // capsule in the actor's frame (Z left at 0). Zero otherwise.
    FVector DownEyeAhead() const;
    float DownContactCycle() const { return CrawlCycle; }
    // True while a Downed clip owns the body (read by the respawn network test).
    bool ShowsOwnBody() const;
    // Eliminated while knocked: the next life starts standing. Without this the respawn played the
    // knock's stand-up at the spawn, and the eyes (the camera) rode its head off the capsule while the
    // server still fired from the capsule's eyes: shots landed away from the reticle.
    void ForgetDown() { bDownSeen=bSnapRise=bSnapFall=false; RiseStart=-100; LastFinal.Reset(); }
    // The weapon is stowed for the knock or a revive; the rig redraws it when this clears.
    bool bStowed=false;
    virtual void TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* TickFunction) override;
    virtual void FinalizeBoneTransform() override;

private:
    void ApplyAim(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,float Weight,float Upper);
    bool SampleShootPose(const FReferenceSkeleton& Ref);
    void KeepLowTorso(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,TArrayView<const FTransform> Rest,double Weight,int32 Design);
    void ApplyShootPose(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref);
    void CloseGrip(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,double Weight);
    void BuildMirror(const FReferenceSkeleton& Ref);
    void ApplyMirror(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref);
    void DrawIn(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref);
    double WallLoose(int32 Design,bool bMay);
    void HangArm(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,bool bRight,double Share,double Turned) const;
    void PlaceHeldModel(TArrayView<const FTransform> Pose,const FReferenceSkeleton& Ref);
    void BuildDown(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const class APryorsCharacter& Runner,double Turned);
    void FinishDown(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const class APryorsCharacter& Runner,double Turned);
    static constexpr double RiseSecondsVisual=.75;
    TArray<FTransform> LastFinal, DownSnap;
    double FallStart=-100, RiseStart=-100;
    bool bDownSeen=false, bSnapFall=false, bSnapRise=false;
    float CrawlMove=0, CrawlCycle=0;
    FVector CrawlTravel=FVector(0,1,0);
    float ReviveWeight=0, ReviveKneel=1, HelpWeight=0;
    float MirrorLinear=0;
    float MirrorWeight=0;
    TWeakObjectPtr<const class USkeletalMesh> MirrorMesh;
    // Per bone: the opposite-side bone and the fixed local correction that maps the
    // mirrored reference pose of that bone onto its own reference pose.
    TArray<int32> MirrorPartner;
    TArray<FMatrix> MirrorFix;
    TBitArray<> MirrorUpper;
    int32 MirrorHips=INDEX_NONE, MirrorSpine=INDEX_NONE;
    int32 GripBone=INDEX_NONE, GripPartner=INDEX_NONE;
    double FistDone=-1.;
    FShellLoad Load;
    void UpdateLoad(const class APryorsCharacter& Runner);
    TWeakObjectPtr<class UStaticMeshComponent> ForeEnd, ShellHull, ShellHead, NextHull, NextHead;
    void PlaceShell();
    // The R-880's pump after a shot. At is that shot, until its stroke is done or a reload takes it over.
    struct FShotPump { double At=-1., Seen=-1., Back=0., Tick=0.; bool bCued=false; };
    FShotPump ShotPump;
    bool bLoadCued=false;
    int32 PumpCue=0;
    void UpdateShotPump(const class APryorsCharacter& Runner);
    // The AWX's bolt after a shot. At is that shot, until the hand is back on the grip. CutAt is when a reload cut it, at Seconds.
    struct FBoltShot { double At=-1., Seen=-1., CutAt=-1., Seconds=0.; bool bCued=false; };
    FBoltShot BoltShot;
    void UpdateBoltShot(const class APryorsCharacter& Runner);
    FMagLoad Magazine;
    PryorsPull::FState Pull;
    PryorsReloadClip::FState Swapped;
    // The elbows brought back to a plain bend.
    PryorsReloadClip::FRelief Relief;
    PryorsReloadClip::FSteady Steady;
    PryorsReloadClip::FCalm Calm;
    // How much of the limits of a weapon that goes down is on.
    float LetGo=0.f;
    uint64 CalmFrame=0;
    float LoadedAgo=10.f;
    // How much of the room for a reload over a crouch is on.
    float ReloadRoom=0.f;
    // When the last shell went in, -1 when the load was cut short.
    double ShellsEnded=-1.;
    void ShowExchange(bool bFree,bool bArms,bool bInHand);
    void UpdateMag(const class APryorsCharacter& Runner);
    TWeakObjectPtr<class UStaticMeshComponent> MagPiece, MagStyle;
    FTransform MagBind=FTransform::Identity;
    // Back on the fore-end or working the pump, also after a shot: the weapon stays at the shoulder until the hand is done.
    bool ClosingPump() const;
    FTransform GripRight;
    FMatrix GripLeft=FMatrix::Identity;
    TWeakObjectPtr<const class UAnimSequence> ShootClip;
    TWeakObjectPtr<const class UAnimSequence> CachedShootClip;
    TArray<FQuat> ShootLocal;
    TBitArray<> ShootTracked;
    // Knuckle positions on each hand in the idle clip of the weapon (SteadyPalms).
    TArray<TPair<int32,FVector>> Palms;
    TWeakObjectPtr<const class UAnimSequence> PalmClip;
    TWeakObjectPtr<const class USkeletalMesh> PalmMesh;
    void SteadyPalms(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref);
    // How much the forearms share the turn of the hands, and how much the up carry fits the fingers.
    float ForearmShare=0.f;
    FQuat PreviousForearm[2]={FQuat::Identity,FQuat::Identity};
    // The last pose shown and its placed weapon without the gesture of a lock, the Terminal or a glass. Empty without one.
    TArray<FTransform> UnderGesture;
    FQuat UnderWeapon=FQuat::Identity;
    uint64 LastGripFrame=0;
    float StockPassage=0.f;
    // Whether StockTurn stands down, and how much of it is left.
    bool StockRest=false;
    float StockShare=0.f;
    // Shares of the walk, of a weapon being put away, of the sights going down and of a reload for PryorsWeaponRoom,
    // the phase of that reload and the seconds since the clock of the draw stopped.
    float RoomWalk=0.f, RoomSide=0.f, RoomAway=0.f, RoomLower=0.f, RoomReload=0.f;
    double RoomPhase=0., RoomAfter=1.;
    // Its last move, and what fades out of it when the weapon or the hands change.
    double RoomMove[7]={}, RoomGap[7]={}, RoomFade=0.;
    int32 RoomLast=INDEX_NONE, LeanDesign=INDEX_NONE;
    // How much of the move of a glass, a lock or the terminal is in: the hands are on the weapon.
    float RoomLean=1.f;
    int32 LastGripDesign=INDEX_NONE;
    FQuat ShootRoot=FQuat::Identity;
    FPryorsFreeArm FreeArm;
    FPryorsSkinClearance SkinClearance;
    // Hip turn the one-handed carry follows, eased.
    double CarryStanceYaw=0.;
    // Share of the empty-handed idle in the one-handed carry, eased.
    double CarryStill=0.;
    double LastTurned=0.;
    // Cross-fade from the last pose shown when a clip changes in one frame (see BeginPoseBlend).
    TArray<FTransform> PoseBlendFrom, PoseBlendLast;
    double PoseBlendAge=1.e9, PoseBlendTime=.2;
    bool bPoseBlendQueued=false;
    float ShootWeight=0;
    float ShootRecoil=0;
    float AimPitch=0;
    // Where the view looks, eased like AimPitch. The weapon goes on to it where the body stops bending.
    float ViewPitch=0;
    FQuat SpotTurn=FQuat::Identity;
    // How far the trunk is turned towards the spot, in degrees.
    float SpotYaw=0.f;
    FVector SpotGive=FVector::ZeroVector;
    // How far each hand is turned on its forearm, told on past half a turn.
    FVector2D ForearmTurn=FVector2D::ZeroVector;
    // How far the firing elbow is turned away from the stock, in degrees.
    float StockElbow=0;
    // Seconds left in which the arms keep up with a weapon called up by a shot.
    float CallLeft=0;
    float AimWeight=0;
    float WallTurn=0;
    float UpLinear=0;
    // The same ramp over a stride, where putting the weapon away belongs to the gesture alone.
    float StrideUp=0;
    FQuat AimGrip=FQuat::Identity;
    TArray<FTransform> PreviousStride;
    struct FBendMemory
    {
        FVector Point=FVector::ZeroVector;
        bool bValid=false;
    };
    FBendMemory Knees[2];
    struct FStrideContact
    {
        FVector LastBall=FVector::ZeroVector;
        FVector Offset=FVector::ZeroVector;
        double Load=0.;
    };
    FStrideContact GrenadeFeet[2];
    uint64 LastStrideFrame=0;
    // The carrying elbow turns at most 260 cm/s around the arm, so fading the carry in or out (crouching,
    // aiming) no longer swings it out 25 cm and back in two frames.
    FBendMemory CarryElbow;
    float SeatRelease=0.f;
    float PoseDelta=0;
    float BlendAge=0;
    float CrouchWeight=0;
    // The crouch as the arms and torso layers see it: eased over .3 s so the hold does not jump to the
    // crouched grip in one frame (CrouchWeight follows the legs at a 60 ms time constant).
    float CrouchUpper=0, CrouchUpperRaw=0;
    float StockPassing=0; // 1 while a long gun passes between standing and crouched
    FVector StepDirection=FVector::ZeroVector;
    float Cycle=0;
    float RunPhase=0;
    float RunWeight=0;
    float CarryStride=0;
    float CarrySprint=0;
    float CarryWeight=0;
    // How much a crouched hold keeps the torso down: eased out while a utility is thrown or the GR-12 reloads.
    float LowHold=1;
    double Facing=0, FacingSpeed=0, LastActorYaw=0;
    float ShootTarget=0;
    // Where the sights started from when they last changed direction, and how long ago.
    float ShootFrom=0, ShootAge=10, ShootGoal=0;
    // The bend that puts the barrel on the view: as last raised, as last applied, and what is left of it when raised halfway.
    double AimBend=0., AimBent=0., AimSlack=0.;
    float AimBendAt=1.f, AimSlackFrom=0.f;
    bool bAimWasDown=false;
    // How far in the weapon is beside an obstacle, 0 to 1. Negative while it is not drawn in.
    double DrawRise=-1.;
    // How loose the support arm hangs there, and whether it has let go.
    float WallFree=0;
    // How free the hands are for the open elbows of a raised pistol.
    float PistolFree=0;
    bool bWallLoose=false;
    bool bFacingReady=false, bStrafing=true;
    float LegYaw=0;
};
