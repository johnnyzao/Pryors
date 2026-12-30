#pragma once

#include "CoreMinimal.h"
#include "PryorsCadence.h"

namespace PryorsFps
{
    inline int32 ReloadAmount(int32 Loaded, int32 Capacity, int32 Reserve)
    {
        return FMath::Clamp(Capacity-Loaded,0,Reserve);
    }

    // Weapon design order. The last four models are R-38, T-45, LB-6 and G-200.
    // Keep their own capacities while borrowing the corresponding family performance.
    inline constexpr int32 Magazines[]={30,12,6,5,30,32,12,32,7,6,50,60,200};
    inline constexpr int32 MagazineAdds[]={10,6,2,2,15,13,4,18,2,0,15,15,0};
    inline constexpr int32 Magazine(int32 Design,int32 Level=0)
    {
        return Design>=0 && Design<int32(UE_ARRAY_COUNT(Magazines)) ?
            Magazines[Design]+(Level>=2 ? MagazineAdds[Design] : 0) : 0;
    }

    // One reload cycle. The R-880 loads one shell per cycle and the AWX changes its magazine and works the bolt.
    inline constexpr double ReloadTimes[]={2.3,2.2,.55,2.8,2.4,2.6,2.3,2.3,2.3,2.5,2.4,2.4,5.};
    inline constexpr bool LoadsByShell(int32 Design) { return Design==2; }
    inline constexpr double ReloadSeconds(int32 Design,int32 Level=0)
    {
        if (Design<0 || Design>=int32(UE_ARRAY_COUNT(Magazines))) return 0.;
        constexpr double Masterwork[]={2.18,1.78,.45,2.4,2.27,2.2,2.09,2.,1.97,2.02,2.18,2.22,4.25};
        return Level>=2 ? Masterwork[Design] : ReloadTimes[Design];
    }

    // Phase (0..1) of the reload cycle when the rounds commit to the magazine.
    // Switching away after this beat keeps the loaded rounds (intentional CS-style animation cancel).
    // Empty AWX and GR-12 reloads wait for the bolt / charging handle before committing.
    inline constexpr double ReloadCommitPhase(int32 Design,bool bEmpty)
    {
        if (LoadsByShell(Design)) return 1.;
        if (Design==3) return bEmpty ? .93 : .70;
        if (Design==6) return bEmpty ? .841 : .71;
        if (Design==0 || Design==5 || Design==7 || Design==10 || Design==11) return .71;
        return .73;
    }

    // The contacts of the hand that the reload take was made for, as phases of the cycle. Unused places are zero.
    struct FReloadContacts { double At[4]; };
    inline constexpr FReloadContacts ReloadContacts(int32 Design,bool bEmpty)
    {
        if (LoadsByShell(Design)) return {{.74}};
        if (Design==3) return {{.24,.70,.875,.96}};
        if (Design==6 && bEmpty) return {{.266,.632,.841}};
        if (Design==6) return {{.29,.71}};
        if (Design==9) return {{.73}};
        if (Design==12) return {{.72}};
        return {{.23,ReloadCommitPhase(Design,bEmpty)}};
    }
    // A Masterwork reloads faster than its take. Each contact keeps its own speed and moves to its place in the gesture.
    struct FReloadPiece { double Start, Offset; };
    inline constexpr double ReloadPieceLead=.03;
    inline constexpr bool ReloadPiece(int32 Design,bool bEmpty,double Seconds,int32 Index,FReloadPiece& Out)
    {
        if (Index<0 || Index>=4) return false;
        const double Phase=ReloadContacts(Design,bEmpty).At[Index], Made=ReloadSeconds(Design);
        const bool bWhole=Seconds>Made-.001;
        if (Phase<=0. || (Index>0 && bWhole)) return false;
        Out={Index ? Phase*Seconds-ReloadPieceLead : 0.,bWhole ? 0. : Index ? Phase*Made-ReloadPieceLead : Phase*(Made-Seconds)};
        return true;
    }

