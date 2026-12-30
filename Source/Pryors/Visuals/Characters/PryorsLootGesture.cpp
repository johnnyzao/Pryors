#include "PryorsLootGesture.h"
#include "PryorsBodyMesh.h"
#include "PryorsCaldera.h"
#include "PryorsCharacter.h"
#include "PryorsFieldGrid.h"
#include "PryorsLootReveal.h"
#include "PryorsMugshot.h"
#include "PryorsSfx.h"
#include "PryorsWeaponDesigns.h"
#include "PryorsTradeRules.h"
#include "Components/CapsuleComponent.h"
#include "AnimationRuntime.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"
#include "Sound/SoundWave.h"

namespace PryorsLootGesture
{
    using namespace PryorsLootReveal;

    double Smooth(double From,double To,double T)
    {
        const double X=FMath::Clamp((T-From)/(To-From),0.,1.);
        return X*X*X*(X*(6.*X-15.)+10.);
    }

    // Closed cycles, standing and crouched, and the way out of empty hands. A key is the turn of a bone from its rest pose, in
    // component space.
    struct FClip
    {
        TArray<FName> Bones;
        TArray<int32> Partner;
        TArray<int16> Keys;
        TArray<bool> Reaches;    // The arm of the clip that collects, the left one.
        // Crouched, the stance over a table follows the one on the floor.
        enum EStance { Standing, Free, Side=3, Road=5, Stances=7 };
        int32 Frames=0,Hips=INDEX_NONE;

        bool Load()
        {
            TArray<uint8> Bytes;
            if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Collect.bin")))) return false;
            FMemoryReader R(Bytes);
            ANSICHAR Magic[4]={};
            uint32 Version=0,Count=0,Total=0;
            R.Serialize(Magic,4);
            R<<Version<<Count<<Total;
            if (R.IsError() || FMemory::Memcmp(Magic,"REAC",4) || Version!=2 || !Count || Count>256 || Total<2 || Total>1024) return false;
            for (uint32 I=0;I<Count;++I)
            {
                uint16 Size=0;
                ANSICHAR Raw[96]={};
                R<<Size;
                if (!Size || Size>=sizeof(Raw)) return false;
                R.Serialize(Raw,Size);
                if (R.IsError()) return false;
                Bones.Add(FName(ANSI_TO_TCHAR(Raw)));
            }
            for (const FName Bone:Bones)
            {
                FString Other=Bone.ToString();
                if (Other.EndsWith(TEXT("_l"))) Other=Other.LeftChop(2)+TEXT("_r");
                else if (Other.EndsWith(TEXT("_r"))) Other=Other.LeftChop(2)+TEXT("_l");
                Reaches.Add(Bone.ToString().EndsWith(TEXT("_l")));
                Partner.Add(Bones.IndexOfByKey(FName(*Other)));
                if (Partner.Last()==INDEX_NONE) return false;
            }
            Hips=Bones.IndexOfByKey(FName(TEXT("pelvis")));
            Frames=Total;
            Keys.SetNumUninitialized(Stances*Frames*Bones.Num()*4);
            if (Hips==INDEX_NONE || R.TotalSize()-R.Tell()!=int64(Keys.Num())*sizeof(int16)) return false;
            R.Serialize(Keys.GetData(),Keys.Num()*sizeof(int16));
            return !R.IsError();
        }
        static const FClip* Get()
        {
            static const FClip* Clip=[]() -> const FClip*
            {
                auto* Loaded=new FClip;
                if (Loaded->Load()) return Loaded;
                UE_LOG(LogTemp,Error,TEXT("LootGesture: invalid or missing Pryors/Motion/Collect.bin"));
                delete Loaded;
                return nullptr;
            }();
            return Clip;
        }
        FQuat Key(int32 Stance,int32 Frame,int32 Bone) const
        {
            const int16* K=&Keys[((Stance*Frames+Frame)*Bones.Num()+Bone)*4];
            return FQuat(K[0],K[1],K[2],K[3]).GetNormalized();
        }
        struct FPlace { double At,In,Out,Crouch,Table; bool bFree,bMirror; };
        static FQuat Between(const FQuat& A,const FQuat& B,double T) { return T<=0. ? A : T>=1. ? B : FQuat::Slerp(A,B,T); }
        // In and Out are the shares of the way in and of the way out already done, at most 1.
        FQuat Sample(const FPlace& P,int32 Bone) const
        {
            const int32 From=P.bMirror ? Partner[Bone] : Bone;
            const auto Stance=[&](int32 I,double At)
            {
                const double Place=(At-FMath::FloorToDouble(At))*Frames;
                const int32 Frame=FMath::Min(FMath::FloorToInt32(Place),Frames-1),Next=(Frame+1)%Frames;
                return FQuat::Slerp(Key(I,Frame,From),Key(I,Next,From),Place-Frame);
            };
            const auto Low=[&](int32 I,double At)
            {
                return P.Table<=0. ? Stance(I,At) : P.Table>=1. ? Stance(I+1,At) : FQuat::Slerp(Stance(I,At),Stance(I+1,At),P.Table);
            };
            FQuat Q=P.Crouch<1. ? Stance(Standing,P.At) : FQuat::Identity;
            if (P.Crouch>0.)
            {
                FQuat Down=Low(P.bFree ? Free : Side,P.At);
                if (P.bFree && Reaches[From])
                {
                    // Empty hands leave the belly over the thigh, and arrive by the same road backwards.
                    const double Last=double(Frames-1)/Frames;
                    if (P.In<1.) Down=Between(Low(Road,FMath::Max(0.,1.-P.In/.6)*Last),Down,Smooth(.42,.85,P.In));
                    else if (P.Out>0.) Down=Between(Down,Low(Road,FMath::Min(1.,P.Out)*Last),Smooth(0.,.12,P.Out));
                }
                Q=P.Crouch>=1. ? Down : FQuat::Slerp(Q,Down,P.Crouch);
            }
            return P.bMirror ? FQuat(Q.X,-Q.Y,-Q.Z,Q.W) : Q;
        }
    };

