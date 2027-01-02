#include "PryorsMotionPlayer.h"
#include "PryorsSupportGrip.h"
#include "PryorsConsume.h"
#include "PryorsCharacter.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Serialization/MemoryReader.h"
#include <atomic>
#include "PryorsLeapHold.inl"

namespace Gesture11
{
    struct FClip
    {
        float Duration=0;
        int32 Frames=0;
        TArray<float> Data;
        // Average rotation of each track, the centre the upper body settles around.
        TArray<FQuat> Mean;
    };

    // Where a library's air clips are cut, in seconds of its own clips. The defaults are Gesture 11's.
    // Jump and RunningJump reach the apex at half their span and touch down at its end.
    struct FAirTiming
    {
        double JumpTakeoff=.355, JumpSpan=.59, FallSpan=.76;
        double RunTakeoff=.71, RunSpan=.14+6./13., RunLand=.85+6./13., RunEnd=1.8+6./13., RunCommit=1.48;
        double LandEnd=.68, LandCommit=.13;
        // A looping fall holds a drop longer than a jump instead of freezing on its last frame,
        // and its clips are separate takes: they cross-fade instead of continuing each other.
        bool bFallLoops=false;
    };

    // One clip after its header: samples at 60 Hz, pelvis translation then local rotations.
    bool ReadClip(FMemoryReader& Reader,FClip& Clip,int32 Width,uint32 Bones)
    {
        Reader << Clip.Duration << Clip.Frames;
        if (!(Clip.Duration>0 && Clip.Duration<=5) || Clip.Frames<2 || Clip.Frames>302) return false;
        Clip.Data.SetNumUninitialized(Width*Clip.Frames);
        Reader.Serialize(Clip.Data.GetData(),Clip.Data.Num()*sizeof(float));
        if (Reader.IsError()) return false;
        for (float V:Clip.Data) if (!FMath::IsFinite(V)) return false;
        for (int32 J=0;J<Clip.Frames;++J)
        {
            const float* P=Clip.Data.GetData()+J*Width;
            if (FMath::Abs(P[0]-FMath::Min(J/60.f,Clip.Duration))>.0001f) return false;
            for (int32 K=5;K<Width;K+=4)
                if (!FQuat(P[K],P[K+1],P[K+2],P[K+3]).IsNormalized()) return false;
        }
        Clip.Mean.SetNum(Bones);
        for (uint32 K=0;K<Bones;++K)
        {
            const float* F=Clip.Data.GetData()+5+4*K;
            const FQuat First(F[0],F[1],F[2],F[3]);
            FVector4 Sum(0,0,0,0);
            for (int32 J=0;J<Clip.Frames;++J)
            {
                const float* Q=F+J*Width;
                const double Sign=First.X*Q[0]+First.Y*Q[1]+First.Z*Q[2]+First.W*Q[3]<0 ? -1. : 1.;
                Sum+=FVector4(Q[0],Q[1],Q[2],Q[3])*Sign;
            }
            Clip.Mean[K]=FQuat(Sum.X,Sum.Y,Sum.Z,Sum.W).GetNormalized();
        }
        return true;
    }

    struct FLibrary
    {
        TArray<FName> Names;
        TArray<bool> Quiet;
        FClip Clips[SlotCount];
        int32 Width=0;
        bool Valid=false;

        FLibrary()
        {
            if (!(Valid=Load()))
                UE_LOG(LogTemp,Error,TEXT("Gesture11: invalid or missing motion library"));
        }

        bool Load()
        {
            TArray<uint8> Bytes;
            if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Gesture11.bin")))) return false;
            FMemoryReader Reader(Bytes);
            uint32 Magic=0,Version=0,Bones=0,Num=0;
            float Hz=0;
            Reader << Magic << Version << Bones << Num << Hz;
            if (Magic!=0x42313147 || Version!=1 || !Bones || Bones>512 || Num!=Count || Hz!=60) return false;
            Width=5+4*Bones;
            for (uint32 I=0;I<Bones;++I)
            {
                uint16 Length=0;
                Reader << Length;
                ANSICHAR Name[128]={};
                if (!Length || Length>=sizeof(Name)) return false;
                Reader.Serialize(Name,Length);
                if (Reader.IsError()) return false;
                const FName Key(ANSI_TO_TCHAR(Name));
                if (Names.Contains(Key)) return false;
                Names.Add(Key);
                static const FName Settle[]={TEXT("spine_03"),TEXT("spine_04"),TEXT("spine_05"),TEXT("neck_01"),
                    TEXT("neck_02"),TEXT("head"),TEXT("clavicle_l"),TEXT("clavicle_r")};
                bool bQuiet=false;
                for (const FName& S:Settle) bQuiet|=S==Key;
                Quiet.Add(bQuiet);
            }
            for (int32 I=0;I<SlotCount;++I)
            {
                if (!IsClip(I)) continue;
                FClip& Clip=Clips[I];
                int32 Id=-1;
                Reader << Id;
                if (Id!=I || !ReadClip(Reader,Clip,Width,Bones)) return false;
            }
            UE_LOG(LogTemp,Display,TEXT("Gesture11: loaded %d clips, %d tracks at 60 Hz"),Count,Names.Num());
            return Reader.AtEnd();
        }

        // Calm keeps that share of the clip's sway on the upper spine, neck and collars: the head
        // and shoulders stay readable instead of rocking with every breath or stride.
        void Sample(const FClip& Clip,double Time,const TArray<int32>& Map,int32 Hips,TArray<FTransform>& Pose,double Calm=1.) const
        {
            const int32 Index=FMath::Clamp(FMath::FloorToInt(Time*60.),0,Clip.Frames-2);
            const float* A=Clip.Data.GetData()+Width*Index;
            const float* B=A+Width;
            const double T=FMath::Clamp((Time-A[0])/FMath::Max(1.e-8,double(B[0]-A[0])),0.,1.);
            // Jump height comes from CharacterMovement, never add it twice.
            Pose[Hips].SetTranslation(FMath::Lerp(FVector(A[1],A[2],A[3]-A[4]),FVector(B[1],B[2],B[3]-B[4]),T));
            for (int32 I=0;I<Map.Num();++I)
            {
                const int32 K=5+4*I;
                const FQuat From(A[K],A[K+1],A[K+2],A[K+3]),To(B[K],B[K+1],B[K+2],B[K+3]);
                FQuat Q=FQuat::Slerp(From,To,T).GetNormalized();
                if (Calm<1. && Quiet[I]) Q=FQuat::Slerp(Clip.Mean[I],Q,Calm).GetNormalized();
                Pose[Map[I]].SetRotation(Q);
            }
        }
    };

    const FLibrary& Library()
    {
        static const FLibrary Data;
        return Data;
    }

    // Alternative air clips for comparison (Salto A/B): jump, fall, landing and running jump baked
    // from another source onto the same tracks as Gesture 11, with their own cut points.
    // Content/Pryors/Motion/JumpGASP.bin: 'GASP', version 1, the Gesture 11 track names in order,
    // ten cut points and the looping flag, then the clips (id, duration, frames, samples).
    struct FOverlay
    {
        FClip Clips[SlotCount];
        bool Has[SlotCount]={};
        FAirTiming Air;
        FDateTime Stamp;

        static FString Path() { return FPaths::ProjectContentDir()/TEXT("Pryors/Motion/JumpGASP.bin"); }

        bool Load(const FLibrary& Base)
        {
            TArray<uint8> Bytes;
            if (!Base.Valid || !FFileHelper::LoadFileToArray(Bytes,*Path())) return false;
            Stamp=IFileManager::Get().GetTimeStamp(*Path());
            FMemoryReader Reader(Bytes);
            uint32 Magic=0,Version=0,Bones=0,Num=0;
            float Hz=0;
            Reader << Magic << Version << Bones << Num << Hz;
            if (Magic!=0x50534147 || Version!=1 || Bones!=uint32(Base.Names.Num()) || !Num || Num>4 || Hz!=60) return false;
            for (uint32 I=0;I<Bones;++I)
            {
                uint16 Length=0;
                Reader << Length;
                ANSICHAR Name[128]={};
                if (!Length || Length>=sizeof(Name)) return false;
                Reader.Serialize(Name,Length);
                if (Reader.IsError() || FName(ANSI_TO_TCHAR(Name))!=Base.Names[I]) return false;
            }
            float Cut[10]={};
            uint32 Loops=0;
            for (float& C:Cut) { Reader << C; if (!FMath::IsFinite(C) || C<0 || C>5) return false; }
            Reader << Loops;
            Air.JumpTakeoff=Cut[0]; Air.JumpSpan=Cut[1]; Air.FallSpan=Cut[2]; Air.RunTakeoff=Cut[3]; Air.RunSpan=Cut[4];
            Air.RunLand=Cut[5]; Air.RunEnd=Cut[6]; Air.RunCommit=Cut[7]; Air.LandEnd=Cut[8]; Air.LandCommit=Cut[9];
            Air.bFallLoops=Loops!=0;
            for (uint32 I=0;I<Num;++I)
            {
                int32 Id=-1;
                Reader << Id;
                if ((Id!=Jump && Id!=Fall && Id!=Land && Id!=RunningJump) || Has[Id]) return false;
                if (!ReadClip(Reader,Clips[Id],Base.Width,Bones)) return false;
                Has[Id]=true;
            }
            return !Reader.IsError() && Reader.AtEnd();
        }
    };

    // Loaded overlays are never freed: a pose being sampled keeps its clip while a new file replaces it.
    std::atomic<const FOverlay*> LiveOverlay{nullptr};

#if !UE_BUILD_SHIPPING
    TAutoConsoleVariable<int32> CVarJump(TEXT("Pryors.Jump"),1,
        TEXT("Air clips: 1 JumpGASP.bin (approved 2026-12-18, default), 0 the old Gesture 11 for comparison. Toggling to 1 reloads a changed file."));
#endif

    // Called once per update on the game thread.
    bool Alternate()
    {
        static bool bWas=false;
#if UE_BUILD_SHIPPING
        const bool bOn=true;
#else
        static bool bParsed=false;
        if (!bParsed)
        {
            bParsed=true;
            if (FParse::Param(FCommandLine::Get(),TEXT("JumpGASP"))) CVarJump->Set(1,ECVF_SetByCommandline);
        }
        const bool bOn=CVarJump.GetValueOnGameThread()==1;
#endif
        if (bOn && !bWas)
        {
            const FOverlay* Current=LiveOverlay.load();
            if (!Current || IFileManager::Get().GetTimeStamp(*FOverlay::Path())!=Current->Stamp)
            {
                static TArray<TUniquePtr<FOverlay>> Kept;
                TUniquePtr<FOverlay> Fresh=MakeUnique<FOverlay>();
                if (Fresh->Load(Library()))
                {
                    LiveOverlay.store(Fresh.Get());
                    Kept.Add(MoveTemp(Fresh));
                    UE_LOG(LogTemp,Display,TEXT("Jump A/B: loaded %s"),*FOverlay::Path());
                }
                else UE_LOG(LogTemp,Warning,TEXT("Jump A/B: %s missing or invalid, keeping Gesture 11"),*FOverlay::Path());
            }
        }
        bWas=bOn;
        return bOn && LiveOverlay.load()!=nullptr;
    }

