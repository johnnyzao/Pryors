#pragma once

#include "PryorsNeighbourhoodSpots.h"
#include "PryorsGateBox.h"
#include "PryorsHomeSecurity.h"

// Trial raid on an empty test plot: gate, doors, warnings, power and central unit. No world and no money in here.
// Approved by the player on 2026-12-24, except the times and distances marked as study values.
namespace PryorsRaidRules
{
    using PryorsHomeSecurity::FDevices;
    namespace Kit=PryorsHomeSecurity;

    enum class ESpot : uint8 { Gate, Remote, Door, Hatch, Grate, Sensor, Camera, Power, Battery, Terminal, Decoy, Loot, Safe, Key, Pot, Car, Box };
    // Press happens at once, without holding.
    enum class EHow : uint8 { None, Locked, Hack, Hold, Press };
    enum ENet : uint8 { GateNet, HouseNet, PlantNet };

    // Reach of the items, and what each device notices. The camera distance is a study value.
    inline constexpr double TerminalReach=8, SensorReach=6, CameraReach=7, WatchReach=9, LockSeconds=60, PowerSeconds=300, SilenceSeconds=90;
    inline constexpr double AnswerSeconds=30, CutWarning=10, GateSeconds=4, MarkSeconds=120, RecallSeconds=60;
    // From the entrance of the street to each gate in the car on loan.
    inline constexpr double CarSeconds[]={11.5,15.4,21.6,23.5,28.7,31.5,35.9};

    inline constexpr const TCHAR* Devices[Kit::Count]={TEXT("Keypad"),TEXT("Motion sensor"),TEXT("Security camera"),TEXT("Gate remote"),TEXT("Changing code"),
        TEXT("Separate networks"),TEXT("Fake terminal"),TEXT("Spare battery")};

    // Between one firewall and the next.
    inline constexpr double NextFirewall=.7;

    // One test plot for each phase, already drawn on the street.
    struct FTrial { int32 Plot,Kind; };
    inline constexpr FTrial Trials[]={{4,0},{1,1},{3,2}};

    // A full set of the devices studied before the gate box. Raids do not have them for now: only the tests use it.
    inline FDevices TrialDevices(int32 Kind)
    {
        FDevices Set;
        const auto Put=[&](int32 Device,int32 Place) { Set.Places[Device]|=uint8(1<<Place); ++Set.Owned[Device]; };
        if (Kind==0) { Put(Kit::Keypad,0); Put(Kit::Sensor,1); Put(Kit::Camera,0); Set.Unit=3; }
        else if (Kind==1)
        {
            Put(Kit::Remote,0); Put(Kit::Sensor,0); Put(Kit::Sensor,2); Put(Kit::Camera,1); Put(Kit::Decoy,2);
            Set.Unit=4;
        }
        else
        {
            Put(Kit::Keypad,0); Put(Kit::Sensor,1); Put(Kit::Sensor,2); Put(Kit::Camera,0); Put(Kit::Split,0); Put(Kit::Decoy,1); Put(Kit::Battery,0);
            Set.Unit=5;
        }
        return Set;
    }

    // What the box of the test plot holds: nothing, a short try, or all that fits.
    inline constexpr int32 Boxes=3;
    inline PryorsCity::FGateBox TrialBox(int32 Kind,int32 Size)
    {
        PryorsCity::FGateBox Box;
        if (Size<=0) return Box;
        Box.bAlarm=true;
        Box.Firewalls=Size==1 ? PryorsGateBox::Stack : (PryorsGateBox::Spaces(Kind+1)-1)*PryorsGateBox::Stack;
        return Box;
    }

    struct FWarning
    {
        double At=0;
        const TCHAR *Text=TEXT(""),*Where=TEXT("");
        // Sure ones arrive even when the house goes dark afterwards.
        bool bPhoto=false,bSure=false;
        // The owner can only return on this one once the gate is open.
        bool bGate=false;
        // The alarm of the gate box: only once the first firewall is destroyed.
        bool bBox=false;
    };
    struct FWay { EHow How=EHow::None; float Seconds=0; const TCHAR* Verb=TEXT(""); };