    UStaticMesh* Model(uint8 Kind,int32 Count,const FVector& At)
    {
        using namespace PryorsTrade;
        const auto Load=[](const TCHAR* Path) { return LoadObject<UStaticMesh>(nullptr,Path,nullptr,LOAD_NoWarn|LOAD_Quiet); };
        UStaticMesh* Mesh=nullptr;
        if (PryorsFieldGrid::IsWeapon(Kind)) Mesh=Load(*WeaponDesigns::Designs[Kind-PryorsFieldGrid::WeaponBase].MeshPath());
        else if (PryorsFieldGrid::IsUtility(Kind)) Mesh=Caldera::Model(Kind-PryorsFieldGrid::UtilityBase);
        else switch (Kind)
        {
        case PryorsFieldGrid::Cash:
            Mesh=Load(Count>=PryorsFieldGrid::CashStack ? TEXT("/Game/Pryors/Equipment/Cash/SM_CashBrick") : TEXT("/Game/Pryors/Equipment/Cash/SM_CashStack"));
            break;
        case PryorsFieldGrid::PoliceFile: Mesh=Load(TEXT("/Game/Pryors/Equipment/PoliceFile/SM_PoliceFile")); break;
        case Plate: Mesh=Load(TEXT("/Game/Pryors/Equipment/ArmorPlate/SM_ArmorPlate")); break;
        case Cocaine: Mesh=Load(TEXT("/Game/Pryors/Equipment/Cocaine/SM_Cocaine")); break;
        case MedicKit: Mesh=Load(TEXT("/Game/Pryors/Equipment/MedicKit/SM_MedicKit_Closed")); break;
        case Pills: Mesh=Load(TEXT("/Game/Pryors/Equipment/Pills/SM_Pills")); break;
        case RepairKit: Mesh=Load(TEXT("/Game/Pryors/Equipment/RepairKit/HD/SM_RepairKit_Case")); break;
        case 112:
        {
            // Places on a board are 19 cm apart, so neighbours differ.
            static const TCHAR* const Bottles[]={TEXT("Whisky"),TEXT("Wine"),TEXT("Rum"),TEXT("Gin"),TEXT("Flask")};
            const int32 Place=FMath::RoundToInt32((At.X+At.Y)/19.)+2*FMath::RoundToInt32(At.Z/36.);
            Mesh=Load(*FString::Printf(TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_%s"),Bottles[(Place%5+5)%5]));
            break;
        }
        case 113: Mesh=Load(TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Tin")); break;
        case 114: Mesh=Load(TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Perfume")); break;
        case 119: Mesh=Load(TEXT("/Game/Pryors/Environments/Interiors/SM_ShelfGoods_Carton")); break;
        case Syringe: Mesh=Load(TEXT("/Game/Pryors/Equipment/Syringe/SM_Syringe")); break;
        }
        if (!Mesh) Mesh=Load(TEXT("/Game/Pryors/Equipment/LootSack/SM_LootSack"));
        return Mesh ? Mesh : Load(TEXT("/Game/Pryors/Equipment/Duffel/SM_Duffel_Drop"));
    }

    void Print(UStaticMeshComponent& Paper,int32 Folder)
    {
        const int32 Slot=Paper.GetMaterialIndex(TEXT("Cover"));
        auto* Sheet=Slot==INDEX_NONE ? nullptr : PryorsMugshot::Cover(Paper.GetWorld(),Folder);
        if (!Sheet) return;
        if (auto* Cover=Paper.CreateDynamicMaterialInstance(Slot)) Cover->SetTextureParameterValue(TEXT("Sheet"),Sheet);
    }

    FQuat Turn(const UStaticMesh& Mesh)
    {
        const FVector Size=Mesh.GetBoundingBox().GetSize();
        return Size.Y>Size.X ? FQuat(FVector::UpVector,UE_DOUBLE_HALF_PI) : FQuat::Identity;
    }

    constexpr double Fade=.18;
    double Now(const APryorsCharacter& Runner) { return Runner.GetWorld()->GetTimeSeconds(); }

    // Both hands belong to something else.
    bool Busy(const APryorsCharacter& Runner)
    {
        return Runner.Out() || Runner.Downed() || Runner.Ride || !Runner.OnFootNow() || Runner.HasCase() || Runner.Utility ||
            Runner.BoxingPhase()>=0.f || Runner.HandsTaken() || Runner.Drinking() || Runner.Smashing() || Runner.ReloadUntil>Runner.Clock();
    }
    bool UsesLegs(const APryorsCharacter& Runner) { return !Runner.bIsCrouched && Runner.GetVelocity().Size()<DragStill; }
    void Hush(FPryorsLootReach& Loot)
    {
        if (auto* Rustle=Loot.Rustle.Get()) Rustle->FadeOut(.15f,0.f);
        Loot.Rustle.Reset();
    }
    // A flat top in front of a crouched runner, between the thigh and the chest.
    bool AtTable(const APryorsCharacter& Runner,bool bMirror)
    {
        if (!Runner.bIsCrouched) return false;
        const FVector Feet=Runner.GetActorLocation()-FVector(0.,0.,Runner.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
        const FVector Side=Runner.GetActorRightVector()*(bMirror ? 12. : -12.);
        FCollisionQueryParams Query(SCENE_QUERY_STAT(PryorsLootTable),false,&Runner);
        for (const double Ahead:{46.,60.})
        {
            const FVector At=Feet+Runner.GetActorForwardVector()*Ahead+Side;
            FHitResult Hit;
            if (Runner.GetWorld()->LineTraceSingleByChannel(Hit,At+FVector(0.,0.,105.),At+FVector(0.,0.,58.),ECC_Visibility,Query) &&
                !Hit.bStartPenetrating && Hit.ImpactNormal.Z>.7) return true;
        }
        return false;
    }
    void Begin(APryorsCharacter& Runner,int32 Count)
    {
        auto& Loot=Runner.Loot;
        const auto* Body=Cast<UPryorsBodyMesh>(Runner.GetMesh());
        if (!Body) return;
        Hush(Loot);
        // Asked again with the hand still out, the arm goes on from where it is.
        TSharedPtr<FPryorsLootReach> Before;
        if (Loot.Start>=0) Before=MakeShared<FPryorsLootReach>(Loot);
        Loot=FPryorsLootReach();
        Loot.Start=Now(Runner);
        Loot.Strokes=Count;
        if (Before)
        {
            Loot.Before=Before;
            Loot.bFree=Before->bFree;
            Loot.bMirror=Before->bMirror;
            Loot.Legs=Before->Legs;
            Loot.Crouch=Before->Crouch;
            Loot.Table=AtTable(Runner,Loot.bMirror) ? 1.f : 0.f;
            return;
        }
        // The free hand is chosen once and stays the same until the gesture ends.
        Loot.bFree=Body->bMotionFree;
        Loot.bMirror=Body->HandMirror()>.5f && !Loot.bFree;
        Loot.Legs=float(UsesLegs(Runner));
        Loot.Crouch=Runner.bIsCrouched ? 1.f : 0.f;
        Loot.Table=AtTable(Runner,Loot.bMirror) ? 1.f : 0.f;
    }
    bool Draws(const APryorsCharacter& Runner)
    {
        return Runner.GetNetMode()!=NM_DedicatedServer && FApp::CanEverRender() && FClip::Get() && !Busy(Runner);
    }
    // Five families, heard as the hand gets to the object.
    enum ESound : uint8 { Silent, Notes, Weapon, Metal, Valuable, Large };
    struct FTakes { const TCHAR* Name; int32 Count; };
    constexpr FTakes Takes[]={{nullptr,0},{TEXT("Cash"),5},{TEXT("Weapon"),4},{TEXT("Metal"),4},{TEXT("Valuable"),4},{TEXT("Large"),4}};
    static_assert(UE_ARRAY_COUNT(Takes)==Large+1);
    ESound SoundOf(uint8 Kind)
    {
        using namespace PryorsFieldGrid;
        // Crowbar and drill are as heavy as a gun.
        if (IsWeapon(Kind) || Kind==101 || Kind==106) return Weapon;
        if (IsAmmo(Kind) || IsUtility(Kind) || IsHackTool(Kind) || IsGateItem(Kind) || IsPracticeKey(Kind)) return Metal;
        if (IsVest(Kind) || (Kind>=PryorsTrade::Duffel1 && Kind<=PryorsTrade::Duffel5)) return Large;
        switch (Kind)
        {
        // Paper: notes, documents and the police file.
        case Cash: case 124: case PoliceFile: return Notes;
        // Lockpick, keys and passes, cutlery, coins and the gold bar.
        case 100: case 102: case 103: case 104: case 105: case 107: case 108: case 110: case 122: case 130: return Metal;
        // Cloth, paintings, violin, server, crates and the big electronics.
        case Silk: case Case: case 126: case 128: case 129: case 131: case 134: case 135: case 136: case 137:
        case StereoUnit: case Loudspeaker: case Television: return Large;
        default: return Valuable;
        }
    }
    bool GoesOn(const APryorsCharacter& Runner)
    {
        const auto& Loot=Runner.Loot;
        return Loot.Start>=0 && Loot.Cancelled<0 && ReachGoesOn(Now(Runner)-Loot.Start,Loot.Strokes);
    }
    void Play(APryorsCharacter& Runner,int32 Items,TConstArrayView<uint8> Kinds)
    {
        if (!Draws(Runner)) return;
        auto& Loot=Runner.Loot;
        const int32 More=ReachStrokes(Items);
        const auto Name=[&Loot,Kinds,More]()
        {
            Loot.Takes.SetNumZeroed(Loot.Strokes);
            // A stroke keeps the first sound it was given.
            for (int32 I=0;I<FMath::Min(More,Kinds.Num());++I)
                if (auto& Take=Loot.Takes[Loot.Strokes-More+I]; Take==Silent) Take=SoundOf(Kinds[I]);
        };
        if (GoesOn(Runner))
            Loot.Strokes=FMath::Max(Loot.Strokes,FMath::Max(0,FMath::CeilToInt32((Now(Runner)-Loot.Start-ReachIn)/ReachCycle))+More);
        else Begin(Runner,More);
        Name();
    }
    void PlayPile(APryorsCharacter& Runner,int32 Items,bool bGold)
    {
        if (!Draws(Runner)) return;
        // What leaves the pile already counts on this clock, so it never waits behind another gesture.
        Begin(Runner,ReachStrokes(Items));
        Runner.Loot.bPile=true;
        Runner.Loot.bGold=bGold;
    }
    bool Stands(const APryorsCharacter& Runner) { return Runner.OnFootNow() && Runner.GetVelocity().Size()<DragStill; }
    void Cancel(APryorsCharacter& Runner)
    {
        auto& Loot=Runner.Loot;
        if (Loot.Start<0 || Loot.Cancelled>=0) return;
        Loot.Cancelled=Now(Runner);
        Hush(Loot);
        if (auto* Taken=Loot.Taken.Get()) Taken->FadeOut(.15f,0.f);
        Loot.Taken.Reset();
    }

    // The bed starts as the hand arrives and dies away with the last stroke. The close is heard as the hand shuts at the bag.
    void Cue(FPryorsLootReach& Loot,const APryorsCharacter& Runner,double T)
    {
        const double Was=Loot.Heard;
        Loot.Heard=T;
        if (!Runner.IsLocallyControlled() || Runner.IsBot() || !PryorsSfx::CanPlay(Runner.GetWorld())) return;
        const auto Crossed=[Was,T](double At) { return Was<At && T>=At; };
        const auto Sound=[&](const TCHAR* Name,float Gain,const TCHAR* Bank=TEXT("LootDrag")) -> UAudioComponent*
        {
            auto* Wave=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/Pryors/Audio/%s/%s.%s"),Bank,Name,Name));
            if (!Wave) return nullptr;
            PryorsSfx::Route(Wave);
            return UGameplayStatics::SpawnSound2D(&Runner,Wave,Gain);
        };
        if (!Loot.bPile)
        {
            for (int32 I=0;I<Loot.Takes.Num();++I)
            {
                const uint8 Kind=Loot.Takes[I];
                if (Kind==Silent || !Crossed(ReachIn+.04+I*ReachCycle)) continue;
                // Never the same recording twice in a row.
                static int32 Heard[UE_ARRAY_COUNT(Takes)]={};
                Heard[Kind]=(Heard[Kind]+FMath::RandRange(1,Takes[Kind].Count-1))%Takes[Kind].Count;
                Loot.Taken=Sound(*FString::Printf(TEXT("LootTake_%s_%d"),Takes[Kind].Name,Heard[Kind]+1),.14f,TEXT("LootTake"));
            }
            return;
        }
        const double Last=ReachIn+(Loot.Strokes-1)*ReachCycle;
        // Between -30 and -23 dB for the bed and -21 dB for the close, under the inventory click.
        if (Crossed(ReachIn-.05)) Loot.Rustle=Sound(Loot.bGold ? TEXT("LootDrag_Gold") : TEXT("LootDrag_Notes"),.13f);
        if (auto* Rustle=Loot.Rustle.Get(); Rustle && Crossed(Last+.15)) Rustle->FadeOut(.22f,0.f);
        // The hand shuts .35 s into the file, after the bag is gathered.
        if (Crossed(Last+ReachShut*ReachCycle-.35)) Sound(Loot.bGold ? TEXT("LootDrag_Gold_Close") : TEXT("LootDrag_Notes_Close"),.14f,
            Loot.bGold ? TEXT("LootDrag") : TEXT("LootDrag/Own"));
    }
    void Update(APryorsCharacter& Runner,float Dt)
    {
        auto& Loot=Runner.Loot;
        if (Loot.Start<0) return;
        if (Busy(Runner) || (Loot.bPile && Runner.GetVelocity().Size()>DragMoves)) Cancel(Runner);
        // Hips only join in while the runner stands. On the move the upper body does it alone.
        Loot.Legs=FMath::FInterpConstantTo(Loot.Legs,float(UsesLegs(Runner)),Dt,5.f);
        // Down in the middle of it, the table counts from here.
        if (Runner.bIsCrouched && Loot.Crouch<=0.f) Loot.Table=AtTable(Runner,Loot.bMirror) ? 1.f : 0.f;
        Loot.Crouch=FMath::FInterpConstantTo(Loot.Crouch,Runner.bIsCrouched ? 1.f : 0.f,Dt,5.f);
        const double T=Now(Runner)-Loot.Start;
        if (T>=ReachIn) Loot.Before.Reset();
        if (Loot.Cancelled<0) Cue(Loot,Runner,T);
        if (Loot.Cancelled>=0 ? Now(Runner)-Loot.Cancelled<Fade : T<ReachLength(Loot.Strokes)) return;
        Hush(Loot);
        Loot=FPryorsLootReach();
    }
    double Phase(const APryorsCharacter& Runner)
    {
        const auto& Loot=Runner.Loot;
        return Loot.Start<0 ? -1. : FMath::Clamp((Now(Runner)-Loot.Start)/ReachLength(Loot.Strokes),0.,1.);
    }

    // The trunk starts first and settles last.
    struct FWeights
    {
        // One gesture, its share of the pose and the place of its hand in the cycle.
        struct FLayer { double Trunk,Arm; FClip::FPlace Place; };
        TArray<FLayer,TInlineAllocator<4>> Layers;
        double Trunk=0.,Arm=0.;
        explicit FWeights(const APryorsCharacter& Runner)
        {
            // What the newest gesture does not hold yet belongs to the one it began over.
            double TrunkLeft=1.,ArmLeft=1.;
            for (const auto* Loot=&Runner.Loot;Loot && Loot->Start>=0 && (TrunkLeft>0. || ArmLeft>0.);Loot=Loot->Before.Get())
            {
                const double T=Now(Runner)-Loot->Start,All=ReachLength(Loot->Strokes),Down=Loot->Crouch;
                const double Stays=Loot->Cancelled<0 ? 1. : 1.-Smooth(0.,Fade,Now(Runner)-Loot->Cancelled);
                // Crouched the arm takes its own road, so it holds sooner and lets go later.
                const double Leaving=FMath::Clamp((T-All+ReachOut)/ReachOut,0.,1.);
                const double TrunkIn=Smooth(0.,ReachIn*.95,T),ArmIn=FMath::Lerp(Smooth(.04,ReachIn,T),Smooth(0.,Loot->bFree ? .13 : .24,T),Down);
                const double ArmOut=FMath::Lerp(Smooth(All-ReachOut,All-.06,T),Loot->bFree ? Smooth(.5,1.,Leaving) : Smooth(All-ReachOut,All-.04,T),Down);
                // Behind the hip the hand settles instead of stopping dead.
                const double Stop=Loot->Strokes-ReachRest,Soft=.05;
                double At=(T-ReachIn)/ReachCycle;
                if (At>Stop) At=Stop+Soft*(1.-FMath::Exp((Stop-At)/Soft));
                Layers.Add({TrunkLeft*Stays*FMath::Min(TrunkIn,1.-Smooth(All-ReachOut*.95,All,T)),
                    ArmLeft*Stays*FMath::Min(ArmIn,1.-ArmOut),{At,T/ReachIn,Leaving,Down,Loot->Table,Loot->bFree,Loot->bMirror}});
                Trunk+=Layers.Last().Trunk;
                Arm+=Layers.Last().Arm;
                TrunkLeft*=Stays*(1.-TrunkIn);
                ArmLeft*=Stays*(1.-ArmIn);
            }
        }
    };
    FBag Bag(const APryorsCharacter& Runner)
    {
        const FWeights Weight(Runner);
        if (Weight.Layers.IsEmpty()) return {};
        return {Weight.Trunk,.07*Weight.Trunk*FMath::Sin(UE_DOUBLE_TWO_PI*(Weight.Layers[0].Place.At-.18))};
    }

    // Degrees the body is turned about the vertical, from the turn of a bone since its rest pose.
    double Heading(const FQuat& Since)
    {
        const FVector Ahead=Since.RotateVector(FVector::YAxisVector);
        return FMath::RadiansToDegrees(FMath::Atan2(-Ahead.X,Ahead.Y));
    }

    void Apply(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,const APryorsCharacter& Runner)
    {
        const auto* Clip=FClip::Get();
        const auto& Loot=Runner.Loot;
        const FWeights Weight(Runner);
        const int32 Hips=Ref.FindBoneIndex(TEXT("pelvis"));
        if (!Clip || (Weight.Trunk<=0. && Weight.Arm<=0.) || !Pose.IsValidIndex(Hips) || Pose.Num()>Ref.GetNum()) return;

        const auto Key=[&](int32 Bone,bool bArm=false)
        {
            FQuat Mixed=Clip->Sample(Weight.Layers[0].Place,Bone);
            double Sum=bArm ? Weight.Layers[0].Arm : Weight.Layers[0].Trunk;
            for (int32 I=1;I<Weight.Layers.Num();++I)
            {
                const auto& Layer=Weight.Layers[I];
                const double Share=bArm ? Layer.Arm : Layer.Trunk;
                if (Share<=0.) continue;
                Sum+=Share;
                Mixed=FQuat::Slerp(Mixed,Clip->Sample(Layer.Place,Bone),Share/Sum);
            }
            return Mixed;
        };
        const auto RestTurn=[&](int32 Bone) { return FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref,Bone).GetRotation(); };
        const auto Around=[](double Degrees) { return FQuat(FVector::UpVector,FMath::DegreesToRadians(Degrees)); };

        enum class EPart : uint8 { None, Lower, Trunk, Look, Arm, Weapon };
        TArray<EPart,TInlineAllocator<160>> Part;
        TArray<FTransform,TInlineAllocator<160>> Local;
        TArray<FQuat,TInlineAllocator<160>> Goal;
        TArray<int32,TInlineAllocator<160>> Keys;
        Part.Init(EPart::None,Pose.Num());
        Local.SetNum(Pose.Num());
        Goal.Init(FQuat::Identity,Pose.Num());
        Keys.Init(INDEX_NONE,Pose.Num());
        for (int32 I=0;I<Clip->Bones.Num();++I)
            if (const int32 Bone=Ref.FindBoneIndex(Clip->Bones[I]); Keys.IsValidIndex(Bone)) Keys[Bone]=I;
        const int32 Waist=Ref.FindBoneIndex(TEXT("spine_01")),Neck=Ref.FindBoneIndex(TEXT("neck_01"));
        const int32 Collars[]={Ref.FindBoneIndex(TEXT("clavicle_l")),Ref.FindBoneIndex(TEXT("clavicle_r"))};
        // The other arm keeps its own pose with or without a weapon. Empty, it only hangs from the moving chest.
        const int32 Holding=Collars[Loot.bMirror ? 0 : 1];
        const int32 Hanging=Loot.bFree ? Ref.FindBoneIndex(Loot.bMirror ? TEXT("upperarm_l") : TEXT("upperarm_r")) : INDEX_NONE;
        const int32 Ribs=Ref.FindBoneIndex(TEXT("spine_05"));
        for (int32 I=Hips;I<Pose.Num();++I)
        {
            const int32 Parent=Ref.GetParentIndex(I);
            Part[I]=I==Hips ? EPart::Lower : I==Waist ? EPart::Trunk : I==Neck ? EPart::Look : I==Holding ? EPart::Weapon :
                I==Collars[0] || I==Collars[1] ? EPart::Arm : Parent>=Hips ? Part[Parent] : EPart::None;
            if (I!=Hips && Part[I]!=EPart::None) Local[I]=Pose[I].GetRelativeTransform(Pose[Parent]);
        }

        // The hips turn toward the pose with the feet planted. The spine makes up what is missing, within its reach.
        const double Before=FRotator::NormalizeAxis(Heading(Pose[Hips].GetRotation()*RestTurn(Hips).Inverse())-Heading(Key(Clip->Hips)));
        const double HipTurn=FMath::Clamp(-Before,-25.,25.)*Loot.Legs;
        const double Missing=Before+HipTurn,Excess=Missing-FMath::Clamp(Missing,-25.,25.);
        struct FLeg { int32 Thigh,Calf,Foot; FTransform Planted; } Legs[2];
        for (int32 I=0;I<2;++I)
        {
            Legs[I]={Ref.FindBoneIndex(I ? TEXT("thigh_r") : TEXT("thigh_l")),Ref.FindBoneIndex(I ? TEXT("calf_r") : TEXT("calf_l")),
                Ref.FindBoneIndex(I ? TEXT("foot_r") : TEXT("foot_l")),FTransform::Identity};
            if (!Pose.IsValidIndex(Legs[I].Thigh) || !Pose.IsValidIndex(Legs[I].Calf) || !Pose.IsValidIndex(Legs[I].Foot)) return;
            Legs[I].Planted=Pose[Legs[I].Foot];
        }
        const FName Spine[]={TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),TEXT("spine_04")};
        Pose[Hips].SetRotation((Around(HipTurn*Weight.Trunk)*Pose[Hips].GetRotation()).GetNormalized());
        Goal[Hips]=Pose[Hips].GetRotation();
        for (int32 I=Hips+1;I<Pose.Num();++I)
        {
            if (Part[I]==EPart::None) continue;
            const int32 Parent=Ref.GetParentIndex(I);
            FTransform Next=Local[I];
            Goal[I]=Goal[Parent]*Next.GetRotation();
            if (Keys[I]!=INDEX_NONE && Part[I]!=EPart::Lower && Part[I]!=EPart::Weapon)
            {
                const FQuat Recorded=Key(Keys[I],Part[I]==EPart::Arm)*RestTurn(I);
                if (Part[I]==EPart::Look) Goal[I]=FQuat::Slerp(Pose[I].GetRotation(),Recorded,Loot.Legs); // On the move the eyes stay on the way.
                else
                {
                    double Extra=Excess;
                    for (int32 S=0;S<4;++S) if (Clip->Bones[Keys[I]]==Spine[S]) Extra+=(Missing-Excess)*(.8-.2*S);
                    Goal[I]=Around(Extra)*Recorded;
                }
                // Blended between the parents, so no bone changes length on the way in or out.
                Next.SetRotation(FQuat::Slerp(Next.GetRotation(),Goal[Parent].Inverse()*Goal[I],Part[I]==EPart::Arm ? Weight.Arm : Weight.Trunk).GetNormalized());
            }
            Goal[I].Normalize();
            Pose[I]=Next*Pose[Parent];
            if (I==Hanging && Pose.IsValidIndex(Ribs))
            {
                // A few degrees out, so the hand clears the hip as the chest turns.
                const FVector Ahead=(Pose[Ribs].GetRotation()*RestTurn(Ribs).Inverse()).RotateVector(FVector::YAxisVector);
                const double Out=FMath::DegreesToRadians(4.*Weight.Trunk*Loot.Legs)*(Loot.bMirror ? -1. : 1.);
                Pose[I].SetRotation((FQuat(Ahead,Out)*Pose[I].GetRotation()).GetNormalized());
            }
        }

        const auto Swing=[&](int32 Bone,const FQuat& By)
        {
            const FVector Pivot=Pose[Bone].GetLocation();
            for (int32 I=Bone;I<Pose.Num();++I)
                if (I==Bone || Ref.BoneIsChildOf(I,Bone))
                {
                    Pose[I].SetLocation(Pivot+By.RotateVector(Pose[I].GetLocation()-Pivot));
                    Pose[I].SetRotation((By*Pose[I].GetRotation()).GetNormalized());
                }
        };
        // The clip stores rotations. A different shoulder span or torso turn can
        // leave the wrist in front of the hip at the end of the return stroke.
        // Swing the whole free arm, preserving the elbow bend and finger pose.
        // The crouched stances are solved on these joints and need none of it.
        double Return=0.;
        for (const auto& Layer:Weight.Layers)
        {
            const double Cycle=Layer.Place.At-FMath::FloorToDouble(Layer.Place.At);
            if (Layer.Place.At>0.) Return+=Smooth(.24,.47,Cycle)*(1.-Smooth(.53,.72,Cycle))*Layer.Arm;
        }
        Return*=1.-Loot.Crouch;
        if (Return>0.)
        {
            const int32 Collar=Collars[Loot.bMirror ? 1 : 0];
            const int32 Shoulder=Ref.FindBoneIndex(Loot.bMirror ? TEXT("upperarm_r") : TEXT("upperarm_l"));
            const int32 Wrist=Ref.FindBoneIndex(Loot.bMirror ? TEXT("hand_r") : TEXT("hand_l"));
            if (Pose.IsValidIndex(Shoulder) && Pose.IsValidIndex(Wrist))
            {
                const FTransform MeshToWorld=Runner.GetMesh()->GetComponentTransform();
                const FVector Forward=MeshToWorld.InverseTransformVectorNoScale(Runner.GetActorForwardVector());
                const FVector Origin=MeshToWorld.InverseTransformPosition(Runner.GetActorLocation());
                const FVector Arm=Pose[Wrist].GetLocation()-Pose[Shoulder].GetLocation();
                const double Depth=(Pose[Wrist].GetLocation()-Origin)|Forward;
                const double Retreat=FMath::Clamp(Depth+14.,0.,19.);
                if (Retreat>0. && Arm.SizeSquared()>1.)
                {
                    const FQuat Turn=FQuat::FindBetweenVectors(Arm,Arm-Forward*Retreat);
                    const double Limit=FMath::DegreesToRadians(22.);
                    Swing(Shoulder,FQuat::Slerp(FQuat::Identity,Turn,Return*FMath::Min(1.,Limit/FMath::Max(Turn.GetAngle(),.001))));
                }
                // Room at the back of the stroke: the shoulder sinks out of the strap and the arm opens from the ribs.
                const auto Tilt=[&](const FVector& Axis,double Degrees)
                {
                    return FQuat(Axis,FMath::DegreesToRadians(Degrees*Return*(Loot.bMirror ? -1. : 1.)));
                };
                const FQuat Held=Pose[Shoulder].GetRotation();
                Swing(Collar,Tilt(FVector::ZAxisVector,-4.)*Tilt(FVector::YAxisVector,7.));
                Swing(Shoulder,Tilt(FVector::YAxisVector,-8.)*Held*Pose[Shoulder].GetRotation().Inverse());
            }
        }

        if (FMath::IsNearlyZero(HipTurn*Weight.Trunk,.01)) return;
        for (const auto& Leg:Legs)
        {
            const FVector Hip=Pose[Leg.Thigh].GetLocation(),Thigh=Pose[Leg.Calf].GetLocation()-Hip,Ankle=Leg.Planted.GetLocation();
            const double Upper=Thigh.Size(),Lower=(Pose[Leg.Foot].GetLocation()-Pose[Leg.Calf].GetLocation()).Size();
            const double Reach=FMath::Clamp((Ankle-Hip).Size(),FMath::Abs(Upper-Lower)+.1,(Upper+Lower)*.9995);
            const FVector Down=(Ankle-Hip).GetSafeNormal(),Bend=(Thigh-Down*(Thigh|Down)).GetSafeNormal();
            const double Along=(Upper*Upper-Lower*Lower+Reach*Reach)/(2.*Reach);
            Swing(Leg.Thigh,FQuat::FindBetweenVectors(Thigh,Down*Along+Bend*FMath::Sqrt(FMath::Max(0.,Upper*Upper-Along*Along))));
            const FVector Knee=Pose[Leg.Calf].GetLocation();
            Swing(Leg.Calf,FQuat::FindBetweenVectors(Pose[Leg.Foot].GetLocation()-Knee,Ankle-Knee));
            Swing(Leg.Foot,Leg.Planted.GetRotation()*Pose[Leg.Foot].GetRotation().Inverse());
        }
    }
}