    // Alternative ground loops for comparison (Locomocao A/B): one stride per gait from the Game Animation
    // Sample, baked onto the Gesture 11 tracks by Tools/Atelier/BakeLocomotionGASP.py, each starting on the
    // left foot's plant and carrying the speed of its source so the cadence can follow the capsule.
    // Content/Pryors/Motion/LocomotionGASP.bin: 'GASL', version 1, the Gesture 11 track names in order,
    // then the clips (id, source speed in cm/s, duration, frames, samples).
    enum : int32 { LowBack=SlotCount, LowFL, LowFR, LowBL, LowBR, GroundCount };
    static_assert(LowBack==28, "Keep BakeLocomocaoGASP slots aligned");
    bool IsLowClip(int32 Id)
    {
        return (Id>=Crouch && Id<=LowRight) || (Id>=LowBack && Id<GroundCount);
    }
    struct FGroundOverlay
    {
        FClip Clips[GroundCount];
        float Speed[GroundCount]={};
        bool Has[GroundCount]={};
        FDateTime Stamp;

        static FString Path() { return FPaths::ProjectContentDir()/TEXT("Pryors/Motion/LocomotionGASP.bin"); }
        static bool Allowed(int32 Id)
        {
            return (Id>=Idle && Id<=LowRight) || Id==TurnLeft || Id==TurnRight || Id==DiagonalLeft || Id==DiagonalRight || Id==RunBack;
        }

        enum class EBank { Study, Low, Run };

        bool Load(const FLibrary& Base, EBank Bank=EBank::Study)
        {
            const FString File=Bank==EBank::Study ? Path() : FPaths::ProjectContentDir()/
                (Bank==EBank::Low ? TEXT("Pryors/Motion/CrouchGASP.bin") : TEXT("Pryors/Motion/RunGASP.bin"));
            TArray<uint8> Bytes;
            if (!Base.Valid || !FFileHelper::LoadFileToArray(Bytes,*File)) return false;
            Stamp=IFileManager::Get().GetTimeStamp(*File);
            FMemoryReader Reader(Bytes);
            uint32 Magic=0,Version=0,Bones=0,Num=0;
            float Hz=0;
            Reader << Magic << Version << Bones << Num << Hz;
            if (Magic!=0x4C534147 || Version!=1 || Bones!=uint32(Base.Names.Num()) || !Num || Num>GroundCount || (Bank==EBank::Low && Num!=9) || (Bank==EBank::Run && Num!=2) || Hz!=60) return false;
            for (uint32 I=0;I<Bones;++I)
            {
                uint16 Length=0;
                Reader << Length;
                ANSICHAR Name[128]={};
                if (!Length || Length>=sizeof(Name)) return false;
                Reader.Serialize(Name,Length);
                if (Reader.IsError() || FName(ANSI_TO_TCHAR(Name))!=Base.Names[I]) return false;
            }
            for (uint32 I=0;I<Num;++I)
            {
                int32 Id=-1;
                float From=0;
                Reader << Id << From;
                if (!(Bank==EBank::Low ? IsLowClip(Id) : Bank==EBank::Run ? Id==Run || Id==Sprint : IsClip(Id) && Allowed(Id)) || Has[Id] || !FMath::IsFinite(From) || From<0 || From>2000) return false;
                if (!ReadClip(Reader,Clips[Id],Base.Width,Bones)) return false;
                Speed[Id]=From;
                Has[Id]=true;
            }
            return !Reader.IsError() && Reader.AtEnd();
        }
    };

    // Keep the gallery and the repair study independent of the crouch-only bank.
    const FGroundOverlay* LowBank=nullptr;
    bool UseLow=false;
    void UpdateLow()
    {
#if UE_BUILD_SHIPPING
        constexpr bool Requested=true;
#else
        static TAutoConsoleVariable<int32> Enable(TEXT("Pryors.CrouchGASP"),1,
            TEXT("Eight-way crouch. Set to 0 to compare with the previous crouch."));
        const bool Requested=Enable.GetValueOnGameThread()!=0;
#endif
        static bool Was=false;
        if (Requested && !Was && !LowBank)
        {
            static FGroundOverlay Bank;
            Bank=FGroundOverlay();
            if (Bank.Load(Library(),FGroundOverlay::EBank::Low)) LowBank=&Bank;
            UE_LOG(LogTemp,Display,TEXT("CrouchGASP: %s"),LowBank ? TEXT("loaded 9 clips") : TEXT("missing or invalid"));
        }
        Was=Requested;
        UseLow=Requested && LowBank;
    }

    // Run and Sprint of every player (approved 2026-12-21): the Neutral takes of the approved jump's family,
    // baked by Tools/Atelier/BakeRunGASP.py. Without the file the game keeps Gesture 11.
    const FGroundOverlay* RunBank=nullptr;
    bool UseRun=false;
    void UpdateRun()
    {
#if UE_BUILD_SHIPPING
        constexpr bool Requested=true;
#else
        static TAutoConsoleVariable<int32> Enable(TEXT("Pryors.RunGASP"),1,
            TEXT("Run and sprint: 1 RunGASP.bin (approved), 0 the old Gesture 11 cycles for comparison."));
        const bool Requested=Enable.GetValueOnGameThread()!=0;
#endif
        static bool Was=false;
        if (Requested && !Was && !RunBank)
        {
            static FGroundOverlay Bank;
            Bank=FGroundOverlay();
            if (Bank.Load(Library(),FGroundOverlay::EBank::Run)) RunBank=&Bank;
            UE_LOG(LogTemp,Display,TEXT("RunGASP: %s"),RunBank ? TEXT("loaded 2 clips") : TEXT("missing or invalid"));
        }
        Was=Requested;
        UseRun=Requested && RunBank;
    }
    bool IsRunClip(int32 Id) { return UseRun && (Id==Run || Id==Sprint); }

    // Walk, run and sprint of every player (approved 2026-12-28): one stride per gait for each body with empty hands,
    // a long gun and a pistol, baked by Tools/Atelier/BakeStride.mjs. Without the file the game keeps the clips above.
    // Content/Pryors/Motion/Stride.bin: 'STRD', version 2, the Gesture 11 track names in order, then the clips
    // (body, hands, slot, ground speed in cm/s, duration, frames, samples). The last four are the arms of each body
    // standing with a long gun and with a pistol: slot 0, no speed, one pose. The legs stay on the idle.
    struct FStrideBank
    {
        enum : int32 { Bodies=2, Hands=3, Gaits=3, Total=Bodies*Hands*Gaits, Stands=Bodies*(Hands-1), All=Total+Stands };
        FClip Clips[All];
        float Speed[Total]={};

        static int32 Slot(int32 Id,int32 Variant) { return Variant*Gaits+Id-Walk; }
        static int32 Stand(int32 Variant) { return Total+Variant/Hands*(Hands-1)+Variant%Hands-1; }

        bool Load(const FLibrary& Base)
        {
            TArray<uint8> Bytes;
            if (!Base.Valid || !FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Stride.bin")))) return false;
            FMemoryReader Reader(Bytes);
            uint32 Magic=0,Version=0,Bones=0,Num=0;
            float Hz=0;
            Reader << Magic << Version << Bones << Num << Hz;
            if (Magic!=0x44525453 || Version!=2 || Bones!=uint32(Base.Names.Num()) || Num!=All || Hz!=60) return false;
            for (uint32 I=0;I<Bones;++I)
            {
                uint16 Length=0;
                Reader << Length;
                ANSICHAR Name[128]={};
                if (!Length || Length>=sizeof(Name)) return false;
                Reader.Serialize(Name,Length);
                if (Reader.IsError() || FName(ANSI_TO_TCHAR(Name))!=Base.Names[I]) return false;
            }
            for (int32 I=0;I<Total;++I)
            {
                int32 Body=-1,Held=-1,Id=-1;
                Reader << Body << Held << Id << Speed[I];
                if (Body!=I/(Hands*Gaits) || Held!=I/Gaits%Hands || Id!=Walk+I%Gaits || !(Speed[I]>0 && Speed[I]<2000)) return false;
                if (!ReadClip(Reader,Clips[I],Base.Width,Bones)) return false;
            }
            for (int32 I=0;I<Stands;++I)
            {
                int32 Body=-1,Held=-1,Id=-1;
                float Pace=-1.f;
                Reader << Body << Held << Id << Pace;
                if (Body!=I/(Hands-1) || Held!=I%(Hands-1)+1 || Id!=0 || Pace!=0.f) return false;
                if (!ReadClip(Reader,Clips[Total+I],Base.Width,Bones)) return false;
            }
            return !Reader.IsError() && Reader.AtEnd();
        }
    };
    const FStrideBank* Strides=nullptr;
    bool UseStrides=false;
    void UpdateStrides()
    {
#if UE_BUILD_SHIPPING
        constexpr bool Requested=true;
#else
        static TAutoConsoleVariable<int32> Enable(TEXT("Pryors.Stride"),1,
            TEXT("Walk, run and sprint: 1 Stride.bin (approved), 0 the clips before it for comparison."));
        const bool Requested=Enable.GetValueOnGameThread()!=0;
#endif
        static bool bTried=false;
        if (!bTried)
        {
            bTried=true;
            static FStrideBank Bank;
            if (Bank.Load(Library())) Strides=&Bank;
            UE_LOG(LogTemp,Display,TEXT("Stride: %s"),Strides ? TEXT("loaded 22 clips") : TEXT("missing or invalid"));
        }
        UseStrides=Requested && Strides;
    }
    bool IsStrideClip(int32 Id) { return Id>=Walk && Id<=Sprint; }
    // Halfway between the paces of the walk and the run, and of the run and the sprint.
    constexpr double RunFrom=185., SprintFrom=450.;

    // The header shared by the two banks below: magic, version 1, the Gesture 11 track names in order.
    bool ReadBank(FMemoryReader& Reader,const FLibrary& Base,uint32 Magic,int32 Total)
    {
        uint32 Found=0,Version=0,Bones=0,Num=0;
        float Hz=0;
        Reader << Found << Version << Bones << Num << Hz;
        if (Found!=Magic || Version!=1 || Bones!=uint32(Base.Names.Num()) || Num!=uint32(Total) || Hz!=60) return false;
        for (uint32 I=0;I<Bones;++I)
        {
            uint16 Length=0;
            Reader << Length;
            ANSICHAR Name[128]={};
            if (!Length || Length>=sizeof(Name)) return false;
            Reader.Serialize(Name,Length);
            if (Reader.IsError() || FName(ANSI_TO_TCHAR(Name))!=Base.Names[I]) return false;
        }
        return true;
    }