    // Minimum re-draw time when reversing a quick-switch that cancelled a committed reload (anti-macro floor).
    inline constexpr double ReloadCancelMinDraw(int32 Design)
    {
        return Design==3 ? .38 : .16;
    }
    inline constexpr double ReloadCancelSwapLock=.05;

    enum class ETrigger : uint8 { Tap, Repeat, Burst };
    struct FPattern
    {
        ETrigger Trigger;
        double Interval;
        int32 Samples;
    };
    constexpr double BurstInterval=.103;
    // The AWX works its bolt between shots (PryorsBolt::ShotEnd), with room for the server's shorter interval.
    inline constexpr double SniperInterval=1.5;
    inline constexpr FPattern Patterns[]={
        {ETrigger::Repeat,MK4AInterval,1}, {ETrigger::Tap,PX9SInterval,1},
        {ETrigger::Tap,.72,8},        {ETrigger::Tap,SniperInterval,1},
        {ETrigger::Repeat,KA47Interval,1}, {ETrigger::Repeat,MX7Interval,1},
        {ETrigger::Tap,GR12Interval,8},        {ETrigger::Repeat,VX9Interval,1},
        {ETrigger::Tap,DesertHawkInterval,1},
        {ETrigger::Tap,DesertHawkInterval,1}, {ETrigger::Repeat,MX7Interval,1},
        {ETrigger::Repeat,MK4AInterval,1}, {ETrigger::Repeat,KA47Interval,1}
    };
    static_assert(UE_ARRAY_COUNT(Patterns)==UE_ARRAY_COUNT(Magazines));

    // Limits are in game units. ADS and walk share the same steady response.
    inline float Movement(double Speed,double WalkSpeed,bool Steady)
    {
        if (Steady || Speed<=WalkSpeed*.56) return 0.f;
        return float(FMath::Clamp(Speed/WalkSpeed,.58,1.55));
    }
    inline float VisualKick(float Move) { return Move==0 ? .085f : FMath::Min(1.18f,.76f*Move+.2f); }

    constexpr bool IsShotgun(int32 Index) { return Index==2 || Index==6; }