    struct FRaid
    {
        int32 Kind=0,Plot=0;
        // How old the security is, 0 to 2.
        int32 Late=0;
        FDevices Set;
        // What is left in the gate box, when its first firewall fell, and whether its alarm already went off.
        PryorsCity::FGateBox Box;
        double BrokenAt=-1;
        bool bRang=false;
        // An alarm came with the box: its siren is on top.
        bool bSiren=false;
        double Now=0,GateAt=-1,CutAt=-1,MarkedUntil=-1;
        bool Nets[3]={};
        uint32 Doors=0;
        bool bHatch=false,bGrate=false,bUnitOff=false,bBatteryOut=false;
        // The cables were checked: the real one, and the fake one.
        bool bReal=false,bFake=false;
        // The copy of the key of the owner of the street, taken from its rack.
        bool bKey=false;
        // Cameras shot down, one bit each. They stay broken until the raid ends.
        uint32 Broken=0;
        // The basic cameras of the house. They need the raider in view for WatchSeconds before the photo, and rest after it.
        static constexpr double WatchSeconds=4, WatchRest=16;
        uint32 WatchBroken=0;
        double Watched[PryorsNeighbourhoodPlan::MostWatches]={};
        double Asleep[4]={},Noticed[2][4]={{-99,-99,-99,-99},{-99,-99,-99,-99}};
        TMap<int32,double> Locked;
        TArray<FWarning> Warnings;

        void Begin(const FTrial& Trial,int32 Age=0,int32 BoxSize=0)
        {
            *this=FRaid();
            Kind=Trial.Kind;
            Plot=Trial.Plot;
            // What comes with the house: its basic cameras, on the central unit.
            Set.Unit=TrialDevices(Kind).Unit;
            Box=TrialBox(Kind,BoxSize);
            bSiren=Box.bAlarm;
            Late=FMath::Clamp(Age,0,2);
            // Somebody forgot the back door of the second test house: whoever finds it just walks in.
            Doors=Kind==1 ? 1 : 0;
        }
        bool Has(int32 Device,int32 Place=0) const { return Kit::At(Set,Device,Place); }
        // The gate only opens by hacking its box, empty or not. From outside nobody knows which: that is the risk of the raider.
        bool Shielded() const { return GateAt<0 && (Box.Firewalls>0 || !Smart()); }
        // From outside, the terminal reads the devices of a house two weeks late. The fake terminal stays out of the list.
        bool Listed(int32 Device) const { return Late>1 && !GateOpen() && Device!=Kit::Decoy && Set.Places[Device]!=0; }
        // Without any of these the locks are plain and open with a lockpick.
        bool Smart() const { return Has(Kit::Keypad) || Has(Kit::Remote) || Has(Kit::Split); }
        bool Backed() const { return Has(Kit::Battery) && !bBatteryOut; }
        bool Dark() const { return CutAt>=0 && Now-CutAt<PowerSeconds; }
        bool Powered() const { return !Dark() || Backed(); }
        // Devices watch and warn. Locks only need power, never the central unit.
        bool Live() const { return Powered() && !bUnitOff; }
        bool GateOpen() const { return GateAt>=0 && Now>=GateAt; }

        // The networks lock as one, whichever door they are tried from.
        static int32 Key(ESpot Spot,int32 Index)
        {
            const bool bOne=Spot==ESpot::Door || Spot==ESpot::Hatch || Spot==ESpot::Grate;
            return int32(Spot==ESpot::Grate ? ESpot::Hatch : Spot)*16+(bOne ? 0 : Index);
        }
        bool IsLocked(ESpot Spot,int32 Index) const { const double* Until=Locked.Find(Key(Spot,Index)); return Until && Now<*Until; }

        void Warn(const TCHAR* Text,const TCHAR* Where,double After=0,bool bPhoto=false,bool bSure=false,bool bGate=false,bool bBox=false)
        {
            for (const auto& W : Warnings) if (!FCString::Strcmp(W.Text,Text) && !FCString::Strcmp(W.Where,Where) && FMath::Abs(W.At-Now-After)<20) return;
            Warnings.Add({Now+After,Text,Where,bPhoto,bSure,bGate,bBox});
        }
        // What had not been sent yet is lost when the house goes quiet.
        void Quiet() { Warnings.RemoveAll([this](const FWarning& W) { return W.At>Now && !W.bSure; }); }
        const FWarning* First() const
        {
            const FWarning* Found=nullptr;
            for (const auto& W : Warnings) if (W.At<=Now && (!Found || W.At<Found->At)) Found=&W;
            return Found;
        }
        const FWarning* Last() const
        {
            const FWarning* Found=nullptr;
            for (const auto& W : Warnings) if (W.At<=Now && (!Found || W.At>=Found->At)) Found=&W;
            return Found;
        }
        int32 Sent() const { int32 Total=0; for (const auto& W : Warnings) Total+=W.At<=Now; return Total; }
        // Seconds until an owner who leaves at once is at the gate. Only after a warning.
        double OwnerIn() const { return CalledAt()>=0 ? CalledAt()+RecallSeconds+CarSeconds[FMath::Clamp(Plot,0,6)]-Now : -1; }
        // When the owner could start back, or -1.
        double CalledAt() const
        {
            double Best=-1;
            for (const auto& W : Warnings)
            {
                if (W.At>Now || (W.bGate && !GateOpen()) || (W.bBox && BrokenAt<0)) continue;
                const double At=FMath::Max3(W.At,W.bGate ? GateAt : 0,W.bBox ? BrokenAt : 0);
                if (Best<0 || At<Best) Best=At;
            }
            return Best;
        }