    // The run at its full pace (approved 2026-12-30): longer steps than the run of Stride.bin, which stays for the slower
    // paces and takes over below them. Tools/Atelier/BakeWideRun.mjs writes it and describes the file. A variant from First
    // on is one of these sets, in the order of the ones of Stride.bin. First is a multiple of the hands, so they read alike.
    struct FWideBank
    {
        enum : int32 { Total=FStrideBank::Bodies*FStrideBank::Hands, First=60, Last=First+Total };
        static_assert(First%FStrideBank::Hands==0);
        FClip Clips[Total];
        float Speed[Total]={};

        static bool Is(int32 Variant) { return Variant>=First && Variant<Last; }

        bool Load(const FLibrary& Base)
        {
            TArray<uint8> Bytes;
            if (!Base.Valid || !FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/RunWide.bin")))) return false;
            FMemoryReader Reader(Bytes);
            if (!ReadBank(Reader,Base,0x45444957,Total)) return false;
            for (int32 I=0;I<Total;++I)
            {
                int32 Body=-1,Held=-1;
                Reader << Body << Held << Speed[I];
                if (Body!=I/FStrideBank::Hands || Held!=I%FStrideBank::Hands || !(Speed[I]>0 && Speed[I]<2000) ||
                    !ReadClip(Reader,Clips[I],Base.Width,Base.Names.Num())) return false;
            }
            return !Reader.IsError() && Reader.AtEnd();
        }
    };
    const FWideBank* Wides=nullptr;
    bool UseWide=false;
    void UpdateWide()
    {
#if UE_BUILD_SHIPPING
        constexpr bool Requested=true;
#else
        static TAutoConsoleVariable<int32> Enable(TEXT("Pryors.WideRun"),1,
            TEXT("Run and steps at full pace: 1 RunWide.bin and StepWide.bin (approved), 0 the slower clips played faster, for comparison."));
        const bool Requested=Enable.GetValueOnGameThread()!=0;
#endif
        static bool bTried=false;
        if (!bTried)
        {
            bTried=true;
            static FWideBank Bank;
            if (Bank.Load(Library())) Wides=&Bank;
            UE_LOG(LogTemp,Display,TEXT("Wide run: %s"),Wides ? TEXT("loaded 6 clips") : TEXT("missing or invalid"));
        }
        UseWide=Requested && Wides && UseStrides;
    }

    // Separate bank so the retired gallery slots and old recordings stay unchanged.
    struct FSwimBank
    {
        FClip Clips[4];
        bool Valid=false;

        FSwimBank()
        {
            Valid=Load();
            if (!Valid) UE_LOG(LogTemp,Error,TEXT("Swim: invalid or missing motion bank"));
        }

        bool Load()
        {
            const auto& Base=Library();
            TArray<uint8> Bytes;
            if (!Base.Valid || !FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Swim.bin")))) return false;
            FMemoryReader Reader(Bytes);
            if (!ReadBank(Reader,Base,0x4D495753,4)) return false;
            for (int32 I=0;I<4;++I)
            {
                int32 Body=-1,Action=-1;
                Reader << Body << Action;
                if (Body!=I/2 || Action!=I%2 || !ReadClip(Reader,Clips[I],Base.Width,Base.Names.Num())) return false;
                if (Clips[I].Frames!=1+FMath::RoundToInt(Clips[I].Duration*60.f)) return false;
            }
            return Reader.AtEnd();
        }
    };

    // The two back diagonals only exist in Step.bin.
    enum : int32 { BackLeft=GroundCount, BackRight };

    // Steps of a body that faces its aim (approved 2026-12-28): eight ways, slow and fast, with a grenade, a long gun
    // and a pistol, for each body. Tools/Atelier/BakeSteps.mjs writes them and describes the file.
    // A variant from First on is one of these sets. From Wide on they are the fast ones at the full pace of the run
    // (approved 2026-12-30), whose hips and legs reach further: StepWide.bin, by Tools/Atelier/BakeWideSteps.mjs.
    struct FStepBank
    {
        enum : int32 { Bodies=2, Hands=3, Paces=2, Ways=8, Total=Bodies*Hands*Paces*Ways, First=100, Wide=First+Bodies*Hands*Paces,
            Last=Wide+Bodies*Hands, WideTotal=Bodies*Hands*Ways, All=Total+WideTotal };
        FClip Clips[All];
        float Speed[All]={};

        static bool Is(int32 Variant) { return Variant>=First && Variant<Last; }
        static bool Fast(int32 Variant) { return Is(Variant) && (Variant>=Wide || (Variant-First)%Paces==1); }
        static int32 Set(int32 Body,int32 Held,bool bFast) { return First+(Body*Hands+Held)*Paces+(bFast ? 1 : 0); }
        static int32 WideSet(int32 Body,int32 Held) { return Wide+Body*Hands+Held; }
        static int32 Way(int32 Id)
        {
            switch (Id)
            {
            case Walk: case Run: return 0;
            case Back: case RunBack: return 1;
            case Left: return 2;
            case Right: return 3;
            case DiagonalLeft: return 4;
            case DiagonalRight: return 5;
            case BackLeft: return 6;
            case BackRight: return 7;
            default: return INDEX_NONE;
            }
        }
        // X forward, Y right.
        static FVector2D Direction(int32 Id)
        {
            constexpr double H=UE_INV_SQRT_2;
            static const FVector2D Table[Ways]={{1,0},{-1,0},{0,-1},{0,1},{H,-H},{H,H},{-H,-H},{-H,H}};
            const int32 W=Way(Id);
            return W==INDEX_NONE ? FVector2D(1,0) : Table[W];
        }
        static int32 Slot(int32 Id,int32 Variant) { return (Variant-First)*Ways+Way(Id); }