    // Half angles in milliradians. Order follows the firearm designs.
    struct FSpreadRange { float Min,Max; };
    struct FSpreadProfile
    {
        FSpreadRange Aim,Standing,Crouching,Moving;
        float PerShot,Recovery;
        FSpreadRange Range(double Speed,bool Aimed,bool Low,bool Air) const
        {
            if (Air) return {65,80};
            if (Aimed) return Aim;
            if (Speed>10.) return Moving;
            return Low ? Crouching : Standing;
        }
    };
    // Share profile values only. Each design keeps its own bloom and recovery clock.
    inline constexpr FSpreadProfile MK4ASpread{{2.5f,6.5f},{20,45},{15,45},{25,45},1.1f,.92f};
    inline constexpr FSpreadProfile KA47Spread{{3,7},{20,50},{15,50},{25,50},.6f,.43f};
    inline constexpr FSpreadProfile MX7Spread{{2,9},{20,45},{15,45},{25,45},1.5f,1.7f};
    inline constexpr FSpreadProfile DesertHawkSpread{{2,6},{20,40},{15,40},{25,40},4.5f,.75f};
    inline constexpr FSpreadProfile SpreadProfiles[]={
        MK4ASpread,
        {{2,6},{20,45},{15,45},{25,45},2.3f,.59f},       // PX9-S
        {{15,40},{15,40},{15,40},{20,45},30,7.5f},       // R-880
        {{1,1.5f},{20,50},{15,50},{25,50},.3f,.05f},     // AWX
        KA47Spread,
        MX7Spread,
        {{15,40},{15,40},{15,40},{20,45},30,7.5f},       // GR-12
        {{2,7},{20,45},{15,45},{25,45},1.1f,2.4f},       // VX-9
        DesertHawkSpread,
        DesertHawkSpread, MX7Spread, MK4ASpread, KA47Spread
    };
    static_assert(UE_ARRAY_COUNT(SpreadProfiles)==UE_ARRAY_COUNT(Patterns));
    // Enhanced handling carries over to Masterwork. Ranges stay in milliradians.
    inline FSpreadProfile EvolvedSpread(int32 Design,int32 Level)
    {
        if (Design<0 || Design>=int32(UE_ARRAY_COUNT(SpreadProfiles))) return {};
        auto P=SpreadProfiles[Design];
        if (Level>=1)
        {
            if (Design==5)
            {
                P.Moving.Min*=.90f; P.Moving.Max*=.90f;
            }
            if (Design==1 || Design==10)
            {
                const float Factor=Design==1 ? .88f : .92f;
                P.Standing.Min*=Factor; P.Standing.Max*=Factor;
                P.Crouching.Min*=Factor; P.Crouching.Max*=Factor;
                P.Moving.Min*=Factor; P.Moving.Max*=Factor;
            }
            if (Design==8 || Design==9) P.Recovery*=Design==8 ? 1.15f : 1.10f;
            if (Design==12) P.PerShot*=.90f;
        }
        return P;
    }
    // Share of the sideways deviation left from Enhanced on.
    inline constexpr double LateralControl[]={.92,1.,1.,1.,.90,1.,1.,.90,1.,1.,.88,.88,.92};
    inline constexpr double AimMultiplier(int32 Design,int32 Level)
    {
        constexpr double Reductions[]={.10,.15,.12,.12,.10,.15,.10,.15,.12,.15,0.,.10,0.};
        if (Level<1 || Design<0 || Design>=int32(UE_ARRAY_COUNT(Reductions))) return 1.;
        return 1./(1.-Reductions[Design]);
    }
    inline constexpr double RangeMultiplier(int32 Design,int32 Level)
    {
        if (Level<2) return 1.;
        constexpr double Factors[]={45./40.,22./18.,9./8.,1.,50./45.,18./15.,11./10.,15./12.,30./25.,30./25.,18./15.,48./40.,52./45.};
        return Design>=0 && Design<int32(UE_ARRAY_COUNT(Factors)) ? Factors[Design] : 1.;
    }

    // Lazy 20 Hz recovery. Keep the fractional tick across shots in the same burst.
    struct FShotBloom
    {
        double Anchor=0.;
        float Extra=0.f;
        // Map a shot to the next 50 ms boundary without delaying the actual weapon.
        // The shot owns that tick. Only the intervening empty ticks recover spread.
        int32 ShotTick(double Now) const
        {
            // Allow 0.1 ms for the precision of world time at exact tick boundaries.
            return FMath::CeilToInt(FMath::Clamp((Now-Anchor)*20.-.002,0.,2000.));
        }
        float Remaining(const FSpreadProfile& Spec,double Now) const
        {
            const int32 EmptyTicks=FMath::Max(0,ShotTick(Now)-1);
            return FMath::Max(0.f,Extra-EmptyTicks*Spec.Recovery);
        }
        float Radius(const FSpreadProfile& Spec,FSpreadRange Range,double Now) const
        {
            return .001f*FMath::Min(Range.Max,Range.Min+Remaining(Spec,Now));
        }
        void Fire(const FSpreadProfile& Spec,FSpreadRange Range,double Now)
        {
            const float Left=Remaining(Spec,Now);
            // Preserve the cadence remainder even when a single empty tick closed the cone.
            Anchor=Extra==0.f || (Left==0.f && Now-Anchor>.25) ? Now : Anchor+ShotTick(Now)*.05;
            Extra=FMath::Min(Range.Max-Range.Min,Left+Spec.PerShot);
        }
    };