        static const TCHAR* Place(ESpot Spot,int32 Index)
        {
            constexpr const TCHAR* Sensors[]={TEXT("At the gate"),TEXT("House door"),TEXT("Plantation container"),TEXT("In the plantation")};
            constexpr const TCHAR* Cameras[]={TEXT("At the gate"),TEXT("In the yard"),TEXT("In the plantation")};
            switch (Spot)
            {
            case ESpot::Sensor: return Sensors[FMath::Clamp(Index,0,3)];
            case ESpot::Camera: return Cameras[FMath::Clamp(Index,0,2)];
            case ESpot::Door: return TEXT("House door");
            case ESpot::Hatch: return TEXT("Plantation container");
            case ESpot::Grate: return TEXT("Yard grate");
            case ESpot::Decoy: return TEXT("Fake terminal");
            default: return TEXT("At the gate");
            }
        }

        FWay Hack(ESpot Spot,int32 Index,const TCHAR* Verb=TEXT("Hack")) const
        {
            if (IsLocked(Spot,Index)) return {EHow::Locked,0,TEXT("Locked for a minute")};
            return {EHow::Hack,0,Verb};
        }
        // Door, hatch or grate: network, a hack, or a lockpick on a plain lock.
        FWay Entry(ESpot Spot,ENet Net) const
        {
            if (!Smart()) return {EHow::Hold,8,TEXT("Pick the lock")};
            if (!Powered()) return {};
            if (Nets[Net]) return {EHow::Hold,10,TEXT("Open through the network")};
            return Hack(Spot,0);
        }
        // The quiet way. Study times, in seconds.
        FWay Quietly(ESpot Spot,int32 Index) const
        {
            switch (Spot)
            {
            case ESpot::Gate:
                if (GateAt>=0) return {};
                if (Shielded()) return {EHow::Locked,0,TEXT("The gate box protects it")};
                if (Powered() && Has(Kit::Keypad)) return Hack(Spot,0);
                return Smart() ? FWay{} : FWay{EHow::Hold,8,TEXT("Pick the lock")};
            case ESpot::Remote:
                return GateAt<0 && !Shielded() && Powered() && Has(Kit::Remote) ? Hack(Spot,0) : FWay{};
            case ESpot::Box: return Shielded() ? Hack(Spot,0,TEXT("Hack the gate box")) : FWay{};
            case ESpot::Door: return Doors>>Index&1 ? FWay{} : Entry(Spot,HouseNet);
            case ESpot::Hatch: return bHatch ? FWay{} : Entry(Spot,PlantNet);
            case ESpot::Grate: return bGrate ? FWay{} : Entry(Spot,PlantNet);
            case ESpot::Sensor:
                return Live() && Has(Kit::Sensor,Index) && Now>=Asleep[Index] ? Hack(Spot,Index,TEXT("Silence the sensor")) : FWay{};
            case ESpot::Power: return Dark() ? FWay{} : FWay{EHow::Hold,4,TEXT("Cut the power")};
            case ESpot::Battery: return Backed() ? FWay{EHow::Hold,6,TEXT("Unplug the battery")} : FWay{};
            case ESpot::Terminal: return Live() ? FWay{EHow::Hold,6,TEXT("Switch off")} : FWay{};
            case ESpot::Decoy: return Live() && !bFake && MarkedUntil<0 ? FWay{EHow::Hold,6,TEXT("Switch off")} : FWay{};
            default: break;
            }
            return {};
        }
        // The second key: a look at the cables before touching a terminal.
        FWay Second(ESpot Spot,int32 Index) const
        {
            switch (Spot)
            {
            case ESpot::Terminal: return Live() && !bReal && Set.Places[Kit::Decoy] ? FWay{EHow::Hold,5,TEXT("Check the cables")} : FWay{};
            case ESpot::Decoy: return Quietly(Spot,Index).How!=EHow::None ? FWay{EHow::Hold,5,TEXT("Check the cables")} : FWay{};
            default: return {};
            }
        }