        bool Load(const FLibrary& Base)
        {
            TArray<uint8> Bytes;
            if (!Base.Valid || !FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Step.bin")))) return false;
            FMemoryReader Reader(Bytes);
            if (!ReadBank(Reader,Base,0x50455453,Total)) return false;
            for (int32 I=0;I<Total;++I)
            {
                int32 Body=-1,Held=-1,Pace=-1,To=-1;
                Reader << Body << Held << Pace << To << Speed[I];
                if (((Body*Hands+Held)*Paces+Pace)*Ways+To!=I || To<0 || To>=Ways || Pace<0 || Pace>=Paces || Held<0 || Held>=Hands ||
                    !(Speed[I]>0 && Speed[I]<2000) || !ReadClip(Reader,Clips[I],Base.Width,Base.Names.Num())) return false;
            }
            return !Reader.IsError() && Reader.AtEnd();
        }

        bool LoadWide(const FLibrary& Base)
        {
            TArray<uint8> Bytes;
            if (!Base.Valid || !FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/StepWide.bin")))) return false;
            FMemoryReader Reader(Bytes);
            if (!ReadBank(Reader,Base,0x57505453,WideTotal)) return false;
            for (int32 I=0;I<WideTotal;++I)
            {
                int32 Body=-1,Held=-1,To=-1;
                float& Source=Speed[Total+I];
                Reader << Body << Held << To << Source;
                if (Body!=I/(Hands*Ways) || Held!=I/Ways%Hands || To!=I%Ways || !(Source>0 && Source<2000) ||
                    !ReadClip(Reader,Clips[Total+I],Base.Width,Base.Names.Num())) return false;
            }
            return !Reader.IsError() && Reader.AtEnd();
        }
    };

    // Jumps (approved 2026-12-28): one take from the lift-off to the landing for each body, hands and pace it left the
    // ground at. A variant from First on is one of them. The fall from a height keeps the clips of JumpGASP.bin.
    struct FLeapBank
    {
        enum : int32 { Bodies=2, Hands=3, Paces=4, Total=Bodies*Hands*Paces, First=200, Last=First+Total };
        struct FLeap
        {
            FClip Clip;
            // Whether the free hand stays on the handguard, the second it touches down, the one a stride takes over
            // from, and the phase at which the walk, the run and the sprint do.
            bool bSupport=false;
            float Touch=0.f, Commit=0.f, Phase[3]={};
        } Leaps[Total];

        static bool Is(int32 Variant) { return Variant>=First && Variant<Last; }
        static int32 Set(int32 Body,int32 Held,int32 Pace) { return First+(Body*Hands+Held)*Paces+Pace; }
        const FLeap& Of(int32 Variant) const { return Leaps[Variant-First]; }

        bool Load(const FLibrary& Base)
        {
            TArray<uint8> Bytes;
            if (!Base.Valid || !FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Pryors/Motion/Leap.bin")))) return false;
            FMemoryReader Reader(Bytes);
            if (!ReadBank(Reader,Base,0x5041454C,Total)) return false;
            for (int32 I=0;I<Total;++I)
            {
                int32 Body=-1,Held=-1,Pace=-1,Support=0;
                auto& L=Leaps[I];
                Reader << Body << Held << Pace << Support << L.Touch << L.Commit << L.Phase[0] << L.Phase[1] << L.Phase[2];
                if (Body!=I/(Hands*Paces) || Held!=I/Paces%Hands || Pace!=I%Paces || !ReadClip(Reader,L.Clip,Base.Width,Base.Names.Num())) return false;
                L.bSupport=Support!=0;
                if (!(L.Touch>0.f && L.Touch<L.Commit && L.Commit<L.Clip.Duration)) return false;
                for (float P:L.Phase) if (!(P>=0.f && P<=1.f)) return false;
            }
            return !Reader.IsError() && Reader.AtEnd();
        }
    };
    const FStepBank* Steps=nullptr;
    const FLeapBank* Leaps=nullptr;
    // Seconds after a standing jump touches down until its arms leave for the stand, and how long they take.
    constexpr double LeapStay=.55, LeapRest=.3;
    bool UseSteps=false, UseWideSteps=false, UseLeaps=false;
    void UpdateSteps()
    {
#if UE_BUILD_SHIPPING
        constexpr bool Requested=true;
#else
        static TAutoConsoleVariable<int32> Enable(TEXT("Pryors.Steps"),1,
            TEXT("Aimed and grenade steps, and jumps: 1 Step.bin and Leap.bin (approved), 0 the clips before them for comparison."));
        const bool Requested=Enable.GetValueOnGameThread()!=0;
#endif
        static bool bTried=false, bWide=false;
        if (!bTried)
        {
            bTried=true;
            static FStepBank StepBank;
            static FLeapBank LeapBank;
            if (StepBank.Load(Library())) Steps=&StepBank;
            bWide=Steps && StepBank.LoadWide(Library());
            if (LeapBank.Load(Library())) Leaps=&LeapBank;
            UE_LOG(LogTemp,Display,TEXT("Steps: %s. Wide steps: %s. Leaps: %s"),Steps ? TEXT("loaded 96 clips") : TEXT("missing or invalid"),
                bWide ? TEXT("loaded 48 clips") : TEXT("missing or invalid"),
                Leaps ? TEXT("loaded 24 clips") : TEXT("missing or invalid"));
        }
        // They hand over to the strides, so they need them.
        UseSteps=Requested && Steps && UseStrides;
        UseWideSteps=UseSteps && bWide && UseWide;
        UseLeaps=Requested && Leaps && UseStrides;
    }

    std::atomic<const FGroundOverlay*> LiveGround{nullptr};
    // Locomocao A/B state for this frame, shared by every body: the toggle is global.
    bool GGround=false;

#if !UE_BUILD_SHIPPING
    TAutoConsoleVariable<int32> CVarRepair(TEXT("Pryors.RepairGASP"),1,
        TEXT("Repair: GASP stance with two tool contacts. 0 keeps the original Clay Graph gesture."));
    TAutoConsoleVariable<int32> CVarLocomotion(TEXT("Pryors.Locomotion"),0,
        TEXT("Ground loops: 1 LocomotionGASP.bin (Game Animation Sample, under review), 0 the approved Gesture 11. Toggling to 1 reloads a changed file."));
#endif

    // Called once per update on the game thread. Development only until the player approves it.
    bool GroundAlternate(bool bNeedsBank)
    {
        static bool bWas=false;
#if UE_BUILD_SHIPPING
        constexpr bool bOn=false;
#else
        static bool bParsed=false;
        if (!bParsed)
        {
            bParsed=true;
            if (FParse::Param(FCommandLine::Get(),TEXT("LocomotionGASP"))) CVarLocomotion->Set(1,ECVF_SetByCommandline);
        }
        const bool bOn=CVarLocomotion.GetValueOnGameThread()==1;
#endif
        const bool bLoad=bOn || bNeedsBank;
        if (bLoad && !bWas)
        {
            const FGroundOverlay* Current=LiveGround.load();
            if (!Current || IFileManager::Get().GetTimeStamp(*FGroundOverlay::Path())!=Current->Stamp)
            {
                static TArray<TUniquePtr<FGroundOverlay>> Kept;
                TUniquePtr<FGroundOverlay> Fresh=MakeUnique<FGroundOverlay>();
                if (Fresh->Load(Library()))
                {
                    LiveGround.store(Fresh.Get());
                    Kept.Add(MoveTemp(Fresh));
                    UE_LOG(LogTemp,Display,TEXT("Locomotion A/B: loaded %s"),*FGroundOverlay::Path());
                }
                else UE_LOG(LogTemp,Warning,TEXT("Locomotion A/B: %s missing or invalid, keeping Gesture 11"),*FGroundOverlay::Path());
            }
        }
        bWas=bLoad;
        return bOn && LiveGround.load()!=nullptr;
    }

    const FClip& ClipOf(int32 Id,bool bAlt,bool bGround=false,int32 Variant=INDEX_NONE)
    {
        if (Steps && FStepBank::Is(Variant) && FStepBank::Way(Id)!=INDEX_NONE) return Steps->Clips[FStepBank::Slot(Id,Variant)];
        if (Leaps && FLeapBank::Is(Variant)) return Leaps->Of(Variant).Clip;
        if (FWideBank::Is(Variant))
        {
            Variant-=FWideBank::First;
            if (Wides && Id==Run) return Wides->Clips[Variant];
        }
        if (Strides && Variant!=INDEX_NONE && Variant<FStepBank::First && IsStrideClip(Id)) return Strides->Clips[FStrideBank::Slot(Id,Variant)];
        // Only the arms ask for the idle of a set.
        if (Strides && Id==Idle && Variant>=0 && Variant<FStepBank::First && Variant%FStrideBank::Hands) return Strides->Clips[FStrideBank::Stand(Variant)];
        // A departing diagonal still needs its samples when switching back during a stride.
        if (LowBank && IsLowClip(Id) && (UseLow || Id>=LowBack)) return LowBank->Clips[Id];
        const FGroundOverlay* Ground=bGround ? LiveGround.load() : nullptr;
        if (Ground && Ground->Has[Id]) return Ground->Clips[Id];
        if (IsRunClip(Id)) return RunBank->Clips[Id];
        const FOverlay* Overlay=bAlt ? LiveOverlay.load() : nullptr;
        return Overlay && Overlay->Has[Id] ? Overlay->Clips[Id] : Library().Clips[Id];
    }

    // Source speed of a ground loop, 0 when the clip keeps the fixed Gesture 11 cadence.
    // Gesture 11 plants its feet at 507 cm/s in Run and 593 in Sprint. Run follows the capsule from there.
    // Sprint keeps its approved cadence at the 640 pace, 8% above the plant, and follows changes from it.
    double SpeedOf(int32 Id,bool bGround,int32 Variant=INDEX_NONE)
    {
        if (Steps && FStepBank::Is(Variant) && FStepBank::Way(Id)!=INDEX_NONE) return Steps->Speed[FStepBank::Slot(Id,Variant)];
        if (FWideBank::Is(Variant))
        {
            Variant-=FWideBank::First;
            if (Wides && Id==Run) return Wides->Speed[Variant];
        }
        if (Strides && Variant!=INDEX_NONE && Variant<FStepBank::First && IsStrideClip(Id)) return Strides->Speed[FStrideBank::Slot(Id,Variant)];
        if (LowBank && IsLowClip(Id) && (UseLow || Id>=LowBack)) return LowBank->Speed[Id];
        const FGroundOverlay* Ground=bGround ? LiveGround.load() : nullptr;
        if (Ground && Ground->Has[Id]) return Ground->Speed[Id];
        if (IsRunClip(Id)) return RunBank->Speed[Id];
        return Id==Run ? 507. : Id==Sprint ? 640. : 0.;
    }

    const FAirTiming& TimingOf(bool bAlt)
    {
        static const FAirTiming Approved;
        const FOverlay* Overlay=bAlt ? LiveOverlay.load() : nullptr;
        return Overlay ? Overlay->Air : Approved;
    }

    int32 Ground(const FVector& V,bool Low,double YawRate,bool bSteps=false)
    {
        const double Speed=V.Size2D();
        if (Speed<8.)
        {
            if (Low) return Crouch;
            if (FMath::Abs(YawRate)>35.) return YawRate<0 ? TurnLeft : TurnRight;
            return Idle;
        }
        const bool bLeft=V.Y<0;
        if (Low && UseLow)
        {
            // Eight equal sectors, after the stance and mirror transforms.
            if (FMath::Abs(V.Y)<.3826834324*Speed) return V.X<0 ? LowBack : LowWalk;
            if (FMath::Abs(V.X)<.3826834324*Speed) return bLeft ? LowLeft : LowRight;
            if (V.X<0) return bLeft ? LowBL : LowBR;
            return bLeft ? LowFL : LowFR;
        }
        if (Low) return FMath::Abs(V.Y)>FMath::Abs(V.X) ? (bLeft ? LowLeft : LowRight) : LowWalk;
        if (bSteps)
        {
            // Eight equal sectors as well. The pace is in the variant, except forwards.
            if (FMath::Abs(V.X)<.3826834324*Speed) return bLeft ? Left : Right;
            if (FMath::Abs(V.Y)>=.3826834324*Speed) return V.X<0 ? (bLeft ? BackLeft : BackRight) : bLeft ? DiagonalLeft : DiagonalRight;
            if (V.X<0) return Back;
            return Speed>SprintFrom ? Sprint : Speed>RunFrom ? Run : Walk;
        }
        if (FMath::Abs(V.Y)>.9*Speed) return bLeft ? Left : Right;
        if (V.X<0) return Speed>RunFrom ? RunBack : Back;
        if (FMath::Abs(V.Y)>.38*Speed) return bLeft ? DiagonalLeft : DiagonalRight;
        return Speed>SprintFrom ? Sprint : Speed>RunFrom ? Run : Walk;
    }

    bool IsGait(int32 Id)
    {
        return (Id>=Walk && Id<=Right) || (Id!=Crouch && IsLowClip(Id)) || Id==DiagonalLeft || Id==DiagonalRight || Id==RunBack ||
            Id==BackLeft || Id==BackRight;
    }
}

#if !UE_BUILD_SHIPPING
#include "PryorsCarryLayers.h"
#endif

bool PryorsConsume::RepairGASP()
{
#if UE_BUILD_SHIPPING
    return true;
#else
    static const bool Forced=FParse::Param(FCommandLine::Get(),TEXT("RepairGASP"));
    return Forced || Gesture11::CVarRepair.GetValueOnAnyThread()==1;
#endif
}

FVector PryorsConsume::RepairShift(float Phase)
{
    using namespace Gesture11;
    const auto* Tracks=LiveGround.load();
    if (!Tracks || !Tracks->Has[Idle] || !Tracks->Has[Crouch]) return FVector::ZeroVector;
    // Sample matching instants of the two Neutral takes. Only a shallow part of
    // the crouch fits above the bumper. The feet are solved back to their supports.
    const auto Hips=[Phase](const FClip& Clip)
    {
        const double At=Phase*Clip.Duration;
        const int32 Width=Library().Width;
        const float* A=Clip.Data.GetData()+Width*FMath::Clamp(FMath::FloorToInt(At*60.),0,Clip.Frames-2);
        const float* B=A+Width;
        const double T=FMath::Clamp((At-A[0])/FMath::Max(1.e-8,double(B[0]-A[0])),0.,1.);
        return FMath::Lerp(FVector(A[1],A[2],A[3]),FVector(B[1],B[2],B[3]),T);
    };
    const double S=Phase*6.;
    const double Load=FMath::SmoothStep(.1,.95,S)*(1.-FMath::SmoothStep(5.25,5.92,S));
    const double Change=FMath::SmoothStep(3.05,3.55,S);
    const FVector Delta=Hips(Tracks->Clips[Crouch])-Hips(Tracks->Clips[Idle]);
    return Load*FVector(Delta.X-2.*Change,.28*Delta.Y,(.085+.025*Change)*Delta.Z);
}

bool FPryorsMotionPlayer::CrouchStudy() const
{
    return Gesture11::UseLow && !bStudy;
}

double FPryorsMotionPlayer::Stride() const
{
    return Gesture11::IsGait(Current) ? Time/Gesture11::ClipOf(Current,bAlt,bGroundClip,Variant).Duration : -1.;
}

int32 FPryorsMotionPlayer::ArmPace() const
{
    using namespace Gesture11;
    // Empty hands have no hold to keep through a jump.
    if (FLeapBank::Is(Variant)) return (Variant-FLeapBank::First)/FLeapBank::Paces%FLeapBank::Hands ? (Variant-FLeapBank::First)%FLeapBank::Paces : 0;
    return Current==Sprint ? 3 : Current==Run || Current==RunBack ? 2 : 0;
}

bool FPryorsMotionPlayer::GroundedForPose(const APryorsCharacter& Actor)
{
    const auto* Movement=Actor.GetCharacterMovement();
    if (!Movement->IsFalling() || Actor.GetLocalRole()!=ROLE_SimulatedProxy)
        return Movement->IsMovingOnGround();

    // Proxy extrapolation can miss the floor between packets. A false takeoff
    // also triggers a landing blend on the next correction, breaking the stride.
    TEnumAsByte<EMovementMode> Mode,GroundMode;
    uint8 CustomMode;
    Movement->UnpackNetworkMovementMode(Actor.GetReplicatedMovementMode(),Mode,CustomMode,GroundMode);
    return Mode==MOVE_Walking || Mode==MOVE_NavWalking;
}

void FPryorsMotionPlayer::Update(const APryorsCharacter& Actor,float Dt,const FStance& Stance)
{
    using namespace Gesture11;
    const auto& Data=Library();
    if (!Data.Valid || !Actor.OnFootNow()) { *this=FPryorsMotionPlayer(); return; }
    const bool InWater=Actor.Swimming() && !Actor.Downed();
    if (InWater || SwimWeight>0.)
    {
        // The visible hand must reach the holster first. On exit the empty hand
        // blends back during the approach to the belt, before the weapon appears.
        const bool Ready=InWater && Stance.BeltClear;
        const bool Entering=SwimWeight<=0.;
        SwimWeight=FMath::Clamp(SwimWeight+(Ready ? Dt : -Dt)/.14,0.,1.);
        SwimBody=Stance.Body;
        SwimClock=Actor.Clock();
        const FVector Velocity=Actor.GetVelocity();
        const double Speed=Velocity.Size2D();
        const double Goal=FMath::SmoothStep(8.,100.,Speed);
        SwimForward=FMath::FInterpConstantTo(SwimForward,Goal,double(Dt),3.5);
        const double Yaw=Speed>12. ? Velocity.Rotation().Yaw : Actor.GetActorRotation().Yaw;
        const double Turn=FMath::Clamp(FRotator::NormalizeAxis(Yaw-SwimYaw),-420.*Dt,420.*Dt);
        SwimYaw=Entering ? Yaw : FRotator::NormalizeAxis(SwimYaw+Turn);
        if (!InWater && SwimWeight<=0.) SwimForward=0.;
    }
#if !UE_BUILD_SHIPPING
    PryorsCarryLayers::Update(Actor,Dt);
#endif
    bAlt=Alternate();
    UpdateLow();
    UpdateRun();
    UpdateStrides();
    UpdateWide();
    UpdateSteps();
    const double ReleaseAge=Actor.ThrowPoseAge();
    const bool bGrenade=Actor.Utility!=0 || (ReleaseAge>=0. && ReleaseAge<.6);
    GGround=GroundAlternate(PryorsConsume::RepairGASP() || bGrenade);
    // Keep the approved forward run, sprint, crouch and air clips. Only the
    // short fixed-rate steps need the directional mocap while carrying a grenade.
    const auto GroundFor=[bGrenade](int32 Id)
    {
        return GGround || (bGrenade && !UseSteps && (Id==Walk || Id==Back || Id==RunBack ||
            Id==Left || Id==Right || Id==DiagonalLeft || Id==DiagonalRight));
    };
    const FAirTiming& Cut=TimingOf(bAlt);
    // Facing the aim with a weapon or a grenade, every way has its own step.
    const bool bSteps=UseSteps && !GGround && Stance.Strafing && !Actor.bIsCrouched && (bGrenade || Stance.Hands>0);
    const double Pace=Actor.GetVelocity().Size2D();
    // The margin keeps a speed around the limit from swapping the two paces over and over.
    bFastSteps=Pace>(bFastSteps ? RunFrom-15. : RunFrom);
    bWideRun=UseWide && Pace>(bWideRun ? PryorsLocomotion::WideRun-15. : PryorsLocomotion::WideRun);
    bool bKeep=false;
    // A grenade throws from the empty-handed run and sprint.
    const auto VariantFor=[&](int32 Id)
    {
        if (Leap!=INDEX_NONE && (Id==Jump || Id==RunningJump)) return FLeapBank::Set(Stance.Body,bGrenade ? 0 : Stance.Hands,Leap);
        // While a change of gait waits to be sure, the one it leaves goes on as it was.
        if (bKeep && Id==Current && UseSteps) return Variant;
        if (FStepBank::Way(Id)!=INDEX_NONE && (bSteps || Id==BackLeft || Id==BackRight))
        {
            const int32 Carried=bGrenade ? 0 : FMath::Max(1,Stance.Hands);
            const bool bFast=Id==Run || (Id!=Walk && bFastSteps);
            return bFast && bWideRun && UseWideSteps ? FStepBank::WideSet(Stance.Body,Carried) : FStepBank::Set(Stance.Body,Carried,bFast);
        }
        return UseStrides && IsStrideClip(Id) && !GroundFor(Id) ? Stance.Body*FStrideBank::Hands+(bGrenade ? 0 : Stance.Hands)+
            (Id==Run && bWideRun ? FWideBank::First : 0) : INDEX_NONE;
    };
    auto ClipAt=[this,&GroundFor,&VariantFor](int32 Id)->const FClip& {
        return ClipOf(Id,bAlt,GroundFor(Id),VariantFor(Id));
    };
#if !UE_BUILD_SHIPPING
    // Reproduce any gallery action on the actual avatar without a gameplay trigger.
    static int32 Study=[](){ int32 Id=-1; FParse::Value(FCommandLine::Get(),TEXT("Gesture11Clip="),Id); return Id; }();
    if (IsClip(Study) && Actor.IsLocallyControlled() && Actor.GetNetMode()==NM_Standalone)
    {
        bGroundClip=GGround;
        Variant=VariantFor(Study);
        Current=Study;
        Time=FMath::Fmod(Time+Dt,double(ClipAt(Study).Duration));
        Blend=.16;
        bStudy=true;
        return;
    }
#endif
    const auto* Movement=Actor.GetCharacterMovement();
    const FVector Velocity=Actor.GetVelocity();
    const double Yaw=Stance.Facing;
    const double Rate=Current==INDEX_NONE ? 0. : FRotator::NormalizeAxis(Yaw-LastYaw)/FMath::Max(.001f,Dt);
    LastYaw=Yaw;
    FVector V=FRotator(0,Yaw,0).UnrotateVector(Velocity);
    // While the body turns to its path the feet run forwards. Reading the sideways drift of
    // the turn as a strafe used to cross seven clips in one reversal.
    if (!Stance.Strafing) V=FVector(Velocity.Size2D(),0,0);
    if (Stance.Mirrored) V.Y=-V.Y;
    int32 Next=Ground(V,Actor.bIsCrouched,Stance.Mirrored ? -Rate : Rate,bSteps);
    // A reversal crosses zero speed and every sector in between. Change gait only once it lasts,
    // but leave a standstill and change height at once.
    Held=Next==Wanted ? Held+Dt : 0.;
    Wanted=Next;
    const bool bLow=IsLowClip(Current);
    if (IsGait(Current) && bLow==Actor.bIsCrouched && Held<.1)
    {
        bKeep=Next!=Current;
        Next=Current;
    }
    BackwardLow=UseLow ? 0. : FMath::FInterpConstantTo(BackwardLow,Next==LowWalk && V.X<0 ? 1. : 0.,double(Dt),6.25);
    double Start=0;
    bool Continuous=false, bRestart=false;
    bool Air=Movement->IsFalling() && !GroundedForPose(Actor);
    // A kerb or a stair is over in a few frames. The stride goes on until the drop is long enough to read as one.
    AirTime=Air ? AirTime+Dt : 0.;
    if (Air && UseLeaps && !bFalling && Velocity.Z<=0. && AirTime<.12) Air=false;
    // A mocap loop plays at the capsule's pace, so the planted foot does not skate. Within a band:
    // past it the stride would read as a different gait.
    const auto Tempo=[&](int32 Id,bool UseBank,int32 Set)
    {
        const double Source=IsGait(Id) ? SpeedOf(Id,UseBank,Set) : 0.;
        if (Source<=0.) return 1.;
        // A step only covers its own way: braking slows it, and the opposite one retraces it until the new step wins.
        if (FStepBank::Is(Set))
        {
            const FVector2D To=FStepBank::Direction(Id);
            const double Along=(V.X*To.X+V.Y*To.Y)/FMath::Max(1.,V.Size2D());
            return FMath::Clamp(V.Size2D()/Source,.4,1.8)*(bSteps ? FMath::Clamp(Along/.92,-1.,1.) : 1.);
        }
        // During the direction filter and cross-fade the outgoing foot still
        // belongs to its original lateral axis. Brake to zero and retrace the
        // loaded step as the capsule reverses, even before the new loop wins.
        if (bGrenade && UseBank && (Id==Left || Id==Right))
            return FMath::Clamp((Id==Left ? -V.Y : V.Y)/Source,-2.1,2.1);
        const double Ratio=Velocity.Size2D()/Source;
        // Reloading crouched is slower than the band of the upright strides.
        return IsLowClip(Id) || (bGrenade && UseBank) ? FMath::Clamp(Ratio,.4,2.1) : FMath::Clamp(Ratio,.75,1.8);
    };
    const double Cadence=Tempo(Current,bGroundClip,Variant);
    const auto Advance=[&](int32 Id,bool Bank,double At,double RateScale,int32 Set)
    {
        const double Result=At+Dt*RateScale;
        if (Result>=0. || RateScale>=0.) return Result;
        const double Period=ClipOf(Id,bAlt,Bank,Set).Duration;
        return FMath::Fmod(Result,Period)+Period;
    };
    const double Age=Advance(Current,bGroundClip,Time,Cadence,Variant);
    if (Movement->IsFlying()) Next=Glide;
    else if (Air)
    {
        if (!bFalling)
        {
            bRunningJump=Velocity.Z>0 && Velocity.Size2D()>RunFrom;
            bDropped=false;
            // The running takes push forwards. Sideways, backwards and off an edge the standing one keeps the legs under.
            Leap=!UseLeaps || GGround ? INDEX_NONE : Velocity.Z<=0. || Pace<60. || V.X<.7*Pace ? 0 :
                Pace>SprintFrom ? 3 : Pace>RunFrom ? 2 : 1;
            if (Leap!=INDEX_NONE) bRunningJump=Leap>=2;
        }
        // Falling past jump speed (a roof, a ledge) holds the fall loop where the library has one,
        // and that drop lands on the landing clip instead of the running jump's own touchdown.
        bDropped|=Cut.bFallLoops && Velocity.Z<-1.05*Movement->JumpZVelocity;
        if (bDropped) Leap=INDEX_NONE;
        if (Leap!=INDEX_NONE) Next=bRunningJump ? RunningJump : Jump;
        else if (bRunningJump && !bDropped)
        {
            Next=RunningJump;
            Start=Cut.RunTakeoff;
        }
        // A library with its own descent keeps the jump down to the floor; only a drop loops the fall.
        else if (Velocity.Z>0. || (Cut.bFallLoops && !bDropped)) { Next=Jump; Start=Cut.JumpTakeoff; }
        else { Next=Fall; Continuous=!Cut.bFallLoops && Current==Jump; }
    }
    // Landing crouched goes straight to the low pose.
    else if (bFalling && Leap!=INDEX_NONE && Actor.bIsCrouched) {}
    else if (bFalling && Leap!=INDEX_NONE)
    {
        // Stopped in the air, it lands on both feet instead of striding on the spot.
        if (Leap>0 && Pace<60.) { Leap=0; bRunningJump=false; }
        Next=bRunningJump ? RunningJump : Jump;
        // On higher ground the landing comes before its moment in the clip. It fades there instead of cutting.
        const double Touch=Leaps->Of(VariantFor(Next)).Touch;
        Continuous=Next==Current && VariantFor(Next)==Variant && Touch-Age<.05;
        Start=Continuous ? Age : Touch;
    }
    // Standing, the landing plays to its end and any stride takes it early. Out of a stride it hands over at its own moment.
    else if (Leap!=INDEX_NONE && (Current==Jump || Current==RunningJump) && FLeapBank::Is(Variant) && !Actor.bIsCrouched &&
        Age<(Leap==0 && Next==Idle ? Leaps->Of(Variant).Clip.Duration : Leaps->Of(Variant).Commit))
    {
        // Every jump touches down at the same second, so the standing landing takes over at the same moment.
        if (Leap>0 && Pace<60.) { Leap=0; bRunningJump=false; }
        Next=bRunningJump ? RunningJump : Jump;
    }
    else if (bFalling)
    {
        Next=bRunningJump && !bDropped ? RunningJump : Land;
        Start=Next==RunningJump ? Cut.RunLand : 0.;
        // Gesture 11's segments continue each other. Separate takes cross-fade, unless the same clip goes on.
        Continuous=!Cut.bFallLoops || Next==Current;
    }
    else if (Current==RunningJump && !FLeapBank::Is(Variant) && Age<Cut.RunEnd && (Age<Cut.RunCommit || (Next==Run && !UseStrides))) Next=RunningJump;
    else if (Current==Land && Age<Cut.LandEnd && (Age<Cut.LandCommit || Next==Idle)) Next=Land;
    // Gesture 11's start and stop belong to its own walk; the mocap loops cross-fade straight to and from the idle.
    else if (!GGround && !bGrenade && !UseStrides && Next==Walk && (Current==Idle || (Current==StartStop && Age<.86))) Next=StartStop;
    else if (!GGround && !bGrenade && !UseStrides && Next==Idle && Current==Walk) { Next=StartStop; Start=2.98; }
    else if (!GGround && !bGrenade && !UseStrides && Next==Idle && Current==StartStop && Time>=2.98 && Age<3.84) Next=StartStop;

    if (Current!=Next || Variant!=VariantFor(Next) || bGroundClip!=GroundFor(Next) || (bFalling && !Air) || (!bFalling && Air))
    {
        const bool bLeap=FLeapBank::Is(Variant), bLeaping=FLeapBank::Is(VariantFor(Next));
        // The same moment of the jump when only the hands change. The air sets its own time below.
        if (bLeap && bLeaping && !(bFalling && !Air)) Start=Age;
        // Carry the normalized stride across gaits, as the approved gallery does.
        else if (IsGait(Current) && IsGait(Next)) Start=Stride()*ClipAt(Next).Duration;
        // A jump hands over at the phase whose legs are closest to its landing, for a stride or a step of that pace.
        else if (bLeap && !bLeaping && IsGait(Next) && !IsLowClip(Next))
            Start=Leaps->Of(Variant).Phase[Next==Sprint ? 2 : Next==Run || (Next!=Walk && bFastSteps) ? 1 : 0]*ClipAt(Next).Duration;
        // The strides take the running landing at the commit, each at the phase whose legs are closest to it.
        else if (Current==RunningJump && bAlt && UseStrides && IsStrideClip(Next) && !GroundFor(Next))
            Start=(Next==Sprint ? .22 : Next==Run ? .34 : .55)*ClipAt(Next).Duration;
        // The running landing hands over on the same foot: a sprint takes it at the commit, a run at its end.
        else if (Current==RunningJump && bAlt && !GGround && IsRunClip(Next)) Start=(Next==Sprint ? .32 : .86)*ClipAt(Next).Duration;
        // A settled gait fades out still playing. Anything else (a fade already under way, a one-shot)
        // keeps the last pose, as before.
        // Opposite crouch loops cross behind different legs. Enter with both
        // feet apart so the blend never pulls one shin through the other.
        const bool LowSide=bGrenade && UseLow && (Next==LowLeft || Next==LowRight) && Next!=Current;
        if (LowSide) Start=(Next==LowLeft ? .82 : .39)*ClipAt(Next).Duration;
        // The two lateral takes start half a stride apart in foot spacing.
        // Match the loaded foot at the handoff, not the raw sample number.
        if (bGrenade && bGroundClip && ((Current==Left && Next==Right) || (Current==Right && Next==Left)))
        {
            const double Phase=Age/ClipOf(Current,bAlt,bGroundClip).Duration;
            Start=FMath::Frac(1.5-FMath::Frac(Phase))*ClipAt(Next).Duration;
        }
        const bool bLive=!LowSide && Blend>=.16 && !Local.IsEmpty() && ((IsGait(Current) && (IsGait(Next) || bLeaping)) ||
            (bLeap && !bLeaping && IsGait(Next)) || (bLeap && bLeaping && Variant!=VariantFor(Next)));
        bRestart=!Continuous;
        bLeavingGround=bGroundClip;
        bGroundClip=GroundFor(Next);
        LeavingVariant=Variant;
        Variant=VariantFor(Next);
        Leaving=bLive ? Current : INDEX_NONE;
        LeavingTime=Age;
        Previous=Local;
        Blend=Continuous || Local.IsEmpty() ? .16 : 0.;
        Current=Next;
        Time=Start;
    }
    else
    {
        Time=Age;
        if (Leaving!=INDEX_NONE) LeavingTime=Advance(Leaving,bLeavingGround,LeavingTime,FLeapBank::Is(LeavingVariant) ? 1. :
            bGrenade || FStepBank::Is(LeavingVariant) || FLeapBank::Is(Variant) || FWideBank::Is(Variant) || FWideBank::Is(LeavingVariant) ? Tempo(Leaving,bLeavingGround,LeavingVariant) : Cadence,LeavingVariant);
    }
    if (Leaving!=INDEX_NONE)
    {
        // A jump left near its end holds it: going round would show the lift-off again.
        const double End=ClipOf(Leaving,bAlt,bLeavingGround,LeavingVariant).Duration;
        LeavingTime=FLeapBank::Is(LeavingVariant) ? FMath::Min(LeavingTime,End) : FMath::Fmod(LeavingTime,End);
    }
    bFalling=Air;
    // The apex and touchdown must follow the actual vertical velocity, even on a ledge.
    if (Air && (Next==RunningJump || Next==Jump || Next==Fall))
    {
        const double Phase=FMath::Clamp(.5-.5*Velocity.Z/FMath::Max(1.,double(Movement->JumpZVelocity)),0.,1.);
        if (Leap!=INDEX_NONE) Time=Phase*Leaps->Of(Variant).Touch;
        else if (Next==RunningJump) Time=Cut.RunTakeoff+Phase*Cut.RunSpan;
        else if (Next==Jump) Time=Cut.JumpTakeoff+Phase*Cut.JumpSpan;
        // A looping fall just plays on.
        else if (!Cut.bFallLoops) Time=(Phase-.5)*Cut.FallSpan;
    }

    const double Duration=ClipAt(Next).Duration;
    const bool OneShot=Next==Jump || (Next==Fall && !Cut.bFallLoops) || Next==Land || Next==RunningJump;
    Time=OneShot ? FMath::Min(Time,Duration) : FMath::Fmod(Time,Duration);
    Blend=FMath::Min(.16,Blend+Dt);
    if (!Air && Current!=Jump && Current!=RunningJump) Leap=INDEX_NONE;

    // With a weapon both arms carry it as the stride does, and standing as the stand of that body does. Steps without an armed clip of their own borrow the
    // arms of the walk or the run at the same phase, and a jump keeps the ones it left the ground with.
    // Crouched, a long gun stays across the chest as it does standing, and a pistol follows the walk.
    const bool bLowGait=IsLowClip(Current) && Current!=Crouch;
    // Back from a throw, whose own pose brings the hand in, the arms already belong to the weapon.
    const bool bThrowing=Actor.Utility!=0 || (ReleaseAge>=0. && ReleaseAge<.2);
    const bool bStride=UseStrides && !bThrowing && Stance.Arms>0 && IsGait(Current) && (!bLowGait || Stance.Arms==2);
    const bool bStand=UseStrides && !bThrowing && Stance.Arms>0 && !bStride &&
        (Current==Idle || Current==TurnLeft || Current==TurnRight || Current==StartStop || IsLowClip(Current));
    // The crouched walk folds the chest over the thighs: the arms rise off them. Hush's pistol drops back from his knee.
    const double Rise=Stance.Arms==1 && bLowGait ? 36. : Stance.Arms==2 && Stance.Body==1 && Current==Crouch ? -20. : 0.;
    CarryRise=FMath::FInterpConstantTo(CarryRise,bStand || bStride ? Rise : 0.,double(Dt),36./.22);
    // A long gun crosses the chest between the sprint and any other hold, and settles as the body stops. Both take
    // longer than the legs, so the weapon never whips round.
    const auto Dashing=[](int32 Id,int32 Set) { return FLeapBank::Is(Set) ? (Set-FLeapBank::First)%FLeapBank::Paces==3 : Id==Sprint; };
    const auto Ease=[&](int32 Id,int32 Set)
    {
        // Changed again on the way, the weapon still has the rest of it to go.
        bCarryDash=Stance.Arms==1 && ((bCarryDash && CarryBlend<CarrySpan) || Dashing(Id,Set)!=Dashing(CarryClip,CarryVariant));
        CarryFrom=CarryPose;
        bCarryOffset=false;
        CarryBlend=0.;
        CarrySpan=bCarryDash ? .35 : Id==Idle || CarryClip==Idle ? .3 : .16;
    };
    // The jumps bring their own.
    const bool bLeapArms=FLeapBank::Is(Variant) && !bGrenade && Stance.Hands>0;
    const bool bAirborne=!bLeapArms && UseStrides && !bGrenade && Stance.Arms>0 && CarryClip!=INDEX_NONE &&
        (Current==Jump || Current==Fall || Current==RunningJump || Current==Land);
    if (bStride)
    {
        const int32 Id=IsStrideClip(Current) ? Current : Current==RunBack || FStepBank::Fast(Variant) ? Run : Walk;
        const int32 Set=Stance.Body*FStrideBank::Hands+Stance.Arms+(Current==Run && FWideBank::Is(Variant) ? FWideBank::First : 0);
        const bool bLive=Id==Current && Variant==Set && Blend<.16 && Leaving!=INDEX_NONE && IsStrideClip(Leaving) &&
            LeavingVariant!=INDEX_NONE && LeavingVariant<FStepBank::First && LeavingVariant%FStrideBank::Hands==Stance.Arms &&
            (Stance.Arms!=1 || Dashing(Leaving,LeavingVariant)==Dashing(Id,Set));
        if (CarryShare>0. && !bLive && (Id!=CarryClip || Set!=CarryVariant)) Ease(Id,Set);
        CarryClip=Id;
        CarryVariant=Set;
        CarryTime=Stride()*ClipOf(Id,bAlt,false,Set).Duration;
        bCarryLive=bLive;
    }
    else if (bLeapArms)
    {
        if (CarryShare>0. && (bRestart || Current!=CarryClip || Variant!=CarryVariant)) Ease(Current,Variant);
        CarryClip=Current;
        CarryVariant=Variant;
        CarryTime=Time;
        bCarryLive=false;
    }
    else if (bStand)
    {
        const int32 Set=Stance.Body*FStrideBank::Hands+Stance.Arms;
        if (CarryShare>0. && (CarryClip!=Idle || Set!=CarryVariant)) Ease(Idle,Set);
        CarryClip=Idle;
        CarryVariant=Set;
        CarryTime=0.;
        bCarryLive=false;
    }
    else if (CarryClip!=INDEX_NONE)
    {
        if (bCarryLive) { Ease(CarryClip,CarryVariant); bCarryLive=false; }
        // Falling past the jump, the arms wait for the ground before they land.
        const double End=Air && FLeapBank::Is(CarryVariant) ? double(Leaps->Of(CarryVariant).Touch) : double(ClipOf(CarryClip,bAlt,false,CarryVariant).Duration);
        CarryTime+=Dt*(bAirborne ? .35 : 1.);
        CarryTime=FLeapBank::Is(CarryVariant) ? FMath::Min(CarryTime,End) : FMath::Fmod(CarryTime,End);
    }
    CarryBlend=FMath::Min(CarrySpan,CarryBlend+Dt);
    CarryShare=FMath::FInterpConstantTo(CarryShare,bStride || bStand || bAirborne || bLeapArms ? 1. : 0.,double(Dt),1./.28);
    const bool bSupport=bLeapArms ? Leaps->Of(Variant).bSupport : (bStride || bStand || bAirborne) && Stance.Arms==1 && !Dashing(CarryClip,CarryVariant);
    // Out of the sprint the free hand comes round to the front with the blend before it reaches for the handguard, and
    // into it lets go at once. Taken any earlier it cuts straight across the body. The same goes for the jump of the sprint,
    // and falling past it the weapon stays upright and that hand free until it lands.
    const bool bReaching=bSupport && !(bCarryDash && CarryBlend<.45*CarrySpan);
    SupportShare=FMath::FInterpConstantTo(SupportShare,bReaching ? 1. : 0.,double(Dt),bCarryDash && !bSupport ? 1./.12 : 1./.2);
    // Out of sight there is nothing to ease: a draw on the run starts from the whole stride.
    // After a throw or a seat the hand returns straight to the hold. Rising from nothing, the weapon first went up beside
    // the head, on the pose under this one.
    const bool bBackAgain=bAside && (bStand || bStride) && !Actor.Ride && !bThrowing;
    if (bThrowing || Actor.Ride) bAside=true;
    else if (bStand || bStride || bAirborne || bLeapArms || Stance.Arms==0) bAside=false;
    if (!Stance.Shown || bBackAgain)
    {
        CarryShare=bStride || bStand || bAirborne || bLeapArms ? 1. : 0.;
        SupportShare=bSupport ? 1. : 0.;
        CarryBlend=CarrySpan;
        CarryRise=Rise;
    }
    // The sprint and the jump hold a long gun still, and between the two nothing changes. Standing, the arms are back in the
    // stand before the clip ends.
    const bool bLeapHold=CarryClip!=INDEX_NONE && (CarryClip==Sprint || FLeapBank::Is(CarryVariant)) && Stance.Arms==1 &&
        PryorsLeapHold::Find(Stance.Design,Stance.Body);
    const int32 HeldPace=!bLeapHold ? LeapPace : FLeapBank::Is(CarryVariant) ? (CarryVariant-FLeapBank::First)%FLeapBank::Paces : 3;
    const double Back=bLeapHold && HeldPace==0 ? 1.-FMath::Clamp((CarryTime-Leaps->Of(CarryVariant).Touch-LeapStay)/LeapRest,0.,1.) : 1.;
    if (bLeapHold && (LeapHeld<=0. || LeapHeld>=1.)) LeapPace=HeldPace;
    LeapDesign=Stance.Design;
    LeapBody=Stance.Body;
    const double LeapRate=CarryClip==Idle || HeldPace==3 ? LeapRest : .16;
    LeapHeld=FMath::Min(Back,FMath::FInterpConstantTo(LeapHeld,bLeapHold ? 1. : 0.,double(Dt),1./LeapRate));
    if (!Stance.Shown) LeapHeld=bLeapHold ? Back : 0.;
    bLeapBack=LeapHeld>=1. || (bLeapBack && LeapHeld>0.);
    if (CarryShare<=0.) CarryClip=INDEX_NONE;
}

bool FPryorsMotionPlayer::LeapWay(double (&Move)[7]) const
{
    return PryorsLeapHold::Way(LeapDesign,LeapBody,LeapPace,bLeapBack,LeapShare(),Move);
}

bool FPryorsMotionPlayer::Sample(const USkeletalMesh& Mesh)
{
    using namespace Gesture11;
    if (Current==INDEX_NONE) return false;
    const auto& Data=Library();
    const auto& Ref=Mesh.GetRefSkeleton();
    if (Skeleton.Get()!=&Mesh)
    {
        Skeleton=&Mesh;
        Previous.Reset();
        CarryPose.Reset();
        CarryFrom.Reset();
        Indices.Reset();
        Pelvis=Ref.FindBoneIndex(TEXT("pelvis"));
        Spine=Ref.FindBoneIndex(TEXT("spine_01"));
        bReady=Pelvis>0 && Spine>Pelvis;
        for (const FName Name:Data.Names)
        {
            const int32 Index=Ref.FindBoneIndex(Name);
            Indices.Add(Index);
            if (Index<0) bReady=false;
        }
        if (!bReady) UE_LOG(LogTemp,Error,TEXT("Gesture11: incompatible skeleton %s"),*Mesh.GetName());
    }
    if (!bReady) return false;
#if !UE_BUILD_SHIPPING
    static bool bChecked=false;
    if (!bChecked && FParse::Param(FCommandLine::Get(),TEXT("PryorsMotionCheck")))
    {
        bChecked=true;
        FPryorsMotionPlayer Probe;
        Probe.Blend=.16;
        Probe.bRaw=true;
        int32 Frames=0;
        double Cm=0., Degrees=0.;
        TArray<FTransform> Sample=Ref.GetRefBonePose();
        for (int32 Id=0;Id<SlotCount;++Id)
        {
            if (!IsClip(Id)) continue;
            Probe.Current=Id;
            const auto& Clip=Data.Clips[Id];
            for (int32 J=0;J<Clip.Frames;++J)
            {
                const float* P=Clip.Data.GetData()+Data.Width*J;
                Probe.Time=P[0];
                if (!Probe.Apply(Mesh,Sample,true,0.)) return false;
                const FVector Expected(P[1],P[2],P[3]-P[4]);
                Cm=FMath::Max(Cm,FVector::Distance(Sample[Pelvis].GetLocation(),Expected));
                for (int32 K=0;K<Indices.Num();++K)
                {
                    const int32 I=Indices[K];
                    const FQuat Q=Sample[Ref.GetParentIndex(I)].GetRotation().Inverse()*Sample[I].GetRotation();
                    const float* B=P+5+K*4;
                    Degrees=FMath::Max(Degrees,FMath::RadiansToDegrees(Q.AngularDistance(FQuat(B[0],B[1],B[2],B[3]).GetNormalized())));
                }
                ++Frames;
            }
        }
        UE_LOG(LogTemp,Display,TEXT("Gesture11 parity %s mesh=%s clips=%d frames=%d max_cm=%.6f max_deg=%.6f"),
            Cm<.01 && Degrees<.01 ? TEXT("PASS") : TEXT("FAIL"),*Mesh.GetName(),Count,Frames,Cm,Degrees);
    }
#endif
    Local=Ref.GetRefBonePose();
    const double Calm=bRaw || Current!=Idle ? 1. : .35;
    // The parity probe compares the original bank, before GASP overlays.
    Data.Sample(bRaw ? Data.Clips[Current] : ClipOf(Current,bAlt,bGroundClip,Variant),Time,Indices,Pelvis,Local,Calm);
    if (bStudy)
    {
        const FClip& Clip=ClipOf(Current,bAlt,bGroundClip,Variant);
        const int32 J=FMath::Min(FMath::FloorToInt(Time*60.),Clip.Frames-2);
        const float* P=Clip.Data.GetData()+Data.Width*J;
        const double Alpha=FMath::Clamp((Time-P[0])/FMath::Max(1.e-8,double(P[Data.Width]-P[0])),0.,1.);
        Local[Pelvis].AddToTranslation(FVector(0,0,FMath::Lerp(double(P[4]),double(P[Data.Width+4]),Alpha)));
    }
    if (Blend<.16 && Leaving!=INDEX_NONE && Previous.Num()==Local.Num())
    {
        Previous=Ref.GetRefBonePose();
        Data.Sample(ClipOf(Leaving,bAlt,bLeavingGround,LeavingVariant),LeavingTime,Indices,Pelvis,Previous,Leaving!=Idle ? 1. : .35);
    }
    if (Blend<.16 && Previous.Num()==Local.Num())
    {
        const double Alpha=FMath::SmoothStep(0.,.16,Blend);
        for (int32 I=0;I<Local.Num();++I)
        {
            const FTransform Target=Local[I];
            Local[I].Blend(Previous[I],Target,Alpha);
        }
    }
    if (!bRaw && CarryClip!=INDEX_NONE)
    {
        CarryPose=bCarryLive ? Local : Ref.GetRefBonePose();
        if (!bCarryLive) Data.Sample(ClipOf(CarryClip,bAlt,false,CarryVariant),CarryTime,Indices,Pelvis,CarryPose);
        if (CarryClip==Sprint && !FLeapBank::Is(CarryVariant) && CarryVariant%FStrideBank::Hands==1)
        {
            const int32 Body=CarryVariant/FStrideBank::Hands;
            if (const auto* Hold=PryorsLeapHold::Find(LeapDesign,Body))
                for (int32 I=0;I<4;++I)
                {
                    const int32 Bone=Ref.FindBoneIndex(PryorsLeapHold::Bones[I]);
                    if (!CarryPose.IsValidIndex(Bone)) continue;
                    const double* Q=Hold->Dash[I];
                    FQuat Still=FQuat(Q[0],Q[1],Q[2],Q[3]).GetNormalized();
                    if (I<2)
                    {
                        const double* M=PryorsLeapHold::Middle[Body][I];
                        const FQuat Away=CarryPose[Bone].GetRotation()*FQuat(M[0],M[1],M[2],M[3]).GetNormalized().Inverse();
                        Still=FQuat::Slerp(FQuat::Identity,Away,PryorsLeapHold::Sway[I])*Still;
                    }
                    CarryPose[Bone].SetRotation(Still.GetNormalized());
                }
        }
        else if (FLeapBank::Is(CarryVariant) && (CarryVariant-FLeapBank::First)/FLeapBank::Paces%FLeapBank::Hands==1)
            if (const auto* Hold=PryorsLeapHold::Find(LeapDesign,(CarryVariant-FLeapBank::First)/(FLeapBank::Hands*FLeapBank::Paces)))
            {
                const auto& Take=Leaps->Of(CarryVariant);
                const int32 Pace=(CarryVariant-FLeapBank::First)%FLeapBank::Paces;
                const double Rest=Pace ? 0. : FMath::SmoothStep(0.,1.,(CarryTime-Take.Touch-LeapStay)/LeapRest);
                for (int32 I=0;I<(Pace==3 ? 4 : 8);++I)
                {
                    const int32 Bone=Ref.FindBoneIndex(PryorsLeapHold::Bones[I]);
                    if (!CarryPose.IsValidIndex(Bone)) continue;
                    const double* Q=Pace==3 ? Hold->Dash[I] : Hold->Both[I];
                    CarryPose[Bone].SetRotation(FQuat::Slerp(FQuat(Q[0],Q[1],Q[2],Q[3]).GetNormalized(),CarryPose[Bone].GetRotation(),Rest).GetNormalized());
                }
            }
        // The difference to the hold it leaves is taken once and fades. Two moving clips more than half a turn apart
        // at some joint would otherwise change the way round in the middle of the blend.
        if (CarryBlend<CarrySpan && CarryFrom.Num()==CarryPose.Num())
        {
            if (!bCarryOffset)
            {
                bCarryOffset=true;
                for (int32 I=0;I<CarryPose.Num();++I)
                    CarryFrom[I].SetRotation((CarryPose[I].GetRotation().Inverse()*CarryFrom[I].GetRotation()).GetNormalized());
            }
            const double Rest=1.-FMath::SmoothStep(0.,CarrySpan,CarryBlend);
            for (int32 I=0;I<CarryPose.Num();++I)
                CarryPose[I].SetRotation((CarryPose[I].GetRotation()*FQuat::Slerp(FQuat::Identity,CarryFrom[I].GetRotation(),Rest)).GetNormalized());
        }
    }
    // The browser translates the whole rig, including IK helpers parented directly to root.
    const FVector Offset=Local[Pelvis].GetLocation()-Ref.GetRefBonePose()[Pelvis].GetLocation();
    for (int32 I=1;I<Local.Num();++I)
        if (I!=Pelvis && Ref.GetParentIndex(I)==0) Local[I].AddToTranslation(Offset);
    return true;
}

void FPryorsMotionPlayer::ApplyUpper(const FReferenceSkeleton& Ref,TArrayView<FTransform> Pose,double Weight,double Joints,double Open) const
{
    if (Weight<=0. || !bReady || Local.Num()!=Pose.Num() || Ref.GetNum()!=Pose.Num()) return;
    TArray<FTransform,TInlineAllocator<128>> Parts;
    Parts.SetNum(Pose.Num());
    for (int32 I=Spine;I<Pose.Num();++I)
        if (I==Spine || Ref.BoneIsChildOf(I,Spine)) Parts[I]=Pose[I].GetRelativeTransform(Pose[Ref.GetParentIndex(I)]);
    static const FName WeaponHand(TEXT("hand_r"));
    const int32 Hand=Ref.FindBoneIndex(WeaponHand);
    for (int32 I=Spine;I<Pose.Num();++I)
    {
        if (I!=Spine && !Ref.BoneIsChildOf(I,Spine)) continue;
        // The weapon clips set the collars about 2 cm wider than this body: without Joints the shoulders and
        // fingers shifted as a weapon came out and snapped back in one frame once it was away.
        if (const double Share=Hand!=INDEX_NONE && Ref.BoneIsChildOf(I,Hand) ? Joints*Open : Joints; Share>0.)
            Parts[I].SetTranslation(FMath::Lerp(Parts[I].GetTranslation(),Local[I].GetTranslation(),Share));
        Parts[I].SetRotation(FQuat::Slerp(Parts[I].GetRotation(),Local[I].GetRotation(),Weight).GetNormalized());
        Pose[I]=Parts[I]*Pose[Ref.GetParentIndex(I)];
    }
}

void FPryorsMotionPlayer::ApplyCarry(const FReferenceSkeleton& Ref,TArrayView<FTransform> Pose,double Left,double Right) const
{
    if (FMath::Max(Left,Right)<=0. || !bReady || CarryPose.Num()!=Pose.Num() || Ref.GetNum()!=Pose.Num()) return;
    static const FName Collars[]={TEXT("clavicle_l"),TEXT("clavicle_r")};
    for (int32 Side=0;Side<2;++Side)
    {
        const double Weight=Side ? Right : Left;
        const int32 Collar=Ref.FindBoneIndex(Collars[Side]);
        if (Weight<=0. || !Pose.IsValidIndex(Collar)) continue;
        TArray<TPair<int32,FTransform>,TInlineAllocator<48>> Parts;
        for (int32 I=Collar;I<Pose.Num();++I)
            if (I==Collar || Ref.BoneIsChildOf(I,Collar)) Parts.Emplace(I,Pose[I].GetRelativeTransform(Pose[Ref.GetParentIndex(I)]));
        for (auto& Part:Parts)
        {
            // The fingers stay on what they hold: only the sampled joints turn.
            if (Indices.Contains(Part.Key))
                Part.Value.SetRotation(FQuat::Slerp(Part.Value.GetRotation(),CarryPose[Part.Key].GetRotation(),Weight).GetNormalized());
            Pose[Part.Key]=Part.Value*Pose[Ref.GetParentIndex(Part.Key)];
        }
    }
}

void FPryorsMotionPlayer::ApplySwim(const USkeletalMesh& Mesh,TArrayView<FTransform> Pose,double Facing)
{
    if (SwimWeight<=0. || !bReady || Skeleton.Get()!=&Mesh) return;
    const auto& Ref=Mesh.GetRefSkeleton();
    if (Pose.Num()!=Ref.GetNum()) return;
    static const Gesture11::FSwimBank Bank;
    if (!Bank.Valid) return;
    const auto& Data=Gesture11::Library();
    const auto SampleWater=[&](int32 Action,TArray<FTransform>& Out)
    {
        Out=Ref.GetRefBonePose();
        const auto& Clip=Bank.Clips[SwimBody*2+Action];
        Data.Sample(Clip,FMath::Fmod(FMath::Max(0.,SwimClock),double(Clip.Duration)),Indices,Pelvis,Out);
    };
    SampleWater(0,FloatPose);
    SampleWater(1,StrokePose);
    if (SwimHandMesh.Get()!=&Mesh)
    {
        SwimHandMesh=&Mesh;
        SwimFingers.Reset();
        for (const TCHAR* Side:{TEXT("l"),TEXT("r")})
            for (const TCHAR* Digit:{TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")})
                for (int32 Joint=1;Joint<=3;++Joint)
                {
                    const int32 Index=Ref.FindBoneIndex(*FString::Printf(TEXT("%s_0%d_%s"),Digit,Joint,Side));
                    if (Index!=INDEX_NONE) SwimFingers.Add(Index);
                }
    }
    // The rest hand is cupped. Open a little further during propulsion.
    for (const int32 Index:SwimFingers)
    {
        const FQuat Rest=FloatPose[Index].GetRotation();
        FloatPose[Index].SetRotation(Rest*FQuat(FVector::UpVector,.08));
        StrokePose[Index].SetRotation(Rest*FQuat(FVector::UpVector,.16));
    }
    const double Advance=FMath::SmoothStep(0.,1.,SwimForward);
    const double Weight=FMath::SmoothStep(0.,1.,SwimWeight);
    // Work backwards while the parent still has its original component transform.
    // Only the pelvis translates. No ground correction survives the full stroke.
    for (int32 I=Pose.Num()-1;I>=0;--I)
    {
        FTransform& Target=FloatPose[I];
        Target.BlendWith(StrokePose[I],Advance);
        const int32 Parent=Ref.GetParentIndex(I);
        if (Parent==INDEX_NONE)
            Target.SetRotation(FQuat(FVector::UpVector,FMath::DegreesToRadians(SwimYaw-Facing))*Target.GetRotation());
        else Pose[I]=Pose[I].GetRelativeTransform(Pose[Parent]);
        Pose[I].BlendWith(Target,Weight);
    }
    for (int32 I=1;I<Pose.Num();++I) Pose[I]=Pose[I]*Pose[Ref.GetParentIndex(I)];
    for (const bool Right:{false,true}) PryorsSupportGrip::Forearm(Pose,Ref,Weight,Right);
}

bool FPryorsMotionPlayer::Apply(const USkeletalMesh& Mesh,TArrayView<FTransform> Pose,bool FreeHands,double Floor)
{
    const auto& Ref=Mesh.GetRefSkeleton();
    if (Pose.Num()!=Ref.GetNum() || !Sample(Mesh)) return false;
    // Keep equipment in its authored orientation above the waist.
    const FTransform Original=Pose[Pelvis];
    Pose[0]=Local[0];
    for (int32 I=1;I<Pose.Num();++I)
    {
        if (!FreeHands && (I==Spine || Ref.BoneIsChildOf(I,Spine))) continue;
        Pose[I]=Local[I]*Pose[Ref.GetParentIndex(I)];
        if (I==Pelvis)
        {
            Pose[I].AddToTranslation(FVector(0,0,Floor));
        }
    }
    if (!FreeHands)
    {
        const FVector Delta=Pose[Pelvis].GetLocation()-Original.GetLocation();
        for (int32 I=Spine;I<Pose.Num();++I)
            if (I==Spine || Ref.BoneIsChildOf(I,Spine)) Pose[I].AddToTranslation(Delta);
    }
    return true;
}