    // The server and the owner build the same number from the shot they both know.
    inline uint32 SpreadSeed(const FRotator& View,int32 Sequence)
    {
        return (uint32(FRotator::CompressAxisToShort(View.Pitch))<<16 | FRotator::CompressAxisToShort(View.Yaw))^
            uint32(Sequence)*0x9E3779B9u;
    }
    // -1 to 1, evenly spread.
    inline double SpreadRoll(uint32 Seed,uint32 Lane)
    {
        uint32 H=Seed+(Lane+1u)*0x9E3779B9u;
        H^=H>>16; H*=0x85EBCA6Bu;
        H^=H>>13; H*=0xC2B2AE35u;
        H^=H>>16;
        return double(H)/2147483647.5-1.;
    }

    // R-880 and GR-12: eight pellets on a ring with an empty centre, in radians from the hip and aimed.
    // Every pellet also moves at random inside its own small square.
    inline constexpr int32 Pellets=8;
    struct FRing { double Side,Diagonal,Random; };
    inline constexpr FRing HipRing{.041,.024,.02}, AimRing{.010,.0062,.0049};

    // View is the direction already resolved for the shot. Seed comes from SpreadSeed.
    inline FVector SampleDirection(FRotator View,int32 Index,int32 Sample,float Radius=0.f,
        float Aimed=0.f,uint32 Seed=0,int32 Level=0)
    {
        double X=0,Y=0;
        if (IsShotgun(Index))
        {
            static constexpr int32 Ring[Pellets][2]={{1,0},{1,1},{0,1},{-1,1},{-1,0},{-1,-1},{0,-1},{1,-1}};
            const auto& Slot=Ring[Sample%Pellets];
            const double Reach=Slot[0] && Slot[1] ? FMath::Lerp(HipRing.Diagonal,AimRing.Diagonal,double(Aimed)) :
                FMath::Lerp(HipRing.Side,AimRing.Side,double(Aimed));
            const double Loose=FMath::Lerp(HipRing.Random,AimRing.Random,double(Aimed));
            X=Slot[0]*Reach+Loose*SpreadRoll(Seed,2+2*Sample);
            Y=Slot[1]*Reach+Loose*SpreadRoll(Seed,3+2*Sample);
            if (Level>=1)
            {
                const double Tightening=Index==2 ? .92 : .94;
                X*=Tightening;
                Y*=Tightening;
            }
        }
        // Uniform disc shared by the whole shell, independent of pellet jitter.
        const double Distance=Radius*FMath::Sqrt(.5+.5*SpreadRoll(Seed,0));
        const double Angle=UE_DOUBLE_PI*SpreadRoll(Seed,1);
        X+=Distance*FMath::Cos(Angle);
        Y+=Distance*FMath::Sin(Angle);
        // Horizontal control narrows lateral shot deviation without moving the camera.
        if (Level>=1 && Index>=0 && Index<int32(UE_ARRAY_COUNT(LateralControl))) X*=LateralControl[Index];
        if (X==0. && Y==0.) return View.Vector();
        return View.RotateVector(FVector(1,X,Y).GetSafeNormal());
    }

    // After a shot the body keeps the sight heading and pose briefly.
    inline constexpr double ShotHold=.45;
    // The R-880 fires every .72 s. Lowered sooner, its support hand would drop to the hip between shots.
    inline constexpr double PumpShotHold=1.2;
    // The AWX stays at the shoulder while its bolt is worked, up to the next shot.
    inline constexpr double BoltShotHold=SniperInterval;
    // Crouched, spaced shots share one hold, so the arms do not drop and rise between them.
    inline constexpr double CrouchShotHold=1.2;
    inline constexpr double ShotHoldSeconds(int32 Design,bool bCrouched) { return Design==2 ? PumpShotHold : Design==3 ? BoltShotHold : bCrouched ? CrouchShotHold : ShotHold; }
    // Releasing the sight within this time of a shot takes effect only once it has passed, so the
    // sight cannot be flicked in and out while firing to strafe. Without firing it leaves at once.
    inline constexpr double ShotAimLock=.25;

    inline constexpr float Pace(uint8 Mode)
    {
        return Mode==1 ? 510.f : Mode==2 ? 120.f : Mode==3 ? 120.f : 251.f;
    }
}