        // The alarm of the gate box is heard from the start of the first hack.
        void Started(ESpot Spot,int32 Index)
        {
            if (Spot==ESpot::Box && Shielded() && Box.bAlarm && !bRang)
            {
                bRang=true;
                Warn(TEXT("Somebody is hacking the gate box"),Place(Spot,Index),0,false,true,false,true);
            }
        }
        void Failed(ESpot Spot,int32 Index)
        {
            Locked.Add(Key(Spot,Index),Now+LockSeconds);
            // The box has its own line and power.
            if (Live() || Spot==ESpot::Box) Warn(TEXT("Failed hack"),Place(Spot,Index));
        }
        void Finished(ESpot Spot,int32 Index,bool bSecond)
        {
            const FWay Way=bSecond ? Second(Spot,Index) : Quietly(Spot,Index);
            if (Way.How==EHow::None || Way.How==EHow::Locked) return;
            const bool bHack=Way.How==EHow::Hack;
            const auto Enter=[&](ENet Net)
            {
                Nets[Net]=true;
                if (!Has(Kit::Split)) for (bool& Each : Nets) Each=true;
            };
            switch (Spot)
            {
            case ESpot::Box:
                if (BrokenAt<0) BrokenAt=Now;
                Box.Firewalls=FMath::Max(0,Box.Firewalls-1);
                if (Box.Firewalls) break;
                // The alarm goes with the last firewall.
                Box.bAlarm=false;
                Enter(GateNet);
                GateAt=Now+GateSeconds;
                break;
            case ESpot::Gate: case ESpot::Remote:
                if (bHack) Enter(GateNet);
                GateAt=bHack ? Now+GateSeconds : Now;
                break;
            case ESpot::Door: if (bHack) Enter(HouseNet); else Doors|=1u<<Index; break;
            case ESpot::Hatch: if (bHack) Enter(PlantNet); else bHatch=true; break;
            case ESpot::Grate: if (bHack) Enter(PlantNet); else bGrate=true; break;
            case ESpot::Sensor:
                Asleep[Index]=Now+SilenceSeconds;
                Warn(TEXT("A sensor stopped answering"),Place(Spot,Index),AnswerSeconds);
                break;
            case ESpot::Power:
            {
                const bool bLive=Live();
                CutAt=Now;
                if (Backed()) { if (bLive) Warn(TEXT("No power, running on the battery"),TEXT("Behind the house")); break; }
                Quiet();
                if (bLive) Warn(TEXT("The house stopped answering"),TEXT("Behind the house"),CutWarning,false,true);
                break;
            }
            case ESpot::Battery:
            {
                const bool bLive=Live();
                bBatteryOut=true;
                if (!bLive || Live()) break;
                Quiet();
                Warn(TEXT("The house stopped answering"),TEXT("Behind the house"),CutWarning,false,true);
                break;
            }
            case ESpot::Terminal: if (bSecond) bReal=true; else { bUnitOff=true; Quiet(); } break;
            case ESpot::Decoy:
                if (bSecond) { bFake=true; break; }
                MarkedUntil=Now+MarkSeconds;
                Warn(TEXT("Somebody used the fake terminal"),Place(Spot,Index),0,true);
                break;
            default: break;
            }
        }
        // One bullet is enough, with or without power. Only the noise of the shot gives it away.
        bool Break(int32 Index)
        {
            if (!Has(Kit::Camera,Index) || Broken>>Index&1) return false;
            Broken|=1u<<Index;
            return true;
        }
        bool BreakWatch(int32 Index)
        {
            if (WatchBroken>>Index&1) return false;
            WatchBroken|=1u<<Index;
            Watched[Index]=0;
            return true;
        }
        // Out of view, it forgets as fast as it was focusing.
        void Watch(int32 Index,PryorsNeighbourhoodPlan::EWatch Over,bool bSeen,double Dt)
        {
            using PryorsNeighbourhoodPlan::EWatch;
            if (WatchBroken>>Index&1) return;
            double& Time=Watched[Index];
            if (Time<0) { Time=FMath::Min(0.,Time+Dt); return; }
            if (!Live() || !bSeen) { Time=FMath::Max(0.,Time-Dt); return; }
            Time+=Dt;
            if (Time<WatchSeconds) return;
            Time=-WatchRest;
            Warn(TEXT("Photo taken"),Over==EWatch::Door ? TEXT("House door") : Over==EWatch::Gate ? TEXT("At the gate") :
                Over==EWatch::Container ? TEXT("Plantation container") : TEXT("Behind the house"),0,true);
        }
        // A stranger inside what the device watches.
        void See(bool bCamera,int32 Index)
        {
            if (!Live() || !Has(bCamera ? Kit::Camera : Kit::Sensor,Index) || (bCamera ? (Broken>>Index&1)!=0 : Now<Asleep[Index])) return;
            if (Now-Noticed[bCamera][Index]>=20) Warn(bCamera ? TEXT("Photo taken") : TEXT("Movement"),Place(bCamera ? ESpot::Camera : ESpot::Sensor,Index),0,bCamera);
            Noticed[bCamera][Index]=Now;
        }
    };
}
